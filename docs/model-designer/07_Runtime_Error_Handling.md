# 07. Manejo de errores de ejecución

## 1. Errores estáticos frente a dinámicos

Un error léxico impide formar tokens válidos; uno sintáctico impide construir el árbol; uno semántico impide asignar un significado permitido. Los errores runtime aparecen cuando se ejecuta una instrucción que podía ser válida en estructura y tipos, pero cuyos valores provocan un fallo.

```c
int main() {
  int divisor = 0;
  return 10 / divisor;
}
```

Los tokens, la declaración y los tipos son válidos. Parsing y SDT pasan. El error ocurre al ejecutar la división de la línea 3. La salida no debe reinterpretarlo como un error de sintaxis ni mostrar un traceback del intérprete Python.

## 2. Catálogo de errores

Código | Condición exacta | Posición que debe informarse
--- | --- | ---
RUN001 | Divisor cero en división entera o real; incluye -0.0. | Línea del operador / ejecutado.
RUN002 | Divisor cero en resto integral. | Línea del operador % ejecutado.
RUN003 | Agotamiento del presupuesto antes de ejecutar la siguiente instrucción contable. | Línea de esa siguiente instrucción.
RUN004 | Reservado, inactivo en este contrato: las variables sin inicializador reciben cero. | No debe emitirse para una declaración válida sin inicializador.
RUN005 | Conversión o resultado float no finito. | Línea de la operación; si ocurre al preparar una entrada externa, línea convencional de entrada.
RUN006 | Un call intentaría superar el límite de activaciones. | Línea de esa llamada.
RUN007 | Entrada inexistente o argumentos externos inválidos para esa entrada. | Línea convencional 1 si no hay instrucción fuente responsable.

Un entero muy grande no provoca automáticamente un error de rango, porque int no tiene ancho fijo en la referencia. No se promete detectar todo agotamiento de memoria o tiempo real con este catálogo. Si se añade un presupuesto de memoria, su política debe definirse y probarse por separado.

## 3. Posición y conservación de metadatos

El lexer conserva línea y columna; las hojas las llevan al árbol; el generador coloca line en cada instrucción; el linker conserva ese campo al resolver destinos. El ejecutor informa la posición de la instrucción que está ejecutando. Nunca debe buscar una cadena de texto en el fuente para adivinar la línea después de fallar.

En una función llamada desde main, una división por cero informa la línea del operador dentro de la función, no la línea de la llamada. Un exceso de profundidad sí informa el call que intenta crear el marco adicional. Un if que salta un bloque con división por cero no produce RUN001, porque esa instrucción no se ejecutó.

```c
int dividir(int a) {
  return 10 / a;
}
int main() { return dividir(0); }
```

El error corresponde a la línea 2. Los argumentos y el retorno son de tipo válido; el fallo depende del valor a=0 en esa activación.

## 4. Presupuesto de instrucciones

El valor por defecto es 100000 instrucciones ejecutables por ejecución. El contador se comparte entre global_init, main y todas las funciones llamadas. No se reinicia por llamada ni al volver de ella. Una ejecución nueva sí comienza con memoria y contador nuevos.

Se cuentan copy, operaciones numéricas, itof, arg, call, return, goto e ifFalse. label no cuenta porque solo marca una posición de enlace. Justo antes de una instrucción contable, si ya se ejecutaron las permitidas, se informa RUN003 con su línea y no se ejecuta esa instrucción.

```text
si instrucción es label: continuar sin aumentar contador
si ejecutadas >= límite: producir RUN003
ejecutadas := ejecutadas + 1
ejecutar instrucción
```

Este mecanismo detiene ciclos sin fin de forma reproducible según el TAC adoptado. No demuestra que el programa tenga un ciclo infinito: un programa correcto pero demasiado largo también puede agotar el presupuesto. La interfaz debe describirlo como límite excedido, no como una prueba matemática de infinitud.

Cambiar la política de copias u optimizar TAC puede cambiar cuántas instrucciones se ejecutan. Si se fija un caso de límite exacto, su esperado pertenece a la versión del TAC y al límite configurado. Los casos nuevos indican explícitamente sus límites especiales.

## 5. Límite de marcos y recursión

El límite por defecto es 64 activaciones de función, incluyendo la entrada. Antes de crear una más, el ejecutor comprueba el límite. global_init no debe consumir uno de esos marcos de función de usuario. Las llamadas se implementan con una pila explícita, no invocando recursivamente el propio evaluador Python.

Un marco contiene función actual, código, PC, parámetros/locales/temporales, argumentos pendientes y destino de retorno en el llamador. Los globales se guardan aparte. Así una llamada recursiva conserva sus valores y un programa recursivo sin base termina con RUN006, en lugar de RecursionError de Python.

El límite controla profundidad, no el número total de llamadas realizadas durante la ejecución. Una secuencia de muchas llamadas que retornan puede mantener poca profundidad y aun así agotar el límite total de instrucciones.

## 6. Valores no finitos y conversiones

Una conversión de un entero extremadamente grande a float puede fallar; una operación real también puede producir infinito. La referencia verifica finitud al almacenar resultados y traduce el desbordamiento numérico pertinente a RUN005. No debe confundirlo con divisor cero ni ocultar un error de programación del compilador.

El adaptador de entrada externa debe validar tipos y aridad antes de invocar la función. int requiere un entero; float permite entero o real finito; char recibe un código entero válido en el rango admitido. bool de Python no se acepta como int externo solo por ser una subclase suya. Los argumentos de la CLI se leen como JSON; nunca con eval.

## 7. Errores de enlace e integración

El linker revisa que cada etiqueta sea única en su región, que cada salto tenga destino y que cada call apunte a una función definida. Los códigos LINK001, LINK002 y LINK003 designan, respectivamente, etiqueta duplicada, destino inexistente y función de destino ausente en el IR.

Estos son fallos del artefacto intermedio o de la integración, distintos de una función fuente no declarada, que SDT ya debería haber rechazado con SEM009. El usuario recibe un mensaje controlado; el detalle técnico queda disponible para depuración. No se captura cualquier KeyError o TypeError como si fuera RUN001.

## 8. Formato de salida y excepción

La salida debe conservar los resultados de las fases previas. Un fallo runtime no borra el hecho de que parsing y SDT habían sido correctos.

```text
Parsing Success!
SDT Verified!
Runtime error in line 3
RUN001: Division by zero.
```

En éxito, el contrato propone una línea Return value: valor. Esta línea no es un printf del programa; es el resultado del ejecutor mostrado por la herramienta.

```text
Parsing Success!
SDT Verified!
Return value: 14
```

En producción se recomienda una excepción propia ExecutionError con code, description y line. El nombre RuntimeError ya existe en Python y no debe redefinirse. La referencia usa ModelError para distinguir su finalidad. La capa CLI/web captura las excepciones de cada fase, conserva los resúmenes y no expone tracebacks al usuario final.

Detenerse en el primer error es la política vigente. No se afirma recuperación múltiple ni continuación segura después de un error léxico, de parsing, SDT o runtime. La heurística del punto y coma del parser mejora la línea, pero no implementa recuperación general.

## 9. Casos mínimos de validación

Prueba | Qué distingue
--- | ---
Dividir por cero dentro de función | La línea debe pertenecer al operador del callee.
Resto por cero | Debe ser RUN002, no RUN001.
While sin término con límite bajo | RUN003 usa el contador compartido y no depende de esperar segundos.
Recursión sin caso base | RUN006 antes de agotar la recursión del anfitrión.
Biblioteca sin entrada elegida | Parsing y SDT pasan; ejecutar produce RUN007.
Float no finito | RUN005 y línea de operación, sin traceback.
Rama no tomada con división inválida | No produce error runtime si el camino nunca se ejecuta.
Variable sin inicializador | Recibe cero; no se activa RUN004.

Para certificar la implementación final se deben ejecutar estas pruebas en la CLI y en la web reales. Que pasen en la referencia demuestra consistencia del modelo, pero no sustituye la integración y sus comprobaciones de salida.
