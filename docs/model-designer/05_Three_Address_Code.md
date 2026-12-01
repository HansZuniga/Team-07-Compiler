# 05. Modelo de código de tres direcciones

## 1. Objetivo y relación con las fases anteriores

El código de tres direcciones, TAC, transforma el árbol validado en operaciones pequeñas y explícitas. Una expresión compleja se divide en instrucciones con, como máximo, una operación principal y operandos identificables. Esto separa el análisis de la ejecución y permite revisar el programa sin depender de la sintaxis original ni del hardware final.

SDT entrega tipos y vinculaciones; el generador produce TAC; el enlace resuelve destinos y valida referencias; el ejecutor interpreta las instrucciones. Elegir CLR(1) no obliga a un formato TAC particular, pero el árbol y las reglas de este proyecto se aprovechan para generarlo sin volver a interpretar el texto.

## 2. Cuádrupla y metadatos

Cada instrucción tiene cuatro campos lógicos: `(op, arg1, arg2, result)`. op identifica la operación; arg1 y arg2 son sus operandos, cuando existen; result es el destino o etiqueta según la operación. Un campo no utilizado vale null. El metadato line conserva el origen para diagnosticar errores en ejecución.

```text
(add, a_2, b_2, t1)   equivale a   t1 = a_2 + b_2
(copy, t1, null, x_2) equivale a   x_2 = t1
```

Aunque el JSON incluya line, la representación lógica sigue siendo una cuádrupla. No se interpreta line como un quinto operando ni se pierde cuando el linker sustituye etiquetas por direcciones. column puede añadirse como metadato opcional si todo el flujo la conserva.

Los números de los operandos son literales numéricos. Las cadenas de texto en posición de operando designan variables o temporales; las cadenas del programa fuente no llegan al TAC ejecutable porque SDT las rechaza. Los nombres de función y las etiquetas se interpretan en sus campos específicos.

## 3. Catálogo completo de instrucciones

Operación | Campos significativos | Significado
--- | --- | ---
copy | arg1, result | Copiar el valor al destino; también implementa + unario tras la promoción necesaria.
add, sub, mul | arg1, arg2, result | Suma, resta o multiplicación en el tipo determinado por SDT.
div | arg1, arg2, result | División real si el resultado es float; en otro caso división hacia cero.
mod | arg1, arg2, result | Resto integral; no admite float.
lt, le, gt, ge | arg1, arg2, result | Comparar y guardar int 0 o 1.
eq, ne | arg1, arg2, result | Igualdad o desigualdad; guardar int 0 o 1.
neg | arg1, result | Cambiar signo con el tipo promovido.
not | arg1, result | Guardar 1 si arg1 es cero; 0 en otro caso.
itof | arg1, result | Convertir int/char a float; la conversión debe ser finita.
label | result | Definir un punto de salto dentro de la región actual.
goto | result | Saltar incondicionalmente a una etiqueta de la misma región.
ifFalse | arg1, result | Saltar si arg1 vale cero; de otro modo continuar.
arg | arg1, arg2 | Guardar valor de argumento en índice arg2, comenzando en 0.
call | arg1, arg2, result | Invocar función arg1 con arg2 argumentos y recibir su resultado en result.
return | arg1 | Devolver el valor al llamador; en la entrada finaliza la ejecución.

No se introducen func/endfunc como opcodes, porque el contenedor ya separa los cuerpos. Si el desarrollador elige un listado plano, debe conservar límites inequívocos equivalentes y no permitir que la ejecución caiga en la siguiente función.

## 4. Nombres, tipos y regiones

Los temporales se nombran t1, t2, etc.; las etiquetas L1, L2, etc. Los contadores se reinician por compilación y no por operación. Las variables usan nombre_(scope_id+1), definido por SDT. Las funciones conservan sus nombres registrados. Cada temporal y variable tiene un tipo en el mapa types.

El contenedor tiene format_version=2, types, globals, global_init, functions y entrypoint. Cada función contiene return_type, params y code. params almacena los nombres TAC de sus parámetros en orden. global_init se ejecuta una sola vez antes de la entrada. En fragmento, functions contiene la región __fragment__.

```json
{
  "format_version": 2,
  "types": {"x_1": "int"},
  "globals": ["x_1"],
  "global_init": [
    {"op":"copy","arg1":0,"arg2":null,"result":"x_1","line":1},
    {"op":"copy","arg1":10,"arg2":null,"result":"x_1","line":1}
  ],
  "functions": {
    "main": {
      "return_type":"int", "params":[],
      "code":[{"op":"return","arg1":"x_1","arg2":null,
               "result":null,"line":2}]
    }
  },
  "entrypoint":"main"
}
```

La reserva inicial a cero y la inicialización explícita son pasos distintos. Las etiquetas pertenecen a la región que las contiene; un goto no puede usarse para entrar en otra función. La única transferencia entre funciones es call/return.

## 5. Reglas numéricas

int no tiene ancho fijo en el modelo de referencia Python. float se interpreta como real de doble precisión del entorno. char es un código validado del carácter; por ejemplo, 'a' se representa con 97. La conversión char → int es una promoción sin instrucción de pérdida; hacia float se usa itof.

La división entera se trunca hacia cero. Para evitar diferencias con // de Python, no se usa directamente ese operador con negativos. Se calcula el cociente absoluto y se aplica el signo. El resto satisface `a = cociente * b + resto` y lleva el signo del dividendo cuando no es cero.

Expresión | Resultado | Razón
--- | --- | ---
7 / 3 | 2 | Truncamiento hacia cero.
-7 / 3 | -2 | No es -3.
-7 % 3 | -1 | -7 = (-2)*3 + (-1).
7 % -3 | 1 | 7 = (-2)*(-3) + 1.
2 + 2.5 | 4.5 | Convertir el operando integral a float.
!0 | 1 | Cero representa falso.
!5 | 0 | Cualquier valor numérico distinto de cero representa verdadero.

Dividir o calcular resto entre cero provoca un error runtime. Los resultados o conversiones float no finitos también se rechazan. Los límites de instrucciones y marcos no garantizan un límite de memoria para enteros arbitrariamente grandes; una versión de producción puede necesitar presupuestos adicionales, que deben especificarse antes de cambiar el comportamiento del lenguaje.

## 6. Capturar valores antes de efectos laterales

El generador evalúa primero el operando izquierdo y lo copia a un temporal antes de evaluar el derecho. Esto es necesario si el derecho modifica una variable que el izquierdo referencia. Convertir la expresión izquierda en un nombre y leer ese nombre mucho después puede producir el valor incorrecto.

```c
int main() { int x = 1; return x + (x = 2); }
```

El contrato educativo devuelve 3: captura el primer x como 1, asigna 2 al segundo y suma. Este ejemplo no afirma que C estándar garantice ese orden de efectos. Se usa para probar el orden explícito adoptado por el lenguaje.

La misma regla aplica a argumentos. Evaluar y capturar cada argumento antes del siguiente; después emitir todos los arg de la llamada externa juntos. Una llamada anidada no debe consumir una lista global de argumentos preparada parcialmente por otra llamada.

## 7. Protocolo de llamadas

Para f(a,b), el generador evalúa a, lo convierte al tipo del primer parámetro y captura su valor. Repite con b. Emite arg con índices 0 y 1, y después call. El ejecutor toma esos argumentos del marco llamador, crea un nuevo marco con parámetros, locales, temporales y PC propios, y transfiere el control.

return evalúa el valor ya convertido al tipo de retorno, cierra únicamente el marco actual y escribe el resultado en el temporal destino del call del llamador. Los globales permanecen compartidos. Esta separación permite que factorial(5) conserve los valores de n de sus cinco activaciones.

Si una función llega a su final, el generador emite retorno cero tipado cuando existe caída posible. Esta política debe aparecer tanto en documentación como en pruebas; no se deja al valor accidental de un temporal o del return de otra función.

## 8. Ejemplos desarrollados y comprobados

En los ejemplos siguientes se calcula primero el resultado esperado. El listado posterior es el TAC del modelo de referencia, incluidas sus copias conservadoras. No se omiten esas instrucciones para hacer que el ejemplo parezca más corto. Las líneas se refieren al código fuente mostrado.

### A. Precedencia aritmética

```c
int main() {
  int x = 2 + 3 * 4;
  return x;
}
```

**Cálculo esperado:** 3*4 = 12; 2+12 = 14. La multiplicación se genera dentro del subárbol Mul antes de la suma del Add.

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 2 / None | t1 / 2
2 | copy | 3 / None | t2 / 2
3 | mul | t2 / 4 | t3 / 2
4 | add | t1 / t3 | t4 / 2
5 | copy | t4 / None | x_2 / 2
6 | return | x_2 / None | None / 3

El modelo ejecutable devuelve **14**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

### B. Ensanchamiento char e int a float

```c
int main() {
  char c = 'a';
  float y = c + 2.5;
  return c;
}
```

**Cálculo esperado:** c contiene 97. La suma convierte 97 a float y produce 99.5 en y. El retorno promueve char a int y devuelve 97.

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 97 / None | c_2 / 2
2 | copy | c_2 / None | t1 / 3
3 | itof | t1 / None | t2 / 3
4 | add | t2 / 2.5 | t3 / 3
5 | copy | t3 / None | y_2 / 3
6 | return | c_2 / None | None / 4

El modelo ejecutable devuelve **97**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

### C. Selección if/else

```c
int main() {
  int x = 2;
  if (x > 1) x = x + 3;
  else x = x - 1;
  return x;
}
```

**Cálculo esperado:** 2>1 es verdadero. Se ejecuta solo x+3, queda 5 y se salta la rama alternativa.

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 2 / None | x_2 / 2
2 | copy | x_2 / None | t1 / 3
3 | gt | t1 / 1 | t2 / 3
4 | ifFalse | t2 / None | L1 / 3
5 | copy | x_2 / None | t3 / 3
6 | add | t3 / 3 | t4 / 3
7 | copy | t4 / None | x_2 / 3
8 | goto | None / None | L2 / 3
9 | label | None / None | L1 / 3
10 | copy | x_2 / None | t5 / 4
11 | sub | t5 / 1 | t6 / 4
12 | copy | t6 / None | x_2 / 4
13 | label | None / None | L2 / 3
14 | return | x_2 / None | None / 5

El modelo ejecutable devuelve **5**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

### D. Ciclo while

```c
int main(){int i=0;int s=0;while(i<4){s=s+i;i=i+1;}return s;}
```

**Cálculo esperado:** El acumulador suma los valores del ciclo y termina en 6. La condición se vuelve a evaluar después de cada vuelta.

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 0 / None | i_2 / 1
2 | copy | 0 / None | s_2 / 1
3 | label | None / None | L1 / 1
4 | copy | i_2 / None | t1 / 1
5 | lt | t1 / 4 | t2 / 1
6 | ifFalse | t2 / None | L2 / 1
7 | copy | s_2 / None | t3 / 1
8 | add | t3 / i_2 | t4 / 1
9 | copy | t4 / None | s_2 / 1
10 | copy | i_2 / None | t5 / 1
11 | add | t5 / 1 | t6 / 1
12 | copy | t6 / None | i_2 / 1
13 | goto | None / None | L1 / 1
14 | label | None / None | L2 / 1
15 | return | s_2 / None | None / 1

El modelo ejecutable devuelve **6**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

### E. Ámbitos y shadowing

```c
int x=10;
int f(int x){return x+1;}
int main(){int x=2;return f(x)+x;}
```

**Cálculo esperado:** Hay tres declaraciones distintas de x: la global vale 10, main tiene una local que vale 2 y f recibe su propio parámetro con valor 2. La llamada f(2) devuelve 3; main suma ese resultado a su x local: 3 + 2 = 5. Tanto el parámetro de f como la local de main ocultan la global en sus respectivos ámbitos, sin modificar su valor 10.

GLOBAL_INIT

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 0 / None | x_1 / 1
2 | copy | 10 / None | x_1 / 1

FUNCTION f (x_2)

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | x_2 / None | t1 / 2
2 | add | t1 / 1 | t2 / 2
3 | return | t2 / None | None / 2

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 2 / None | x_3 / 3
2 | copy | x_3 / None | t3 / 3
3 | arg | t3 / 0 | None / 3
4 | call | f / 1 | t4 / 3
5 | copy | t4 / None | t5 / 3
6 | add | t5 / x_3 | t6 / 3
7 | return | t6 / None | None / 3

El modelo ejecutable devuelve **5**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

### F. Función con parámetros

```c
int sumar(int a,int b){return a+b;}
int main(){return sumar(2,3);}
```

**Cálculo esperado:** sumar recibe 2 y 3 en su propio marco, retorna 5 y main devuelve ese mismo valor.

FUNCTION sumar (a_2, b_2)

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | a_2 / None | t1 / 1
2 | add | t1 / b_2 | t2 / 1
3 | return | t2 / None | None / 1

FUNCTION main ()

N.º | op | arg1 / arg2 | result / línea
--- | --- | --- | ---
1 | copy | 2 / None | t3 / 2
2 | copy | 3 / None | t4 / 2
3 | arg | t3 / 0 | None / 2
4 | arg | t4 / 1 | None / 2
5 | call | sumar / 2 | t5 / 2
6 | return | t5 / None | None / 2

El modelo ejecutable devuelve **5**, coincidiendo con el cálculo previo. Los nombres de temporales son identificadores de esta generación, no valores matemáticos.

## 9. Qué debe revisar el desarrollador

Cada operador del lenguaje debe tener una instrucción definida o una expansión explícita. Todos los valores deben tener tipo conocido. Las llamadas deben respetar parámetros y separar activaciones. Los saltos deben tener destinos en la misma región. Cada instrucción que pueda fallar debe conservar su línea fuente.

Las pruebas de TAC textual del formato anterior deben migrarse: ahora existen regiones y capturas adicionales. Primero se compara el significado y el resultado manual; después, si se exige un listado exacto, se fija el nuevo contrato. No se cambia el esperado solo porque la implementación produzca algo distinto.
