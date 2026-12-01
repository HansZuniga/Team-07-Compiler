"""Tests of the linker, with hand-built quadruples."""

import pytest

from linker import Linker, LinkError
from tac import Quadruple, TACFunction, TACProgram


def build(functions, global_init=()):
    """functions: {name: [(op, arg1, arg2, result, line), ...]}"""
    program = TACProgram()
    program.global_init = [Quadruple(*row) for row in global_init]
    for name, rows in functions.items():
        function = TACFunction(name, "int")
        function.code = [Quadruple(*row) for row in rows]
        program.functions[name] = function
    return program


LOOP = [
    ("label", None, None, "L1", 1),
    ("ifFalse", 0, None, "L2", 2),
    ("goto", None, None, "L1", 3),
    ("label", None, None, "L2", 4),
    ("return", 0, None, None, 5),
]


def test_labels_become_addresses():
    linked = Linker().link(build({"main": LOOP}))
    assert [(q.op, q.result, q.line) for q in linked.functions["main"].code] == [
        ("label", "L1", 1), ("ifFalse", 3, 2), ("goto", 0, 3),
        ("label", "L2", 4), ("return", None, 5),
    ]


def test_the_original_program_is_not_modified():
    program = build({"main": LOOP})
    Linker().link(program)
    assert program.functions["main"].code[2].result == "L1"


def test_everything_else_is_kept():
    program = build({"f": LOOP}, [("copy", 0, None, "x_1", 1)])
    program.types = {"x_1": "int", "a_2": "float"}
    program.globals = ["x_1"]
    program.entrypoint = "f"
    program.functions["f"].params = ["a_2"]
    linked = Linker().link(program).to_dict()
    original = program.to_dict()
    for data in (linked, original):
        del data["functions"]["f"]["code"]
    assert linked == original


def test_the_same_label_may_exist_in_two_functions():
    linked = Linker().link(build({"f": [LOOP[4]] + LOOP, "main": LOOP}))
    assert linked.functions["f"].code[3].result == 1
    assert linked.functions["main"].code[2].result == 0


def test_forward_and_recursive_calls():
    call = ("call", "f", 0, "t1", 1)
    Linker().link(build({"main": [call], "f": [call]}))


@pytest.mark.parametrize(
    "functions, code, line, words",
    [
        ({"main": LOOP + [("label", None, None, "L1", 9)]},
         "LINK001", 9, ("L1", "main")),
        ({"main": [("goto", None, None, "L7", 4)]},
         "LINK002", 4, ("L7", "main")),
        ({"main": [("ifFalse", 1, None, "L7", 4)]},
         "LINK002", 4, ("L7", "main")),
        # a jump cannot enter another function
        ({"f": LOOP, "main": [("goto", None, None, "L1", 8)]},
         "LINK002", 8, ("L1", "main")),
        ({"main": [("call", "g", 0, "t1", 6)]}, "LINK003", 6, ("g",)),
    ],
)
def test_link_errors(functions, code, line, words):
    with pytest.raises(LinkError) as info:
        Linker().link(build(functions))
    error = info.value
    assert (error.code, error.line) == (code, line)
    assert str(error) == f"Link error in line {line}"
    assert error.details().startswith(f"{code}: ")
    assert all(word in error.details() for word in words)


@pytest.mark.parametrize(
    "row, code",
    [
        (("goto", None, None, "L1", 1), "LINK002"),
        (("call", "g", 0, "t1", 1), "LINK003"),
    ],
)
def test_global_init_is_linked_too(row, code):
    with pytest.raises(LinkError) as info:
        Linker().link(build({"main": LOOP}, [row]))
    assert info.value.code == code
