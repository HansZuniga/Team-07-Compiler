# 03. Tabla ACTION/GOTO y operación del parser

## 1. Qué decide cada tabla

ACTION usa el estado actual y el terminal que sigue en la entrada para decidir shift, reduce, accept o error. GOTO usa el estado que queda expuesto después de una reducción y el no terminal recién construido para decidir el siguiente estado. **Reduce pertenece a ACTION; GOTO no es la tabla de reducciones.**

Ambas tablas pueden añadir un estado a la pila, pero representan pasos diferentes. Shift consume un terminal de la entrada y crea su hoja. GOTO ocurre después de reemplazar símbolos por un no terminal, sin consumir un token nuevo.

Consulta | Resultado | Efecto sobre la entrada
--- | --- | ---
ACTION[i, terminal] = shift j | Apilar hoja y estado j. | Avanza exactamente un token.
ACTION[i, terminal] = reduce p | Aplicar producción p y después consultar GOTO. | No avanza el lookahead.
GOTO[i, A] = j | Apilar el nodo A y estado j. | No consume entrada.
ACTION[i, $] = accept | Aceptar Program completo. | Termina el análisis sintáctico.
ACTION vacía | Reportar error sintáctico. | No inventar tokens ni elegir una acción arbitraria.

## 2. Cómo se llena ACTION

Para una transición de Ii a Ij con un terminal t, se escribe shift j en ACTION[i,t]. Para un ítem completo `[A -> alpha •, a]`, con A distinto del símbolo aumentado, se coloca reduce por esa producción en ACTION[i,a]. No se llena toda la fila ni se consulta FOLLOW(A) para extenderla.

Para `[Start -> Program •, $]` se escribe accept en ACTION[i,$]. No se añade una reducción ordinaria p0. Para transiciones con un no terminal A se escribe GOTO[i,A]=j. Una celda sin acción permitida representa error, aunque no exista físicamente en el JSON disperso.

Un conflicto shift/reduce significa que una misma celda recibió un desplazamiento y una reducción. Un conflicto reduce/reduce significa que recibió dos reducciones distintas. El cargador debe rechazar una tabla conflictiva: no basta con conservar el último valor escrito. En la colección de este modelo no se encontraron conflictos.

## 3. Tamaño y representación

Hay 32 terminales de la gramática y la marca `$`: 33 columnas posibles de ACTION. Hay 28 no terminales contando Start; Start no necesita una transición ordinaria de GOTO. Con 301 estados, la representación rectangular conceptual puede contener muchas celdas vacías. El recurso guarda solo 3210 celdas ACTION y 570 celdas GOTO ocupadas.

Esta distinción importa al mostrar la tabla en la web: una columna no visible o una celda no almacenada no debe confundirse con una acción omitida por error. Las columnas deben obtenerse de la gramática y las entradas, sin fijar el total antiguo de 50 columnas.

## 4. Formato de intercambio

La gramática usa objetos con id, lhs y rhs. rhs vacío representa epsilon. La tabla usa dos listas, action y goto. Los campos y códigos conservan el formato que el motor original lee con ParsingTable.from_files.

```json
{
  "action": [
    {"state": 0, "terminal": "...", "actions": [["s", 1]]}
  ],
  "goto": [
    {"state": 0, "nonterminal": "...", "target": 2}
  ]
}
```

El fragmento anterior ilustra el esquema, no una celda real: los destinos válidos se obtienen de la colección. Los códigos son s para shift, r para reduce y acc para accept. Cada celda ocupada debe tener una única acción. Un destino de reducción es un ID de producción; un destino de shift o GOTO es un ID de estado. Intercambiarlos produce errores difíciles de detectar solo por el número.

## 5. Invariantes del motor

La pila de estados inicia en [0]. La pila de nodos inicia vacía. Siempre debe cumplirse `len(estados) = len(nodos) + 1`. El cursor apunta al siguiente terminal no consumido y la lista termina en `$`.

En shift se agrega la hoja del token y su nuevo estado. En reduce A -> beta se retiran tantos nodos y estados como símbolos tenga beta; esos nodos se conservan como hijos, de izquierda a derecha. Se consulta GOTO con el estado expuesto y A, se construye el nuevo nodo y se apila. Para epsilon no se retira ningún elemento; el nuevo nodo tiene cero hijos.

```text
s := tope(estados)
t := terminal[cursor]
a := ACTION[s,t]
si a = shift j:
  apilar hoja(t), j
  cursor := cursor + 1
si a = reduce (A -> beta):
  hijos := últimos |beta| nodos, conservando su orden
  retirar |beta| nodos y estados
  j := GOTO[tope(estados), A]
  apilar nodo(A,hijos), j
si a = accept: devolver raíz Program
si no existe a: error sintáctico
```

Una reducción no significa ejecutar una suma ni modificar una variable del programa. Reconoce una estructura y construye un nodo. El valor y los tipos se procesan después mediante SDT y generación/ejecución, según el contrato del proyecto.

## 6. Traza real de una declaración independiente

La entrada `int x = 10;` se adapta a `int ID = INT ; $`. La siguiente traza se obtuvo con el parser original cargando los recursos ampliados. Se muestran las pilas antes de cada acción. Sus estados pertenecen a esta gramática; no deben compararse con números del modelo anterior.

Paso | Estados | Símbolos / lookahead | Acción
--- | --- | --- | ---
1 | 0 | (vacía) / int | shift 32
2 | 0 32 | int / ID | reduce 8 (Type -> int), goto 24
3 | 0 24 | Type / ID | shift 73
4 | 0 24 73 | Type ID / = | shift 133
5 | 0 24 73 133 | Type ID = / INT | shift 15
6 | 0 24 73 133 15 | Type ID = INT / ; | reduce 46 (Primary -> INT), goto 18
7 | 0 24 73 133 18 | Type ID = Primary / ; | reduce 44 (Unary -> Primary), goto 25
8 | 0 24 73 133 25 | Type ID = Unary / ; | reduce 40 (Mul -> Unary), goto 17
9 | 0 24 73 133 17 | Type ID = Mul / ; | reduce 36 (Add -> Mul), goto 6
10 | 0 24 73 133 6 | Type ID = Add / ; | reduce 33 (Relation -> Add), goto 20
11 | 0 24 73 133 20 | Type ID = Relation / ; | reduce 28 (Equality -> Relation), goto 10
12 | 0 24 73 133 10 | Type ID = Equality / ; | reduce 25 (Expr -> Equality), goto 197
13 | 0 24 73 133 197 | Type ID = Expr / ; | reduce 11 (Init -> = Expr), goto 134
14 | 0 24 73 134 | Type ID Init / ; | shift 198
15 | 0 24 73 134 198 | Type ID Init ; / $ | reduce 7 (Decl -> Type ID Init ;), goto 9
16 | 0 9 | Decl / $ | reduce 53 (Unit -> Decl), goto 26
17 | 0 26 | Unit / $ | reduce 52 (Units -> Unit), goto 27
18 | 0 27 | Units / $ | reduce 1 (Program -> Units), goto 19
19 | 0 19 | Program / $ | accept

### Tres observaciones del ejemplo

El estado después de reconocer Type ID es I73. Allí el lookahead `=` permite continuar el inicializador; `;` permite el inicializador vacío. Al llegar al literal entero, el estado I15 contiene una reducción Primary -> INT válida con sus lookaheads. Esa reducción no consume el punto y coma: primero se completa la cadena Primary, Unary, Mul, Add, Relation, Equality y Expr.

La aceptación ocurre en I19 al ver `$`. El nodo final es Program y contiene todas las unidades. Puede haber muchas reducciones aunque la entrada tenga pocos tokens; por eso el número de pasos de la traza no coincide con tokens, producciones ni estados totales.

## 7. Fila contextual después de Type ID

Estas son las celdas ocupadas del estado I73. Una ausencia de ID en esa fila implica que una segunda variable contigua, sin coma o separador definido, no es válida en ese contexto.

Consulta | Valor
--- | ---
ACTION[73,(] | [['r', 57]]
ACTION[73,;] | [['r', 12]]
ACTION[73,=] | [['s', 133]]
GOTO[73,Init] | 134

## 8. Árbol, traza y semántica

El árbol es la estructura reconocida, la traza es el registro de decisiones y el parser es el algoritmo que produce ambos. Leer las hojas de izquierda a derecha recupera el orden de tokens. Construirlo bottom-up significa crear padres mediante reducciones; no obliga a recorrerlo después en un único orden universal.

SDT puede recorrer declaraciones antes de sus usos y generar expresiones por sus dependencias. En control de flujo, el visitante debe colocar etiquetas y saltos alrededor del cuerpo. La página debe distinguir árbol de sintaxis, tabla de tokens y traza para que no parezcan tres implementaciones diferentes del parser.

## 9. Errores y validación de recursos

Una celda vacía provoca el primer error sintáctico. Deben conservarse línea, columna, token inesperado, estado y terminales esperados en los detalles. El resumen del proyecto sigue siendo Parsing error in line n. El motor original tiene una heurística para atribuir un punto y coma faltante a la línea del token anterior; es una mejora diagnóstica, no recuperación para continuar compilando.

Un GOTO inexistente después de una reducción válida, una producción desconocida o una tabla conflictiva son problemas de recursos del compilador, no fallos del programa del alumno. Se deben reportar como errores de configuración, sin disfrazarlos de un token inesperado.

Al integrar: cargar gramática y tabla de la misma versión, revisar destinos y producciones, ejecutar ejemplos aceptados y rechazados, y actualizar las pruebas que asumían la antigua raíz de main. Las 41 pruebas del modelo ampliado cubren las 70 producciones del lenguaje; esa evidencia se detalla en el documento 08.
