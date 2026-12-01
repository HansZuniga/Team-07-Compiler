# 04. Reglas semánticas y tabla de símbolos

## 1. Qué verifica el SDT

El parser responde si la estructura pertenece a la gramática. El SDT verifica si esa estructura tiene un significado permitido: variables declaradas, nombres sin duplicación indebida, operaciones numéricas, conversiones válidas, llamadas existentes y retornos compatibles. Un árbol correcto puede fallar en SDT.

```c
int main() {
  x = 10;
  return 0;
}
```

La asignación tiene forma válida, pero x no está declarada. Se reporta error semántico, no error sintáctico. No debe ejecutarse la entrada ni generarse un artefacto ejecutable después de ese fallo.

## 2. Registro y consulta de símbolos

El SDT crea los registros al procesar declaraciones o, para el programa con funciones, al registrar primero nombres globales y firmas. La tabla no aparece completa por sí sola ni la crea ACTION/GOTO. La consulta verifica cada uso de un nombre contra el entorno visible y recupera su tipo y su identidad de almacenamiento.

Registro | Campos necesarios
--- | ---
Variable | Nombre fuente, tipo, scope_id, clase global/local/param, posición de declaración y nombre TAC.
Función | Nombre, tipo de retorno, lista ordenada de parámetros, nodo del cuerpo y posición de definición.
Ámbito | Identificador único, relación de anidamiento y mapa de nombres declarados directamente en él.
Vinculación de uso | Relación de cada hoja ID con su declaración exacta; no solo una coincidencia por nombre.

La tabla semántica no es la memoria de ejecución. Puede mostrar tipo y ámbito de x aunque todavía no exista una activación de su función. El ejecutor crea valores por activación usando la información del código generado.

## 3. Pases de análisis

### Modo programa

Primero se recorren las unidades superiores y se registran todas las funciones y variables globales. Se rechaza cualquier colisión en ese espacio externo. Segundo, se validan los inicializadores globales. Tercero, se valida cada cuerpo usando todas las firmas y globales registradas. Finalmente, solo si todo pasó, se genera TAC.

Esto permite llamadas adelantadas y recursión sin ejecutar una función al registrarla. Una declaración global posterior a main también queda visible en sus cuerpos. Los inicializadores globales se restringen a expresiones constantes, por lo que ese registro anticipado no implica leer valores globales aún no inicializados.

### Modo fragmento

Las declaraciones y sentencias se validan en orden fuente. Un uso anterior a la declaración falla. La entrada no adquiere mágicamente un ámbito de main. Al no haber funciones, el retorno del fragmento tiene tipo int.

## 4. Ámbitos, duplicados y shadowing

El ámbito global tiene ID 0. Cada función crea un ámbito nuevo; sus parámetros y las declaraciones del bloque exterior comparten ese ámbito. Los bloques interiores crean ámbitos adicionales. Se busca un nombre desde el ámbito actual hacia afuera y se detiene en la primera declaración visible.

```c
int x = 10;
int f(int a) {
  int x = 2;
  { int x = 7; a = a + x; }
  return a + x;
}
int main() { return f(1); }
```

El x del bloque vale 7 y solo afecta la suma de a en ese bloque. Después se vuelve a ver el x local de la función, cuyo valor es 2. El x global permanece en 10. f(1) devuelve 10. Cada hoja de uso debe conservar qué x le corresponde, incluso después de cerrar el ámbito.

Dos declaraciones de x en el mismo ámbito fallan. Una x en un bloque interior puede ocultar otra externa. Un parámetro no puede redeclararse en el bloque exterior de su función, aunque sí ocultarse dentro de un bloque interior.

Los nombres TAC usan nombre_(scope_id+1). El global x se llama x_1; las variables de la primera función suelen usar sufijo _2. El sufijo distingue declaraciones estáticas, no llamadas. Dos llamadas recursivas a f pueden tener ambas un a_2, pero sus valores viven en marcos de ejecución distintos.

## 5. Tipos y conversiones

char se representa como un código de carácter; en aritmética se promueve a int. int usa enteros del modelo educativo, sin asumir 32 bits. float usa la representación real del ejecutor de referencia. Estas decisiones no constituyen una ABI ni aseguran equivalencia con todos los tamaños de C.

Origen → destino | char | int | float
--- | --- | --- | ---
char | Permitido | Permitido sin pérdida en el modelo | Permitido con itof.
int | Rechazado | Permitido | Permitido con itof.
float | Rechazado | Rechazado | Permitido.

Las mismas reglas rigen inicialización, asignación, argumentos y retorno. No se agrega un cast implícito para hacer pasar una prueba. Una operación entre int y float produce float; las comparaciones producen int 0 o 1; ! produce 1 si su operando es cero y 0 en otro caso. % exige operandos integrales, permitiendo char promovido a int.

```c
int main() {
  int x = 3;
  float y = x + 2.5;
  return x;
}
```

Es válido. Se convierte x a float para la suma; y recibe 5.5. Si se sustituyera por `int y = 2.5;`, se rechazaría el estrechamiento. La prioridad de * sobre + se decide en la gramática, no en la tabla de símbolos.

## 6. Inicialización y autolectura

Una variable local sin inicializador recibe cero tipado cuando se ejecuta su declaración. Los globales se reservan todos con cero antes de sus inicializadores explícitos. Los parámetros reciben argumentos de la llamada; no se reinician a cero al entrar al bloque.

La autolectura `int x = x + 1;` se rechaza. La nueva x ya ha sido declarada en su ámbito y oculta cualquier x externa durante su propio inicializador, pero todavía no tiene un valor inicial válido para esa expresión. El código SEM008 expresa esta situación; no se resuelve consultando por accidente la x exterior.

Los inicializadores globales admiten literales, paréntesis y operaciones constantes. Se rechazan nombres, llamadas y asignaciones, aunque parezca que se podrían ejecutar en orden. Una división constante por cero puede pasar tipado y fallar al ejecutar global_init: el diseño no la convierte obligatoriamente en un error sintáctico o semántico.

## 7. Funciones y llamadas

Una llamada exige que el nombre visible sea una función registrada, que coincida el número de argumentos y que cada expresión sea asignable al parámetro correspondiente. El tipo de la llamada es el retorno de la función. No existe sobrecarga por cantidad o tipos.

```c
float convertir(int a) { return a; }
int main() { convertir(3); return 0; }
```

La función convierte su retorno a float. La llamada usada como sentencia puede ignorar su resultado; sigue siendo una expresión que el SDT valida y el generador emite.

Una variable local que oculte el nombre de una función impide llamarla con ese nombre visible. Es un error semántico, aunque el registro global conserve la firma. No se debe saltar la búsqueda léxica para «encontrar alguna función».

Si main existe, debe ser int main() sin parámetros. Si ninguna función se llama main, la biblioteca sigue siendo analizable; su ejecución necesita una entrada explícita. Si una función numérica llega al final sin ejecutar return, este lenguaje define retorno cero tipado. Es una política explícita de la herramienta, no una afirmación general sobre C.

## 8. Asignación como expresión y orden

p70 permite `a = b = 3` y `return a = a + 1;`. El SDT valida primero el destino y luego el tipo del lado derecho. La asignación devuelve el valor ya convertido al tipo del destino. El destino debe ser un ID, no una expresión arbitraria.

El contrato evalúa operandos y argumentos de izquierda a derecha. Para `x + (x = 2)`, se conserva primero el valor inicial de x. Este orden hace reproducibles las pruebas del lenguaje educativo; algunas expresiones con efectos no tienen esa misma garantía en C. No se usan como prueba de conformidad con C estándar.

## 9. Datos que el generador necesita conservar

Mapa | Contenido y motivo
--- | ---
type_of[nodo] | Tipo de cada expresión, incluidas cadenas de paso y paréntesis.
binding[hoja ID] | Declaración exacta de cada uso y destino; resuelve shadowing.
block_scope[bloque] | Ámbito asignado durante SDT, para reutilizarlo al generar.
function_of[nodo] | Firma y metadatos de la definición o llamada.
firmas | Tipos de retorno y parámetros en orden.

ParseNode usa __slots__ y no admite atributos arbitrarios sin cambiar su clase. La opción coherente con la referencia es mantener estos mapas externos. Recomputar tipos o abrir ámbitos con IDs distintos en generación puede hacer que el código use nombres diferentes de los validados.

## 10. Catálogo de errores semánticos

Código | Motivo | Ejemplo
--- | --- | ---
SEM001 | Nombre duplicado en su espacio/ámbito. | Dos parámetros con el mismo nombre.
SEM002 | Variable no declarada. | return z; sin z visible.
SEM003 | Conversión incompatible del modelo de referencia. | float enviado a parámetro int.
SEM005 | Tipo u operando no permitido. | Operar con STRING o usar % con float.
SEM008 | Autolectura en inicializador. | int x = x + 1;
SEM009 | Nombre de llamada inexistente o no funcional. | f() sin definición o f variable visible.
SEM010 | Cantidad de argumentos incorrecta. | f(1,2) cuando f recibe uno.
SEM011 | Inicializador global no constante. | int x = f();
SEM012 | Sentencia superior mezclada con funciones. | Asignación suelta después de main.
SEM013 | Firma de main inválida. | float main() o main con parámetros.

La aplicación anterior distingue algunos errores de conversión con SEM004 o SEM007. Si conserva esos códigos históricos, debe documentar la correspondencia y mantener el resumen SDT error in line n; no cambiar resultados esperados sin revisar el significado. Los oráculos nuevos usan los códigos de la referencia indicados aquí.

## 11. Condiciones de aceptación del SDT

Se valida el árbol completo, incluidas ramas de if que podrían no ejecutarse. Una variable no declarada en `if(0){...}` sigue siendo error semántico; en cambio, una división por cero en una rama no tomada no es error de ejecución. Esto separa las comprobaciones estáticas del comportamiento dinámico.

El desarrollador debe demostrar búsqueda por ámbito, vinculación estable, registro anticipado de firmas, validación de tipos y parámetros, y ausencia de generación ejecutable si falla alguna regla. Mostrar solo una tabla de símbolos final no demuestra que todos los usos se hayan resuelto correctamente.
