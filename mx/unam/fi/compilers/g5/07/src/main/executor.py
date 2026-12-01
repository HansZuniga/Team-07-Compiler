"""
Authors:
    Team 07:
    - Arzate Rios Adrian Axel
    - Bojorquez Covarrubias Evans Martin
    - Parra Bello Carlos Enrique
    - Yanez Barajas Brandon
    - Zuniga Garcia Hans David

Program description:
Executor: a virtual machine that runs the linked three-address code (Model
Designer documents 05 and 07).

- global_init runs once, and then the entry function.
- Every call creates a frame with its own variables, temporaries, pending
  arguments and program counter. Frames are kept in an explicit stack, so a
  recursive program never uses Python's own recursion.
- Globals are stored apart and shared by every frame.
- Integer division truncates toward zero and the remainder has the sign of
  the dividend, as in C (Python's // and % round differently).

Runtime errors (the first one stops the execution)
    RUN001  division by zero (also -0.0)
    RUN002  modulo by zero
    RUN003  instruction limit exceeded (labels do not count)
    RUN004  reserved: a variable without initializer holds zero
    RUN005  a float conversion or result is not finite
    RUN006  call frame limit exceeded (the entry function is one frame;
            global_init is not)
    RUN007  missing entry function, or invalid external arguments
"""

import math

DEFAULT_INSTRUCTION_LIMIT = 100000
DEFAULT_FRAME_LIMIT = 64
MAX_CHAR_CODE = 0x10FFFF
ENTRY_LINE = 1                  # line when no instruction is responsible


class ExecutionError(Exception):
    """Runtime error. str() gives "Runtime error in line n"."""

    def __init__(self, code, description, line):
        self.code = code
        self.description = description
        self.line = line
        super().__init__(f"Runtime error in line {line}")

    def details(self):
        return f"{self.code}: {self.description}"


class ExecutionResult:
    """
    Outcome of a successful execution.

    value         value returned by the entry function
    return_type   its type
    globals       final value of every global, by TAC name
    variables     final value of the entry function's variables, by TAC name
    instructions  number of executed instructions
    """

    def __init__(self, value, return_type, global_values, variables,
                 instructions):
        self.value = value
        self.return_type = return_type
        self.globals = global_values
        self.variables = variables
        self.instructions = instructions

    @property
    def message(self):
        return f"Return value: {self.value}"


class Frame:
    """One activation of a function (or of global_init)."""

    __slots__ = ("name", "code", "pc", "memory", "pending", "destination")

    def __init__(self, name, code, destination=None):
        self.name = name
        self.code = code
        self.pc = 0                     # index of the next instruction
        self.memory = {}
        self.pending = {}               # arguments prepared for a call
        self.destination = destination  # caller's temporary for the result


def divide(dividend, divisor):
    """Integer division truncated toward zero."""
    quotient = abs(dividend) // abs(divisor)
    return quotient if (dividend < 0) == (divisor < 0) else -quotient


def remainder(dividend, divisor):
    """Remainder with the sign of the dividend."""
    rest = abs(dividend) % abs(divisor)
    return -rest if dividend < 0 else rest


_ARITHMETIC = {
    "add": lambda a, b: a + b,
    "sub": lambda a, b: a - b,
    "mul": lambda a, b: a * b,
    "lt": lambda a, b: int(a < b),
    "le": lambda a, b: int(a <= b),
    "gt": lambda a, b: int(a > b),
    "ge": lambda a, b: int(a >= b),
    "eq": lambda a, b: int(a == b),
    "ne": lambda a, b: int(a != b),
}


class Executor:
    """
    Usage:
        result = Executor(Linker().link(program)).run()
        print(result.message)                  # Return value: 14

    on_step, if given, is called as on_step(number, region, address, quad)
    before every executed instruction (execution trace).
    """

    def __init__(self, program, instruction_limit=DEFAULT_INSTRUCTION_LIMIT,
                 frame_limit=DEFAULT_FRAME_LIMIT, on_step=None):
        self.program = program
        self.instruction_limit = instruction_limit
        self.frame_limit = frame_limit
        self.on_step = on_step

    def run(self, entry=None, arguments=()):
        """Execute the program. Every run starts with clean memory."""
        self._globals = {}
        self._global_names = frozenset(self.program.globals)
        self._executed = 0
        self._frames = []

        function = self._entry_function(entry)
        values = self._external_arguments(function, arguments)
        self._frames.append(Frame("global_init", self.program.global_init))
        self._execute()
        frame = self._enter(function, values, None, ENTRY_LINE)
        value = self._execute()
        variables = {
            name: frame.memory[name] for name in frame.memory
            if not _is_temporary(name)
        }
        return ExecutionResult(value, function.return_type, self._globals,
                               variables, self._executed)

    # -- entry -------------------------------------------------------------

    def _entry_function(self, entry):
        name = entry if entry is not None else self.program.entrypoint
        if name is None:
            raise ExecutionError(
                "RUN007", "There is no main function; select an entry.",
                ENTRY_LINE)
        if name not in self.program.functions:
            raise ExecutionError(
                "RUN007", f"Entry function '{name}' does not exist.",
                ENTRY_LINE)
        return self.program.functions[name]

    def _external_arguments(self, function, arguments):
        if len(arguments) != len(function.params):
            raise ExecutionError(
                "RUN007", f"'{function.name}' needs {len(function.params)} "
                f"argument(s), not {len(arguments)}.", ENTRY_LINE)
        values = []
        for position, (value, param) in enumerate(
                zip(arguments, function.params), 1):
            data_type = self.program.types[param]
            if not _valid_external(value, data_type):
                raise ExecutionError(
                    "RUN007", f"Argument {position} of '{function.name}' is "
                    f"not a valid {data_type}.", ENTRY_LINE)
            if data_type == "float":
                value = _to_float(value, ENTRY_LINE)
            values.append(value)
        return values

    # -- frames and memory -------------------------------------------------

    def _enter(self, function, values, destination, line):
        if len(self._frames) >= self.frame_limit:
            raise ExecutionError(
                "RUN006", f"Call frame limit exceeded ({self.frame_limit}).",
                line)
        frame = Frame(function.name, function.code, destination)
        frame.memory.update(zip(function.params, values))
        self._frames.append(frame)
        return frame

    def _read(self, frame, operand, line):
        if not isinstance(operand, str):
            return _finite(operand, line)
        if operand in self._global_names:
            return self._globals[operand]
        return frame.memory[operand]

    def _write(self, frame, name, value, line):
        _finite(value, line)
        if name in self._global_names:
            self._globals[name] = value
        else:
            frame.memory[name] = value

    # -- main loop ---------------------------------------------------------

    def _execute(self):
        """Run until the bottom frame ends; returns its value."""
        while True:
            frame = self._frames[-1]
            if frame.pc >= len(frame.code):
                if frame.code is not self.program.global_init:
                    raise ValueError(f"{frame.name} ends without a return")
                self._frames.pop()
                return None
            address = frame.pc
            quad = frame.code[address]
            frame.pc += 1
            if quad.op == "label":
                continue
            if self._executed >= self.instruction_limit:
                raise ExecutionError(
                    "RUN003", "Instruction limit exceeded "
                    f"({self.instruction_limit}).", quad.line)
            self._executed += 1
            if self.on_step is not None:
                self.on_step(self._executed, frame.name, address, quad)

            if quad.op == "call":
                self._call(frame, quad)
            elif quad.op == "return":
                value = self._read(frame, quad.arg1, quad.line)
                self._frames.pop()
                if not self._frames:
                    return value
                self._write(self._frames[-1], frame.destination, value,
                            quad.line)
            else:
                self._step(frame, quad)

    def _call(self, frame, quad):
        function = self.program.functions[quad.arg1]
        values = [frame.pending[index] for index in range(quad.arg2)]
        frame.pending = {}
        self._enter(function, values, quad.result, quad.line)

    def _step(self, frame, quad):
        op, line = quad.op, quad.line
        if op == "goto":
            frame.pc = quad.result
            return
        first = self._read(frame, quad.arg1, line)
        if op == "ifFalse":
            if first == 0:
                frame.pc = quad.result
        elif op == "arg":
            frame.pending[quad.arg2] = first
        elif op == "copy":
            self._write(frame, quad.result, first, line)
        elif op == "neg":
            self._write(frame, quad.result, -first, line)
        elif op == "not":
            self._write(frame, quad.result, int(first == 0), line)
        elif op == "itof":
            self._write(frame, quad.result, _to_float(first, line), line)
        else:
            second = self._read(frame, quad.arg2, line)
            self._write(frame, quad.result,
                        self._binary(quad, first, second), line)

    def _binary(self, quad, first, second):
        if quad.op == "div":
            if second == 0:
                raise ExecutionError("RUN001", "Division by zero.", quad.line)
            if self.program.types[quad.result] == "float":
                return first / second
            return divide(first, second)
        if quad.op == "mod":
            if second == 0:
                raise ExecutionError("RUN002", "Modulo by zero.", quad.line)
            return remainder(first, second)
        return _ARITHMETIC[quad.op](first, second)


# ---------------------------------------------------------------------------
# Values
# ---------------------------------------------------------------------------

def _finite(value, line):
    if isinstance(value, float) and not math.isfinite(value):
        raise ExecutionError("RUN005", "Float value is not finite.", line)
    return value


def _to_float(value, line):
    try:
        return float(value)
    except OverflowError:
        raise ExecutionError(
            "RUN005", "Float value is not finite.", line) from None


def _valid_external(value, data_type):
    if isinstance(value, bool):
        return False
    if data_type == "float":
        return isinstance(value, int) or (
            isinstance(value, float) and math.isfinite(value))
    if not isinstance(value, int):
        return False
    return data_type == "int" or 0 <= value <= MAX_CHAR_CODE


def _is_temporary(name):
    """Temporaries are t1, t2, ...; variables always end in _<scope>."""
    return "_" not in name
