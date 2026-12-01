# Resultados de los casos de prueba

Generado con `python tests/cases/run_cases.py --markdown`. Cada caso
se ejecuta con el programa real (`main.py --file <caso>` y `--sdt`, o
`--run` en las categorías 5 y 6) y su salida se compara con el archivo
`.expected`. Los casos 01 a 41 de las categorías 5 y 6 y sus resultados
son los del documento 08 del Model Designer.

**85 de 85 casos correctos.**

## 1. Sintaxis y semántica válidas

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `01_minimal` | Programa mínimo: main con bloque vacío. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `02_declarations` | Declaraciones int/float/char con y sin inicializador. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `03_expressions` | Precedencia, paréntesis, unarios, % y comparaciones. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `04_if_else` | if, if/else e if anidado sin llaves (dangling else). | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `05_while` | while con y sin llaves, y anidado. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `06_scopes` | Bloques anidados, sombreado y variables externas visibles. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `07_widening` | Ampliación permitida: char -> int -> float. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `08_document_example` | Ejemplo del documento de reglas SDT del equipo. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `09_empty_statements` | Sentencias vacías y bloques vacíos. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `10_full_program` | Programa completo con todo el subconjunto. | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `11_unmatched_and_unary_plus` | else if y while con cuerpo Unmatched (p20, p21) y + unario (p41). | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |
| `12_global_after_main` | Declaración global después de main (antes syntax/05, gramática de 71 producciones). | Parsing Success!<br>SDT Verified! | Parsing Success!<br>SDT Verified! | ✅ |

## 2. Sintaxis inválida

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `01_missing_semicolon_declaration` | Falta ';' al final de una declaración (línea 2). | Parsing error in line 2 | Parsing error in line 2 | ✅ |
| `02_missing_semicolon_before_brace` | Falta ';' en el return antes de '}' (línea 3). | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `03_missing_parenthesis` | Falta ')' en la condición del if. | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `04_missing_closing_brace` | Falta la '}' final del programa. | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `06_missing_expression` | Asignación sin valor. | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `07_compound_assignment` | '+=' no está en el subconjunto. | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `09_missing_return_type` | main sin 'int' al inicio. | Parsing error in line 1 | Parsing error in line 1 | ✅ |
| `10_else_without_if` | else sin if. | Parsing error in line 3 | Parsing error in line 3 | ✅ |
| `11_declaration_without_name` | Declaración sin identificador. | Parsing error in line 2 | Parsing error in line 2 | ✅ |
| `12_unbalanced_parentheses` | Paréntesis de más en una expresión. | Parsing error in line 3 | Parsing error in line 3 | ✅ |

## 3. Sintaxis válida, semántica inválida

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `01_duplicate_declaration` | SEM001: x declarada dos veces en el mismo bloque. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `02_undeclared_variable` | SEM002: y nunca se declaró. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `03_out_of_scope` | SEM002: z solo existe dentro de su bloque. | Parsing Success!<br>SDT error in line 5 | Parsing Success!<br>SDT error in line 5 | ✅ |
| `04_undeclared_in_expression` | SEM002: variable no declarada dentro de una expresión. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `05_assignment_type_mismatch` | SEM003: float no cabe en int (estrechamiento). | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `06_char_plus_one` | SEM003: char + 1 da int y no cabe en char. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `07_string_initialization` | SEM005: una cadena no se asigna a int. | Parsing Success!<br>SDT error in line 2 | Parsing Success!<br>SDT error in line 2 | ✅ |
| `08_narrowing_initialization` | SEM004: valor int inválido para char. | Parsing Success!<br>SDT error in line 2 | Parsing Success!<br>SDT error in line 2 | ✅ |
| `09_modulo_with_float` | SEM005: % no acepta float. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `10_string_in_arithmetic` | SEM005: una cadena en una suma. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `11_string_condition` | SEM005: una cadena como condición del while. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `12_return_float` | SEM007: main regresa int, no float. | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `13_first_error_only` | Hay dos errores; solo se reporta el primero (línea 3). | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |
| `14_undefined_function_call` | SEM009: llamada a una función que no existe (antes syntax/08). | Parsing Success!<br>SDT error in line 3 | Parsing Success!<br>SDT error in line 3 | ✅ |

## 4. Errores léxicos

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `01_invalid_character` | '@' no pertenece al lenguaje. | Lexical error in line 3 | Lexical error in line 3 | ✅ |
| `02_malformed_number` | Número mal formado: 12abc. | Lexical error in line 2 | Lexical error in line 2 | ✅ |
| `03_unterminated_string` | Cadena sin comilla de cierre. | Lexical error in line 3 | Lexical error in line 3 | ✅ |
| `04_malformed_char` | Literal de carácter con dos caracteres. | Lexical error in line 2 | Lexical error in line 2 | ✅ |
| `05_logical_and` | '&&' no está en el subconjunto: '&' es error léxico. | Lexical error in line 3 | Lexical error in line 3 | ✅ |
| `06_before_syntax_error` | Hay error de sintaxis (línea 2) y léxico (línea 4): el léxico detiene todo antes del parser. | Lexical error in line 4 | Lexical error in line 4 | ✅ |
| `07_before_semantic_error` | Hay error semántico (línea 2) y léxico (línea 3): el parser y el SDT nunca corren. | Lexical error in line 3 | Lexical error in line 3 | ✅ |

## 5. Ejecución correcta

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `01_fragment_decl` | Fragmento sin return: termina en 0. | Parsing Success!<br>SDT Verified!<br>Return value: 0 | Parsing Success!<br>SDT Verified!<br>Return value: 0 | ✅ |
| `02_fragment_assign` | Fragmento: 10+2 = 12. | Parsing Success!<br>SDT Verified!<br>Return value: 12 | Parsing Success!<br>SDT Verified!<br>Return value: 12 | ✅ |
| `03_global_main` | main lee la global x = 10. | Parsing Success!<br>SDT Verified!<br>Return value: 10 | Parsing Success!<br>SDT Verified!<br>Return value: 10 | ✅ |
| `04_function_params` | Parámetros: 2+3 = 5. | Parsing Success!<br>SDT Verified!<br>Return value: 5 | Parsing Success!<br>SDT Verified!<br>Return value: 5 | ✅ |
| `05_professor_function` | Ejemplo del profesor, entrada function con a=4: 4+1 = 5. | Parsing Success!<br>SDT Verified!<br>Return value: 5 | Parsing Success!<br>SDT Verified!<br>Return value: 5 | ✅ |
| `06_forward_call` | Llamada a una función definida después: 3*2 = 6. | Parsing Success!<br>SDT Verified!<br>Return value: 6 | Parsing Success!<br>SDT Verified!<br>Return value: 6 | ✅ |
| `07_recursion` | Recursión: 5*4*3*2*1 = 120; cada llamada conserva su n. | Parsing Success!<br>SDT Verified!<br>Return value: 120 | Parsing Success!<br>SDT Verified!<br>Return value: 120 | ✅ |
| `08_global_shadow` | Global, parámetro y local llamados x: f(2) = 3 y 3+2 = 5. | Parsing Success!<br>SDT Verified!<br>Return value: 5 | Parsing Success!<br>SDT Verified!<br>Return value: 5 | ✅ |
| `09_float_call` | El argumento 7 se amplía a float: 7/2 = 3.5, entonces devuelve 1. | Parsing Success!<br>SDT Verified!<br>Return value: 1 | Parsing Success!<br>SDT Verified!<br>Return value: 1 | ✅ |
| `10_global_write` | Dos llamadas cambian la misma global: 1 -> 2 -> 3. | Parsing Success!<br>SDT Verified!<br>Return value: 3 | Parsing Success!<br>SDT Verified!<br>Return value: 3 | ✅ |
| `11_nested_calls` | Llamadas anidadas: 1+2 = 3, 3+4 = 7, 3+7 = 10. | Parsing Success!<br>SDT Verified!<br>Return value: 10 | Parsing Success!<br>SDT Verified!<br>Return value: 10 | ✅ |
| `12_left_value_snapshot` | El operando izquierdo se guarda antes de la asignación: 1+2 = 3. | Parsing Success!<br>SDT Verified!<br>Return value: 3 | Parsing Success!<br>SDT Verified!<br>Return value: 3 | ✅ |
| `13_argument_snapshot` | El primer argumento se guarda antes de la asignación: 1+2 = 3. | Parsing Success!<br>SDT Verified!<br>Return value: 3 | Parsing Success!<br>SDT Verified!<br>Return value: 3 | ✅ |
| `14_widen_char` | char 'a' = 97, ampliado a int. | Parsing Success!<br>SDT Verified!<br>Return value: 97 | Parsing Success!<br>SDT Verified!<br>Return value: 97 | ✅ |
| `15_empty_main` | main vacío devuelve 0. | Parsing Success!<br>SDT Verified!<br>Return value: 0 | Parsing Success!<br>SDT Verified!<br>Return value: 0 | ✅ |
| `16_while` | while: 0+1+2+3 = 6. | Parsing Success!<br>SDT Verified!<br>Return value: 6 | Parsing Success!<br>SDT Verified!<br>Return value: 6 | ✅ |
| `17_dangling` | El else pertenece al if interior: x = 2. | Parsing Success!<br>SDT Verified!<br>Return value: 2 | Parsing Success!<br>SDT Verified!<br>Return value: 2 | ✅ |
| `18_default_global` | Global sin inicializador: 0. | Parsing Success!<br>SDT Verified!<br>Return value: 0 | Parsing Success!<br>SDT Verified!<br>Return value: 0 | ✅ |
| `19_early_return` | El código después de return no se ejecuta: 3. | Parsing Success!<br>SDT Verified!<br>Return value: 3 | Parsing Success!<br>SDT Verified!<br>Return value: 3 | ✅ |
| `20_global_const` | Global constante: 2+3*4 = 14. | Parsing Success!<br>SDT Verified!<br>Return value: 14 | Parsing Success!<br>SDT Verified!<br>Return value: 14 | ✅ |
| `21_negative_div` | Trunca hacia cero: -7/3 = -2, -7%3 = -1, suma -3. | Parsing Success!<br>SDT Verified!<br>Return value: -3 | Parsing Success!<br>SDT Verified!<br>Return value: -3 | ✅ |
| `38_unmatched_control` | else if y while con if sin else: x llega a 3. | Parsing Success!<br>SDT Verified!<br>Return value: 3 | Parsing Success!<br>SDT Verified!<br>Return value: 3 | ✅ |
| `39_all_operators` | Comparaciones 6, !0 1, 8-3-1 = 4, 2*3 = 6, 7/3 = 2, 7%3 = 1: 20. | Parsing Success!<br>SDT Verified!<br>Return value: 20 | Parsing Success!<br>SDT Verified!<br>Return value: 20 | ✅ |
| `42_left_associativity` | Asociatividad izquierda: (8-3)-1 = 4, no 8-(3-1) = 6. | Parsing Success!<br>SDT Verified!<br>Return value: 4 | Parsing Success!<br>SDT Verified!<br>Return value: 4 | ✅ |
| `43_while_zero_iterations` | El cuerpo nunca se ejecuta: x sigue en 5. | Parsing Success!<br>SDT Verified!<br>Return value: 5 | Parsing Success!<br>SDT Verified!<br>Return value: 5 | ✅ |
| `44_nested_while` | 3 vueltas por 4 vueltas = 12; j vuelve a 0 en cada declaración. | Parsing Success!<br>SDT Verified!<br>Return value: 12 | Parsing Success!<br>SDT Verified!<br>Return value: 12 | ✅ |
| `45_block_shadowing` | La x del bloque (6) no cambia la x exterior: 1. | Parsing Success!<br>SDT Verified!<br>Return value: 1 | Parsing Success!<br>SDT Verified!<br>Return value: 1 | ✅ |
| `46_without_initializer` | Sin inicializador valen cero: 0 + 1 + 0 = 1; incluye sentencia vacía. | Parsing Success!<br>SDT Verified!<br>Return value: 1 | Parsing Success!<br>SDT Verified!<br>Return value: 1 | ✅ |
| `47_division_signs` | 7/-3 = -2, 7%-3 = 1, -7/-3 = 2: -200 + 10 + 2 = -188. | Parsing Success!<br>SDT Verified!<br>Return value: -188 | Parsing Success!<br>SDT Verified!<br>Return value: -188 | ✅ |
| `48_widening_chain` | char 'A' = 65 -> int 65 -> float 65.0; 65.0/2 = 32.5, comparación 1. | Parsing Success!<br>SDT Verified!<br>Return value: 1 | Parsing Success!<br>SDT Verified!<br>Return value: 1 | ✅ |
| `49_unary_operators` | 5 + 3 - 0 + 1 = 9. | Parsing Success!<br>SDT Verified!<br>Return value: 9 | Parsing Success!<br>SDT Verified!<br>Return value: 9 | ✅ |
| `50_else_if` | Se toma la segunda rama: 20. | Parsing Success!<br>SDT Verified!<br>Return value: 20 | Parsing Success!<br>SDT Verified!<br>Return value: 20 | ✅ |
| `51_branch_not_taken` | La división entre cero no se ejecuta: 4. | Parsing Success!<br>SDT Verified!<br>Return value: 4 | Parsing Success!<br>SDT Verified!<br>Return value: 4 | ✅ |

## 6. Errores de ejecución

| Caso | Descripción | Salida esperada | Salida obtenida | OK |
|------|-------------|-----------------|-----------------|----|
| `30_runtime_callee` | La línea es la de / en la función llamada, no la de la llamada. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN001: Division by zero. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN001: Division by zero. | ✅ |
| `31_infinite` | Ciclo sin fin con límite de 200 instrucciones. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN003: Instruction limit exceeded (200). | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN003: Instruction limit exceeded (200). | ✅ |
| `32_call_depth` | Recursión sin caso base con límite de 8 marcos. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN006: Call frame limit exceeded (8). | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN006: Call frame limit exceeded (8). | ✅ |
| `33_modzero` | Módulo entre cero. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN002: Modulo by zero. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN002: Modulo by zero. | ✅ |
| `35_library_no_entry` | Sin main ni función de entrada elegida. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN007: There is no main function; select an entry. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN007: There is no main function; select an entry. | ✅ |
| `40_main_call` | main se llama a sí misma con límite de 8 marcos. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN006: Call frame limit exceeded (8). | Parsing Success!<br>SDT Verified!<br>Runtime error in line 1<br>RUN006: Call frame limit exceeded (8). | ✅ |
| `41_nonfinite` | Los cuadrados sucesivos salen del rango de float. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 3<br>RUN005: Float value is not finite. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 3<br>RUN005: Float value is not finite. | ✅ |
| `52_negative_zero` | -0.0 también es cero; la línea es la del operador /. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 3<br>RUN001: Division by zero. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 3<br>RUN001: Division by zero. | ✅ |
| `53_global_initializer` | Falla al inicializar la global, antes de main. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN001: Division by zero. | Parsing Success!<br>SDT Verified!<br>Runtime error in line 2<br>RUN001: Division by zero. | ✅ |
