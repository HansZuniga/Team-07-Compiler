"""
Authors:
    Team 07:
    - Arzate Rios Adrian Axel
    - Bojorquez Covarrubias Evans Martin
    - Parra Bello Carlos Enrique
    - Yanez Barajas Brandon
    - Zuniga Garcia Hans David

Program description:
Linker: it resolves the labels of the three-address code into instruction
addresses and checks every reference (Model Designer document 07).

Every region (global_init and every function) is linked on its own, so a
jump can never enter another function. Two passes per region:

    1. build the label table: label -> address (index in the region),
    2. replace the target of every goto/ifFalse with its address and check
       that every called function exists.

The `label` instructions stay in the code, so the addresses are the
positions of the TAC listing; the executor skips them. The TACProgram
received is not modified.

Errors (a fault of the intermediate code, never of the source program)
    LINK001  a label is defined twice in the same region
    LINK002  a jump to a label that is not in its region
    LINK003  a call to a function that does not exist
"""

from tac import Quadruple, TACFunction, TACProgram

JUMPS = ("goto", "ifFalse")
GLOBAL_INIT_NAME = "global_init"


class LinkError(Exception):
    """First link error. str() gives "Link error in line n"."""

    def __init__(self, code, description, line):
        self.code = code
        self.description = description
        self.line = line
        super().__init__(f"Link error in line {line}")

    def details(self):
        return f"{self.code}: {self.description}"


class Linker:
    """
    Usage:
        linked = Linker().link(program)
    Returns a TACProgram whose jump targets are addresses (integers).
    Raises LinkError on the first error.
    """

    def link(self, program):
        linked = TACProgram()
        linked.types = dict(program.types)
        linked.globals = list(program.globals)
        linked.entrypoint = program.entrypoint
        linked.global_init = self._region(
            GLOBAL_INIT_NAME, program.global_init, program.functions)
        for name, function in program.functions.items():
            copy = TACFunction(name, function.return_type, function.params)
            copy.code = self._region(name, function.code, program.functions)
            linked.functions[name] = copy
        return linked

    def _region(self, region, code, functions):
        labels = self._label_table(region, code)
        linked = []
        for quad in code:
            result = quad.result
            if quad.op in JUMPS:
                if result not in labels:
                    raise LinkError("LINK002", f"Label {result} does not "
                                    f"exist in {region}.", quad.line)
                result = labels[result]
            elif quad.op == "call" and quad.arg1 not in functions:
                raise LinkError("LINK003", f"Function {quad.arg1} does not "
                                "exist.", quad.line)
            linked.append(
                Quadruple(quad.op, quad.arg1, quad.arg2, result, quad.line))
        return linked

    @staticmethod
    def _label_table(region, code):
        labels = {}
        for address, quad in enumerate(code):
            if quad.op == "label":
                if quad.result in labels:
                    raise LinkError("LINK001", f"Label {quad.result} is "
                                    f"defined twice in {region}.", quad.line)
                labels[quad.result] = address
        return labels
