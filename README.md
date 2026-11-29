# Team-07-Compiler

Proyecto final de **Compiladores**, Grupo 5, Facultad de Ingeniería, UNAM.
Profesor: René Adrián Dávila Pérez.

Paquete: `unam.fi.compilers.g5.07`

## Objetivo del proyecto

Construir un compilador para un subconjunto definido de C que reciba un archivo de
código fuente, lo analice (léxico, sintáctico y semántico), genere código intermedio
de tres direcciones y lo ejecute para mostrar los resultados.

## Tipo de proyecto elegido: compilador

El enunciado permite construir un compilador, un intérprete o un ensamblador.
Elegimos un **compilador** porque:

- Continúa las fases construidas en las entregas anteriores
  (Lexer → Parser & SDT → código intermedio).
- Agrega la fase de síntesis que sigue en la teoría del curso: la generación de
  código intermedio a partir del mismo esquema de traducción dirigida por la sintaxis.
- Se construye solo con la teoría vista en clase, sin herramientas de caja negra.

## Método de análisis sintáctico: Bottom-Up CLR(1)

Se reutiliza el parser **CLR(1) (Canonical LR(1))** de la entrega Parser & SDT.
Lo elegimos porque cada ítem LR(1) lleva su propio lookahead, lo que da mayor
precisión que LR(0) y SLR(1): cada reducción se coloca solo bajo los símbolos
que realmente pueden seguir, lo que permite manejar un subconjunto amplio de C
sin conflictos (161 estados, 0 conflictos).

## Lenguaje de implementación

Python 3, sin generadores de parsers ni bibliotecas de análisis.

## Reutilización de entregas anteriores

- **Lexer** de la primera entrega: primera fase del compilador.
- **Parser CLR(1), Parse Tree, SDT y tabla de símbolos** de la entrega Parser & SDT.

Las fases reutilizadas se integran sin reconstruirse; las fases nuevas trabajan
sobre el árbol ya validado por el SDT.

## Arquitectura general

```
archivo .c → Lexer → Parser CLR(1) → SDT → Código intermedio → Linker → Ejecutor → resultados
```

| Fase | Módulo | Estado |
|------|--------|--------|
| Análisis léxico | `lexer.py` | Reutilizado de Parser & SDT |
| Análisis sintáctico CLR(1) | `token_stream.py`, `clr1_parser.py` | Reutilizado de Parser & SDT |
| Análisis semántico (SDT y tabla de símbolos) | `sdt.py` | Reutilizado de Parser & SDT |
| Generación de código intermedio (tres direcciones) | `codegen.py` | En desarrollo |
| Enlace (resolución de etiquetas) | `linker.py` | En desarrollo |
| Ejecución y resultados | `executor.py` | En desarrollo |

Estructura del paquete:

```
resources/   palabras reservadas, gramática y tabla ACTION/GOTO
src/main/    módulos del compilador y CLI (main.py)
tests/       pruebas unitarias y casos de extremo a extremo
examples/    programas de ejemplo
docs/        modelos del Model Designer
```

## Equipo 07

| Integrante | Rol |
|------------|-----|
| Hans David Zúñiga García | Project Manager |
| Carlos Enrique Parra Bello | Developer |
| Brandon Yáñez Barajas | Model Designer |
| Evans Martin Bojórquez Covarrubias | Technical Writer |
| Adrian Axel Arzate Ríos | Presenter |

## Entregables

- Repositorio público (este).
- Reporte: `07-Compilers-FinalProject.pdf`.
- Presentación.

Fecha de entrega: 1 de diciembre de 2026.

## Antecedentes

- Parser & SDT: https://github.com/HansZuniga/Team-07-Parser-SDT

## Uso

Se documentará cuando el compilador esté integrado.
