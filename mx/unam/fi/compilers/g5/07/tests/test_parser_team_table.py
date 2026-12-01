"""
Extra tests for the test suite (issue #10), run with the team grammar and
ACTION/GOTO table (productions 0-70, states 0-300):

1. SHIFT/REDUCE behavior and state transitions on the real table, compared
   step by step with the trace of the Model Designer document
   "03. Tabla ACTION/GOTO y operacion del parser" for  int x = 10;
2. A parse tree is generated for every valid case in tests/cases/valid/,
   with Program as root and the tokens of the program as its leaves.
3. The professor's example  int x = 10;  : it passes parser and SDT both
   alone (fragment) and inside main.

These tests are skipped if resources/parser/ does not have the Model
Designer files yet.
"""

from pathlib import Path

import pytest

from clr1_parser import GRAMMAR_PATH, TABLE_PATH, Parser
from sdt import SemanticAnalyzer
from token_stream import tokenize_file, tokenize_source

pytestmark = pytest.mark.skipif(
    not (GRAMMAR_PATH.is_file() and TABLE_PATH.is_file()),
    reason="team grammar/table not in resources/parser/ yet",
)

VALID_CASES = sorted(
    (Path(__file__).resolve().parent / "cases" / "valid").glob("*.c")
)


@pytest.fixture(scope="module")
def parser():
    return Parser()


def leaves(node):
    """Terminal leaves of the tree, left to right (epsilon nodes add none)."""
    if node.is_terminal:
        return [node]
    return [leaf for child in node.children for leaf in leaves(child)]


# ---------------------------------------------------------------------------
# 1. SHIFT / REDUCE and state transitions with the team table
# ---------------------------------------------------------------------------

# (stack of states before the action, lookahead, action)
EXPECTED_TRACE = [
    ((0,), "int", "shift 32"),
    ((0, 32), "ID", "reduce 8 (Type -> int), goto 24"),
    ((0, 24), "ID", "shift 73"),
    ((0, 24, 73), "=", "shift 133"),
    ((0, 24, 73, 133), "INT", "shift 15"),
    ((0, 24, 73, 133, 15), ";", "reduce 46 (Primary -> INT), goto 18"),
    ((0, 24, 73, 133, 18), ";", "reduce 44 (Unary -> Primary), goto 25"),
    ((0, 24, 73, 133, 25), ";", "reduce 40 (Mul -> Unary), goto 17"),
    ((0, 24, 73, 133, 17), ";", "reduce 36 (Add -> Mul), goto 6"),
    ((0, 24, 73, 133, 6), ";", "reduce 33 (Relation -> Add), goto 20"),
    ((0, 24, 73, 133, 20), ";", "reduce 28 (Equality -> Relation), goto 10"),
    ((0, 24, 73, 133, 10), ";", "reduce 25 (Expr -> Equality), goto 197"),
    ((0, 24, 73, 133, 197), ";", "reduce 11 (Init -> = Expr), goto 134"),
    ((0, 24, 73, 134), ";", "shift 198"),
    ((0, 24, 73, 134, 198), "$",
     "reduce 7 (Decl -> Type ID Init ;), goto 9"),
    ((0, 9), "$", "reduce 53 (Unit -> Decl), goto 26"),
    ((0, 26), "$", "reduce 52 (Units -> Unit), goto 27"),
    ((0, 27), "$", "reduce 1 (Program -> Units), goto 19"),
    ((0, 19), "$", "accept"),
]


def test_shift_reduce_trace_matches_the_team_table(parser):
    result = parser.parse(tokenize_source("int x = 10;"), trace=True)
    actual = [(tuple(s.states), s.lookahead, s.action) for s in result.steps]
    assert actual == EXPECTED_TRACE


def test_reductions_do_not_consume_the_lookahead(parser):
    # A reduce keeps the same lookahead for the next step; only a shift
    # moves to the next terminal.
    steps = parser.parse(
        tokenize_source("int main() { int x; }"), trace=True
    ).steps
    for step, following in zip(steps, steps[1:]):
        if step.action.startswith("reduce"):
            assert following.lookahead == step.lookahead


def test_epsilon_reduction_pops_no_state(parser):
    steps = parser.parse(
        tokenize_source("int main() { int x; }"), trace=True
    ).steps
    for step, following in zip(steps, steps[1:]):
        if "epsilon" in step.action:
            # Nothing is popped: the stack only grows by the GOTO state.
            assert following.states[:-1] == step.states


def test_reduce_pops_the_length_of_the_right_hand_side(parser):
    steps = parser.parse(tokenize_source("int x = 10;"), trace=True).steps
    decl = next(s for s in steps if s.action.startswith("reduce 7 "))
    after = steps[steps.index(decl) + 1]
    # Decl -> Type ID Init ;  pops 4 states and pushes GOTO[0, Decl] = 9.
    assert after.states == decl.states[:-4] + (9,)


# ---------------------------------------------------------------------------
# 2. A parse tree for every valid case
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("case", VALID_CASES, ids=lambda p: p.stem)
def test_every_valid_case_generates_a_parse_tree(parser, case):
    terminals = tokenize_file(case)
    tree = parser.parse(terminals).tree
    assert tree.symbol == "Program"
    assert tree.production.id == 1
    # The leaves are exactly the tokens of the program, in order.
    assert [(leaf.symbol, leaf.lexeme) for leaf in leaves(tree)] == [
        (t.symbol, t.lexeme) for t in terminals[:-1]
    ]


def test_there_are_twelve_valid_cases():
    assert len(VALID_CASES) == 12


# ---------------------------------------------------------------------------
# 3. The professor's example: int x = 10;
# ---------------------------------------------------------------------------

def test_professor_example_alone_is_a_fragment(parser):
    result = parser.parse(tokenize_source("int x = 10;"))
    assert result.message == "Parsing Success!"
    sdt = SemanticAnalyzer().analyze(result.tree)
    assert (sdt.message, sdt.mode) == ("SDT Verified!", "fragment")
    (x,) = sdt.symbols.records
    assert (x.name, x.data_type, x.scope_id, x.line) == ("x", "int", 0, 1)


def test_professor_example_inside_main_passes_parser_and_sdt(parser):
    result = parser.parse(tokenize_source("int main() {\n    int x = 10;\n}"))
    assert result.message == "Parsing Success!"
    sdt = SemanticAnalyzer().analyze(result.tree)
    assert sdt.message == "SDT Verified!"
    (x,) = sdt.symbols.records
    assert (x.name, x.data_type, x.scope_id, x.line) == ("x", "int", 1, 2)
    assert (x.initializer_type, x.initializer_lexeme) == ("int", "10")
