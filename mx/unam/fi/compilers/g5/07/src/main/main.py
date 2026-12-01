"""
Entry point of the Team 07 compiler: lexer, CLR(1) parser, SDT, three-address
code, linker and executor.

Usage
-----
Analyze a source file:

    python main.py --file ../../examples/example_profesor.c

Analyze a literal string:

    python main.py --text 'int a = 10;'

Show the terminal sequence the CLR(1) parser will receive:

    python main.py --text 'int a = 10;' --terminals

Parse a program with the CLR(1) parser (Parsing Success! / Parsing error
in line n / Lexical error in line n):

    python main.py --file program.c --parse

Also show every parser step, or the parse tree:

    python main.py --file program.c --trace
    python main.py --file program.c --tree

Full analysis: parser + SDT (Parsing Success! and SDT Verified! / SDT
error in line n), optionally with the symbol table:

    python main.py --file program.c --sdt
    python main.py --file program.c --symbols

Compile and execute (also: the three-address code, every executed
instruction, or the final value of the variables):

    python main.py --file program.c --run
    python main.py --file program.c --tac
    python main.py --file program.c --run --tac
    python main.py --file program.c --exec-trace
    python main.py --file program.c --vars

A file without main needs an entry function; its arguments are a JSON list:

    python main.py --file library.c --run --entry function --args '[4]'

Every phase stops at its first error and only that error is shown. A
runtime error also shows its code:

    Parsing Success!
    SDT Verified!
    Runtime error in line 3
    RUN001: Division by zero.

With no arguments, it runs the professor's reading example:

    printf("This is an example");
    int a = 10;
"""

import argparse
import json
import sys
from pathlib import Path

from lexer import Lexer
from token_stream import LexicalError, build_terminals
from clr1_parser import ParseError, Parser, TableError
from codegen import CodeGenerator
from executor import (
    DEFAULT_FRAME_LIMIT, DEFAULT_INSTRUCTION_LIMIT, ExecutionError, Executor,
)
from linker import LinkError, Linker
from sdt import SemanticAnalyzer, SemanticError

RESOURCES_DIR = Path(__file__).resolve().parents[2] / "resources"
DEFAULT_EXAMPLE = Path(__file__).resolve().parents[2] / "examples" / "example_profesor.c"


def print_report(lexer: Lexer) -> None:
    print(f"{'TYPE':<12} {'LEXEME':<25} {'LINE':<6} {'COLUMN':<6}")
    print("-" * 52)
    for token in lexer.tokens:
        print(f"{token.type:<12} {token.lexeme!r:<25} {token.line:<6} {token.column:<6}")

    if lexer.errors:
        print()
        print("Lexical errors:")
        print(f"{'LEXEME':<25} {'LINE':<6} {'COLUMN':<6}")
        print("-" * 40)
        for error in lexer.errors:
            print(f"{error.lexeme!r:<25} {error.line:<6} {error.column:<6}")

    print()
    print(f"Total of tokens: {lexer.get_total_tokens()}")
    if lexer.errors:
        print(f"Total of lexical errors: {len(lexer.errors)}")


def print_terminals(lexer: Lexer) -> None:
    try:
        terminals = build_terminals(lexer.tokens, lexer.errors)
    except LexicalError as error:
        print(error)
        return

    print(f"{'TERMINAL':<12} {'LEXEME':<25} {'LINE':<6} {'COLUMN':<6}")
    print("-" * 52)
    for terminal in terminals:
        print(
            f"{terminal.symbol:<12} {terminal.lexeme!r:<25} "
            f"{terminal.line:<6} {terminal.column:<6}"
        )
    print()
    print("Parser input: " + " ".join(t.symbol for t in terminals))


def print_trace(steps) -> None:
    print(f"{'STEP':<6} {'STACK (states)':<28} {'INPUT':<8} ACTION")
    print("-" * 78)
    for step in steps:
        states = " ".join(str(s) for s in step.states)
        if len(states) > 27:
            states = "... " + states[-23:]
        print(f"{step.number:<6} {states:<28} {step.lookahead:<8} {step.action}")
    print()


def print_symbols(symbols) -> None:
    print(f"{'NAME':<12} {'TYPE':<7} {'SCOPE':<6} {'LINE':<5} INITIALIZER")
    print("-" * 52)
    for symbol in symbols.records:
        if not symbol.has_initializer:
            init = "-"
        elif symbol.initializer_lexeme is not None:
            init = f"{symbol.initializer_type} {symbol.initializer_lexeme}"
        else:
            init = f"{symbol.initializer_type} (expression)"
        print(
            f"{symbol.name:<12} {symbol.data_type:<7} {symbol.scope_id:<6} "
            f"{symbol.line:<5} {init}"
        )
    print()


def print_variables(symbols, result) -> None:
    values = {**result.globals, **result.variables}
    print(f"{'NAME':<12} {'TYPE':<7} {'SCOPE':<6} VALUE")
    print("-" * 40)
    for symbol in symbols.records:
        if symbol.ir_name in values:
            print(f"{symbol.name:<12} {symbol.data_type:<7} "
                  f"{symbol.scope_id:<6} {values[symbol.ir_name]}")


def run_phases(lexer: Lexer, args) -> None:
    """Parser, SDT and code phases, up to the last one `args` asks for."""
    try:
        terminals = build_terminals(lexer.tokens, lexer.errors)
    except LexicalError as error:
        print(error)
        return

    try:
        parser = Parser()
    except TableError as error:
        print(error)
        return

    try:
        result = parser.parse(terminals, trace=args.trace)
    except ParseError as error:
        if args.trace:
            print_trace(error.steps)
            print(error.details())
        print(error)
        return

    if args.trace:
        print_trace(result.steps)
    if args.tree:
        print(result.tree.pretty())
        print()
    print(result.message)

    execute = args.run or args.exec_trace or args.vars
    if not (args.sdt or args.symbols or args.tac or execute):
        return
    program = None
    try:
        analysis = SemanticAnalyzer().analyze(result.tree)
        if args.tac or execute:
            program = CodeGenerator().generate(analysis)
    except SemanticError as error:
        if args.symbols:
            print()
            print_symbols(error.symbols)
            print(error.details())
        print(error)
        return
    except RecursionError:
        print("Compiler limit exceeded: the program is nested too deeply")
        return
    if args.symbols:
        print()
        print_symbols(analysis.symbols)
    print(analysis.message)

    if args.tac:
        print()
        print(program.listing())
    if execute:
        run_program(program, analysis.symbols, args)


def run_program(program, symbols, args) -> None:
    """Link and execute the three-address code."""
    try:
        linked = Linker().link(program)
    except LinkError as error:
        print(error)
        print(error.details())
        return

    def print_step(number, region, address, _):
        # Shown as in the --tac listing: row numbers and labels.
        function = program.functions.get(region)
        code = program.global_init if function is None else function.code
        print(f"{number:<7} {region:<16} {address + 1:<5} {code[address]}")

    if args.exec_trace:
        print()
        print(f"{'STEP':<7} {'FUNCTION':<16} {'ROW':<5} INSTRUCTION")
        print("-" * 60)
    executor = Executor(linked, args.max_instructions, args.max_frames,
                        print_step if args.exec_trace else None)
    result = error = None
    try:
        result = executor.run(args.entry, args.args)
    except ExecutionError as execution_error:
        error = execution_error
    if args.vars and result is not None:
        print()
        print_variables(symbols, result)
    if args.tac or args.exec_trace or args.vars:
        print()
    if error is not None:
        print(error)
        print(error.details())
    else:
        print(result.message)


def json_list(text):
    try:
        values = json.loads(text)
    except (ValueError, RecursionError):
        values = None
    if not isinstance(values, list):
        raise argparse.ArgumentTypeError("it must be a JSON list, like [4, 2.5]")
    return values


def limit(text):
    if not (text.isascii() and text.isdigit()):
        raise argparse.ArgumentTypeError("it must be a non-negative integer")
    return int(text)


def main() -> None:
    # int has no fixed width: allow reading and printing very long numbers,
    # and never fail because the terminal cannot show a character.
    if hasattr(sys, "set_int_max_str_digits"):
        sys.set_int_max_str_digits(0)
    sys.stdout.reconfigure(errors="backslashreplace")

    parser = argparse.ArgumentParser(description="Team 07 compiler")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--file", help="path to a source file to scan")
    group.add_argument("--text", help="literal source text to scan")
    parser.add_argument(
        "--terminals",
        action="store_true",
        help="show the grammar terminals sent to the parser instead of the tokens",
    )
    parser.add_argument(
        "--parse",
        action="store_true",
        help="run the CLR(1) parser and print Parsing Success! or the error",
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help="run the parser and show every shift/reduce step",
    )
    parser.add_argument(
        "--tree",
        action="store_true",
        help="run the parser and show the parse tree",
    )
    parser.add_argument(
        "--sdt",
        action="store_true",
        help="run the parser and the semantic analysis (SDT)",
    )
    parser.add_argument(
        "--symbols",
        action="store_true",
        help="run parser + SDT and show the symbol table",
    )
    parser.add_argument(
        "--run",
        action="store_true",
        help="compile and execute the program",
    )
    parser.add_argument(
        "--tac",
        action="store_true",
        help="show the three-address code (add --run to execute it too)",
    )
    parser.add_argument(
        "--exec-trace",
        action="store_true",
        help="execute and show every executed instruction",
    )
    parser.add_argument(
        "--vars",
        action="store_true",
        help="execute and show the final value of the variables",
    )
    parser.add_argument(
        "--entry",
        metavar="FUNCTION",
        help="function to execute (default: main)",
    )
    parser.add_argument(
        "--args",
        type=json_list,
        default=[],
        metavar="JSON",
        help="arguments of the entry function, as a JSON list",
    )
    parser.add_argument(
        "--max-instructions",
        type=limit,
        default=DEFAULT_INSTRUCTION_LIMIT,
        metavar="N",
        help="instruction limit (default: %(default)s)",
    )
    parser.add_argument(
        "--max-frames",
        type=limit,
        default=DEFAULT_FRAME_LIMIT,
        metavar="N",
        help="call frame limit (default: %(default)s)",
    )
    args = parser.parse_args()

    keywords_path = RESOURCES_DIR / "keywords.txt"
    lexer = Lexer(keywords_path=keywords_path)

    try:
        if args.file is not None:
            lexer.tokenize_file(args.file)
        elif args.text is not None:
            lexer.tokenize(args.text)
        else:
            lexer.tokenize_file(DEFAULT_EXAMPLE)
    except (OSError, UnicodeDecodeError) as error:
        parser.error(f"cannot read the source file: {error}")

    if (args.parse or args.trace or args.tree or args.sdt or args.symbols
            or args.run or args.tac or args.exec_trace or args.vars):
        run_phases(lexer, args)
    elif args.terminals:
        print_terminals(lexer)
    else:
        print_report(lexer)


if __name__ == "__main__":
    main()
