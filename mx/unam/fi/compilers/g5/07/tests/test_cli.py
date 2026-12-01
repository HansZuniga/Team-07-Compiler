"""
End-to-end tests of the command line: every test runs the real main.py in
another process and compares its output.
"""

import subprocess
import sys
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[1]
MAIN = PACKAGE / "src" / "main" / "main.py"
EXAMPLES = PACKAGE / "examples"

OK = ["Parsing Success!", "SDT Verified!"]


def cli(*options):
    return subprocess.run(
        [sys.executable, str(MAIN), *map(str, options)],
        capture_output=True, text=True, encoding="utf-8", check=False,
        stdin=subprocess.DEVNULL, timeout=60,
    )


def output(*options):
    completed = cli(*options)
    assert completed.returncode == 0, completed.stderr
    assert completed.stderr == ""
    return completed.stdout.splitlines()


def run_file(tmp_path, source, *options):
    path = tmp_path / "program.c"
    path.write_text(source, encoding="utf-8")
    return output("--file", path, *options)


# ---------------------------------------------------------------------------
# --run
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "example, options, expected",
    [
        ("factorial.c", [], OK + ["Return value: 120"]),
        ("average.c", [], OK + ["Return value: 10"]),
        ("fragment.c", [], OK + ["Return value: 12"]),
        ("library.c", ["--entry", "function", "--args", "[4]"],
         OK + ["Return value: 5"]),
        ("division_by_zero.c", [],
         OK + ["Runtime error in line 2", "RUN001: Division by zero."]),
        ("library.c", [],
         OK + ["Runtime error in line 1",
               "RUN007: There is no main function; select an entry."]),
    ],
)
def test_run_examples(example, options, expected):
    assert output("--file", EXAMPLES / example, "--run", *options) == expected


@pytest.mark.parametrize(
    "source, expected",
    [
        ("int main() {\n  int x = 1 @ 2;\n}", ["Lexical error in line 2"]),
        ("int main() {\n  int x = ;\n}", ["Parsing error in line 2"]),
        ("int main() {\n\n  return y;\n}",
         ["Parsing Success!", "SDT error in line 3"]),
        ("int main() {\n  return 5 % 0;\n}",
         OK + ["Runtime error in line 2", "RUN002: Modulo by zero."]),
        ("", ["Parsing error in line 1"]),
    ],
    ids=["lexical", "syntax", "semantic", "runtime", "empty"],
)
def test_every_phase_stops_with_its_own_error(tmp_path, source, expected):
    for option in ("--run", "--vars", "--exec-trace"):
        lines = run_file(tmp_path, source, option)
        # a runtime error also shows the trace that led to it
        assert [line for line in lines if line in expected] == expected
        if option == "--run":
            assert lines == expected


@pytest.mark.parametrize(
    "source, options, expected",
    [
        ("while (1) ;", ["--max-instructions", "200"],
         ["Runtime error in line 1", "RUN003: Instruction limit exceeded (200)."]),
        ("while (1) ;", [],
         ["Runtime error in line 1",
          "RUN003: Instruction limit exceeded (100000)."]),
        ("int main() { return main(); }", ["--max-frames", "8"],
         ["Runtime error in line 1", "RUN006: Call frame limit exceeded (8)."]),
        ("int main() { return main(); }", [],
         ["Runtime error in line 1", "RUN006: Call frame limit exceeded (64)."]),
        ("float f(float a) { return a / 2; }",
         ["--entry", "f", "--args", "[7]"], ["Return value: 3.5"]),
        ("int f(int a) { return a; }", ["--entry", "f", "--args", "[true]"],
         ["Runtime error in line 1",
          "RUN007: Argument 1 of 'f' is not a valid int."]),
        ("float f(float a) { return a; }", ["--entry", "f", "--args", "[NaN]"],
         ["Runtime error in line 1",
          "RUN007: Argument 1 of 'f' is not a valid float."]),
        ("int main() { }", ["--entry", "other"],
         ["Runtime error in line 1",
          "RUN007: Entry function 'other' does not exist."]),
    ],
)
def test_limits_entry_and_arguments(tmp_path, source, options, expected):
    assert run_file(tmp_path, source, "--run", *options) == OK + expected


# ---------------------------------------------------------------------------
# --tac, --exec-trace, --vars
# ---------------------------------------------------------------------------

SOURCE = "int g = 3;\nint main() {\n  int i;\n  if (g) i = 7;\n  return i;\n}"

LISTING = [
    "GLOBAL_INIT",
    "   1  g_1 = 0                      line 1",
    "   2  g_1 = 3                      line 1",
    "",
    "FUNCTION main ()",
    "   1  i_2 = 0                      line 3",
    "   2  ifFalse g_1 goto L1          line 4",
    "   3  i_2 = 7                      line 4",
    "   4  L1:                          line 4",
    "   5  return i_2                   line 5",
]

TRACE = [
    "STEP    FUNCTION         ROW   INSTRUCTION",
    "-" * 60,
    "1       global_init      1     g_1 = 0",
    "2       global_init      2     g_1 = 3",
    "3       main             1     i_2 = 0",
    "4       main             2     ifFalse g_1 goto L1",
    "5       main             3     i_2 = 7",
    "6       main             5     return i_2",
]

VARIABLES = [
    "NAME         TYPE    SCOPE  VALUE",
    "-" * 40,
    "g            int     0      3",
    "i            int     1      7",
]

RETURN = ["Return value: 7"]


@pytest.mark.parametrize(
    "options, expected",
    [
        (["--run"], OK + RETURN),
        (["--tac"], OK + [""] + LISTING),
        (["--run", "--tac"], OK + [""] + LISTING + [""] + RETURN),
        (["--exec-trace"], OK + [""] + TRACE + [""] + RETURN),
        (["--vars"], OK + [""] + VARIABLES + [""] + RETURN),
        (["--tac", "--exec-trace", "--vars"],
         OK + [""] + LISTING + [""] + TRACE + [""] + VARIABLES + [""] + RETURN),
    ],
)
def test_output_order(tmp_path, options, expected):
    assert run_file(tmp_path, SOURCE, *options) == expected


def test_tac_does_not_execute(tmp_path):
    lines = run_file(tmp_path, "return 1 / 0;", "--tac")
    assert lines[:2] == OK and "Runtime" not in "".join(lines)


def test_trace_is_shown_before_a_runtime_error(tmp_path):
    lines = run_file(tmp_path, "int x = 1;\nx = 1 / 0;", "--exec-trace")
    assert lines[-2:] == ["Runtime error in line 2", "RUN001: Division by zero."]
    assert "1       __fragment__     1     x_1 = 1" in lines


def test_variables_hidden_by_other_scopes(tmp_path):
    lines = run_file(tmp_path, "int x = 1; { float x = 2; if (0) { int y; } }",
                     "--vars")
    assert lines[5:7] == ["x            int     0      1",
                          "x            float   1      2.0"]
    assert lines[7:] == ["", "Return value: 0"]


# ---------------------------------------------------------------------------
# Previous options
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "options, expected",
    [
        (["--parse"], ["Parsing Success!"]),
        (["--sdt"], OK),
        (["--parse", "--run"], OK + RETURN),
    ],
)
def test_previous_options(tmp_path, options, expected):
    assert run_file(tmp_path, SOURCE, *options) == expected


def test_without_options_it_shows_the_tokens():
    assert output()[0].split() == ["TYPE", "LEXEME", "LINE", "COLUMN"]
    assert output("--text", "int x;", "--terminals")[-1] == (
        "Parser input: int ID ; $")


# ---------------------------------------------------------------------------
# No input ends in a Python traceback
# ---------------------------------------------------------------------------

@pytest.mark.parametrize(
    "source",
    [
        "{" * 1500 + "}" * 1500,
        "return " + "1+(" * 1500 + "1" + ")" * 1500 + ";",
        "int x; " + "x=" * 1500 + "1;",
        "if (1) ; else " * 1500 + ";",
        "int f(int a) { return a; }\nint main() { return "
        + "f(" * 1500 + "1" + ")" * 1500 + "; }",
    ],
    ids=["blocks", "right", "assignments", "else_if", "calls"],
)
def test_deep_nesting_is_a_controlled_error(tmp_path, source):
    lines = run_file(tmp_path, source, "--run")
    assert lines == [
        "Parsing Success!",
        "Compiler limit exceeded: the program is nested too deeply",
    ]


def test_very_long_integers(tmp_path):
    number = "9" * 5000
    assert run_file(tmp_path, f"return {number};", "--run") == OK + [
        f"Return value: {number}"]


@pytest.mark.parametrize(
    "options",
    [
        ["--file", "does_not_exist.c", "--run"],
        ["--file", ".", "--run"],
        ["--text", "int x;", "--run", "--args", "4"],
        ["--text", "int x;", "--run", "--args", "[4"],
        ["--text", "int x;", "--run", "--args", "[" * 20000],
        ["--text", "int x;", "--run", "--max-frames", "-1"],
        ["--text", "int x;", "--run", "--max-instructions", "many"],
    ],
    ids=["missing", "folder", "not_a_list", "bad_json", "deep_json",
         "negative", "not_a_number"],
)
def test_wrong_options(options):
    completed = cli(*options)
    assert completed.returncode == 2
    assert "Traceback" not in completed.stderr
    assert "error:" in completed.stderr


def test_file_that_is_not_text(tmp_path):
    path = tmp_path / "binary.c"
    path.write_bytes(b"\xff\xfe\x00int")
    completed = cli("--file", path, "--run")
    assert completed.returncode == 2 and "Traceback" not in completed.stderr
