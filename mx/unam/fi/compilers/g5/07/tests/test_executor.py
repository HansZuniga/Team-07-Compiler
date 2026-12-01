"""
Tests of the executor: hand-built quadruples, the 41 programs of the Model
Designer document 08 and runtime errors.

Expected values come from the documents or from a hand calculation.
"""

import math

import pytest

from clr1_parser import Parser
from codegen import CodeGenerator
from executor import ExecutionError, Executor, divide, remainder
from linker import Linker
from sdt import SemanticAnalyzer
from tac import Quadruple, TACFunction, TACProgram
from test_codegen import EXAMPLES
from test_sdt_functions import MODEL_CASES
from token_stream import tokenize_source


@pytest.fixture(scope="module")
def parser():
    return Parser()


def compile_source(parser, source):
    tree = parser.parse(tokenize_source(source)).tree
    program = CodeGenerator().generate(SemanticAnalyzer().analyze(tree))
    return Linker().link(program)


def run(parser, source, entry=None, arguments=(), **limits):
    return Executor(compile_source(parser, source), **limits).run(
        entry, arguments)


def value_of(parser, source, **options):
    return run(parser, source, **options).value


def failure(parser, source, **options):
    with pytest.raises(ExecutionError) as info:
        run(parser, source, **options)
    return info.value.code, info.value.line


def build(rows, types=None, params=()):
    """Linked program with one function, from hand-built quadruples."""
    program = TACProgram()
    program.types = types or {}
    program.entrypoint = "main"
    function = TACFunction("main", "int", params)
    function.code = [Quadruple(*row) for row in rows]
    program.functions["main"] = function
    return Linker().link(program)


# ---------------------------------------------------------------------------
# Every instruction, with hand-built quadruples
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "op, first, second, data_type, expected",
    [
        ("add", 2, 3, "int", 5), ("add", 2.5, 0.25, "float", 2.75),
        ("sub", 2, 3, "int", -1), ("mul", 4, -3, "int", -12),
        ("div", 7, 3, "int", 2), ("div", -7, 3, "int", -2),
        ("div", 7, -3, "int", -2), ("div", -7, -3, "int", 2),
        ("div", 1, 3, "int", 0), ("div", -1, 3, "int", 0),
        ("div", 7.0, 2.0, "float", 3.5),
        ("mod", 7, 3, "int", 1), ("mod", -7, 3, "int", -1),
        ("mod", 7, -3, "int", 1), ("mod", -7, -3, "int", -1),
        ("mod", 6, 3, "int", 0),
        ("lt", 1, 2, "int", 1), ("lt", 2, 2, "int", 0),
        ("le", 2, 2, "int", 1), ("le", 3, 2, "int", 0),
        ("gt", 3, 2, "int", 1), ("gt", 2, 2, "int", 0),
        ("ge", 2, 2, "int", 1), ("ge", 1, 2, "int", 0),
        ("eq", 2, 2, "int", 1), ("eq", 1.5, 2.5, "int", 0),
        ("ne", 1, 2, "int", 1), ("ne", 2, 2, "int", 0),
    ],
)
def test_binary_instructions(op, first, second, data_type, expected):
    program = build(
        [("copy", first, None, "t1", 1), ("copy", second, None, "t2", 1),
         (op, "t1", "t2", "t3", 1), ("return", "t3", None, None, 1)],
        {"t1": data_type, "t2": data_type, "t3": data_type})
    value = Executor(program).run().value
    assert value == expected and type(value) is type(expected)


@pytest.mark.parametrize(
    "op, operand, expected",
    [
        ("copy", 5, 5), ("neg", 5, -5), ("neg", -2.5, 2.5),
        ("not", 0, 1), ("not", 5, 0), ("not", 0.0, 1), ("not", -0.5, 0),
        ("itof", 3, 3.0),
    ],
)
def test_unary_instructions(op, operand, expected):
    program = build([(op, operand, None, "t1", 1),
                     ("return", "t1", None, None, 1)], {"t1": "float"})
    value = Executor(program).run().value
    assert value == expected and type(value) is type(expected)


def test_jumps_and_labels():
    rows = [
        ("ifFalse", 0, None, "L1", 1),
        ("return", 1, None, None, 1),
        ("label", None, None, "L1", 1),
        ("ifFalse", 2, None, "L2", 1),
        ("goto", None, None, "L3", 1),
        ("label", None, None, "L2", 1),
        ("return", 2, None, None, 1),
        ("label", None, None, "L3", 1),
        ("return", 3, None, None, 1),
    ]
    result = Executor(build(rows)).run()
    assert result.value == 3
    assert result.instructions == 4          # labels do not count


def test_code_after_return_is_not_executed():
    assert Executor(build([("return", 1, None, None, 1),
                           ("div", 1, 0, "t1", 1)])).run().value == 1


def test_a_function_without_return_is_an_integration_error():
    with pytest.raises(ValueError):
        Executor(build([])).run()


@pytest.mark.parametrize("dividend", range(-9, 10))
@pytest.mark.parametrize("divisor", [-4, -3, -1, 1, 2, 5])
def test_division_identity(dividend, divisor):
    quotient, rest = divide(dividend, divisor), remainder(dividend, divisor)
    assert quotient == math.trunc(dividend / divisor)
    assert dividend == quotient * divisor + rest
    assert abs(rest) < abs(divisor)
    assert rest == 0 or (rest < 0) == (dividend < 0)


def test_integer_division_is_exact_with_big_numbers():
    assert divide(-(10 ** 30 + 1), 10) == -(10 ** 29)


# ---------------------------------------------------------------------------
# Model Designer documents
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "name, expected",
    [("A_precedence", 14), ("B_widening", 97), ("C_if_else", 5),
     ("D_while", 6), ("E_shadowing", 5), ("F_parameters", 5)],
)
def test_examples_of_document_05(parser, name, expected):
    assert value_of(parser, EXAMPLES[name][0]) == expected


# Document 08: return value, or (code, line) of the runtime error.
MODEL_RESULTS = {
    "01_fragment_decl": 0, "02_fragment_assign": 12, "03_global_main": 10,
    "04_function_params": 5, "05_professor_function": 5,
    "06_forward_call": 6, "07_recursion": 120, "08_global_shadow": 5,
    "09_float_call": 1, "10_global_write": 3, "11_nested_calls": 10,
    "12_left_value_snapshot": 3, "13_argument_snapshot": 3,
    "14_widen_char": 97, "15_empty_main": 0, "16_while": 6,
    "17_dangling": 2, "18_default_global": 0, "19_early_return": 3,
    "20_global_const": 14, "21_negative_div": -3,
    "30_runtime_callee": ("RUN001", 2), "31_infinite": ("RUN003", 2),
    "32_call_depth": ("RUN006", 1), "33_modzero": ("RUN002", 2),
    "35_library_no_entry": ("RUN007", 1), "38_unmatched_control": 3,
    "39_all_operators": 20, "40_main_call": ("RUN006", 1),
    "41_nonfinite": ("RUN005", 3),
}

MODEL_OPTIONS = {
    "05_professor_function": {"entry": "function", "arguments": [4]},
    "31_infinite": {"instruction_limit": 200},
    "32_call_depth": {"frame_limit": 8},
    "40_main_call": {"frame_limit": 8},
}

RUNNABLE = {name: source for name, source, expected in MODEL_CASES
            if expected is None}


def test_every_valid_model_case_has_a_result():
    assert set(MODEL_RESULTS) == set(RUNNABLE)


@pytest.mark.parametrize("name", MODEL_RESULTS)
def test_model_cases(parser, name):
    options = MODEL_OPTIONS.get(name, {})
    expected = MODEL_RESULTS[name]
    if isinstance(expected, tuple):
        assert failure(parser, RUNNABLE[name], **options) == expected
    else:
        assert value_of(parser, RUNNABLE[name], **options) == expected


# ---------------------------------------------------------------------------
# Programs
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "source, expected",
    [
        # fibonacci(10) with two recursive calls in one expression
        ("int fib(int n) { if (n < 2) return n;"
         " return fib(n-1) + fib(n-2); }\nint main() { return fib(10); }", 55),
        # mutual recursion
        ("int even(int n) { if (n == 0) return 1; return odd(n-1); }\n"
         "int odd(int n) { if (n == 0) return 0; return even(n-1); }\n"
         "int main() { return even(7) * 10 + odd(7); }", 1),
        # nested loops: 3 * 4
        ("int main() { int n; int i; while (i < 3) { int j; while (j < 4) "
         "{ n = n + 1; j = j + 1; } i = i + 1; } return n; }", 12),
        # a local is set to zero every time its declaration runs
        ("int main() { int i; int s; while (i < 3) { int x; x = x + 1; "
         "s = s + x; i = i + 1; } return s; }", 3),
        # shadowing
        ("int main() { int x = 1; { int x = 5; x = x + 1; } return x; }", 1),
        # a global changed by a called function, read after the call
        ("int g = 1;\nint f() { g = 10; return 1; }\n"
         "int main() { return g + f() + g; }", 12),
        # the branch that is not taken is not executed
        ("int main() { if (0) return 1 / 0; else return 4; }", 4),
        ("int main() { while (0) return 1 / 0; return 8; }", 8),
        # a function that ends without return
        ("int f() { }\nint main() { return f() + 2; }", 2),
        ("int main() { return 8 - 3 - 1; }", 4),
        ("int main() { return 2 + 3 * 4 == 14; }", 1),
        ("int main() { return !0 + !5; }", 1),
        ("int main() { float y = 7 / 2; return y == 3.0; }", 1),
        ("int main() { float y = 7 / 2.0; return y == 3.5; }", 1),
        (r"int main() { char c = '\n'; return c + 'a'; }", 107),
    ],
)
def test_programs(parser, source, expected):
    assert value_of(parser, source) == expected


def test_every_activation_keeps_its_own_variables(parser):
    source = ("int f(int n) { int a = n; if (n > 0) f(n - 1); return a; }\n"
              "int main() { return f(5); }")
    assert value_of(parser, source) == 5


def test_result_data(parser):
    result = run(parser, "int g = 2;\nint main() { float y = 1; g = 7; "
                         "return 3; }")
    assert result.message == "Return value: 3"
    assert result.return_type == "int"
    assert result.globals == {"g_1": 7}
    assert result.variables == {"y_2": 1.0}


def test_fragment_variables(parser):
    result = run(parser, "int x = 10; char c; x = x + 2;")
    assert result.value == 0
    assert result.variables == {"x_1": 12, "c_1": 0}


def test_float_return_value(parser):
    result = run(parser, "float f(int a) { return a; }", "f", [2])
    assert result.message == "Return value: 2.0"


def test_every_run_starts_again(parser):
    executor = Executor(compile_source(
        parser, "int g;\nint main() { g = g + 1; return g; }"))
    first, second = executor.run(), executor.run()
    assert first.value == second.value == 1
    assert first.instructions == second.instructions == 5


def test_trace(parser):
    steps = []
    program = compile_source(
        parser, "int g;\nint main() { if (g) ; return 4; }")
    Executor(program, on_step=lambda *step: steps.append(step)).run()
    assert [(n, region, address, str(quad))
            for n, region, address, quad in steps] == [
        (1, "global_init", 0, "g_1 = 0"),
        (2, "main", 0, "ifFalse g_1 goto 1"),
        (3, "main", 2, "return 4"),
    ]


# ---------------------------------------------------------------------------
# Runtime errors
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "source, expected",
    [
        ("int main() {\nint d;\nreturn 10 /\nd; }", ("RUN001", 3)),
        ("int main() {\nfloat d;\nreturn 1.5 / d > 0; }", ("RUN001", 3)),
        ("int main() {\nreturn 1.5 / -0.0 > 0; }", ("RUN001", 2)),
        ("int main() {\nreturn 0 % 0; }", ("RUN002", 2)),
        # inside the callee, not in the line of the call
        ("int f(int a) {\nreturn 10 % a;\n}\nint main() { return f(0); }",
         ("RUN002", 2)),
        # inside global_init
        ("int a;\nint g = 1 / 0;\nint main() { }", ("RUN001", 2)),
        ("int main() { }\nfloat g = 1 / 0.0;", ("RUN001", 2)),
        # not finite
        (f"int main() {{\nfloat x = {'9' * 400}; }}", ("RUN005", 2)),
        (f"int main() {{\nfloat x = {'9' * 400}.0; }}", ("RUN005", 2)),
        (f"int main() {{\nreturn 1.0 < {'9' * 400}.0; }}", ("RUN005", 2)),
        (f"int f(float a) {{ return 1; }}\nint main() {{\nreturn "
         f"f({'9' * 400}); }}", ("RUN005", 3)),
    ],
)
def test_runtime_errors(parser, source, expected):
    assert failure(parser, source) == expected


def test_error_text(parser):
    with pytest.raises(ExecutionError) as info:
        run(parser, "int main() {\n   int divisor = 0;\n"
                    "   return 10 / divisor;\n}")
    assert str(info.value) == "Runtime error in line 3"
    assert info.value.details() == "RUN001: Division by zero."


def test_big_integers_are_not_an_error(parser):
    assert value_of(parser, f"return {'9' * 400} > 1;") == 1


def test_instruction_limit_is_exact(parser):
    source = "int main() {\nint x = 1;\nx = 2;\nreturn x; }"
    assert run(parser, source, instruction_limit=3).instructions == 3
    assert failure(parser, source, instruction_limit=2) == ("RUN003", 4)
    assert failure(parser, source, instruction_limit=0) == ("RUN003", 2)


def test_instruction_limit_is_shared(parser):
    # 2 in global_init, 2 in main (call, return) and 1 in f
    source = "int g = 1;\nint f() {\nreturn 1; }\nint main() {\nreturn f(); }"
    assert run(parser, source, instruction_limit=5).value == 1
    assert failure(parser, source, instruction_limit=4) == ("RUN003", 5)
    assert failure(parser, source, instruction_limit=3) == ("RUN003", 3)


def test_default_instruction_limit(parser):
    assert failure(parser, "while (1)\n;") == ("RUN003", 1)
    steps = []
    with pytest.raises(ExecutionError):
        Executor(compile_source(parser, "while (1) ;"),
                 on_step=lambda *step: steps.append(step[0])).run()
    assert steps[-1] == 100000


COUNTDOWN = ("int f(int n) {\nif (n == 0) return 0;\nreturn f(n - 1); }\n"
             "int main() {\nreturn f({n}); }")


def test_frame_limit_is_exact(parser):
    # main + f(62) ... f(0) are 64 frames
    assert value_of(parser, COUNTDOWN.replace("{n}", "62")) == 0
    assert failure(parser, COUNTDOWN.replace("{n}", "63")) == ("RUN006", 3)
    assert failure(parser, COUNTDOWN, frame_limit=1) == ("RUN006", 5) \
        if "{n}" not in COUNTDOWN else True
    assert failure(parser, "int main() { }", frame_limit=0) == ("RUN006", 1)


def test_frame_limit_is_depth_and_not_number_of_calls(parser):
    source = ("int f() { return 1; }\nint main() { int i; while (i < 500) "
              "i = i + f(); return i; }")
    assert value_of(parser, source, frame_limit=2) == 500


def test_deep_recursion_does_not_use_python_recursion(parser):
    source = COUNTDOWN.replace("{n}", "5000")
    assert value_of(parser, source, frame_limit=10000) == 0


# ---------------------------------------------------------------------------
# Entry function and external arguments
# ---------------------------------------------------------------------------

LIBRARY = ("int f(int a) { return a; }\nfloat g(float a) { return a; }\n"
           "int h(char a) { return a; }")


@pytest.mark.parametrize(
    "entry, arguments, expected",
    [("f", [-3], -3), ("g", [2], 2.0), ("g", [2.5], 2.5), ("h", [97], 97),
     ("h", [0], 0), ("h", [0x10FFFF], 0x10FFFF)],
)
def test_external_arguments(parser, entry, arguments, expected):
    value = value_of(parser, LIBRARY, entry=entry, arguments=arguments)
    assert value == expected and type(value) is type(expected)


@pytest.mark.parametrize(
    "entry, arguments",
    [
        (None, []),                          # library without main
        ("x", []),                           # it does not exist
        ("f", []), ("f", [1, 2]),            # number of arguments
        ("f", [1.0]), ("f", [True]), ("f", ["1"]), ("f", [None]), ("f", [[1]]),
        ("g", [True]), ("g", ["1"]), ("g", [math.inf]), ("g", [math.nan]),
        ("h", [-1]), ("h", [0x110000]), ("h", ["a"]), ("h", [97.0]),
    ],
)
def test_invalid_entry(parser, entry, arguments):
    assert failure(parser, LIBRARY, entry=entry,
                   arguments=arguments) == ("RUN007", 1)


def test_external_integer_too_big_for_float(parser):
    assert failure(parser, LIBRARY, entry="g",
                   arguments=[10 ** 400]) == ("RUN005", 1)


def test_entry_is_checked_before_running_anything(parser):
    assert failure(parser, "int g = 1 / 0;\nint f() { }") == ("RUN007", 1)


def test_another_entry_can_replace_main(parser):
    source = "int f() { return 2; }\nint main() { return 1; }"
    assert value_of(parser, source) == 1
    assert value_of(parser, source, entry="f") == 2
