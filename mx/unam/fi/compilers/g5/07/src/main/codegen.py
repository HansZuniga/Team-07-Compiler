"""
Authors:
    Team 07:
    - Arzate Rios Adrian Axel
    - Bojorquez Covarrubias Evans Martin
    - Parra Bello Carlos Enrique
    - Yanez Barajas Brandon
    - Zuniga Garcia Hans David

Program description:
Intermediate code generator. It walks the parse tree that the SDT already
verified and emits three-address code, following the translation scheme of
Model Designer document 06 (productions p0-p70).

The generator never looks names up nor computes types again: it uses the
maps of SDTResult (type_of, binding, function_of).

Main rules of the scheme
------------------------
- The left operand of a binary operator is copied to a temporary BEFORE the
  right operand is generated, and every argument is copied before the next
  one, so a later assignment cannot change them.
- char -> int needs no instruction; a conversion to float emits itof.
- All the globals get a typed zero first, and then their initializers run
  in source order (global_init). A local without initializer gets a typed
  zero when its declaration is executed.
- A function whose end can be reached gets a final `return` of a typed
  zero. `falls` says if the end of a statement can be reached.
- Temporaries (t1, t2, ...) and labels (L1, L2, ...) are numbered once per
  compilation.
"""

from sdt import (
    CHAR, FLOAT, FRAGMENT_MODE, FRAGMENT_RETURN_TYPE, INT, MAIN_NAME,
    assignable, flatten, promote,
)
from tac import FRAGMENT_NAME, Quadruple, TACFunction, TACProgram

# Production ids (team grammar, productions 0-70).
_P_ITEM_DECL = 5
_P_INIT = 11
_P_IF_ELSE = (17, 20)
_P_WHILE = (18, 21)
_P_IF = 19
_P_EXPR_STMT, _P_RETURN, _P_EMPTY = 22, 23, 24
_BINARY_OPS = {
    26: "eq", 27: "ne",
    29: "lt", 30: "le", 31: "gt", 32: "ge",
    34: "add", 35: "sub",
    37: "mul", 38: "div", 39: "mod",
}
_UNARY_OPS = {41: "copy", 42: "neg", 43: "not"}
_P_PRIMARY_ID = 45
_P_INT, _P_FLOAT, _P_CHAR = 46, 47, 48
_P_PARENS = 50
_P_CALLS = (64, 65)
_P_ASSIGN = 70
# Single-child productions that only pass through.
_P_PASS_STMT = (13, 14, 15, 16)
_P_PASS_EXPR = (25, 28, 33, 36, 40, 44)

_ZERO = {CHAR: 0, INT: 0, FLOAT: 0.0}

_ESCAPES = {
    "n": "\n", "t": "\t", "r": "\r", "0": "\0",
    "\\": "\\", "'": "'", '"': '"',
}


def char_code(lexeme):
    """Code of a character literal: 'a' -> 97, '\\n' -> 10."""
    body = lexeme[1:-1]
    return ord(_ESCAPES[body[1]] if body[0] == "\\" else body)


class _Value:
    """Where an expression is (literal, variable or temporary)."""

    __slots__ = ("addr", "data_type", "line")

    def __init__(self, addr, data_type, line):
        self.addr = addr
        self.data_type = data_type
        self.line = line               # line of its first token


class CodeGenerator:
    """
    Usage:
        analysis = SemanticAnalyzer().analyze(tree)
        program = CodeGenerator().generate(analysis)
        print(program.listing())
    """

    def generate(self, analysis):
        self.analysis = analysis
        self.program = TACProgram()
        self._temps = 0
        self._labels = 0
        self._code = None              # quadruples of the current region
        self._return_type = None
        # 1  Program -> Units
        if analysis.mode == FRAGMENT_MODE:
            self._fragment(analysis.units)
        else:
            self._globals(analysis.units)
            for unit in analysis.units:
                if unit.symbol == "Function":
                    self._function(unit)
            if MAIN_NAME in self.program.functions:
                self.program.entrypoint = MAIN_NAME
        return self.program

    # -- auxiliary functions of the scheme ---------------------------------

    def newtemp(self, data_type):
        self._temps += 1
        name = f"t{self._temps}"
        self.program.types[name] = data_type
        return name

    def newlabel(self):
        self._labels += 1
        return f"L{self._labels}"

    def emit(self, op, arg1=None, arg2=None, result=None, line=None):
        self._code.append(Quadruple(op, arg1, arg2, result, line))

    def coerce(self, value, data_type):
        """Address of `value` as `data_type`; only widening is possible."""
        if not assignable(data_type, value.data_type):
            raise ValueError(
                f"Invalid conversion {value.data_type} -> {data_type}"
            )
        if data_type == FLOAT and value.data_type != FLOAT:
            temp = self.newtemp(FLOAT)
            self.emit("itof", value.addr, None, temp, value.line)
            return temp
        return value.addr

    def _name(self, symbol):
        """TAC name of a declaration, with its type registered."""
        self.program.types[symbol.ir_name] = symbol.data_type
        return symbol.ir_name

    # -- regions -----------------------------------------------------------

    def _fragment(self, units):
        function = TACFunction(FRAGMENT_NAME, FRAGMENT_RETURN_TYPE)
        self.program.functions[FRAGMENT_NAME] = function
        self.program.entrypoint = FRAGMENT_NAME
        self._code = function.code
        self._return_type = FRAGMENT_RETURN_TYPE
        falls = True
        for unit in units:                                   # 51-54
            unit_falls = (self._decl(unit) if unit.symbol == "Decl"
                          else self._stmt(unit))
            falls = falls and unit_falls
        if falls:
            self._return_zero(_last_line(units[-1]))

    def _globals(self, units):
        decls = [unit for unit in units if unit.symbol == "Decl"]
        self._code = self.program.global_init
        for node in decls:
            symbol = self.analysis.binding[node.children[1]]
            name = self._name(symbol)
            self.program.globals.append(name)
            self.emit("copy", _ZERO[symbol.data_type], None, name, symbol.line)
        for node in decls:
            if node.children[2].production.id == _P_INIT:
                self._initialize(node)

    def _function(self, node):
        # 56  Function -> Type FunctionName ( ParamsOpt ) Block
        signature = self.analysis.function_of[node]
        function = TACFunction(
            signature.name, signature.return_type,
            [self._name(symbol) for symbol in signature.symbols],
        )
        self.program.functions[signature.name] = function
        self._code = function.code
        self._return_type = signature.return_type
        block = node.children[5]
        if self._block(block):
            self._return_zero(block.children[2].line)

    def _return_zero(self, line):
        self.emit("return", _ZERO[self._return_type], line=line)

    # -- blocks and declarations -------------------------------------------

    def _block(self, node):
        # 2  Block -> { Items }      3/4  Items      5/6  Item
        falls = True
        for item in flatten(node.children[1], "Items"):
            child = item.children[0]
            item_falls = (self._decl(child)
                          if item.production.id == _P_ITEM_DECL
                          else self._stmt(child))
            falls = falls and item_falls
        return falls

    def _decl(self, node):
        # 7  Decl -> Type ID Init ;  (local or fragment)
        if node.children[2].production.id == _P_INIT:
            self._initialize(node)
        else:
            # 12  Init -> epsilon: typed zero
            symbol = self.analysis.binding[node.children[1]]
            self.emit("copy", _ZERO[symbol.data_type], None,
                      self._name(symbol), symbol.line)
        return True

    def _initialize(self, node):
        # 11  Init -> = Expr
        symbol = self.analysis.binding[node.children[1]]
        value = self._expr(node.children[2].children[1])
        addr = self.coerce(value, symbol.data_type)
        self.emit("copy", addr, None, self._name(symbol), symbol.line)

    # -- statements --------------------------------------------------------

    def _stmt(self, node):
        """Emit a statement; True if its end can be reached (`falls`)."""
        while node.production.id in _P_PASS_STMT:            # 13-16
            child = node.children[0]
            if child.symbol == "Block":
                return self._block(child)
            node = child
        pid = node.production.id

        if pid == _P_EMPTY:                                  # 24  Simple -> ;
            return True

        if pid == _P_EXPR_STMT:                              # 22  Expr ;
            self._expr(node.children[0])
            return True

        line = node.children[0].line         # if, while or return token

        if pid == _P_RETURN:                                 # 23  return Expr ;
            value = self._expr(node.children[1])
            addr = self.coerce(value, self._return_type)
            self.emit("return", addr, line=line)
            return False

        if pid == _P_IF:                                     # 19, diagram D1
            condition = self._expr(node.children[2])
            end = self.newlabel()
            self.emit("ifFalse", condition.addr, None, end, line)
            self._stmt(node.children[4])
            self.emit("label", result=end, line=line)
            return True

        if pid in _P_IF_ELSE:                                # 17/20, diagram D2
            condition = self._expr(node.children[2])
            otherwise, end = self.newlabel(), self.newlabel()
            self.emit("ifFalse", condition.addr, None, otherwise, line)
            then_falls = self._stmt(node.children[4])
            self.emit("goto", result=end, line=line)
            self.emit("label", result=otherwise, line=line)
            else_falls = self._stmt(node.children[6])
            self.emit("label", result=end, line=line)
            return then_falls or else_falls

        if pid in _P_WHILE:                                  # 18/21, diagram D3
            start, end = self.newlabel(), self.newlabel()
            self.emit("label", result=start, line=line)
            condition = self._expr(node.children[2])
            self.emit("ifFalse", condition.addr, None, end, line)
            self._stmt(node.children[4])
            self.emit("goto", result=start, line=line)
            self.emit("label", result=end, line=line)
            return True

        raise ValueError(f"No code action for statement production {pid}")

    # -- expressions -------------------------------------------------------

    def _expr(self, node):
        # Operators and parentheses use an explicit stack, so a long or
        # deeply nested expression does not hit Python's recursion limit.
        # Each entry is (node, left): left is None until the left operand
        # (or the only operand) is ready.
        pending = []
        while True:
            pid = node.production.id
            if pid in _P_PASS_EXPR:                          # same addr
                node = node.children[0]
                continue
            if pid in _BINARY_OPS:
                pending.append((node, None))
                node = node.children[0]
                continue
            if pid in _UNARY_OPS or pid == _P_PARENS:
                pending.append((node, None))
                node = node.children[1]
                continue

            value = self._operand(node)
            while pending:
                parent, left = pending.pop()
                if parent.production.id not in _BINARY_OPS:
                    value = self._wrapper(parent, value)
                elif left is not None:
                    value = self._binary(parent, left, value)
                else:
                    # BIN: save the left value, then generate the right side.
                    pending.append((parent, self._save(value)))
                    node = parent.children[2]
                    break
            else:
                return value

    def _operand(self, node):
        pid = node.production.id
        if pid in _P_CALLS:                                  # 64/65
            return self._call(node)
        if pid == _P_ASSIGN:                                 # 70
            return self._assign(node)
        leaf = node.children[0]
        if pid == _P_PRIMARY_ID:                             # 45
            symbol = self.analysis.binding[leaf]
            return _Value(self._name(symbol), symbol.data_type, leaf.line)
        if pid == _P_INT:                                    # 46
            return _Value(int(leaf.lexeme), INT, leaf.line)
        if pid == _P_FLOAT:                                  # 47
            return _Value(float(leaf.lexeme), FLOAT, leaf.line)
        if pid == _P_CHAR:                                   # 48
            return _Value(char_code(leaf.lexeme), CHAR, leaf.line)
        raise ValueError(f"No code action for expression production {pid}")

    def _save(self, value):
        """Copy a value to a new temporary, so nothing can change it."""
        temp = self.newtemp(value.data_type)
        self.emit("copy", value.addr, None, temp, value.line)
        return _Value(temp, value.data_type, value.line)

    def _binary(self, node, left, right):
        # 26, 27, 29-32, 34, 35, 37-39      `left` is already saved
        common = FLOAT if FLOAT in (left.data_type, right.data_type) else INT
        left_addr = self.coerce(left, common)
        right_addr = self.coerce(right, common)
        data_type = self.analysis.type_of[node]
        result = self.newtemp(data_type)
        self.emit(_BINARY_OPS[node.production.id], left_addr, right_addr,
                  result, node.children[1].line)
        return _Value(result, data_type, left.line)

    def _wrapper(self, node, inner):
        line = node.children[0].line
        pid = node.production.id
        if pid == _P_PARENS:                                 # 50  ( Expr )
            return _Value(inner.addr, inner.data_type, line)
        # 41/42  + and - give the promoted type      43  ! gives int
        op = _UNARY_OPS[pid]
        data_type = INT if op == "not" else promote(inner.data_type)
        result = self.newtemp(data_type)
        self.emit(op, inner.addr, None, result, line)
        return _Value(result, data_type, line)

    def _assign(self, node):
        # 70  Expr -> ID = Expr
        id_leaf, _, value_node = node.children
        symbol = self.analysis.binding[id_leaf]
        addr = self.coerce(self._expr(value_node), symbol.data_type)
        name = self._name(symbol)
        self.emit("copy", addr, None, name, id_leaf.line)
        return _Value(name, symbol.data_type, id_leaf.line)

    def _call(self, node):
        # CALL: evaluate and save every argument, then all the `arg`
        # together, so a nested call cannot mix with them.
        name_leaf, _, args_opt, _ = node.children
        function = self.analysis.function_of[node]
        args = flatten(args_opt.children[0], "Args") if args_opt.children else []
        saved = []
        for arg, data_type in zip(args, function.param_types):
            value = self._expr(arg)
            addr = self.coerce(value, data_type)
            saved.append(self._save(_Value(addr, data_type, value.line)).addr)
        for index, temp in enumerate(saved):
            self.emit("arg", temp, index, None, name_leaf.line)
        result = self.newtemp(function.return_type)
        self.emit("call", function.name, len(saved), result, name_leaf.line)
        return _Value(result, function.return_type, name_leaf.line)


def _last_line(node):
    """Line of the last token below `node`."""
    stack = [node]
    while stack:
        node = stack.pop()
        if node.is_terminal:
            return node.terminal.line
        stack.extend(node.children)
    return 1
