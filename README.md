# Team-07-Compiler

Proyecto final de **Compiladores**, Grupo 5, Facultad de Ingeniería, UNAM.
Profesor: René Adrián Dávila Pérez.

Paquete: `unam.fi.compilers.g5.07`

## Descripción

Compilador para un subconjunto de C, construido solo con la teoría vista en clase,
sin generadores de parsers ni bibliotecas de análisis. Recibe un archivo de código
fuente, lo analiza, genera código intermedio de tres direcciones y lo ejecuta para
mostrar los resultados.

## Fases del compilador

| Fase | Módulo | Estado |
|------|--------|--------|
| Análisis léxico | `lexer.py` | Reutilizado de Parser & SDT |
| Análisis sintáctico CLR(1) | `token_stream.py`, `clr1_parser.py` | Reutilizado de Parser & SDT |
| Análisis semántico (SDT y tabla de símbolos) | `sdt.py` | Reutilizado de Parser & SDT |
| Generación de código intermedio | `codegen.py` | En desarrollo |
| Enlace y ejecución | `linker.py`, `executor.py` | En desarrollo |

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
