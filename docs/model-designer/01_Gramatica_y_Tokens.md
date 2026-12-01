# 01. Gramática y contrato de entrada

## 1. Qué lenguaje se define

La gramática establece qué estructuras puede reconocer el parser. El lexer identifica unidades como identificadores, números y signos; el parser verifica cómo se combinan. Aceptar todos los tokens no equivale a aceptar cualquier programa de C. Este documento define un lenguaje educativo con sintaxis de C y un alcance cerrado, para que la implementación y sus pruebas tengan un contrato verificable.

La ampliación elimina la obligación de escribir todo dentro de main. Se admiten fragmentos independientes, variables globales y varias funciones en un mismo archivo, con parámetros numéricos y llamadas. Se conserva el parser CLR(1); se modifica la gramática y se reconstruye su autómata. Cambiar únicamente una condición en la interfaz no basta.

## 2. Dos modos de entrada

### Fragmento sin funciones

Si ninguna unidad superior es una definición de función, las declaraciones y sentencias se validan en orden de aparición y se ejecutan en una región sintética llamada `__fragment__`. Esta región pertenece al modelo intermedio; no se agrega texto artificial a la entrada ni se inventan líneas de main.

```c
int x = 10;
x = x + 2;
return x;
```

El fragmento devuelve 12. Si no ejecuta return, termina con 0. Una declaración aislada `int x = 10;` es válida y, al ejecutarse como fragmento, termina con 0. Su objetivo es permitir las entradas cortas usadas por el profesor.

### Programa o biblioteca con funciones

Si aparece alguna definición de función, las unidades superiores deben ser funciones o declaraciones globales. Las sentencias ejecutables sueltas fuera de funciones se rechazan semánticamente. La gramática acepta una estructura general de unidades; el SDT impone esta distinción para dar un diagnóstico específico.

```c
int base = 10;
int sumar(int a, int b) { return a + b; }
int main() { return sumar(base, 2); }
```

El programa devuelve 12. Las firmas de las funciones y los nombres globales se registran antes de validar los cuerpos; por eso una función puede llamar a otra definida después. Esta política forma parte del lenguaje educativo: no exige un prototipo previo como otras variantes de C.

Una biblioteca con funciones pero sin main puede analizarse y generar TAC. Ejecutarla exige seleccionar una función y proporcionar sus argumentos. No se debe reportar un error de sintaxis por carecer de main, ni ejecutar silenciosamente la primera función.

## 3. Alcance y exclusiones

Elemento | Política
--- | ---
Tipos declarables | int, float y char; retornos y parámetros usan esos mismos tipos.
Funciones | Definiciones completas en el mismo archivo; sin sobrecarga, prototipos ni funciones anidadas.
Control | if, if/else, while y bloques anidados.
Expresiones | Aritmética, comparaciones, operadores unarios, llamadas, paréntesis y asignación a ID.
main | Si existe, debe tener firma int main() sin parámetros.
Cadenas | Se reconocen como STRING para diagnosticar su uso; SDT rechaza su ejecución.
No incluido | void, #include, printf, arreglos, punteros, estructuras, for, &&, \|\|, `++`, `--` y enlace de varios archivos.

La modularidad alcanzada consiste en separar responsabilidades en funciones del archivo. No se afirma que el proyecto compile programas arbitrarios de C ni que implemente la ABI de una plataforma.

## 4. Interfaz entre lexer y parser

El lexer conserva tipo, lexema, línea y columna. El adaptador de tokens traduce cada token al terminal de la gramática y agrega `$` una sola vez al final. El parser consulta el terminal; el árbol conserva el lexema para que SDT distinga, por ejemplo, las variables x y y aunque ambas usen ID.

Entrada | Terminal | Información que debe conservarse
--- | --- | ---
x o sumar | ID | Nombre y posición; no se sustituyen todos los nombres por una misma variable.
10 | INT | Lexema decimal y posición.
2.5 | FLOAT | Lexema real y posición.
'a' | CHAR | Un carácter válido; su representación numérica se define después.
"hola" | STRING | Lexema para diagnóstico semántico.
int, if, return | Literal de palabra reservada | No se clasifican como ID si están reservadas.
main | main | El lexer actual lo separa; la gramática contiene su nombre y su llamada.
=, ==, ;, ( | Signo literal | Conservar la diferencia entre asignación y comparación.
Fin de archivo | $ | Marca artificial de fin; no es una línea nueva del programa.

Las comillas simples deben encerrar un carácter o un escape admitido por el lexer. `''` y `'ab'` no representan un literal char válido en este modelo. Los comentarios y espacios no llegan como terminales sintácticos. Una entrada léxicamente inválida no debe pasar a parsing.

## 5. Gramática completa

La numeración es parte del contrato con SDT y el generador. Hay 71 producciones en total: p0 es la aumentada y p1–p70 son las 70 producciones del lenguaje. epsilon se almacena como lado derecho vacío; no se envía al parser como token.

```
p0: Start -> Program
p1: Program -> Units
p2: Block -> { Items }
p3: Items -> Items Item
p4: Items -> epsilon
p5: Item -> Decl
p6: Item -> Stmt
p7: Decl -> Type ID Init ;
p8: Type -> int
p9: Type -> float
p10: Type -> char
p11: Init -> = Expr
p12: Init -> epsilon
p13: Stmt -> Matched
p14: Stmt -> Unmatched
p15: Matched -> Simple
p16: Matched -> Block
p17: Matched -> if ( Expr ) Matched else Matched
p18: Matched -> while ( Expr ) Matched
p19: Unmatched -> if ( Expr ) Stmt
p20: Unmatched -> if ( Expr ) Matched else Unmatched
p21: Unmatched -> while ( Expr ) Unmatched
p22: Simple -> Expr ;
p23: Simple -> return Expr ;
p24: Simple -> ;
p25: Expr -> Equality
p26: Equality -> Equality == Relation
p27: Equality -> Equality != Relation
p28: Equality -> Relation
p29: Relation -> Relation < Add
p30: Relation -> Relation <= Add
p31: Relation -> Relation > Add
p32: Relation -> Relation >= Add
p33: Relation -> Add
p34: Add -> Add + Mul
p35: Add -> Add - Mul
p36: Add -> Mul
p37: Mul -> Mul * Unary
p38: Mul -> Mul / Unary
p39: Mul -> Mul % Unary
p40: Mul -> Unary
p41: Unary -> + Unary
p42: Unary -> - Unary
p43: Unary -> ! Unary
p44: Unary -> Primary
p45: Primary -> ID
p46: Primary -> INT
p47: Primary -> FLOAT
p48: Primary -> CHAR
p49: Primary -> STRING
p50: Primary -> ( Expr )
p51: Units -> Units Unit
p52: Units -> Unit
p53: Unit -> Decl
p54: Unit -> Stmt
p55: Unit -> Function
p56: Function -> Type FunctionName ( ParamsOpt ) Block
p57: FunctionName -> ID
p58: FunctionName -> main
p59: ParamsOpt -> Params
p60: ParamsOpt -> epsilon
p61: Params -> Params , Param
p62: Params -> Param
p63: Param -> Type ID
p64: Primary -> ID ( ArgsOpt )
p65: Primary -> main ( ArgsOpt )
p66: ArgsOpt -> Args
p67: ArgsOpt -> epsilon
p68: Args -> Args , Expr
p69: Args -> Expr
p70: Expr -> ID = Expr
```

## 6. Precedencia y asociatividad

La prioridad está en los niveles de la gramática. Primary reconoce átomos y paréntesis; Unary los envuelve; Mul combina factores; Add combina términos; Relation y Equality forman comparaciones; Expr incorpora asignación. Así, una suma recibe como hijo un Mul ya formado y no puede cambiar arbitrariamente su agrupación.

Nivel, de mayor a menor | Operadores | Asociación
--- | --- | ---
Primary | literales, ID, llamadas y paréntesis | Los paréntesis fijan el grupo.
Unary | +, -, ! | A la derecha por Unary -> operador Unary.
Mul | *, /, % | A la izquierda por recursión izquierda.
Add | +, - | A la izquierda por recursión izquierda.
Relation | <, <=, >, >= | A la izquierda.
Equality | ==, != | A la izquierda.
Expr | ID = Expr | A la derecha.

En `2 + 3 * 4`, el nodo de multiplicación forma el hijo derecho de la suma; el resultado es 14. En `8 - 3 - 1`, la estructura es `(8 - 3) - 1`, resultado 4. `a = b = 3` asigna primero a b y después a a. No se permiten destinos arbitrarios como `(a + 1) = 3`.

## 7. Recursión izquierda y dangling else

CLR(1) puede analizar reglas como `Add -> Add + Mul`: no intenta expandir recursivamente Add antes de consumir entrada. Usa estados y reducciones. La recursión izquierda describe de forma natural cadenas con asociación izquierda. Un parser predictivo LL(1) directo sí necesitaría transformar estas reglas y volver a definir cómo reconstruye la asociación.

Las producciones Matched y Unmatched separan sentencias cuyos if ya tienen else de aquellas que todavía pueden recibirlo. Con esto, el else se asocia al if pendiente más cercano. No se elige una acción al azar ante un conflicto ni se supone que el lookahead vuelva no ambigua cualquier gramática.

## 8. Ejemplos de aceptación y rechazo

```c
int function(int a) { return a = a + 1; }
```

La biblioteca anterior es sintáctica y semánticamente válida. Al seleccionar function con argumento 4 devuelve 5. La aceptación de la asignación como expresión se incorpora con p70; no se confunde con el operador ==.

```c
int main() { return 0; }
int x = 10;
```

Es válido: x se registra como global aunque aparezca después de main. En cambio, `int main(){return 0;} x = 3;` se rechaza por mezclar funciones con una sentencia externa. `void main(){}` está fuera de los tipos soportados y produce error sintáctico.

## 9. Migración que debe implementar el desarrollador

p1 cambia de una cabecera fija de main a Program -> Units. p22 deja de ser una asignación especial y se convierte en sentencia de expresión. p51–p70 incorporan unidades, funciones, parámetros, argumentos, llamadas y asignación. Los demás IDs conservan su significado anterior.

Al cambiar estas reglas también cambian los estados y varias posiciones del árbol. Deben regenerarse ACTION/GOTO y actualizarse los visitantes SDT y TAC; no se conservan las rutas fijas de la web a estados del modelo anterior. El criterio de cierre es aceptar los ejemplos incluidos y rechazar las construcciones excluidas con diagnósticos coherentes.
