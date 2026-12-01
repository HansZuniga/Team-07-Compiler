# 08. Casos de prueba y resultados esperados

## 1. Propósito y método

Las pruebas confrontan el diseño con entradas concretas, no solo con diagramas. Cada caso contiene fuente, resultado esperado razonado, configuración cuando difiere de la normal y comparación con el modelo ejecutable. El esperado no se obtiene copiando ciegamente lo que imprime el compilador que se pretende validar.

Se usaron el lexer, el adaptador y el parser del repositorio recibido, cargando la gramática y ACTION/GOTO ampliados. La validación semántica, generación TAC y ejecución pertenecen al modelo de referencia del paquete. Esta separación permite comprobar el contrato antes de que el desarrollador termine su integración; no equivale a afirmar que la aplicación final ya pasó estas pruebas.

## 2. Resumen de evidencia

Se verificaron 41 casos nuevos, con 41 coincidencias entre esperado y resultado de referencia. Los árboles alcanzaron las 70 producciones de lenguaje, p1–p70. p0 es la producción aumentada de aceptación y no necesita aparecer como nodo reducido. La colección produjo 301 estados sin conflictos.

Además se revisaron los resúmenes de los 43 casos anteriores de parsing/SDT: 41 conservaron su resultado y dos cambiaron por la ampliación deliberada del alcance. No se ejecutó aquí todo el conjunto pytest del repositorio ni se certificó el ejecutor pendiente de integración.

## 3. Convenciones de ejecución y salida

La entrada por defecto es main en un programa con funciones o __fragment__ en un fragmento. Una biblioteca sin main exige seleccionar una función. Los valores retornados se muestran como salida de la herramienta; no son impresiones del lenguaje fuente.

```text
Parsing Success!
SDT Verified!
Return value: valor
```

En error semántico se conserva Parsing Success! y se emite SDT error in line n con su código en los detalles. En error runtime se conservan ambos mensajes de éxito previos y se agrega Runtime error in line n con su código. Un fallo de parsing no permite llegar a SDT.

Por defecto se permiten 100000 instrucciones y 64 marcos. Los casos de límite usan configuraciones pequeñas cuando se indica. Debe compararse fase, código, línea y valor correspondiente; no solo que «salga un error».

## 4. Cobertura funcional prevista

Área | Casos principales | Qué se comprueba
--- | --- | ---
Fragmentos y globales | 01, 02, 03, 18, 20 | Entrada sin main, uso global y reserva/inicialización.
Funciones | 04–07, 10, 11, 35, 40 | Parámetros, llamada adelantada, recursión, efectos y entrada explícita.
Capturas | 12 y 13 | Valor izquierdo y argumentos preservados antes de efectos posteriores.
Tipos | 09, 14, 25, 37, 39, 41 | Ensanchamientos, estrechamiento rechazado, STRING y float no finito.
Control y ámbitos | 08, 15–17, 19, 38 | Bloques, while, else cercano, retorno temprano y caída.
Errores semánticos | 22–29 y 34 | Duplicados, llamada, aridad, autolectura, globales y firma main.
Errores runtime | 30–33, 35, 40, 41 | Código, fase, línea y presupuestos.

## 5. Fichas completas de los 41 casos

Cada fuente es exactamente la usada en la verificación. El cálculo esperado se expresa antes del resultado observado. Para fallos estáticos o dinámicos se indica la regla que debe activarse. En los programas compactados en una línea, la línea esperada puede ser 1: no se reformateó el fuente para evitar alterar esa posición.

### Caso 01. 01_fragment_decl.c

```c
int x=10;
```

**Razonamiento esperado:** Declaración válida; fragmento sin return termina en 0.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 0; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 02. 02_fragment_assign.c

```c
int x=10; x=x+2; return x;
```

**Razonamiento esperado:** 10+2=12.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 12; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 03. 03_global_main.c

```c
int x=10;
int main(){return x;}
```

**Razonamiento esperado:** main consulta x global.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 10; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 04. 04_function_params.c

```c
int sumar(int a,int b){return a+b;}
int main(){return sumar(2,3);}
```

**Razonamiento esperado:** 2+3=5.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 5; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 05. 05_professor_function.c

```c
int function(int a){return a=a+1;}
```

**Razonamiento esperado:** Entrada function con a=4; asignación expresión devuelve 5.

**Configuración:** entrada function; argumentos [4].

**Esperado:** Retorno 5; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 06. 06_forward_call.c

```c
int main(){return doble(3);}
int doble(int x){return x*2;}
```

**Razonamiento esperado:** Firmas registradas antes de validar cuerpos; 3*2=6.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 6; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 07. 07_recursion.c

```c
int fact(int n){if(n<=1)return 1;return n*fact(n-1);}
int main(){return fact(5);}
```

**Razonamiento esperado:** 5*4*3*2*1=120; cada llamada conserva su n.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 120; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 08. 08_global_shadow.c

```c
int x=10;
int f(int x){return x+1;}
int main(){int x=2;return f(x)+x;}
```

**Razonamiento esperado:** f(2)=3; x local de main=2; global no altera resultado.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 5; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 09. 09_float_call.c

```c
float mitad(float x){return x/2;}
int main(){float z=mitad(7);if(z==3.5)return 1;else return 0;}
```

**Razonamiento esperado:** Argumento 7 se ensancha; división real7/2=3.5.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 1; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 10. 10_global_write.c

```c
int g=1;
int inc(){g=g+1;return g;}
int main(){inc();inc();return g;}
```

**Razonamiento esperado:** Dos llamadas actualizan la misma global:1→2→3.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 11. 11_nested_calls.c

```c
int add(int a,int b){return a+b;}
int main(){return add(add(1,2),add(3,4));}
```

**Razonamiento esperado:** Resultados internos3y7; externos10; argumentos separados por llamada.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 10; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 12. 12_left_value_snapshot.c

```c
int main(){int x=1;return x+(x=2);}
```

**Razonamiento esperado:** Orden definido izq→der: capturar1 antes de asignar2; 1+2=3. Es política educativa, no garantía C para expresiones no secuenciadas.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

Este caso prueba el orden definido por el lenguaje educativo. No se usa para afirmar que las mismas expresiones con efectos tengan un resultado portátil garantizado en C.

### Caso 13. 13_argument_snapshot.c

```c
int add(int a,int b){return a+b;}
int main(){int x=1;return add(x,x=2);}
```

**Razonamiento esperado:** Capturar primer argumento1 antes de segundo2; retorna3 según orden definido.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

Este caso prueba el orden definido por el lenguaje educativo. No se usa para afirmar que las mismas expresiones con efectos tengan un resultado portátil garantizado en C.

### Caso 14. 14_widen_char.c

```c
char letra(char c){return c;}
int main(){return letra('a');}
```

**Razonamiento esperado:** char'a'=97; retorno char se ensancha a int.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 97; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 15. 15_empty_main.c

```c
int main(){}
```

**Razonamiento esperado:** Caída de main retorna0.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 0; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 16. 16_while.c

```c
int main(){int i=0;int s=0;while(i<4){s=s+i;i=i+1;}return s;}
```

**Razonamiento esperado:** 0+1+2+3=6.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 6; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 17. 17_dangling.c

```c
int main(){int x=0;if(1)if(0)x=1;else x=2;return x;}
```

**Razonamiento esperado:** else al if interior.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 2; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 18. 18_default_global.c

```c
int g;
int main(){return g;}
```

**Razonamiento esperado:** Global sin inicializador se pone en0 antes de main.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 0; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 19. 19_early_return.c

```c
int f(){return 3;int x=1/0;}
int main(){return f();}
```

**Razonamiento esperado:** Código después de return no se ejecuta.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 20. 20_global_const.c

```c
int g=2+3*4;
int main(){return g;}
```

**Razonamiento esperado:** Inicialización globalconstante14 antes de main.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 14; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 21. 21_negative_div.c

```c
int main(){return -7/3 + -7%3;}
```

**Razonamiento esperado:** -2 + -1=-3.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno -3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 22. 22_parameter_duplicate.c

```c
int f(int x){int x=2;return x;}
int main(){return f(1);}
```

**Razonamiento esperado:** Parámetro y bloque exterior comparten ámbito.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM001; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 23. 23_wrong_arity.c

```c
int f(int x){return x;}
int main(){return f();}
```

**Razonamiento esperado:** Falta un argumento.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM010; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 24. 24_undefined_call.c

```c
int main(){return desconocida(1);}
```

**Razonamiento esperado:** Función no definida.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM009; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 25. 25_narrow_argument.c

```c
int f(int x){return x;}
int main(){return f(1.5);}
```

**Razonamiento esperado:** float→int rechazado.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM003; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 26. 26_duplicate_function.c

```c
int f(){return 1;}
int f(){return 2;}
int main(){return f();}
```

**Razonamiento esperado:** Firmaexterna duplicada.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM001; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 27. 27_self_init.c

```c
int main(){int x=x;return x;}
```

**Razonamiento esperado:** Autolectura rechazada aunque el SDT antiguo la admita.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM008; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 28. 28_global_dynamic.c

```c
int f(){return 1;}
int g=f();
int main(){return g;}
```

**Razonamiento esperado:** Inicializador global requiere expresión constante; no llamada.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM011; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 29. 29_top_statement_mixed.c

```c
int g=1;
g=g+1;
int main(){return g;}
```

**Razonamiento esperado:** Si hay funciones, declaraciones externas y funciones solamente.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM012; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 30. 30_runtime_callee.c

```c
int divide(int d){
    return 10/d;
}
int main(){return divide(0);}
```

**Razonamiento esperado:** Diagnóstico apunta a / en función llamada, no línea del call.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase runtime; código RUN001; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 31. 31_infinite.c

```c
int main(){
while(1){;}
}
```

**Razonamiento esperado:** La condición constante1 y goto comparten línea2; límite200.

**Configuración:** límite de instrucciones 200.

**Esperado:** Fase runtime; código RUN003; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 32. 32_call_depth.c

```c
int f(){return f();}
int main(){return f();}
```

**Razonamiento esperado:** Recursión sin caso base; marco8 se bloquea al crear el siguiente.

**Configuración:** límite de marcos 8.

**Esperado:** Fase runtime; código RUN006; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 33. 33_modzero.c

```c
int main(){
return 7%0;
}
```

**Razonamiento esperado:** Modulo por cero al ejecutar línea2.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase runtime; código RUN002; línea 2. **Verificado:** coincide en el modelo de referencia.

### Caso 34. 34_main_signature.c

```c
float main(){return 1.0;}
```

**Razonamiento esperado:** main debe devolver int.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM013; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 35. 35_library_no_entry.c

```c
int f(int x){return x;}
```

**Razonamiento esperado:** Sin main, para ejecutar hay que seleccionar --entry f y argumentos.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase runtime; código RUN007; línea 1. **Verificado:** coincide en el modelo de referencia.

La ausencia de main no invalida la biblioteca. El error aparece al intentar ejecutarla sin elegir una entrada, después de que la estructura y sus tipos se validaron.

### Caso 36. 36_no_void.c

```c
int main(void){return 0;}
```

**Razonamiento esperado:** void no se incluye: parámetros vacíos se escriben ().

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase syntax; código SYNTAX; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 37. 37_string.c

```c
int main(){int x="hola";return x;}
```

**Razonamiento esperado:** STRING se reconoce pero se rechaza semánticamente.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase semantic; código SEM005; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 38. 38_unmatched_control.c

```c
int main(){int x=0;if(0)x=1;else if(1)x=2;while(x<3)if(1)x=x+1;return x;}
```

**Razonamiento esperado:** Ejercita elseunmatched y whileunmatched.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 3; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 39. 39_all_operators.c

```c
int main(){char c='a';float f=+c;int z=0;z=(1<2)+(1<=1)+(2>1)+(2>=2)+(1==1)+(1!=2);z=z+!0;z=z+(8-3-1);z=z+(2*3);z=z+(7/3);z=z+(7%3);;{;}return z;}
```

**Razonamiento esperado:** 6 comparaciones+1+4+6+2+1=20; incluye Typechar,float, unario+,vacios.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Retorno 20; parsing y SDT correctos. **Verificado:** coincide en el modelo de referencia.

### Caso 40. 40_main_call.c

```c
int main(){return main();}
```

**Razonamiento esperado:** Llamada a main ejercita p65 y se detiene por límite de marcos.

**Configuración:** límite de marcos 8.

**Esperado:** Fase runtime; código RUN006; línea 1. **Verificado:** coincide en el modelo de referencia.

### Caso 41. 41_nonfinite.c

```c
int main(){
float x=100000000000000000000.0;
while(x>0.0){x=x*x;}
return 0;
}
```

**Razonamiento esperado:** Cuadrados sucesivos hacen no finito el float; operador en línea3.

**Configuración:** entrada y presupuestos por defecto.

**Esperado:** Fase runtime; código RUN005; línea 3. **Verificado:** coincide en el modelo de referencia.

## 6. Migración de la regresión anterior

Caso anterior | Resultado anterior | Resultado con el modelo ampliado
--- | --- | ---
syntax/05_code_after_main.c | Parsing error in line 4. | Parsing Success! y SDT Verified!: ahora la declaración posterior es global válida.
syntax/08_function_call.c | Parsing error in line 3. | Parsing Success! y SDT error in line 3: la llamada tiene sintaxis válida, pero no existe su función.
Otros 41 casos | Resúmenes de las categorías originales. | Se conserva el mismo resumen de fase y línea revisado.

No se deben borrar las dos pruebas para mantener una cifra de aprobados. Deben cambiarse de clasificación o actualizarse sus esperados con la explicación del nuevo contrato. Los tests internos que fijaban IDs de estados, raíz de main o rutas de hijos también deben adaptarse conscientemente.

## 7. Cómo interpretar la cobertura

Cobertura de producciones significa que cada p1–p70 apareció al menos una vez en los árboles de los casos analizados. No significa que cada combinación de tipos, cada rama de todos los programas o todos los estados del autómata se hayan ejecutado. Tampoco prueba ausencia de errores para entradas arbitrariamente largas.

Por eso la evidencia combina cobertura de reglas con casos específicos de semántica y ejecución: capturas, shadowing, retorno temprano, llamada anidada, recursión, tipos, inicialización y presupuestos. Al extender el lenguaje se añaden oráculos antes de integrar el nuevo comportamiento y se revisan los anteriores que cambien de significado.

## 8. Ejecución reproducible del contrato

Desde el paquete completo de diseño se regeneran tablas con herramientas/generar_modelo.py. Después herramientas/verificar_modelo.py recibe la ruta a src/main del repositorio original y comprueba los 41 casos con sus recursos ampliados. herramientas/verificar_regresion_v1.py compara los 43 resúmenes anteriores.

Estos documentos PDF contienen el contrato, fuentes y resultados legibles. Los archivos ejecutables y JSON permanecen en el paquete técnico entregado previamente. La aplicación del desarrollador debe sustituir el modelo de referencia en la validación final; no basta con volver a ejecutar el verificador y declarar completa la web.

## 9. Criterio de cierre de la entrega final

En este documento, **la web** se refiere a **Team-07-Web**, la página existente del equipo. Al integrar el modelo de **71 producciones y 301 estados CLR(1)**, deben regenerarse sus datos estáticos `compiler-data.js`, `cases-data.js` y `demo-results.js` a partir de los recursos y pruebas del modelo ampliado. También deben actualizarse sus textos, ejemplos y navegación para que coincidan con el backend; no deben conservarse datos del modelo anterior de 51 producciones y 161 estados.

La integración queda comprobada cuando la aplicación real acepta fragmentos, globales y funciones dentro del alcance; produce los resultados manuales; rechaza tipos, nombres y llamadas inválidos; conserva líneas fuente; y detiene los errores runtime sin traceback. Deben quedar actualizados los recursos, los visitantes, el formato TAC, el linker, el ejecutor, las pruebas y los textos de la web.

No es criterio de aceptación compilar «cualquier C». Si una prueba usa punteros, stdio, void o múltiples archivos, primero se identifica que queda fuera del alcance documentado. Se puede ampliar el proyecto después, pero cada ampliación requiere gramática, semántica, TAC y pruebas consistentes.
