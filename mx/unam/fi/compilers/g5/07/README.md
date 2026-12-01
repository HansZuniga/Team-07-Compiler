# unam.fi.compilers.g5.07 — Compiler

> Base importada de [Team-07-Parser-SDT](https://github.com/HansZuniga/Team-07-Parser-SDT).
> Los números de issue en este archivo se refieren a ese repositorio.

## Estructura

```
07/
├── resources/
│   ├── keywords.txt          # print, int, float, char, return, if, else, while
│   └── parser/               # gramatica.json + action_goto.json (Model Designer, #2-#4)
├── src/main/
│   ├── lexer.py              # Lexer del proyecto anterior (+ float/char/while y 'c')
│   ├── token_stream.py       # Puente lexer -> parser: tokens a terminales + $
│   ├── clr1_parser.py        # Motor CLR(1): shift/reduce/goto/accept, árbol y traza
│   ├── sdt.py                # SDT: tabla de símbolos, ámbitos y tipos
│   ├── tac.py                # Cuádruplas y contenedor del código de tres direcciones
│   ├── codegen.py            # Generador de código intermedio
│   ├── linker.py             # Etiquetas -> direcciones
│   ├── executor.py           # Máquina virtual
│   └── main.py               # CLI
├── examples/                 # programas de ejemplo
└── tests/                    # pytest
    └── cases/                # programas de prueba + salida esperada (#10)
```

## Lexer → parser (issue #7)

El parser no vuelve a hacer análisis léxico: `token_stream.py` ejecuta el
lexer, se detiene si hubo errores léxicos (`Lexical error in line n`) y
traduce cada token al terminal de la gramática:

| Token del lexer          | Terminal     |
|--------------------------|--------------|
| `KEYWORD 'int'`          | `int`        |
| `IDENTIFIER 'main'`      | `main`       |
| `IDENTIFIER 'x'`         | `ID`         |
| `CONSTANT '10'`          | `INT`        |
| `CONSTANT '3.5'`         | `FLOAT`      |
| `LITERAL 'a'`            | `CHAR`       |
| `LITERAL "hola"`         | `STRING`     |
| `OPERATOR '='`           | `=`          |
| `PUNCTUATION ';'`        | `;`          |
| fin de la entrada        | `$`          |

Cada `Terminal` conserva el token original (lexema, línea, columna) para los
mensajes de error del parser y para el SDT.

> Los nombres de los terminales son los de la gramática CLR(1) del equipo
> (producciones 0-70). `main` sigue siendo `IDENTIFIER` en el
> lexer (en C no es palabra reservada); solo su terminal es `main`, porque
> la gramática lo distingue en `FunctionName` y en las llamadas. El lexer reconoce además
> los operadores `%` y `!` que usa la gramática.

```python
from token_stream import tokenize_source, LexicalError

terminals = tokenize_source("int x = 10;")
[t.symbol for t in terminals]   # ['int', 'ID', '=', 'INT', ';', '$']
```

## Motor CLR(1) (issue #5)

`clr1_parser.py` no calcula la colección LR(1): lee la gramática y la tabla
ACTION/GOTO del Model Designer desde `resources/parser/`:

- `gramatica.json`: producciones `{id, lhs, rhs}` (rhs vacío = epsilon).
- `action_goto.json`: `action` con `["s", n]`, `["r", p]` o `["acc", 0]` y
  `goto` con `{state, nonterminal, target}`. Si una celda trae más de una
  acción (conflicto), la tabla se rechaza.

En cada paso consulta `ACTION[estado, terminal]`: *shift* apila el estado y
avanza; *reduce* saca `|rhs|` estados y apila `GOTO[estado, lhs]`; *accept*
termina con `Parsing Success!`; una celda vacía da `Parsing error in line n`.

Cada reducción crea un nodo del árbol (`ParseNode`: símbolo, producción,
hijos y, en las hojas, el `Terminal` con lexema y línea). La raíz es
`Program` y queda lista para el SDT (#8).

**Línea del error.** Un `;` faltante se detecta hasta leer el siguiente
token, que suele estar en la línea de abajo. El parser prueba insertar un
`;`: si con él el token siguiente sí puede continuar, reporta la línea del
token anterior (donde faltó el `;`). Si no, reporta la línea del token
inesperado.

```python
from token_stream import tokenize_source
from clr1_parser import Parser, ParseError

parser = Parser()
try:
    result = parser.parse(tokenize_source(codigo), trace=True)
    print(result.message)        # Parsing Success!
    result.tree                  # raíz del árbol
    result.steps                 # traza paso a paso
except ParseError as error:
    print(error)                 # Parsing error in line n
```

## SDT / análisis semántico (issue #8)

`sdt.py` recorre el árbol que entrega el parser y aplica en cada nodo la
acción semántica de su producción, según el documento del equipo
"04. Reglas semánticas y tabla de símbolos". Solo revisa nombres y tipos; no
ejecuta el programa.

- **Modos:** un archivo sin funciones es un *fragmento* y se revisa en
  orden. Si hay alguna función es un *programa*: solo admite funciones y
  globales, y se revisa en tres pases (firmas y globales, inicializadores
  globales, cuerpos), así que una función puede llamar a otra posterior.
- **Ámbitos:** el nivel superior es el 0; cada función abre uno que
  comparten sus parámetros y su bloque exterior. Se busca del
  más interno al más externo; se permite sombrear en un bloque interior,
  pero no declarar dos veces en el mismo. La tabla conserva todos los
  registros aunque el bloque ya se haya cerrado.
- **Tipos:** inicializar, asignar y `return` admiten la misma clase o una
  más amplia (`char -> int -> float`). Las cadenas no se asignan a nada.

| Destino \ origen | char | int | float |
|------------------|------|-----|-------|
| char             | sí   | no  | no    |
| int              | sí   | sí  | no    |
| float            | sí   | sí  | sí    |

- `+ - * /` piden números (char sube a int; float si hay algún float);
  `%` solo char/int; comparaciones y `!` dan int; `return` debe ser
  compatible con el tipo de la función (int en un fragmento). La asignación
  es una expresión con el tipo de su destino.

Se reporta el primer error, con la línea del token responsable:

| Código | Error | Ejemplo |
|--------|-------|---------|
| SEM001 | declaración duplicada en el mismo ámbito | `int x; int x;` |
| SEM002 | identificador no declarado | `y = 1;` |
| SEM003 | asignación o argumento incompatible | `char c; c = c + 1;` |
| SEM004 | inicialización incompatible | `int x = 2.5;` |
| SEM005 | cadena u operando no permitido | `float f; int m = f % 2;` |
| SEM007 | `return` no compatible con la función | `return 2.5;` |
| SEM008 | variable leída en su propio inicializador | `int x = x;` |
| SEM009 | el nombre llamado no es una función visible | `foo(1);` |
| SEM010 | cantidad de argumentos incorrecta | `f(1, 2)` si recibe uno |
| SEM011 | inicializador global no constante | `int g = f();` |
| SEM012 | sentencia fuera de una función | `x = 1;` junto a `main` |
| SEM013 | firma de `main` inválida | `float main()` |

El documento agrupa SEM004 y SEM007 en SEM003; aquí se conservan. SEM006
desapareció: las cadenas ya se rechazan con SEM005.

```
Parsing Success!
SDT Verified!            # o: SDT error in line n
```

## Código intermedio

`codegen.py` recorre el árbol ya verificado por el SDT y emite cuádruplas
`(op, arg1, arg2, result)` con su línea fuente, según los documentos "05.
Modelo de código de tres direcciones" y "06. Esquema de traducción por
producción". Usa los tipos y las declaraciones que guardó el SDT; no vuelve a
buscar nombres.

- Cada variable se llama `nombre_(ámbito+1)`: `x_1` es global, `x_2` ya es
  otra `x`. Los temporales son `t1, t2, ...` y las etiquetas `L1, L2, ...`.
- El operando izquierdo y cada argumento se copian a un temporal antes de
  evaluar lo que sigue, para que una asignación posterior no los cambie.
- `char -> int` no emite nada; la conversión a `float` emite `itof`.
- Los globales se reservan con cero y después se inicializan en
  `global_init`; una local sin inicializador recibe cero.
- Una función cuyo final se puede alcanzar termina con `return` cero.

## Linker y ejecutor

`linker.py` cambia la etiqueta de cada salto por su dirección dentro de la
misma función y revisa las referencias (`LINK001` etiqueta duplicada,
`LINK002` destino inexistente, `LINK003` función inexistente).

`executor.py` ejecuta `global_init` y después la función de entrada (`main`,
el fragmento, o la que se elija). Cada llamada crea un marco en una pila
propia. La división entera trunca hacia cero y el residuo lleva el signo del
dividendo, como en C.

| Código | Error de ejecución |
|--------|--------------------|
| RUN001 | división entre cero |
| RUN002 | módulo entre cero |
| RUN003 | límite de instrucciones (100000 por defecto) |
| RUN004 | reservado: toda variable empieza en cero |
| RUN005 | valor `float` no finito |
| RUN006 | límite de marcos (64 por defecto) |
| RUN007 | sin función de entrada, o argumentos inválidos |

```
Parsing Success!
SDT Verified!
Return value: 14         # o: Runtime error in line n + RUN001: Division by zero.
```

## Uso

Desde `src/main/`:

```bash
python main.py                                  # ejemplo del profesor
python main.py --file programa.c                # tabla de tokens
python main.py --text "int x = 10;" --terminals # lo que recibe el parser
python main.py --file programa.c --parse        # Parsing Success! / error
python main.py --file programa.c --trace        # pasos shift/reduce
python main.py --file programa.c --tree         # árbol de parseo
python main.py --file programa.c --sdt          # parser + SDT
python main.py --file programa.c --symbols      # parser + SDT + tabla de símbolos
python main.py --file programa.c --run          # compila y ejecuta
python main.py --file programa.c --tac          # código intermedio (sin ejecutar)
python main.py --file programa.c --exec-trace   # ejecuta y muestra cada instrucción
python main.py --file programa.c --vars         # ejecuta y muestra las variables
python main.py --file biblioteca.c --run --entry function --args "[4]"
python main.py --file programa.c --run --max-instructions 200 --max-frames 8
```

## Pruebas

Desde `07/`:

```bash
python -m pytest tests
```

Las pruebas con la gramática completa se saltan (`skipped`) si
`resources/parser/` todavía no tiene los archivos del Model Designer.

### Casos de prueba

`tests/cases/` tiene 85 programas en seis categorías. Cada caso es un `.c` y
un `.expected` con la salida exacta que debe dar `main.py --file <caso>` con
`--sdt`, o con `--run` en `execution/` y `runtime/`. `descriptions.json`
describe cada uno y guarda sus opciones si necesita otras.

Los casos 01 a 41 de `execution/` y `runtime/` y sus resultados son los del
documento 08 del Model Designer; los demás se calcularon a mano.

| Carpeta | Categoría | Salida |
|---------|-----------|--------|
| `valid/` (12) | sintaxis y semántica válidas | `Parsing Success!` + `SDT Verified!` |
| `syntax/` (10) | sintaxis inválida | `Parsing error in line n` |
| `semantic/` (14) | sintaxis válida, semántica inválida | `Parsing Success!` + `SDT error in line n` |
| `lexical/` (7) | errores léxicos | `Lexical error in line n` |
| `execution/` (33) | ejecución correcta | `Return value: n` |
| `runtime/` (9) | errores de ejecución | `Runtime error in line n` + código |

```bash
python tests/cases/run_cases.py              # esperado vs. obtenido
python tests/cases/run_cases.py --markdown   # regenera tests/cases/RESULTS.md
```

`tests/test_cases.py` corre los mismos casos dentro de pytest.
`RESULTS.md` documenta la salida esperada y la obtenida de cada caso.
