"""
Tests of the SDT with the 71-production grammar: fragments, globals,
functions, calls and assignment expressions.

MODEL_CASES are the 41 programs of the Model Designer document
"08. Casos de prueba y resultados". Here only their static outcome is
checked (parser + SDT); return values and runtime errors belong to the
executor tests. An expected outcome of None means SDT Verified!.
"""

import pytest

from clr1_parser import ParseError, Parser
from sdt import FRAGMENT_MODE, PROGRAM_MODE, SemanticAnalyzer, SemanticError
from token_stream import tokenize_source

MODEL_CASES = [
    ('01_fragment_decl',
     'int x=10;',
     None),
    ('02_fragment_assign',
     'int x=10; x=x+2; return x;',
     None),
    ('03_global_main',
     'int x=10;\nint main(){return x;}',
     None),
    ('04_function_params',
     'int sumar(int a,int b){return a+b;}\nint main(){return sumar(2,3);}',
     None),
    ('05_professor_function',
     'int function(int a){return a=a+1;}',
     None),
    ('06_forward_call',
     'int main(){return doble(3);}\nint doble(int x){return x*2;}',
     None),
    ('07_recursion',
     'int fact(int n){if(n<=1)return 1;return n*fact(n-1);}\nint main(){return fact(5);}',
     None),
    ('08_global_shadow',
     'int x=10;\nint f(int x){return x+1;}\nint main(){int x=2;return f(x)+x;}',
     None),
    ('09_float_call',
     'float mitad(float x){return x/2;}\nint main(){float z=mitad(7);if(z==3.5)return 1;else return 0;}',
     None),
    ('10_global_write',
     'int g=1;\nint inc(){g=g+1;return g;}\nint main(){inc();inc();return g;}',
     None),
    ('11_nested_calls',
     'int add(int a,int b){return a+b;}\nint main(){return add(add(1,2),add(3,4));}',
     None),
    ('12_left_value_snapshot',
     'int main(){int x=1;return x+(x=2);}',
     None),
    ('13_argument_snapshot',
     'int add(int a,int b){return a+b;}\nint main(){int x=1;return add(x,x=2);}',
     None),
    ('14_widen_char',
     "char letra(char c){return c;}\nint main(){return letra('a');}",
     None),
    ('15_empty_main',
     'int main(){}',
     None),
    ('16_while',
     'int main(){int i=0;int s=0;while(i<4){s=s+i;i=i+1;}return s;}',
     None),
    ('17_dangling',
     'int main(){int x=0;if(1)if(0)x=1;else x=2;return x;}',
     None),
    ('18_default_global',
     'int g;\nint main(){return g;}',
     None),
    ('19_early_return',
     'int f(){return 3;int x=1/0;}\nint main(){return f();}',
     None),
    ('20_global_const',
     'int g=2+3*4;\nint main(){return g;}',
     None),
    ('21_negative_div',
     'int main(){return -7/3 + -7%3;}',
     None),
    ('22_parameter_duplicate',
     'int f(int x){int x=2;return x;}\nint main(){return f(1);}',
     ('SEM001', 1)),
    ('23_wrong_arity',
     'int f(int x){return x;}\nint main(){return f();}',
     ('SEM010', 2)),
    ('24_undefined_call',
     'int main(){return desconocida(1);}',
     ('SEM009', 1)),
    ('25_narrow_argument',
     'int f(int x){return x;}\nint main(){return f(1.5);}',
     ('SEM003', 2)),
    ('26_duplicate_function',
     'int f(){return 1;}\nint f(){return 2;}\nint main(){return f();}',
     ('SEM001', 2)),
    ('27_self_init',
     'int main(){int x=x;return x;}',
     ('SEM008', 1)),
    ('28_global_dynamic',
     'int f(){return 1;}\nint g=f();\nint main(){return g;}',
     ('SEM011', 2)),
    ('29_top_statement_mixed',
     'int g=1;\ng=g+1;\nint main(){return g;}',
     ('SEM012', 2)),
    ('30_runtime_callee',
     'int divide(int d){\n      return 10/d;\n}\nint main(){return divide(0);}',
     None),
    ('31_infinite',
     'int main(){\nwhile(1){;}\n}',
     None),
    ('32_call_depth',
     'int f(){return f();}\nint main(){return f();}',
     None),
    ('33_modzero',
     'int main(){\nreturn 7%0;\n}',
     None),
    ('34_main_signature',
     'float main(){return 1.0;}',
     ('SEM013', 1)),
    ('35_library_no_entry',
     'int f(int x){return x;}',
     None),
    ('36_no_void',
     'int main(void){return 0;}',
     ('SYNTAX', 1)),
    ('37_string',
     'int main(){int x="hola";return x;}',
     ('SEM005', 1)),
    ('38_unmatched_control',
     'int main(){int x=0;if(0)x=1;else if(1)x=2;while(x<3)if(1)x=x+1;return x;}',
     None),
    ('39_all_operators',
     "int main(){char c='a';float f=+c;int z=0;z=(1<2)+(1<=1)+(2>1)+(2>=2)+(1==1)+(1!=2);z=z+!0;\n   z=z+(8-3-1);z=z+(2*3);z=z+(7/3);z=z+(7%3);;{;}return z;}",
     None),
    ('40_main_call',
     'int main(){return main();}',
     None),
    ('41_nonfinite',
     'int main(){\nfloat x=100000000000000000000.0;\nwhile(x>0.0){x=x*x;}\nreturn 0;\n}',
     None),
]


@pytest.fixture(scope="module")
def parser():
    return Parser()


def analyze(parser, source):
    return SemanticAnalyzer().analyze(parser.parse(tokenize_source(source)).tree)


def outcome(parser, source):
    try:
        analyze(parser, source)
    except ParseError as error:
        return ("SYNTAX", error.line)
    except SemanticError as error:
        return (error.code, error.line)
    return None


def walk(node):
    stack = [node]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.children))


@pytest.mark.parametrize(
    "source, expected",
    [(source, expected) for _, source, expected in MODEL_CASES],
    ids=[name for name, _, _ in MODEL_CASES],
)
def test_model_designer_cases(parser, source, expected):
    assert outcome(parser, source) == expected


def test_model_designer_cases_cover_every_production(parser):
    used = set()
    for _, source, expected in MODEL_CASES:
        if expected is not None and expected[0] == "SYNTAX":
            continue
        for node in walk(parser.parse(tokenize_source(source)).tree):
            if node.production is not None:
                used.add(node.production.id)
    assert used == set(range(1, 71))


@pytest.mark.parametrize(
    "source, expected",
    [
        # modes
        ("x = 1;\nint x;", ("SEM002", 1)),                # fragment: in order
        ("return 1.5;", ("SEM007", 1)),                    # fragment returns int
        ("{ int x; }\nx = 1;", ("SEM002", 2)),
        ("int main() { return x; }\nint x = 3;", None),   # later global visible
        # one namespace for functions and globals
        ("int f;\nint f() { }", ("SEM001", 2)),
        ("int f() { }\nint f;", ("SEM001", 2)),
        ("int f(int a, int a) { }", ("SEM001", 1)),
        ("int f(int a) { { int a; } }", None),
        ("int f(int f) { return f; }", None),
        # calls
        ("int f() { }\nint main() { int f;\nreturn f(); }", ("SEM009", 3)),
        ("int f() { int f = f(); }", ("SEM009", 1)),
        ("int x;\nint main() { return x(); }", ("SEM009", 2)),
        ("main();", ("SEM009", 1)),
        ("int f() { }\nint main() { return f; }", ("SEM002", 2)),
        ("int f() { }\nint main() { f = 1; }", ("SEM002", 2)),
        ("int f() { }\nint main() { return f(1); }", ("SEM010", 2)),
        ("float f(float a) { return a; }\nint main() { f('a'); f(1); }", None),
        ("int f(char c) { return c; }\nint main() { return f(97); }", ("SEM003", 2)),
        ("int f(int a) { }\nint main() { f(\"s\"); }", ("SEM005", 2)),
        # return type of each function
        ("char f() { return 1; }", ("SEM007", 1)),
        ("float f() { return 'a'; }", None),
        ("float f() { return 1; }\nint main() { return f(); }", ("SEM007", 2)),
        # assignment expression
        ("int a; int b; a = b = 3;", None),
        ("int a; float b; a = b = 3;", ("SEM003", 1)),     # type of b is float
        ("int x = (x = 3);", None),                        # written, not read
        ("int x = (x = 3) + x;", ("SEM008", 1)),
        ("int x; { int x = x + 1; }", ("SEM008", 1)),      # hides the outer x
        # global initializers
        ("int a = 1;\nint b = a;\nint main() { }", ("SEM011", 2)),
        ("int a = a;\nint main() { }", ("SEM011", 1)),
        ("int a = b = 1;\nint main() { }", ("SEM011", 1)),
        ("float a = -(2 + 'a') * 1.5;\nint main() { }", None),
        ("int a = 1 / 0;\nint main() { }", None),         # a runtime error
        ("int a = 1;\nint b = a;", None),                 # fragment: allowed
        # main
        ("int main(int a) { }", ("SEM013", 1)),
        ("char main() { }", ("SEM013", 1)),
        ("int main() { }\nint main() { }", ("SEM001", 2)),
        # the whole tree is checked, executed or not
        ("if (0) { y = 1; }", ("SEM002", 1)),
        ("return 0;\ny = 1;", ("SEM002", 2)),
    ],
)
def test_semantic_rules(parser, source, expected):
    assert outcome(parser, source) == expected


def test_modes_and_units(parser):
    result = analyze(parser, "int x; x = 1;")
    assert result.mode == FRAGMENT_MODE
    assert [u.symbol for u in result.units] == ["Decl", "Stmt"]
    result = analyze(parser, "int g; int f() { } int main() { }")
    assert result.mode == PROGRAM_MODE
    assert [u.symbol for u in result.units] == ["Decl", "Function", "Function"]


def test_document_names_of_shadowed_variables(parser):
    # Document 05, example E: global x_1, parameter x_2, local x_3.
    result = analyze(parser, "int x=10;\nint f(int x){return x+1;}\n"
                             "int main(){int x=2;return f(x)+x;}")
    assert [(s.ir_name, s.storage, s.line) for s in result.symbols.records] == [
        ("x_1", "global", 1), ("x_2", "param", 2), ("x_3", "local", 3),
    ]
    used = [
        (symbol.ir_name, leaf.line) for leaf, symbol in result.binding.items()
        if leaf.terminal.column > 6
    ]
    assert ("x_2", 2) in used and ("x_3", 3) in used
    assert ("x_1", 2) not in used and ("x_1", 3) not in used


def test_binding_survives_the_end_of_the_scope(parser):
    source = "int x = 1;\n{ float x = 2.5;\nx = 3; }\nx = 4;"
    result = analyze(parser, source)
    by_line = {leaf.line: symbol.ir_name for leaf, symbol in result.binding.items()}
    assert by_line == {1: "x_1", 2: "x_2", 3: "x_2", 4: "x_1"}


def test_signatures(parser):
    result = analyze(parser, "float f(int a, char b) { return a; }\n"
                             "int main() { f(1, 'x'); }")
    function = result.symbols.functions["f"]
    assert (function.return_type, function.param_types) == ("float", ("int", "char"))
    assert [s.ir_name for s in function.symbols] == ["a_2", "b_2"]
    callers = [n for n in result.function_of if n.symbol == "Primary"]
    assert [result.function_of[n] for n in callers] == [function]


def test_every_expression_node_has_a_type(parser):
    source = ("float f(int a) { return a; }\n"
              "int main() { int x; x = !(2 + 3 * 'a' < 1.5) == -x;\n"
              "float y = f(x = 2) + 1; return x; }")
    tree = parser.parse(tokenize_source(source)).tree
    result = SemanticAnalyzer().analyze(tree)
    kinds = {"Expr", "Equality", "Relation", "Add", "Mul", "Unary", "Primary"}
    nodes = [n for n in walk(tree) if n.symbol in kinds]
    assert nodes and all(n in result.type_of for n in nodes)
    types = {n.production.id: result.type_of[n] for n in nodes}
    assert (types[29], types[43], types[26]) == ("int", "int", "int")
    assert (types[64], types[34], types[70]) == ("float", "float", "int")


def test_the_block_of_a_function_shares_the_scope_of_its_parameters(parser):
    result = analyze(parser, "int f(int a) { { int b; } }\nint main() { }")
    assert sorted(result.block_scope.values()) == [1, 2, 3]
    assert result.symbols.functions["f"].symbols[0].scope_id == 1
