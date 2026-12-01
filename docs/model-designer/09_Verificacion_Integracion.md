# Verificación de la integración del compilador

## Hallazgo y cambio

El ZIP recibido incluía los módulos sdt.py, tac.py, codegen.py, linker.py,
executor.py y main.py preparados para p0-p70, pero las dos copias de la gramática
y ACTION/GOTO seguían en 51 producciones y 161 estados. Esta mezcla podía
rechazar funciones y fragmentos o causar fallos del generador sobre un árbol
incompatible. Se sustituyeron conjuntamente los recursos en resources/parser
y docs/model-designer/Datos por el modelo canónico de 71 producciones.

No se modificaron los motores Python de Carlos. Se actualizaron las tablas,
los documentos, los índices y la documentación de uso.

## Evidencia posterior

- 71 producciones, 301 estados, 1709 transiciones, cero conflictos.
- 826 pruebas pytest correctas sobre los módulos del proyecto.
- 85/85 casos CLI comparados con su salida esperada.
- Retorno de la función del profesor con a=4: 5.
- Factorial recursivo de 5: 120.
- Captura de operando y argumentos con efectos: 3 en cada caso.
- Errores runtime de división, resto, límite de instrucciones, límite de marcos,
  entrada ausente, no finitud y global_init: con el código y línea esperados.

Parte de los casos CLI forma parte de pytest. Las cifras no son 911 pruebas
independientes. La ejecución se realizó con Python 3.12 y pytest 9.2.0.
Las salidas concretas se encuentran en tests/cases/RESULTS.md.

## Límites

La comprobación corresponde al subconjunto educativo documentado. No certifica
conformidad con todo C ni programas arbitrariamente grandes. El registro
anticipado de globales y funciones sigue siendo la política del proyecto y
difiere de C cuando allí sería necesaria una declaración previa.

Team-07-Web no viene en el ZIP del compilador revisado. Su integración,
regeneración de datos y comprobación HTTP quedan pendientes. Tampoco se creó
una presentación ni se publicó o fusionó un repositorio remoto.
