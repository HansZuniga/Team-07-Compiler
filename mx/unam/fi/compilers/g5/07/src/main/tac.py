"""
Authors:
    Team 07:
    - Arzate Rios Adrian Axel
    - Bojorquez Covarrubias Evans Martin
    - Parra Bello Carlos Enrique
    - Yanez Barajas Brandon
    - Zuniga Garcia Hans David

Program description:
Three-address code (TAC): the quadruples and the container that holds them
(Model Designer document 05).

A quadruple is (op, arg1, arg2, result) plus the source line it comes from.
A field that is not used is None. Numbers are literal values; strings name
variables, temporaries, labels or functions.

    op                       fields             meaning
    copy                     arg1, result       result = arg1
    add sub mul div mod      arg1, arg2, result result = arg1 op arg2
    lt le gt ge eq ne        arg1, arg2, result result = 0 or 1
    neg  not  itof           arg1, result       result = op arg1
    label  goto              result             jump target / jump
    ifFalse                  arg1, result       jump if arg1 is zero
    arg                      arg1, arg2         argument number arg2 (from 0)
    call                     arg1, arg2, result result = arg1(), arg2 args
    return                   arg1               leave the current function
"""

FORMAT_VERSION = 2
FRAGMENT_NAME = "__fragment__"     # region of an input without functions

BINARY_OPERATORS = {
    "add": "+", "sub": "-", "mul": "*", "div": "/", "mod": "%",
    "lt": "<", "le": "<=", "gt": ">", "ge": ">=", "eq": "==", "ne": "!=",
}

OPCODES = frozenset(BINARY_OPERATORS) | {
    "copy", "neg", "not", "itof", "label", "goto", "ifFalse", "arg", "call",
    "return",
}


class Quadruple:
    """One three-address instruction."""

    __slots__ = ("op", "arg1", "arg2", "result", "line")

    def __init__(self, op, arg1=None, arg2=None, result=None, line=None):
        if op not in OPCODES:
            raise ValueError(f"Unknown TAC operation {op!r}")
        self.op = op
        self.arg1 = arg1
        self.arg2 = arg2
        self.result = result
        self.line = line

    def as_tuple(self):
        return (self.op, self.arg1, self.arg2, self.result)

    def to_dict(self):
        return {
            "op": self.op, "arg1": self.arg1, "arg2": self.arg2,
            "result": self.result, "line": self.line,
        }

    def __str__(self):
        if self.op in BINARY_OPERATORS:
            return (f"{self.result} = {self.arg1} "
                    f"{BINARY_OPERATORS[self.op]} {self.arg2}")
        return {
            "copy": f"{self.result} = {self.arg1}",
            "neg": f"{self.result} = - {self.arg1}",
            "not": f"{self.result} = ! {self.arg1}",
            "itof": f"{self.result} = itof {self.arg1}",
            "label": f"{self.result}:",
            "goto": f"goto {self.result}",
            "ifFalse": f"ifFalse {self.arg1} goto {self.result}",
            "arg": f"arg {self.arg2}, {self.arg1}",
            "call": f"{self.result} = call {self.arg1}, {self.arg2}",
            "return": f"return {self.arg1}",
        }[self.op]

    def __repr__(self):
        return f"Quadruple{self.as_tuple()!r} line {self.line}"


class TACFunction:
    """Code of one function. `params` are TAC names, in source order."""

    __slots__ = ("name", "return_type", "params", "code")

    def __init__(self, name, return_type, params=()):
        self.name = name
        self.return_type = return_type
        self.params = list(params)
        self.code = []

    def to_dict(self):
        return {
            "return_type": self.return_type,
            "params": list(self.params),
            "code": [quad.to_dict() for quad in self.code],
        }


class TACProgram:
    """
    The whole translated program.

    types        variable or temporary -> "char", "int" or "float"
    globals      TAC names of the global variables, in source order
    global_init  quadruples executed once, before the entry function
    functions    name -> TACFunction, in source order
    entrypoint   "main", "__fragment__", or None for a library without main
    """

    def __init__(self):
        self.types = {}
        self.globals = []
        self.global_init = []
        self.functions = {}
        self.entrypoint = None

    def to_dict(self):
        """Container of document 05, ready for json.dump."""
        return {
            "format_version": FORMAT_VERSION,
            "types": dict(self.types),
            "globals": list(self.globals),
            "global_init": [quad.to_dict() for quad in self.global_init],
            "functions": {
                name: function.to_dict()
                for name, function in self.functions.items()
            },
            "entrypoint": self.entrypoint,
        }

    def listing(self):
        """Readable text: one section per region, one quadruple per row."""
        lines = []
        if self.global_init:
            lines += ["GLOBAL_INIT", *_rows(self.global_init), ""]
        for function in self.functions.values():
            params = ", ".join(function.params)
            lines += [f"FUNCTION {function.name} ({params})",
                      *_rows(function.code), ""]
        return "\n".join(lines).rstrip()


def _rows(code):
    for number, quad in enumerate(code, 1):
        yield f"{number:>4}  {str(quad):<28} line {quad.line}"
