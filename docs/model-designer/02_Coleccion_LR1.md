# 02. Construcción del autómata CLR(1)

## 1. Para qué se construye

El autómata resume los prefijos que el parser puede haber reconocido. Un estado no es una producción ni un token: es un conjunto de ítems que describe alternativas todavía compatibles con lo leído. El número de estados depende de la gramática y de sus contextos; no debe confundirse con el número de reglas.

La colección se calcula al preparar los recursos del compilador. Durante un análisis normal, el motor carga la gramática y ACTION/GOTO; no vuelve a ejecutar CLOSURE para cada token. La traza registra las consultas del motor a esos recursos.

## 2. Notación de un ítem

Un ítem LR(1) se escribe `[A -> alpha • beta, a]`. El punto separa la parte reconocida de la pendiente. El símbolo a es el lookahead: un terminal que autoriza esa reducción cuando el punto llegue al final. No es necesariamente el símbolo que está inmediatamente después del punto ni significa ejecutar lectura adicional.

```text
[Decl -> Type ID • Init ;, a]
```

Type e ID ya se reconocieron; falta Init y después el punto y coma. Para decidir qué puede empezar Init se expande el no terminal, sin mover el punto de la regla original. Si una producción es vacía, su ítem tiene el punto al final desde el principio: puede reducir sin consumir tokens, pero solo con los lookaheads autorizados.

## 3. FIRST y FOLLOW

FIRST de una secuencia contiene los terminales con los que puede comenzar una cadena derivada de ella. Si puede ser vacía, incluye epsilon. Para calcular FIRST(X Y), se incorpora FIRST(X) sin epsilon y se continúa con Y solo si X es anulable.

FOLLOW(A) reúne terminales que pueden aparecer después de A en alguna derivación. Se incluye aquí para documentación y comparación con SLR. **CLR(1) no usa FOLLOW(A) como permiso global para todas las reducciones de A**: usa el lookahead del ítem concreto, calculado durante el cierre.

En `[A -> alpha • B beta, a]`, los nuevos ítems de B reciben `FIRST(beta a)`, sin epsilon. Si beta es anulable, el terminal a puede propagarse. El cálculo no consiste en copiar FIRST(B).

### Ejemplo de inicializador

En `Decl -> Type ID • Init ;`, beta es `;`. Por tanto, FIRST(beta a) = {;}, sin importar el lookahead exterior. El cierre agrega:

```text
[Init -> • = Expr, ;]
[Init -> •, ;]
```

Con `int x;`, el inicializador vacío se reduce al ver `;`. Con `int x = 10;`, se desplaza `=`. Con `int x y;`, un ID no autoriza el inicializador vacío y se detecta error. Es la diferencia entre un contexto permitido y una reducción demasiado general.

### Ejemplo de lista de sentencias

En `Block -> { • Items }, a`, primero se agregan las reglas de Items con lookahead `}`. La regla recursiva `Items -> • Items Item` también obliga a cerrar Items; allí FIRST(Item seguido del lookahead) agrega los inicios de Item. El punto fijo puede ampliar los lookaheads aunque inicialmente solo se viera `}`. La recursión se procesa con un conjunto de ítems visitados; no genera una expansión infinita.

## 4. Algoritmo CLOSURE

```text
closure(K):
  I := copia de K
  pendientes := ítems de K
  mientras haya pendientes:
    retirar [A -> alpha • B beta, a]
    si B es no terminal:
      para cada b en FIRST(beta a), excluyendo epsilon:
        para cada producción B -> gamma:
          nuevo := [B -> • gamma, b]
          si nuevo no está en I:
            agregarlo a I y a pendientes
  devolver I
```

Un ítem se identifica por producción, posición del punto y lookahead. Si cambia cualquiera de esos tres componentes, es distinto. El algoritmo termina porque hay un número finito de producciones, posiciones y terminales posibles. No se agregan todas las producciones de la gramática por costumbre: solo las alcanzadas por un no terminal inmediatamente después del punto.

## 5. Algoritmo GOTO y colección

```text
goto(I, X):
  K := ítems de I cuyo punto está antes de X,
       avanzando ese punto una posición
  devolver closure(K)

I0 := closure({[Start -> • Program, $]})
registrar I0
para cada estado pendiente I:
  para cada símbolo X que aparece después de un punto:
    J := goto(I, X)
    reutilizar J si el conjunto completo ya existe
    en otro caso, registrar un estado nuevo
    guardar la transición I --X--> J
```

La igualdad canónica compara conjuntos completos de ítems LR(1), incluidos sus lookaheads. No se fusionan estados solo por compartir un núcleo LR(0). LALR(1) sí hace esa fusión; suele ahorrar estados, pero puede introducir conflictos reduce/reduce. No se afirma que esa fusión falle en esta gramática sin haberlo medido.

El generador usado ordena símbolos y recorre estados en anchura, de modo que la numeración se reproduce al regenerar los mismos datos. Los números identifican conjuntos; no tienen significado semántico por sí mismos.

## 6. Inicio de la colección ampliada

En el modelo anterior, Program comenzaba obligatoriamente con int main. Ahora Program comienza con Units, que puede derivar una declaración, una sentencia o una función. Por esa razón I0 tiene un cierre más amplio: es un cambio esperado del alcance, no evidencia de que se hayan insertado reglas sin criterio.

### I0 completo, con lookaheads agrupados

Agrupar la presentación no fusiona estados: una fila con varios lookaheads representa varios ítems del mismo estado.

Ítem | Lookaheads
--- | ---
p0: Start -> • Program | $
p1: Program -> • Units | $
p2: Block -> • { Items } | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p7: Decl -> • Type ID Init ; | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p8: Type -> • int | ID, main
p9: Type -> • float | ID, main
p10: Type -> • char | ID, main
p13: Stmt -> • Matched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p14: Stmt -> • Unmatched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p15: Matched -> • Simple | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p16: Matched -> • Block | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p17: Matched -> • if ( Expr ) Matched else Matched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p18: Matched -> • while ( Expr ) Matched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p19: Unmatched -> • if ( Expr ) Stmt | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p20: Unmatched -> • if ( Expr ) Matched else Unmatched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p21: Unmatched -> • while ( Expr ) Unmatched | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p22: Simple -> • Expr ; | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p23: Simple -> • return Expr ; | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p24: Simple -> • ; | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p25: Expr -> • Equality | ;
p26: Equality -> • Equality == Relation | !=, ;, ==
p27: Equality -> • Equality != Relation | !=, ;, ==
p28: Equality -> • Relation | !=, ;, ==
p29: Relation -> • Relation < Add | !=, ;, <, <=, ==, >, >=
p30: Relation -> • Relation <= Add | !=, ;, <, <=, ==, >, >=
p31: Relation -> • Relation > Add | !=, ;, <, <=, ==, >, >=
p32: Relation -> • Relation >= Add | !=, ;, <, <=, ==, >, >=
p33: Relation -> • Add | !=, ;, <, <=, ==, >, >=
p34: Add -> • Add + Mul | !=, +, -, ;, <, <=, ==, >, >=
p35: Add -> • Add - Mul | !=, +, -, ;, <, <=, ==, >, >=
p36: Add -> • Mul | !=, +, -, ;, <, <=, ==, >, >=
p37: Mul -> • Mul * Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p38: Mul -> • Mul / Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p39: Mul -> • Mul % Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p40: Mul -> • Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p41: Unary -> • + Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p42: Unary -> • - Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p43: Unary -> • ! Unary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p44: Unary -> • Primary | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p45: Primary -> • ID | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p46: Primary -> • INT | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p47: Primary -> • FLOAT | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p48: Primary -> • CHAR | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p49: Primary -> • STRING | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p50: Primary -> • ( Expr ) | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p51: Units -> • Units Unit | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p52: Units -> • Unit | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p53: Unit -> • Decl | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p54: Unit -> • Stmt | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p55: Unit -> • Function | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p56: Function -> • Type FunctionName ( ParamsOpt ) Block | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
p64: Primary -> • ID ( ArgsOpt ) | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p65: Primary -> • main ( ArgsOpt ) | !=, %, *, +, -, /, ;, <, <=, ==, >, >=
p70: Expr -> • ID = Expr | ;

## 7. FIRST y FOLLOW de todos los no terminales

Los siguientes conjuntos proceden de la gramática completa p0–p70. epsilon representa anulabilidad.

No terminal | FIRST | FOLLOW
--- | --- | ---
Add | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | !=, ), +, ,, -, ;, <, <=, ==, >, >=
Args | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | ), ,
ArgsOpt | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, epsilon, main | )
Block | { | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, else, float, if, int, main, return, while, {, }
Decl | char, float, int | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {, }
Equality | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | !=, ), ,, ;, ==
Expr | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | ), ,, ;
Function | char, float, int | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
FunctionName | ID, main | (
Init | =, epsilon | ;
Item | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, { | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {, }
Items | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, epsilon, float, if, int, main, return, while, { | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {, }
Matched | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, if, main, return, while, { | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, else, float, if, int, main, return, while, {, }
Mul | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=
Param | char, float, int | ), ,
Params | char, float, int | ), ,
ParamsOpt | char, epsilon, float, int | )
Primary | (, CHAR, FLOAT, ID, INT, STRING, main | !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=
Program | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, { | $
Relation | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | !=, ), ,, ;, <, <=, ==, >, >=
Simple | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, main, return | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, else, float, if, int, main, return, while, {, }
Start | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, { | $
Stmt | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, if, main, return, while, { | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {, }
Type | char, float, int | ID, main
Unary | !, (, +, -, CHAR, FLOAT, ID, INT, STRING, main | !=, %, ), *, +, ,, -, /, ;, <, <=, ==, >, >=
Unit | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, { | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
Units | !, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, { | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {
Unmatched | if, while | !, $, (, +, -, ;, CHAR, FLOAT, ID, INT, STRING, char, float, if, int, main, return, while, {, }

## 8. Resultado y verificaciones

La construcción produjo 301 estados, 1709 transiciones, 3210 celdas ACTION y 570 celdas GOTO. Hay 31092 ítems LR(1) antes de agrupar visualmente lookaheads. La tabla no presenta celdas con más de una acción. La producción aumentada acepta únicamente cuando el punto termina y el siguiente terminal es `$`.

Estas cifras describen el modelo ampliado. No se deben mezclar con los 161 estados del modelo de un único main ni con el número de producciones. El incremento refleja más contextos sintácticos y tiene un costo de construcción y almacenamiento; por sí solo no implica que analizar cada entrada se vuelva exponencial.

Los controles del generador comprueban cierre hasta punto fijo, destinos existentes, conjuntos repetidos reutilizados, consistencia de FIRST y una sola acción por celda ocupada. La ausencia de conflictos no sustituye las pruebas de entradas correctas e incorrectas.

## 9. Índice completo de estados y transiciones

Se listan todos los estados para localizar un contexto durante la integración. «Ítems» cuenta los LR(1) individuales; «grupos» reúne el mismo par producción/punto con varios lookaheads. Las transiciones indican símbolo y destino. Las celdas vacías de ACTION se explican en el documento 03.

Estado | Ítems / grupos | Transiciones
--- | --- | ---
I0 | 653 / 54 | !→I1; (→I2; +→I3; -→I4; ;→I5; Add→I6; Block→I7; CHAR→I8; Decl→I9; Equality→I10; Expr→I11; FLOAT→I12; Function→I13; ID→I14; INT→I15; Matched→I16; Mul→I17; Primary→I18; Program→I19; Relation→I20; STRING→I21; Simple→I22; Stmt→I23; Type→I24; Unary→I25; Unit→I26; Units→I27; Unmatched→I28; char→I29; float→I30; if→I31; int→I32; main→I33; return→I34; while→I35; {→I36
I1 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I38; main→I33
I2 | 277 / 30 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I46; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I3 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I56; main→I33
I4 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I57; main→I33
I5 | 19 / 1 | Sin transiciones
I6 | 25 / 3 | +→I58; -→I59
I7 | 19 / 1 | Sin transiciones
I8 | 12 / 1 | Sin transiciones
I9 | 19 / 1 | Sin transiciones
I10 | 7 / 3 | !=→I60; ==→I61
I11 | 19 / 1 | ;→I62
I12 | 12 / 1 | Sin transiciones
I13 | 19 / 1 | Sin transiciones
I14 | 25 / 3 | (→I63; =→I64
I15 | 12 / 1 | Sin transiciones
I16 | 19 / 1 | Sin transiciones
I17 | 45 / 4 | %→I65; *→I66; /→I67
I18 | 12 / 1 | Sin transiciones
I19 | 1 / 1 | Sin transiciones
I20 | 31 / 5 | <→I68; <=→I69; >→I70; >=→I71
I21 | 12 / 1 | Sin transiciones
I22 | 19 / 1 | Sin transiciones
I23 | 19 / 1 | Sin transiciones
I24 | 40 / 4 | FunctionName→I72; ID→I73; main→I74
I25 | 12 / 1 | Sin transiciones
I26 | 19 / 1 | Sin transiciones
I27 | 633 / 52 | !→I1; (→I2; +→I3; -→I4; ;→I5; Add→I6; Block→I7; CHAR→I8; Decl→I9; Equality→I10; Expr→I11; FLOAT→I12; Function→I13; ID→I14; INT→I15; Matched→I16; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I22; Stmt→I23; Type→I24; Unary→I25; Unit→I75; Unmatched→I28; char→I29; float→I30; if→I31; int→I32; main→I33; return→I34; while→I35; {→I36
I28 | 19 / 1 | Sin transiciones
I29 | 2 / 1 | Sin transiciones
I30 | 2 / 1 | Sin transiciones
I31 | 57 / 3 | (→I76
I32 | 2 / 1 | Sin transiciones
I33 | 12 / 1 | (→I77
I34 | 284 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I78; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I35 | 38 / 2 | (→I79
I36 | 57 / 3 | Items→I80
I37 | 24 / 2 | (→I63
I38 | 12 / 1 | Sin transiciones
I39 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I82; main→I55
I40 | 277 / 30 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I83; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I41 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I84; main→I55
I42 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I85; main→I55
I43 | 25 / 3 | +→I86; -→I87
I44 | 12 / 1 | Sin transiciones
I45 | 7 / 3 | !=→I88; ==→I89
I46 | 12 / 1 | )→I90
I47 | 12 / 1 | Sin transiciones
I48 | 25 / 3 | (→I91; =→I92
I49 | 12 / 1 | Sin transiciones
I50 | 45 / 4 | %→I93; *→I94; /→I95
I51 | 12 / 1 | Sin transiciones
I52 | 31 / 5 | <→I96; <=→I97; >→I98; >=→I99
I53 | 12 / 1 | Sin transiciones
I54 | 12 / 1 | Sin transiciones
I55 | 12 / 1 | (→I100
I56 | 12 / 1 | Sin transiciones
I57 | 12 / 1 | Sin transiciones
I58 | 201 / 17 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I101; Primary→I18; STRING→I21; Unary→I25; main→I33
I59 | 201 / 17 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I102; Primary→I18; STRING→I21; Unary→I25; main→I33
I60 | 257 / 25 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; Relation→I103; STRING→I21; Unary→I25; main→I33
I61 | 257 / 25 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; Relation→I104; STRING→I21; Unary→I25; main→I33
I62 | 19 / 1 | Sin transiciones
I63 | 312 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I111; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I64 | 266 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I124; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I65 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I125; main→I33
I66 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I126; main→I33
I67 | 156 / 13 | !→I1; (→I2; +→I3; -→I4; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Primary→I18; STRING→I21; Unary→I127; main→I33
I68 | 226 / 20 | !→I1; (→I2; +→I3; -→I4; Add→I128; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; STRING→I21; Unary→I25; main→I33
I69 | 226 / 20 | !→I1; (→I2; +→I3; -→I4; Add→I129; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; STRING→I21; Unary→I25; main→I33
I70 | 226 / 20 | !→I1; (→I2; +→I3; -→I4; Add→I130; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; STRING→I21; Unary→I25; main→I33
I71 | 226 / 20 | !→I1; (→I2; +→I3; -→I4; Add→I131; CHAR→I8; FLOAT→I12; ID→I37; INT→I15; Mul→I17; Primary→I18; STRING→I21; Unary→I25; main→I33
I72 | 19 / 1 | (→I132
I73 | 22 / 4 | =→I133; Init→I134
I74 | 1 / 1 | Sin transiciones
I75 | 19 / 1 | Sin transiciones
I76 | 322 / 32 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I135; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I77 | 312 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I136; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I78 | 19 / 1 | ;→I137
I79 | 303 / 31 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I138; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I80 | 610 / 50 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Decl→I141; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Item→I143; Matched→I144; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Stmt→I146; Type→I147; Unary→I25; Unmatched→I148; char→I149; float→I150; if→I151; int→I152; main→I33; return→I153; while→I154; {→I155; }→I156
I81 | 24 / 2 | (→I91
I82 | 12 / 1 | Sin transiciones
I83 | 12 / 1 | )→I157
I84 | 12 / 1 | Sin transiciones
I85 | 12 / 1 | Sin transiciones
I86 | 201 / 17 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I158; Primary→I51; STRING→I53; Unary→I54; main→I55
I87 | 201 / 17 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I159; Primary→I51; STRING→I53; Unary→I54; main→I55
I88 | 257 / 25 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; Relation→I160; STRING→I53; Unary→I54; main→I55
I89 | 257 / 25 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; Relation→I161; STRING→I53; Unary→I54; main→I55
I90 | 12 / 1 | Sin transiciones
I91 | 312 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I162; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I92 | 266 / 30 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I163; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I93 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I164; main→I55
I94 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I165; main→I55
I95 | 156 / 13 | !→I39; (→I40; +→I41; -→I42; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Primary→I51; STRING→I53; Unary→I166; main→I55
I96 | 226 / 20 | !→I39; (→I40; +→I41; -→I42; Add→I167; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; STRING→I53; Unary→I54; main→I55
I97 | 226 / 20 | !→I39; (→I40; +→I41; -→I42; Add→I168; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; STRING→I53; Unary→I54; main→I55
I98 | 226 / 20 | !→I39; (→I40; +→I41; -→I42; Add→I169; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; STRING→I53; Unary→I54; main→I55
I99 | 226 / 20 | !→I39; (→I40; +→I41; -→I42; Add→I170; CHAR→I44; FLOAT→I47; ID→I81; INT→I49; Mul→I50; Primary→I51; STRING→I53; Unary→I54; main→I55
I100 | 312 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I171; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I101 | 45 / 4 | %→I65; *→I66; /→I67
I102 | 45 / 4 | %→I65; *→I66; /→I67
I103 | 31 / 5 | <→I68; <=→I69; >→I70; >=→I71
I104 | 31 / 5 | <→I68; <=→I69; >→I70; >=→I71
I105 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I173; main→I123
I106 | 278 / 30 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I174; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I107 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I175; main→I123
I108 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I176; main→I123
I109 | 28 / 3 | +→I177; -→I178
I110 | 3 / 2 | ,→I179
I111 | 12 / 1 | )→I180
I112 | 13 / 1 | Sin transiciones
I113 | 10 / 3 | !=→I181; ==→I182
I114 | 2 / 1 | Sin transiciones
I115 | 13 / 1 | Sin transiciones
I116 | 28 / 3 | (→I183; =→I184
I117 | 13 / 1 | Sin transiciones
I118 | 49 / 4 | %→I185; *→I186; /→I187
I119 | 13 / 1 | Sin transiciones
I120 | 36 / 5 | <→I188; <=→I189; >→I190; >=→I191
I121 | 13 / 1 | Sin transiciones
I122 | 13 / 1 | Sin transiciones
I123 | 13 / 1 | (→I192
I124 | 1 / 1 | Sin transiciones
I125 | 12 / 1 | Sin transiciones
I126 | 12 / 1 | Sin transiciones
I127 | 12 / 1 | Sin transiciones
I128 | 25 / 3 | +→I58; -→I59
I129 | 25 / 3 | +→I58; -→I59
I130 | 25 / 3 | +→I58; -→I59
I131 | 25 / 3 | +→I58; -→I59
I132 | 30 / 9 | Param→I193; Params→I194; ParamsOpt→I195; Type→I196; char→I149; float→I150; int→I152
I133 | 266 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I197; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I134 | 19 / 1 | ;→I198
I135 | 57 / 3 | )→I199
I136 | 12 / 1 | )→I200
I137 | 19 / 1 | Sin transiciones
I138 | 38 / 2 | )→I201
I139 | 19 / 1 | Sin transiciones
I140 | 19 / 1 | Sin transiciones
I141 | 19 / 1 | Sin transiciones
I142 | 19 / 1 | ;→I202
I143 | 19 / 1 | Sin transiciones
I144 | 19 / 1 | Sin transiciones
I145 | 19 / 1 | Sin transiciones
I146 | 19 / 1 | Sin transiciones
I147 | 19 / 1 | ID→I203
I148 | 19 / 1 | Sin transiciones
I149 | 1 / 1 | Sin transiciones
I150 | 1 / 1 | Sin transiciones
I151 | 57 / 3 | (→I204
I152 | 1 / 1 | Sin transiciones
I153 | 284 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I205; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I154 | 38 / 2 | (→I206
I155 | 57 / 3 | Items→I207
I156 | 19 / 1 | Sin transiciones
I157 | 12 / 1 | Sin transiciones
I158 | 45 / 4 | %→I93; *→I94; /→I95
I159 | 45 / 4 | %→I93; *→I94; /→I95
I160 | 31 / 5 | <→I96; <=→I97; >→I98; >=→I99
I161 | 31 / 5 | <→I96; <=→I97; >→I98; >=→I99
I162 | 12 / 1 | )→I208
I163 | 1 / 1 | Sin transiciones
I164 | 12 / 1 | Sin transiciones
I165 | 12 / 1 | Sin transiciones
I166 | 12 / 1 | Sin transiciones
I167 | 25 / 3 | +→I86; -→I87
I168 | 25 / 3 | +→I86; -→I87
I169 | 25 / 3 | +→I86; -→I87
I170 | 25 / 3 | +→I86; -→I87
I171 | 12 / 1 | )→I209
I172 | 26 / 2 | (→I183
I173 | 13 / 1 | Sin transiciones
I174 | 13 / 1 | )→I210
I175 | 13 / 1 | Sin transiciones
I176 | 13 / 1 | Sin transiciones
I177 | 218 / 17 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I211; Primary→I119; STRING→I121; Unary→I122; main→I123
I178 | 218 / 17 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I212; Primary→I119; STRING→I121; Unary→I122; main→I123
I179 | 296 / 30 | !→I105; (→I106; +→I107; -→I108; Add→I109; CHAR→I112; Equality→I113; Expr→I213; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I180 | 12 / 1 | Sin transiciones
I181 | 282 / 25 | !→I105; (→I106; +→I107; -→I108; Add→I109; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; Relation→I214; STRING→I121; Unary→I122; main→I123
I182 | 282 / 25 | !→I105; (→I106; +→I107; -→I108; Add→I109; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; Relation→I215; STRING→I121; Unary→I122; main→I123
I183 | 313 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I216; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I184 | 296 / 30 | !→I105; (→I106; +→I107; -→I108; Add→I109; CHAR→I112; Equality→I113; Expr→I217; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I185 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I218; main→I123
I186 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I219; main→I123
I187 | 169 / 13 | !→I105; (→I106; +→I107; -→I108; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Primary→I119; STRING→I121; Unary→I220; main→I123
I188 | 246 / 20 | !→I105; (→I106; +→I107; -→I108; Add→I221; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; STRING→I121; Unary→I122; main→I123
I189 | 246 / 20 | !→I105; (→I106; +→I107; -→I108; Add→I222; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; STRING→I121; Unary→I122; main→I123
I190 | 246 / 20 | !→I105; (→I106; +→I107; -→I108; Add→I223; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; STRING→I121; Unary→I122; main→I123
I191 | 246 / 20 | !→I105; (→I106; +→I107; -→I108; Add→I224; CHAR→I112; FLOAT→I115; ID→I172; INT→I117; Mul→I118; Primary→I119; STRING→I121; Unary→I122; main→I123
I192 | 313 / 34 | !→I105; (→I106; +→I107; -→I108; Add→I109; Args→I110; ArgsOpt→I225; CHAR→I112; Equality→I113; Expr→I114; FLOAT→I115; ID→I116; INT→I117; Mul→I118; Primary→I119; Relation→I120; STRING→I121; Unary→I122; main→I123
I193 | 2 / 1 | Sin transiciones
I194 | 3 / 2 | ,→I226
I195 | 19 / 1 | )→I227
I196 | 2 / 1 | ID→I228
I197 | 1 / 1 | Sin transiciones
I198 | 19 / 1 | Sin transiciones
I199 | 577 / 45 | !→I1; (→I2; +→I3; -→I4; ;→I229; Add→I6; Block→I230; CHAR→I8; Equality→I10; Expr→I231; FLOAT→I12; ID→I14; INT→I15; Matched→I232; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I233; Stmt→I234; Unary→I25; Unmatched→I28; if→I235; main→I33; return→I236; while→I237; {→I238
I200 | 12 / 1 | Sin transiciones
I201 | 512 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I5; Add→I6; Block→I7; CHAR→I8; Equality→I10; Expr→I11; FLOAT→I12; ID→I14; INT→I15; Matched→I239; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I22; Unary→I25; Unmatched→I240; if→I31; main→I33; return→I34; while→I35; {→I36
I202 | 19 / 1 | Sin transiciones
I203 | 21 / 3 | =→I133; Init→I241
I204 | 322 / 32 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I242; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I205 | 19 / 1 | ;→I243
I206 | 303 / 31 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I244; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I207 | 610 / 50 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Decl→I141; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Item→I143; Matched→I144; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Stmt→I146; Type→I147; Unary→I25; Unmatched→I148; char→I149; float→I150; if→I151; int→I152; main→I33; return→I153; while→I154; {→I155; }→I245
I208 | 12 / 1 | Sin transiciones
I209 | 12 / 1 | Sin transiciones
I210 | 13 / 1 | Sin transiciones
I211 | 49 / 4 | %→I185; *→I186; /→I187
I212 | 49 / 4 | %→I185; *→I186; /→I187
I213 | 2 / 1 | Sin transiciones
I214 | 36 / 5 | <→I188; <=→I189; >→I190; >=→I191
I215 | 36 / 5 | <→I188; <=→I189; >→I190; >=→I191
I216 | 13 / 1 | )→I246
I217 | 2 / 1 | Sin transiciones
I218 | 13 / 1 | Sin transiciones
I219 | 13 / 1 | Sin transiciones
I220 | 13 / 1 | Sin transiciones
I221 | 28 / 3 | +→I177; -→I178
I222 | 28 / 3 | +→I177; -→I178
I223 | 28 / 3 | +→I177; -→I178
I224 | 28 / 3 | +→I177; -→I178
I225 | 13 / 1 | )→I247
I226 | 7 / 5 | Param→I248; Type→I196; char→I149; float→I150; int→I152
I227 | 38 / 2 | Block→I249; {→I36
I228 | 2 / 1 | Sin transiciones
I229 | 20 / 1 | Sin transiciones
I230 | 20 / 1 | Sin transiciones
I231 | 20 / 1 | ;→I250
I232 | 57 / 3 | else→I251
I233 | 20 / 1 | Sin transiciones
I234 | 19 / 1 | Sin transiciones
I235 | 58 / 3 | (→I252
I236 | 285 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I253; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I237 | 39 / 2 | (→I254
I238 | 58 / 3 | Items→I255
I239 | 19 / 1 | Sin transiciones
I240 | 19 / 1 | Sin transiciones
I241 | 19 / 1 | ;→I256
I242 | 57 / 3 | )→I257
I243 | 19 / 1 | Sin transiciones
I244 | 38 / 2 | )→I258
I245 | 19 / 1 | Sin transiciones
I246 | 13 / 1 | Sin transiciones
I247 | 13 / 1 | Sin transiciones
I248 | 2 / 1 | Sin transiciones
I249 | 19 / 1 | Sin transiciones
I250 | 20 / 1 | Sin transiciones
I251 | 512 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I5; Add→I6; Block→I7; CHAR→I8; Equality→I10; Expr→I11; FLOAT→I12; ID→I14; INT→I15; Matched→I259; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I22; Unary→I25; Unmatched→I260; if→I31; main→I33; return→I34; while→I35; {→I36
I252 | 323 / 32 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I261; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I253 | 20 / 1 | ;→I262
I254 | 304 / 31 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I263; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I255 | 611 / 50 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Decl→I141; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Item→I143; Matched→I144; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Stmt→I146; Type→I147; Unary→I25; Unmatched→I148; char→I149; float→I150; if→I151; int→I152; main→I33; return→I153; while→I154; {→I155; }→I264
I256 | 19 / 1 | Sin transiciones
I257 | 577 / 45 | !→I1; (→I2; +→I3; -→I4; ;→I265; Add→I6; Block→I266; CHAR→I8; Equality→I10; Expr→I267; FLOAT→I12; ID→I14; INT→I15; Matched→I268; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I269; Stmt→I270; Unary→I25; Unmatched→I148; if→I271; main→I33; return→I272; while→I273; {→I274
I258 | 512 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Matched→I275; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Unary→I25; Unmatched→I276; if→I151; main→I33; return→I153; while→I154; {→I155
I259 | 19 / 1 | Sin transiciones
I260 | 19 / 1 | Sin transiciones
I261 | 58 / 3 | )→I277
I262 | 20 / 1 | Sin transiciones
I263 | 39 / 2 | )→I278
I264 | 20 / 1 | Sin transiciones
I265 | 20 / 1 | Sin transiciones
I266 | 20 / 1 | Sin transiciones
I267 | 20 / 1 | ;→I279
I268 | 57 / 3 | else→I280
I269 | 20 / 1 | Sin transiciones
I270 | 19 / 1 | Sin transiciones
I271 | 58 / 3 | (→I281
I272 | 285 / 30 | !→I1; (→I2; +→I3; -→I4; Add→I6; CHAR→I8; Equality→I10; Expr→I282; FLOAT→I12; ID→I14; INT→I15; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Unary→I25; main→I33
I273 | 39 / 2 | (→I283
I274 | 58 / 3 | Items→I284
I275 | 19 / 1 | Sin transiciones
I276 | 19 / 1 | Sin transiciones
I277 | 578 / 45 | !→I1; (→I2; +→I3; -→I4; ;→I229; Add→I6; Block→I230; CHAR→I8; Equality→I10; Expr→I231; FLOAT→I12; ID→I14; INT→I15; Matched→I285; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I233; Stmt→I234; Unary→I25; Unmatched→I28; if→I235; main→I33; return→I236; while→I237; {→I238
I278 | 521 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I229; Add→I6; Block→I230; CHAR→I8; Equality→I10; Expr→I231; FLOAT→I12; ID→I14; INT→I15; Matched→I286; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I233; Unary→I25; Unmatched→I240; if→I235; main→I33; return→I236; while→I237; {→I238
I279 | 20 / 1 | Sin transiciones
I280 | 512 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Matched→I287; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Unary→I25; Unmatched→I288; if→I151; main→I33; return→I153; while→I154; {→I155
I281 | 323 / 32 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I289; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I282 | 20 / 1 | ;→I290
I283 | 304 / 31 | !→I39; (→I40; +→I41; -→I42; Add→I43; CHAR→I44; Equality→I45; Expr→I291; FLOAT→I47; ID→I48; INT→I49; Mul→I50; Primary→I51; Relation→I52; STRING→I53; Unary→I54; main→I55
I284 | 611 / 50 | !→I1; (→I2; +→I3; -→I4; ;→I139; Add→I6; Block→I140; CHAR→I8; Decl→I141; Equality→I10; Expr→I142; FLOAT→I12; ID→I14; INT→I15; Item→I143; Matched→I144; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I145; Stmt→I146; Type→I147; Unary→I25; Unmatched→I148; char→I149; float→I150; if→I151; int→I152; main→I33; return→I153; while→I154; {→I155; }→I292
I285 | 58 / 3 | else→I293
I286 | 20 / 1 | Sin transiciones
I287 | 19 / 1 | Sin transiciones
I288 | 19 / 1 | Sin transiciones
I289 | 58 / 3 | )→I294
I290 | 20 / 1 | Sin transiciones
I291 | 39 / 2 | )→I295
I292 | 20 / 1 | Sin transiciones
I293 | 521 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I229; Add→I6; Block→I230; CHAR→I8; Equality→I10; Expr→I231; FLOAT→I12; ID→I14; INT→I15; Matched→I296; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I233; Unary→I25; Unmatched→I260; if→I235; main→I33; return→I236; while→I237; {→I238
I294 | 578 / 45 | !→I1; (→I2; +→I3; -→I4; ;→I265; Add→I6; Block→I266; CHAR→I8; Equality→I10; Expr→I267; FLOAT→I12; ID→I14; INT→I15; Matched→I297; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I269; Stmt→I270; Unary→I25; Unmatched→I148; if→I271; main→I33; return→I272; while→I273; {→I274
I295 | 521 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I265; Add→I6; Block→I266; CHAR→I8; Equality→I10; Expr→I267; FLOAT→I12; ID→I14; INT→I15; Matched→I298; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I269; Unary→I25; Unmatched→I276; if→I271; main→I33; return→I272; while→I273; {→I274
I296 | 20 / 1 | Sin transiciones
I297 | 58 / 3 | else→I299
I298 | 20 / 1 | Sin transiciones
I299 | 521 / 42 | !→I1; (→I2; +→I3; -→I4; ;→I265; Add→I6; Block→I266; CHAR→I8; Equality→I10; Expr→I267; FLOAT→I12; ID→I14; INT→I15; Matched→I300; Mul→I17; Primary→I18; Relation→I20; STRING→I21; Simple→I269; Unary→I25; Unmatched→I288; if→I271; main→I33; return→I272; while→I273; {→I274
I300 | 20 / 1 | Sin transiciones

## 10. Reproducción y límites de la evidencia

La colección se obtiene de los recursos de la versión ampliada mediante herramientas/generar_modelo.py. La huella SHA-256 de la gramática usada es:

```
fe0c1c04b0c7f64a9bef6870010e7d8797334a8d74e6055e706edbc3f09ff9fc
```

La ejecución repetida produjo los mismos archivos. Esta verificación confirma determinismo y consistencia del diseño; no certifica una integración que todavía no se haya realizado en la aplicación del desarrollador. El motor debe cargar esta gramática y su tabla juntas.
