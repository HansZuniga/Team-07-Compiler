"""
Tests of the intermediate code generator (tac.py and codegen.py).

EXAMPLES are the worked listings A-F of the Model Designer document
"05. Modelo de codigo de tres direcciones", copied from the document and
not from the output of the generator. Every row is
(op, arg1, arg2, result, line).
"""

import json

import pytest

import codegen
from clr1_parser import Parser
from codegen import CodeGenerator, char_code
from sdt import SemanticAnalyzer
from tac import BINARY_OPERATORS, OPCODES, Quadruple
from test_sdt_functions import MODEL_CASES, walk
from token_stream import tokenize_source


@pytest.fixture(scope="module")
def parser():
    return Parser()


def generate(parser, source):
    tree = parser.parse(tokenize_source(source)).tree
    return CodeGenerator().generate(SemanticAnalyzer().analyze(tree))


def rows(code):
    return [quad.as_tuple() + (quad.line,) for quad in code]


def texts(program, name="main"):
    return [str(quad) for quad in program.functions[name].code]


def in_main(body):
    return "int main() {" + body + "}"


# ---------------------------------------------------------------------------
# Worked examples of document 05
# ---------------------------------------------------------------------------

EXAMPLES = {
    "A_precedence": (
        "int main() {\n   int x = 2 + 3 * 4;\n   return x;\n}",
        [],
        {"main": ([], [
            ("copy", 2, None, "t1", 2),
            ("copy", 3, None, "t2", 2),
            ("mul", "t2", 4, "t3", 2),
            ("add", "t1", "t3", "t4", 2),
            ("copy", "t4", None, "x_2", 2),
            ("return", "x_2", None, None, 3),
        ])},
    ),
    "B_widening": (
        "int main() {\n   char c = 'a';\n   float y = c + 2.5;\n"
        "   return c;\n}",
        [],
        {"main": ([], [
            ("copy", 97, None, "c_2", 2),
            ("copy", "c_2", None, "t1", 3),
            ("itof", "t1", None, "t2", 3),
            ("add", "t2", 2.5, "t3", 3),
            ("copy", "t3", None, "y_2", 3),
            ("return", "c_2", None, None, 4),
        ])},
    ),
    "C_if_else": (
        "int main() {\n   int x = 2;\n   if (x > 1) x = x + 3;\n"
        "   else x = x - 1;\n   return x;\n}",
        [],
        {"main": ([], [
            ("copy", 2, None, "x_2", 2),
            ("copy", "x_2", None, "t1", 3),
            ("gt", "t1", 1, "t2", 3),
            ("ifFalse", "t2", None, "L1", 3),
            ("copy", "x_2", None, "t3", 3),
            ("add", "t3", 3, "t4", 3),
            ("copy", "t4", None, "x_2", 3),
            ("goto", None, None, "L2", 3),
            ("label", None, None, "L1", 3),
            ("copy", "x_2", None, "t5", 4),
            ("sub", "t5", 1, "t6", 4),
            ("copy", "t6", None, "x_2", 4),
            ("label", None, None, "L2", 3),
            ("return", "x_2", None, None, 5),
        ])},
    ),
    "D_while": (
        "int main(){int i=0;int s=0;while(i<4){s=s+i;i=i+1;}return s;}",
        [],
        {"main": ([], [
            ("copy", 0, None, "i_2", 1),
            ("copy", 0, None, "s_2", 1),
            ("label", None, None, "L1", 1),
            ("copy", "i_2", None, "t1", 1),
            ("lt", "t1", 4, "t2", 1),
            ("ifFalse", "t2", None, "L2", 1),
            ("copy", "s_2", None, "t3", 1),
            ("add", "t3", "i_2", "t4", 1),
            ("copy", "t4", None, "s_2", 1),
            ("copy", "i_2", None, "t5", 1),
            ("add", "t5", 1, "t6", 1),
            ("copy", "t6", None, "i_2", 1),
            ("goto", None, None, "L1", 1),
            ("label", None, None, "L2", 1),
            ("return", "s_2", None, None, 1),
        ])},
    ),
    "E_shadowing": (
        "int x=10;\nint f(int x){return x+1;}\n"
        "int main(){int x=2;return f(x)+x;}",
        [
            ("copy", 0, None, "x_1", 1),
            ("copy", 10, None, "x_1", 1),
        ],
        {
            "f": (["x_2"], [
                ("copy", "x_2", None, "t1", 2),
                ("add", "t1", 1, "t2", 2),
                ("return", "t2", None, None, 2),
            ]),
            "main": ([], [
                ("copy", 2, None, "x_3", 3),
                ("copy", "x_3", None, "t3", 3),
                ("arg", "t3", 0, None, 3),
                ("call", "f", 1, "t4", 3),
                ("copy", "t4", None, "t5", 3),
                ("add", "t5", "x_3", "t6", 3),
                ("return", "t6", None, None, 3),
            ]),
        },
    ),
    "F_parameters": (
        "int sumar(int a,int b){return a+b;}\n"
        "int main(){return sumar(2,3);}",
        [],
        {
            "sumar": (["a_2", "b_2"], [
                ("copy", "a_2", None, "t1", 1),
                ("add", "t1", "b_2", "t2", 1),
                ("return", "t2", None, None, 1),
            ]),
            "main": ([], [
                ("copy", 2, None, "t3", 2),
                ("copy", 3, None, "t4", 2),
                ("arg", "t3", 0, None, 2),
                ("arg", "t4", 1, None, 2),
                ("call", "sumar", 2, "t5", 2),
                ("return", "t5", None, None, 2),
            ]),
        },
    ),
}


@pytest.mark.parametrize("name", EXAMPLES)
def test_worked_examples_of_the_model(parser, name):
    source, global_init, functions = EXAMPLES[name]
    program = generate(parser, source)
    assert rows(program.global_init) == global_init
    assert list(program.functions) == list(functions)
    for function_name, (params, code) in functions.items():
        assert program.functions[function_name].params == params
        assert rows(program.functions[function_name].code) == code


# ---------------------------------------------------------------------------
# Container
# ---------------------------------------------------------------------------

def test_container_of_the_model(parser):
    data = generate(parser, "int x=10;\nint main(){return x;}").to_dict()
    assert data == {
        "format_version": 2,
        "types": {"x_1": "int"},
        "globals": ["x_1"],
        "global_init": [
            {"op": "copy", "arg1": 0, "arg2": None, "result": "x_1", "line": 1},
            {"op": "copy", "arg1": 10, "arg2": None, "result": "x_1", "line": 1},
        ],
        "functions": {
            "main": {
                "return_type": "int", "params": [],
                "code": [{"op": "return", "arg1": "x_1", "arg2": None,
                          "result": None, "line": 2}],
            },
        },
        "entrypoint": "main",
    }
    assert json.loads(json.dumps(data)) == data


@pytest.mark.parametrize(
    "source, entrypoint, names",
    [
        ("int x = 1;", "__fragment__", ["__fragment__"]),
        ("int f(int a) { return a; }", None, ["f"]),
        ("int main() { } int f() { }", "main", ["main", "f"]),
    ],
)
def test_entrypoint(parser, source, entrypoint, names):
    program = generate(parser, source)
    assert program.entrypoint == entrypoint
    assert list(program.functions) == names


def test_types_of_variables_and_temporaries(parser):
    program = generate(
        parser,
        "float g;\nfloat f(char c) { return c; }\n"
        "int main() { int i; return f('a') < i; }",
    )
    assert program.types == {
        "g_1": "float", "c_2": "char", "i_3": "int",
        "t1": "float",                  # itof c_2
        "t2": "char",                   # argument 'a'
        "t3": "float",                  # result of f
        "t4": "float",                  # saved left operand
        "t5": "float",                  # itof i_3
        "t6": "int",                    # comparison
    }


def test_counters_restart_in_every_compilation(parser):
    generator = CodeGenerator()
    for _ in range(2):
        tree = parser.parse(tokenize_source("if (1 + 2) ;")).tree
        program = generator.generate(SemanticAnalyzer().analyze(tree))
        assert texts(program, "__fragment__") == [
            "t1 = 1", "t2 = t1 + 2", "ifFalse t2 goto L1", "L1:", "return 0"]


def test_types_of_unary_operators(parser):
    program = generate(parser, in_main("float y; +'a'; -'a'; -y; !y; !'a';"))
    assert [program.types[f"t{n}"] for n in range(1, 6)] == [
        "int", "int", "float", "int", "int"]


def test_listing(parser):
    assert generate(parser, "int g;\nint f(int a, int b) { return g; }"
                    ).listing().splitlines() == [
        "GLOBAL_INIT",
        "   1  g_1 = 0                      line 1",
        "",
        "FUNCTION f (a_2, b_2)",
        "   1  return g_1                   line 2",
    ]


# ---------------------------------------------------------------------------
# Expressions
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("op, text", sorted(BINARY_OPERATORS.items()))
def test_binary_operators(parser, op, text):
    code = generate(parser, f"return 7 {text} 2;").functions["__fragment__"].code
    assert [quad.as_tuple() for quad in code] == [
        ("copy", 7, None, "t1", ), (op, "t1", 2, "t2"),
        ("return", "t2", None, None)]


@pytest.mark.parametrize(
    "body, expected",
    [
        # associativity, parentheses
        ("return 8 - 3 - 1;",
         ["t1 = 8", "t2 = t1 - 3", "t3 = t2", "t4 = t3 - 1", "return t4"]),
        ("return 8 - (3 - 1);",
         ["t1 = 8", "t2 = 3", "t3 = t2 - 1", "t4 = t1 - t3", "return t4"]),
        # unary operators
        ("return -7;", ["t1 = - 7", "return t1"]),
        ("return +'a';", ["t1 = 97", "return t1"]),
        ("return !!5;", ["t1 = ! 5", "t2 = ! t1", "return t2"]),
        # literals
        (r"char c = '\n';", ["c_2 = 10", "return 0"]),
        ("return ((3));", ["return 3"]),
        # conversions
        ("float y = 1;", ["t1 = itof 1", "y_2 = t1", "return 0"]),
        ("int i = 'a';", ["i_2 = 97", "return 0"]),
        ("float y = 'a';", ["t1 = itof 97", "y_2 = t1", "return 0"]),
        ("return 1 < 2.5;",
         ["t1 = 1", "t2 = itof t1", "t3 = t2 < 2.5", "return t3"]),
        ("return 2.5 < 1;",
         ["t1 = 2.5", "t2 = itof 1", "t3 = t1 < t2", "return t3"]),
        # assignment is an expression, right associative
        ("int a; int b; a = b = 3;",
         ["a_2 = 0", "b_2 = 0", "b_2 = 3", "a_2 = b_2", "return 0"]),
        ("float y; int i; y = i = 3;",
         ["y_2 = 0.0", "i_2 = 0", "i_2 = 3", "t1 = itof i_2", "y_2 = t1",
          "return 0"]),
        # the left value is saved before the right side changes it
        ("int x=1; return x + (x=2);",
         ["x_2 = 1", "t1 = x_2", "x_2 = 2", "t2 = t1 + x_2", "return t2"]),
    ],
)
def test_expressions(parser, body, expected):
    assert texts(generate(parser, in_main(body))) == expected


def test_char_literals():
    assert char_code("'a'") == 97
    escapes = {"n": 10, "t": 9, "r": 13, "0": 0, "\\": 92, "'": 39, '"': 34}
    for letter, code in escapes.items():
        assert char_code(f"'\\{letter}'") == code


# ---------------------------------------------------------------------------
# Declarations, scopes and globals
# ---------------------------------------------------------------------------

def test_locals_without_initializer_get_a_typed_zero(parser):
    program = generate(parser, in_main("int i; float y; char c;"))
    values = [quad.arg1 for quad in program.functions["main"].code[:3]]
    assert values == [0, 0.0, 0]
    assert [type(value) for value in values] == [int, float, int]


def test_shadowing_gives_different_names(parser):
    program = generate(parser, in_main("int x=1; { int x=2; x=3; } x=4;"))
    assert texts(program) == ["x_2 = 1", "x_3 = 2", "x_3 = 3", "x_2 = 4",
                              "return 0"]


def test_every_global_is_reserved_before_the_initializers(parser):
    program = generate(
        parser, "int a = 1;\nint main() { return a; }\nfloat b = 2;")
    assert rows(program.global_init) == [
        ("copy", 0, None, "a_1", 1),
        ("copy", 0.0, None, "b_1", 3),
        ("copy", 1, None, "a_1", 1),
        ("itof", 2, None, "t1", 3),
        ("copy", "t1", None, "b_1", 3),
    ]
    assert program.globals == ["a_1", "b_1"]


def test_parameters_are_not_set_to_zero(parser):
    assert texts(generate(parser, "int f(int a) { }"), "f") == ["return 0"]


def test_fragment_variables_are_not_globals(parser):
    program = generate(parser, "int x=10; x=x+2; return x;")
    assert program.globals == [] and program.global_init == []
    assert texts(program, "__fragment__") == [
        "x_1 = 10", "t1 = x_1", "t2 = t1 + 2", "x_1 = t2", "return x_1"]


# ---------------------------------------------------------------------------
# Control flow
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "body, expected",
    [
        ("if (1) ;", ["ifFalse 1 goto L1", "L1:", "return 0"]),
        ("int x; if (1) if (0) x=1; else x=2;",          # dangling else
         ["x_2 = 0", "ifFalse 1 goto L1", "ifFalse 0 goto L2", "x_2 = 1",
          "goto L3", "L2:", "x_2 = 2", "L3:", "L1:", "return 0"]),
        ("int x; if (0) x=1; else if (1) x=2;",          # p20
         ["x_2 = 0", "ifFalse 0 goto L1", "x_2 = 1", "goto L2", "L1:",
          "ifFalse 1 goto L3", "x_2 = 2", "L3:", "L2:", "return 0"]),
        ("while (1) if (1) ;",                           # p21
         ["L1:", "ifFalse 1 goto L2", "ifFalse 1 goto L3", "L3:", "goto L1",
          "L2:", "return 0"]),
    ],
)
def test_control_flow(parser, body, expected):
    assert texts(generate(parser, in_main(body))) == expected


@pytest.mark.parametrize(
    "body, has_final_return",
    [
        ("", True),
        ("return 1;", False),
        ("{ return 1; }", False),
        ("return 1; ;", False),
        ("if (1) return 1;", True),
        ("if (1) return 1; else return 2;", False),
        ("if (1) return 1; else ;", True),
        ("if (1) ; else return 1;", True),
        ("while (1) return 1;", True),
        ("if (1) { return 1; } else if (2) return 2; else { return 3; }", False),
    ],
)
def test_final_return(parser, body, has_final_return):
    source = "int main() {\n" + body + "\n}"
    quad = generate(parser, source).functions["main"].code
    final = bool(quad) and rows(quad)[-1] == ("return", 0, None, None, 3)
    assert final is has_final_return


def test_fragment_without_final_return(parser):
    program = generate(parser, "return 1; int x;")
    assert texts(program, "__fragment__") == ["return 1", "x_1 = 0"]


def test_final_return_is_typed(parser):
    code = generate(parser, "float f() { }").functions["f"].code
    assert code[0].arg1 == 0.0 and isinstance(code[0].arg1, float)


def test_fragment_final_return_uses_the_last_line(parser):
    code = generate(parser, "int x =\n1\n;").functions["__fragment__"].code
    assert rows(code)[-1] == ("return", 0, None, None, 3)


# ---------------------------------------------------------------------------
# Calls
# ---------------------------------------------------------------------------

ADD = "int add(int a,int b){return a+b;}\n"


@pytest.mark.parametrize(
    "body, expected",
    [
        ("return add(add(1,2),add(3,4));",
         ["t3 = 1", "t4 = 2", "arg 0, t3", "arg 1, t4", "t5 = call add, 2",
          "t6 = t5",
          "t7 = 3", "t8 = 4", "arg 0, t7", "arg 1, t8", "t9 = call add, 2",
          "t10 = t9",
          "arg 0, t6", "arg 1, t10", "t11 = call add, 2", "return t11"]),
        # an argument is saved before the next one changes it
        ("int x=1; return add(x,x=2);",
         ["x_3 = 1", "t3 = x_3", "x_3 = 2", "t4 = x_3", "arg 0, t3",
          "arg 1, t4", "t5 = call add, 2", "return t5"]),
        # the result of a call statement is discarded
        ("main();", ["t3 = call main, 0", "return 0"]),
    ],
)
def test_calls(parser, body, expected):
    assert texts(generate(parser, ADD + in_main(body))) == expected


def test_argument_and_return_are_widened(parser):
    program = generate(
        parser, "float f(float x) { return 1; }\nint main() { f('a'); }")
    assert texts(program, "f") == ["t1 = itof 1", "return t1"]
    assert texts(program) == ["t2 = itof 97", "t3 = t2", "arg 0, t3",
                              "t4 = call f, 1", "return 0"]


def test_lines_of_an_expression_in_several_lines(parser):
    source = ("int f(int a) { return a; }\n"
              "int main() {\nreturn\n1\n+\nf\n(\n-\n2\n)\n;\n}")
    assert rows(generate(parser, source).functions["main"].code) == [
        ("copy", 1, None, "t1", 4),
        ("neg", 2, None, "t2", 8),
        ("copy", "t2", None, "t3", 8),
        ("arg", "t3", 0, None, 6),
        ("call", "f", 1, "t4", 6),
        ("add", "t1", "t4", "t5", 5),
        ("return", "t5", None, None, 3),
    ]


# ---------------------------------------------------------------------------
# The 41 model cases: every generated program is well formed
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "source",
    [source for _, source, expected in MODEL_CASES if expected is None],
    ids=[name for name, _, expected in MODEL_CASES if expected is None],
)
def test_generated_code_is_well_formed(parser, source):
    program = generate(parser, source)
    regions = [program.global_init]
    regions += [function.code for function in program.functions.values()]
    labels_seen = set()
    for code in regions:
        labels = [quad.result for quad in code if quad.op == "label"]
        assert len(labels) == len(set(labels))
        assert not labels_seen & set(labels)
        labels_seen |= set(labels)
        for position, quad in enumerate(code):
            assert quad.op in OPCODES and quad.line is not None
            if quad.op in ("goto", "ifFalse"):
                assert quad.result in labels
            if quad.op == "call":
                callee = program.functions[quad.arg1]
                assert quad.arg2 == len(callee.params)
                args = code[position - quad.arg2:position]
                assert [a.op for a in args] == ["arg"] * quad.arg2
                assert [a.arg2 for a in args] == list(range(quad.arg2))
                for arg, param in zip(args, callee.params):
                    assert program.types[arg.arg1] == program.types[param]
            elif quad.op not in ("label", "goto"):
                for operand in (quad.arg1, quad.arg2):
                    if isinstance(operand, str):
                        assert operand in program.types
            if quad.op in BINARY_OPERATORS:
                kinds = {program.types[operand] if isinstance(operand, str)
                         else type(operand).__name__
                         for operand in (quad.arg1, quad.arg2)}
                assert kinds == {"float"} or "float" not in kinds


def test_every_production_is_translated(parser):
    # p49 (STRING) is missing on purpose: the SDT always rejects it.
    used = set()
    for _, source, expected in MODEL_CASES:
        if expected is None:
            generate(parser, source)
            tree = parser.parse(tokenize_source(source)).tree
            used |= {node.production.id for node in walk(tree)
                     if node.production is not None}
    assert used == set(range(1, 71)) - {49}


def test_a_production_without_action_is_an_error(parser, monkeypatch):
    tree = parser.parse(tokenize_source("return 1 + 2;")).tree
    analysis = SemanticAnalyzer().analyze(tree)
    ops = dict(codegen._BINARY_OPS)
    del ops[34]
    monkeypatch.setattr(codegen, "_BINARY_OPS", ops)
    with pytest.raises(ValueError):
        CodeGenerator().generate(analysis)


def test_unknown_operation_is_an_error():
    with pytest.raises(ValueError):
        Quadruple("jump")


@pytest.mark.parametrize(
    "source",
    [
        "int main() {\nint x = 0;\n" + "x = x + 1;\n" * 3000 + "}",
        "int x = 0;\n" + "x = x + 1;\n" * 3000,
        "return 1" + " + 1" * 3000 + ";",
        "return " + "(" * 3000 + "1" + ")" * 3000 + ";",
        "return " + "- " * 3000 + "1;",
        "return " + "1+(" * 800 + "1" + ")" * 800 + ";",
    ],
    ids=["statements", "units", "sum", "parentheses", "unary", "right"],
)
def test_long_program_does_not_hit_the_recursion_limit(parser, source):
    assert generate(parser, source).entrypoint is not None
