# 06. Esquema de traducción por producción

## 1. Objetivo y momento de aplicación

Este esquema define qué hace el generador en cada producción p0–p70. Se aplica al árbol después de que SDT valide el programa completo. No se genera una instrucción cada vez que el parser reduce: el parser construye el árbol; el visitante posterior usa tipos, declaraciones y ámbitos resueltos para emitir código correcto.

Las reglas estructurales no necesitan instrucciones propias. Decir «no emite» no significa que se omitan sus hijos: deben visitarse en el orden indicado. Los operadores emiten cálculos; las declaraciones emiten inicialización; el control intercalará condiciones, saltos, cuerpos y etiquetas.

## 2. Atributos y funciones auxiliares

Nombre | Definición
--- | ---
addr | Literal, variable o temporal donde está el valor de la expresión.
type | Tipo sintetizado por SDT y conservado en type_of.
Init.expected | Tipo heredado desde la declaración que recibirá el inicializador.
Init.present | Distingue inicializador explícito de epsilon.
list | Lista ordenada de unidades, parámetros o argumentos; no ejecuta sus miembros.
falls | Indica si existe caída estructural al final de una sentencia; se usa de manera conservadora.
newtemp(type) | Obtiene un nombre temporal fresco y registra su tipo.
newlabel() | Obtiene una etiqueta fresca de la generación.
gen(op,a,b,r,line) | Agrega una cuádrupla con metadato de línea a la región actual.
coerce(addr,src,dst) | Devuelve el mismo valor para identidad/char→int o emite itof hacia float; rechaza conversiones inválidas.
name(symbol) | Nombre TAC estable de la declaración vinculada por SDT.

Los atributos type y binding no se reconstruyen leyendo solo el nombre de una hoja. La vinculación identifica una declaración concreta, aun si hay otras con el mismo lexema en distintos ámbitos. El bloque exterior comparte ámbito con los parámetros de su función.

## 3. Operación auxiliar BIN

```text
BIN(izquierdo, operador, derecho):
  lv := generar(izquierdo)
  guardado := newtemp(type_of[izquierdo])
  gen(copy, lv, null, guardado, línea del izquierdo)
  rv := generar(derecho)
  común := float si alguno es float; en otro caso int
  lv2 := coerce(guardado, tipo izquierdo, común)
  rv2 := coerce(rv, tipo derecho, común)
  salida := newtemp(type_of[nodo completo])
  gen(opcode(operador), lv2, rv2, salida, línea del operador)
  devolver salida
```

El tipo común de operandos y el tipo de resultado no siempre coinciden: una comparación puede convertir operandos a float y aun así producir int. % ya debe haber pasado la restricción integral. La captura izquierda es previa a la generación derecha, no posterior.

## 4. Operación auxiliar CALL

```text
CALL(nombre, argumentos, firma):
  valores := []
  para cada argumento en orden fuente:
    v := generar(argumento)
    v := coerce(v, tipo argumento, tipo parámetro)
    copia := newtemp(tipo parámetro)
    gen(copy, v, null, copia, línea argumento)
    agregar copia a valores
  para i desde 0 hasta cantidad(valores)-1:
    gen(arg, valores[i], i, null, línea llamada)
  salida := newtemp(tipo de retorno)
  gen(call, nombre, cantidad(valores), salida, línea llamada)
  devolver salida
```

No emitir arg durante la primera pasada si aún se están evaluando argumentos de una llamada externa. En f(g(),h()), g y h deben terminar sus propios protocolos antes de que se preparen los arg de f. Cada marco mantiene su lista de argumentos pendientes.

## 5. Reglas de secuenciación y retorno

Items y Units mantienen el orden fuente aunque su gramática sea recursiva por la izquierda. Para una secuencia S1 S2, falls es la conjunción de ambas posibilidades de caída. El visitante puede generar código posterior a un return, pero ese código nunca se ejecuta en ese camino; los errores semánticos del código posterior sí se verifican.

Un if sin else puede caer al final aunque su cuerpo retorne. Un if/else puede caer si alguna rama puede hacerlo. Un while se considera conservadoramente capaz de terminar; no se intenta demostrar que su condición siempre sea verdadera. El retorno cero final puede quedar inalcanzable, pero evita dejar una caída ejecutable sin retorno.

## 6. Plantillas de control

### D1. if sin else: p19

La expresión produce un valor; ifFalse salta a Lfin cuando vale cero. Si no salta, se genera el cuerpo y luego se encuentra Lfin. No se calcula el cuerpo antes de decidir la rama.

[[DIAGRAM:D1]]

```text
<generar Expr y obtener c>
ifFalse c goto Lfin
<generar Stmt>
Lfin:
```

### D2. if/else: p17 y p20

La rama verdadera termina con goto Lfin para no caer dentro del else. La etiqueta Lelse inicia la alternativa. La distinción Matched/Unmatched ya resolvió a qué if pertenece el else; la traducción conserva esa estructura.

[[DIAGRAM:D2]]

```text
<generar Expr y obtener c>
ifFalse c goto Lelse
<generar rama verdadera>
goto Lfin
Lelse:
<generar rama alternativa>
Lfin:
```

### D3. while: p18 y p21

Linicio debe estar antes de las instrucciones que calculan la condición. Así, el salto al inicio vuelve a leer los valores modificados por el cuerpo. Poner Linicio después del cálculo usaría una condición vieja y podría generar un ciclo incorrecto.

[[DIAGRAM:D3]]

```text
Linicio:
<generar Expr y obtener c>
ifFalse c goto Lfin
<generar cuerpo>
goto Linicio
Lfin:
```

## 7. Acciones completas p0–p70

Las siguientes reglas son normativas para este modelo. p0 es aumentada y normalmente no aparece como nodo del árbol devuelto por el parser. Las cadenas de paso propagan addr y type; su existencia permite conservar la estructura completa para SDT y para la visualización.

### p0: Start -> Program

Propagar Program; raíz aumentada opcional, sin código propio.

### p1: Program -> Units

Obtener Units.list. Determinar modo programa o fragmento. Aplicar los pases de registro, validación y generación descritos en 04 y 05. Emitir global_init y cuerpos separados; no insertar main alrededor del texto.

No emitir los cuerpos durante el registro de firmas. La región de inicialización global y las regiones de función son separadas; la entrada se selecciona por metadatos, no por posición en el listado.

### p2: Block -> { Items }

Abrir ámbito según block_scope. En el bloque exterior de función compartir ámbito con sus parámetros. Visitar Items en orden; cerrar ámbito. Sin instrucciones propias.

### p3: Items -> Items Item

Visitar Items₁ y después Item. Items.falls=Items₁.falls AND Item.falls; no invertir el orden de la lista recursiva.

### p4: Items -> epsilon

No emitir. Items.falls=true.

### p5: Item -> Decl

Visitar Decl. Item.falls=Decl.falls. Sin código propio.

### p6: Item -> Stmt

Visitar Stmt. Item.falls=Stmt.falls. Sin código propio.

### p7: Decl -> Type ID Init ;

Resolver el símbolo de la declaración. Si local/fragmento: emitir copia de Init.addr convertido o cero tipado. Si global: reservar con cero en global_init y emitir su inicializador constante en orden fuente. Registrar line del ID. No inicializar parámetros a cero.

Ejemplo: una local int sin inicializador emite copy 0 a su nombre vinculado; una float recibe 0.0. Si es parámetro, su carga pertenece al protocolo call y no a esta producción.

### p8: Type -> int

Type.type=int. No emitir.

### p9: Type -> float

Type.type=float. No emitir.

### p10: Type -> char

Type.type=char. No emitir.

### p11: Init -> = Expr

Visitar Expr; rechazar autolectura del símbolo declarado y tipos incompatibles. Init.addr=coerce(Expr.addr,Expr.type,Init.expected). En global exigir expresión constante sin identificadores, llamadas ni asignaciones.

### p12: Init -> epsilon

Init.present=false; Init.addr=null. No emitir; p7 emite el cero tipado.

### p13: Stmt -> Matched

Visitar Matched y propagar falls. Sin código propio.

### p14: Stmt -> Unmatched

Visitar Unmatched y propagar falls. Sin código propio.

### p15: Matched -> Simple

Visitar Simple y propagar falls. Sin código propio.

### p16: Matched -> Block

Visitar Block y propagar falls. Sin código propio.

### p17: Matched -> if ( Expr ) Matched else Matched

IFELSE(Expr,Matched₁,Matched₂). falls=Matched₁.falls OR Matched₂.falls. Diagrama D2.

### p18: Matched -> while ( Expr ) Matched

WHILE(Expr,Matched). falls=true conservador. Diagrama D3.

### p19: Unmatched -> if ( Expr ) Stmt

IF(Expr,Stmt). falls=true conservador. Diagrama D1.

### p20: Unmatched -> if ( Expr ) Matched else Unmatched

IFELSE(Expr,Matched,Unmatched). falls=Matched.falls OR Unmatched.falls. Diagrama D2.

### p21: Unmatched -> while ( Expr ) Unmatched

WHILE(Expr,Unmatched). falls=true conservador. Diagrama D3.

### p22: Simple -> Expr ;

Visitar Expr para conservar sus efectos; descartar addr. Simple.falls=true. La asignación es ahora p70, no esta regla.

### p23: Simple -> return Expr ;

Visitar Expr; convertir solo por ensanchamiento al retorno de la función actual (int en fragmento). Emitir return con línea del token return. falls=false. Retorno termina solo esta activación.

El tipo esperado es el de la función actual. Al ejecutar la instrucción, se abandona solo esa activación y se devuelve el valor al llamador; en la entrada termina el programa.

### p24: Simple -> ;

No emitir. Simple.falls=true.

### p25: Expr -> Equality

Visitar Equality; copiar addr y type al padre. Sin instrucción propia.

### p26: Equality -> Equality == Relation

BIN(eq,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir eq al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p27: Equality -> Equality != Relation

BIN(ne,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir ne al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p28: Equality -> Relation

Visitar Relation; copiar addr y type al padre. Sin instrucción propia.

### p29: Relation -> Relation < Add

BIN(lt,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir lt al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p30: Relation -> Relation <= Add

BIN(le,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir le al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p31: Relation -> Relation > Add

BIN(gt,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir gt al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p32: Relation -> Relation >= Add

BIN(ge,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir ge al temporal resultado. La comparación produce int: 0 o 1. La captura conserva el valor ante efectos laterales.

### p33: Relation -> Add

Visitar Add; copiar addr y type al padre. Sin instrucción propia.

### p34: Add -> Add + Mul

BIN(add,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir add al temporal resultado. El resultado es float si algún operando es float; en otro caso es int, con char promovido a int. La captura conserva el valor ante efectos laterales.

### p35: Add -> Add - Mul

BIN(sub,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir sub al temporal resultado. El resultado es float si algún operando es float; en otro caso es int, con char promovido a int. La captura conserva el valor ante efectos laterales.

### p36: Add -> Mul

Visitar Mul; copiar addr y type al padre. Sin instrucción propia.

### p37: Mul -> Mul * Unary

BIN(mul,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir mul al temporal resultado. El resultado es float si algún operando es float; en otro caso es int, con char promovido a int. La captura conserva el valor ante efectos laterales.

### p38: Mul -> Mul / Unary

BIN(div,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir div al temporal resultado. La división produce float si algún operando es float; en otro caso produce int y trunca hacia cero. Divisor cero se controla en ejecución. La captura conserva el valor ante efectos laterales.

### p39: Mul -> Mul % Unary

BIN(mod,L,R): visitar L; capturar L.addr en temporal de su tipo ANTES de visitar R; visitar R; homogeneizar operandos con coerce; emitir mod al temporal resultado. El resto admite solo operandos integrales, con char promovido a int, y produce int. Divisor cero se controla en ejecución. La captura conserva el valor ante efectos laterales.

### p40: Mul -> Unary

Visitar Unary; copiar addr y type al padre. Sin instrucción propia.

### p41: Unary -> + Unary

Visitar Unary₁; k=promote(Unary₁.type); t=newtemp(k); gen(copy,Unary₁.addr,null,t); Unary.addr=t; Unary.type=k.

### p42: Unary -> - Unary

Visitar Unary₁; k=promote(Unary₁.type); t=newtemp(k); gen(neg,Unary₁.addr,null,t); Unary.addr=t; Unary.type=k.

### p43: Unary -> ! Unary

Visitar Unary₁; t=newtemp(int); gen(not,Unary₁.addr,null,t); Unary.addr=t; Unary.type=int.

### p44: Unary -> Primary

Visitar Primary; copiar addr y type al padre. Sin instrucción propia.

### p45: Primary -> ID

Primary.addr=binding[ID].ir; Primary.type=binding[ID].type. Debe ser variable visible, no función usada como valor. No emitir.

### p46: Primary -> INT

Primary.addr=valor entero del token; Primary.type=int. No emitir.

### p47: Primary -> FLOAT

Primary.addr=valor float del token; Primary.type=float. No emitir.

### p48: Primary -> CHAR

Primary.addr=código del carácter validado/decodificado; Primary.type=char. No emitir.

### p49: Primary -> STRING

Rechazar STRING en SDT con SEM005; no tiene dirección ni TAC ejecutable.

### p50: Primary -> ( Expr )

Visitar Expr; Primary.addr=Expr.addr; Primary.type=Expr.type. Sin instrucción propia ni nuevo ámbito.

### p51: Units -> Units Unit

Units.list=Units_1.list concatenada con [Unit]. No emitir por sí sola.

### p52: Units -> Unit

Units.list=[Unit]. No emitir.

### p53: Unit -> Decl

Unit.kind=declaration; Unit.node=Decl. Validar/generar según el modo; no duplicar visitas.

### p54: Unit -> Stmt

Unit.kind=statement; Unit.node=Stmt. Permitido solo en modo fragmento; en programa con funciones produce SEM012.

### p55: Unit -> Function

Unit.kind=function; Unit.node=Function. Activa modo programa; no ejecutar su cuerpo durante registro.

### p56: Function -> Type FunctionName ( ParamsOpt ) Block

Pase A: registrar nombre, retorno y parámetros de todas las funciones; rechazar duplicados. Pase B: abrir ámbito de función, declarar parámetros, validar Block; guardar binding/type_of. Generación: crear región functions[name], traducir cuerpo una vez; si falls, return cero del tipo. No ejecutar el cuerpo en global_init.

El ámbito ya lo asignó SDT. Los parámetros registrados se escriben en params en orden fuente. Al terminar la generación del cuerpo, añadir retorno cero tipado si falls es verdadero. Restaurar la región y el contexto anteriores antes de continuar con otra función.

### p57: FunctionName -> ID

FunctionName.name=ID.lexeme; no emitir.

### p58: FunctionName -> main

FunctionName.name="main"; exigir firma int main() en validación; no emitir.

### p59: ParamsOpt -> Params

ParamsOpt.list=Params.list; no emitir.

### p60: ParamsOpt -> epsilon

ParamsOpt.list=[]; no emitir.

### p61: Params -> Params , Param

Params.list=Params_1.list+[Param]; conservar orden, sin emitir.

### p62: Params -> Param

Params.list=[Param]; no emitir.

### p63: Param -> Type ID

Param=(Type.type,ID). Registrar en ámbito exterior del cuerpo de su función; rechazar nombres repetidos. El ejecutor enlaza argumentos a estos símbolos al crear marco, sin copia de cero.

### p64: Primary -> ID ( ArgsOpt )

CALL(ID.lexeme, ArgsOpt.list): resolver firma global salvo nombre oculto por variable; verificar cantidad/tipos; evaluar argumentos izq→der, convertir y capturar cada valor en temporal inmediatamente; emitir arg contiguos y luego call a nuevo temporal del tipo retorno. Guardar línea del identificador.

### p65: Primary -> main ( ArgsOpt )

CALL("main", ArgsOpt.list), igual que p64; admite recursión con límite de marcos.

### p66: ArgsOpt -> Args

ArgsOpt.list=Args.list; lista de nodos Expr, sin evaluación anticipada.

### p67: ArgsOpt -> epsilon

ArgsOpt.list=[]; no emitir.

### p68: Args -> Args , Expr

Args.list=Args_1.list+[Expr]; conservar orden. CALL visita y captura cada Expr antes de evaluar la siguiente.

### p69: Args -> Expr

Args.list=[Expr]; sin emitir por sí sola.

### p70: Expr -> ID = Expr

Resolver ID; visitar Expr del lado derecho; aplicar coerce al tipo del destino; emitir copy. Expr.addr=destino; Expr.type=tipo destino. Expresión de asignación asociativa por la derecha. Guardar línea del ID.

Resolver el destino usando binding de la hoja izquierda, no buscando por texto al final de la compilación. Para a=b=3, generar la asignación interior primero y usar su valor como fuente de la exterior.

## 8. Ejemplo completo de aplicación

Para `int main(){int x=2+3*4;return x;}`, p37 calcula la multiplicación dentro de Mul. p34 recibe ese valor como operando derecho de la suma. p11 entrega el resultado convertido del inicializador; p7 lo copia a x. p23 genera return con el valor de x. p56 cierra el cuerpo en su región y p1 conserva main como entrada.

La cadena Primary→Unary→Mul no significa volver a leer el literal en cada nivel ni emitir una copia por cada nivel de precedencia. Las reglas de paso propagan el mismo addr. Las copias adicionales solo pertenecen a las decisiones explícitas del modelo, como capturar operandos o argumentos.

## 9. Controles de implementación

Una producción nueva sin acción definida debe causar un error del generador en desarrollo, no ignorarse silenciosamente. Todas las p0–p70 tienen una acción o una declaración explícita de que no generan código propio. Todos los operadores se corresponden con el catálogo TAC del documento 05.

Las instrucciones deben mantener tipos y posiciones. Las cinco producciones de control usan una de las tres plantillas D1–D3. Las pruebas deben comprobar tanto los caminos que se ejecutan como los que se saltan. La cobertura de una producción no demuestra por sí sola que se preserven todos los valores; por eso se incluyen shadowing, llamadas anidadas y capturas con efectos laterales.
