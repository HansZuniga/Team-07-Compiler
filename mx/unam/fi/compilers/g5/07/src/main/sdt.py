"""
Authors:
    Team 07:
    - Arzate Rios Adrian Axel
    - Bojorquez Covarrubias Evans Martin
    - Parra Bello Carlos Enrique
    - Yanez Barajas Brandon
    - Zuniga Garcia Hans David

Program description:
Syntax-Directed Translation / semantic analysis.

Runs after the CLR(1) parser accepts the source. It walks the parse tree
and applies, at every node, the semantic action of the production that
built it (Model Designer documents 04 and 06, productions p0-p70). It
checks names and types only; it never runs the program.

Two input modes
---------------
- Fragment: no unit is a function. Declarations and statements are checked
  in source order; `return` must be assignable to int.
- Program: at least one unit is a function. Only functions and global
  declarations are allowed at the top level. The analysis has three passes:
      1. register every function signature and global name,
      2. check the global initializers (constant expressions only),
      3. check every function body.
  A function may therefore call another one defined later.

Type policy
-----------
- Literals: INT -> int, FLOAT -> float, CHAR -> char. A STRING is
  recognized by the parser but always rejected here.
- Initialization, assignment, argument and return accept identity or
  widening char -> int -> float; narrowing is rejected:

      destination \\ source   char  int  float
      char                    yes   no   no
      int                     yes   yes  no
      float                   yes   yes  yes

- + - * / need numbers; char is promoted to int; float if any operand is
  float, int otherwise. % needs char/int and gives int.
- Comparisons (== != < <= > >=) and ! give int.
- Unary + and - give the promoted type.
- An assignment is an expression; its type is the destination's type.
- A call has the return type of the function.

Error codes (the first error found is reported)
-----------------------------------------------
    SEM001  duplicate name in the same scope
    SEM002  undeclared variable
    SEM003  incompatible assignment or argument
    SEM004  incompatible initialization        (type x = expr;)
    SEM005  operand or type not allowed (strings, % with float)
    SEM007  return value not compatible with the function
    SEM008  a variable is read in its own initializer
    SEM009  called name is not a visible function
    SEM010  wrong number of arguments
    SEM011  global initializer is not a constant expression
    SEM012  statement outside a function in program mode
    SEM013  invalid signature of main

SEM004 and SEM007 are kept from the previous version; document 04 groups
them under SEM003. SEM006 (non-numeric condition) no longer exists: the
only non-numeric type was string, now rejected with SEM005.

Scopes
------
The top level is scope 0. Every function opens a scope shared by its
parameters and its outer block; every inner block opens another one.
Lookups go from the innermost open scope outwards.

Data kept for the code generator
--------------------------------
ParseNode has __slots__, so the attributes live in maps of SDTResult keyed
by node: type_of, binding, block_scope and function_of.
"""

INT = "int"
FLOAT = "float"
CHAR = "char"
STRING = "string"

DECLARABLE_TYPES = (CHAR, INT, FLOAT)
INTEGRAL_TYPES = frozenset((CHAR, INT))

# Storage classes of a variable.
GLOBAL = "global"
LOCAL = "local"
PARAM = "param"

# Input modes.
FRAGMENT_MODE = "fragment"
PROGRAM_MODE = "program"
FRAGMENT_RETURN_TYPE = INT

MAIN_NAME = "main"

# Widening order: a value can be stored in a type of equal or higher rank.
_RANK = {CHAR: 0, INT: 1, FLOAT: 2}

_LITERAL_TYPES = {"INT": INT, "FLOAT": FLOAT, "CHAR": CHAR}


def assignable(destination, source):
    """True if a value of type `source` can be stored in `destination`."""
    return (
        destination in _RANK
        and source in _RANK
        and _RANK[source] <= _RANK[destination]
    )


def promote(data_type):
    """Arithmetic promotion: char becomes int; int and float stay."""
    return INT if data_type == CHAR else data_type


# ---------------------------------------------------------------------------
# Symbol table
# ---------------------------------------------------------------------------

class Symbol:
    """One declared variable or parameter."""

    __slots__ = (
        "name", "data_type", "scope_id", "line", "column", "storage",
        "has_initializer", "initializer_type", "initializer_lexeme",
    )

    def __init__(self, name, data_type, scope_id, line, column, storage=LOCAL):
        self.name = name
        self.data_type = data_type
        self.scope_id = scope_id
        self.line = line
        self.column = column
        self.storage = storage
        self.has_initializer = False
        self.initializer_type = None
        self.initializer_lexeme = None

    @property
    def ir_name(self):
        """Name in the three-address code: the scope makes it unique."""
        return f"{self.name}_{self.scope_id + 1}"

    def __repr__(self):
        return (
            f"Symbol({self.name!r}, {self.data_type}, scope={self.scope_id}, "
            f"line={self.line})"
        )


class FunctionSymbol:
    """
    Signature of one function. `node` is its Function parse node; `symbols`
    are its parameter Symbols, filled when the body is analyzed.
    """

    __slots__ = (
        "name", "return_type", "param_types", "node", "line", "column",
        "symbols",
    )

    def __init__(self, name, return_type, param_types, node, line, column):
        self.name = name
        self.return_type = return_type
        self.param_types = tuple(param_types)
        self.node = node
        self.line = line
        self.column = column
        self.symbols = []

    def __repr__(self):
        params = ", ".join(self.param_types)
        return f"FunctionSymbol({self.return_type} {self.name}({params}))"


class SymbolTable:
    """
    Stack of open scopes plus the list of every variable ever declared.

    `records` keeps declaration order and survives scope closing, so the
    final table can be printed after the analysis. `functions` maps every
    function name to its signature; functions share the outermost
    namespace with the global variables.
    """

    def __init__(self):
        self._open = []        # list of (scope_id, {name: Symbol})
        self._next_scope = 0
        self.records = []
        self.functions = {}

    @property
    def current_scope(self):
        return self._open[-1][0]

    def open_scope(self):
        scope_id = self._next_scope
        self._next_scope += 1
        self._open.append((scope_id, {}))
        return scope_id

    def close_scope(self):
        self._open.pop()

    def lookup_current(self, name):
        """Symbol declared with `name` in the innermost scope, or None."""
        return self._open[-1][1].get(name)

    def lookup(self, name):
        """Visible symbol with `name`, innermost scope first, or None."""
        for _, symbols in reversed(self._open):
            if name in symbols:
                return symbols[name]
        return None

    def lookup_function(self, name):
        """Visible function, or None. A variable hides a function's name."""
        if self.lookup(name) is not None:
            return None
        return self.functions.get(name)

    def declare(self, name, data_type, line, column, storage=LOCAL):
        symbol = Symbol(name, data_type, self.current_scope, line, column,
                        storage)
        self._open[-1][1][name] = symbol
        self.records.append(symbol)
        return symbol


# ---------------------------------------------------------------------------
# Results and errors
# ---------------------------------------------------------------------------

class SemanticError(Exception):
    """
    First semantic error found. `line`, `column` and `lexeme` come from the
    token responsible for it. str() gives "SDT error in line n".
    """

    def __init__(self, code, description, terminal):
        self.code = code
        self.description = description
        self.terminal = terminal
        self.line = terminal.line
        self.column = terminal.column
        self.lexeme = terminal.lexeme
        self.symbols = None          # symbol table up to the error
        super().__init__(f"SDT error in line {self.line}")

    def details(self):
        return (
            f"{self} (column {self.column}, {self.lexeme!r}): "
            f"{self.code} {self.description}"
        )


class SDTResult:
    """
    Outcome of a successful analysis.

    mode         FRAGMENT_MODE or PROGRAM_MODE
    units        top-level Decl, Stmt and Function nodes, in source order
    symbols      SymbolTable with every record and function signature
    type_of      expression node -> type
    binding      ID leaf of a variable -> Symbol it refers to
    block_scope  Block node -> scope id
    function_of  Function node, or Primary node of a call -> FunctionSymbol
    """

    message = "SDT Verified!"

    def __init__(self, symbols):
        self.symbols = symbols
        self.mode = None
        self.units = []
        self.type_of = {}
        self.binding = {}
        self.block_scope = {}
        self.function_of = {}


class _Expr:
    """Synthesized attributes of an expression node."""

    __slots__ = ("data_type", "literal_lexeme", "terminal")

    def __init__(self, data_type, terminal, literal_lexeme=None):
        self.data_type = data_type
        self.terminal = terminal            # first token, for error positions
        self.literal_lexeme = literal_lexeme


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------

# Production ids (team grammar, productions 0-70).
_P_PROGRAM = 1
_P_ITEM_DECL = 5
_P_TYPES = {8: INT, 9: FLOAT, 10: CHAR}
_P_INIT = 11
_P_IF_ELSE = (17, 20)
_P_WHILE = (18, 21)
_P_IF = 19
_P_EXPR_STMT, _P_RETURN, _P_EMPTY = 22, 23, 24
_P_COMPARISON = (26, 27, 29, 30, 31, 32)
_P_ARITHMETIC = (34, 35, 37, 38)
_P_MODULO = 39
_P_BINARY = frozenset(_P_COMPARISON + _P_ARITHMETIC + (_P_MODULO,))
_P_SIGN = (41, 42)
_P_NOT = 43
_P_PRIMARY_ID = 45
_P_LITERALS = (46, 47, 48)
_P_STRING = 49
_P_PARENS = 50
_P_CALLS = (64, 65)
_P_WRAPPERS = frozenset(_P_SIGN + (_P_NOT, _P_PARENS))
_P_ASSIGN = 70
# Single-child productions that only pass through.
_P_PASS_STMT = (13, 14, 15, 16)
_P_PASS_EXPR = (25, 28, 33, 36, 40, 44)


def flatten(node, list_symbol):
    """
    Elements of a left-recursive list, left to right, without recursion:
        Units -> Units Unit | Unit          Items -> Items Item | epsilon
        Params -> Params , Param | Param    Args -> Args , Expr | Expr
    """
    elements = []
    while node.children:
        elements.append(node.children[-1])
        if node.children[0].symbol != list_symbol:
            break
        node = node.children[0]
    elements.reverse()
    return elements


class SemanticAnalyzer:
    """
    Usage:
        result = SemanticAnalyzer().analyze(parse_result.tree)
        print(result.message)          # SDT Verified!
    Raises SemanticError on the first semantic error.
    """

    def analyze(self, tree):
        self.symbols = SymbolTable()
        self.result = SDTResult(self.symbols)
        self._return_type = FRAGMENT_RETURN_TYPE
        self._function_name = None      # None inside a fragment
        self._initializing = None       # symbol whose initializer is checked
        self._constant_only = False     # inside a global initializer
        try:
            self._program(tree)
        except SemanticError as error:
            error.symbols = self.symbols
            raise
        return self.result

    # -- structure ---------------------------------------------------------

    def _program(self, node):
        # 1  Program -> Units        51/52  Units      53-55  Unit
        if node.production is None or node.production.id != _P_PROGRAM:
            raise ValueError(f"Expected production {_P_PROGRAM} at {node!r}")
        units = [unit.children[0] for unit in flatten(node.children[0], "Units")]
        self.result.units = units
        self.symbols.open_scope()                            # scope 0
        if any(unit.symbol == "Function" for unit in units):
            self.result.mode = PROGRAM_MODE
            self._program_units(units)
        else:
            self.result.mode = FRAGMENT_MODE
            for unit in units:
                if unit.symbol == "Decl":
                    self._decl(unit)
                else:
                    self._stmt(unit)
        self.symbols.close_scope()

    def _program_units(self, units):
        # Pass 1: signatures and global names.
        global_decls = []
        for unit in units:
            if unit.symbol == "Function":
                self._register_function(unit)
            elif unit.symbol == "Decl":
                global_decls.append((unit, self._declare(unit, GLOBAL)))
            else:
                self._fail("SEM012", "a statement must be inside a function",
                           self._first_terminal(unit))
        # Pass 2: global initializers.
        self._constant_only = True
        for unit, symbol in global_decls:
            self._initialize(unit, symbol)
        self._constant_only = False
        # Pass 3: bodies.
        for unit in units:
            if unit.symbol == "Function":
                self._function_body(unit)

    def _register_function(self, node):
        # 56  Function -> Type FunctionName ( ParamsOpt ) Block
        # 57/58  FunctionName -> ID | main
        return_type = _P_TYPES[node.children[0].production.id]
        name_leaf = node.children[1].children[0]
        name = name_leaf.lexeme
        self._reject_duplicate(name, name_leaf)
        param_types = [
            _P_TYPES[param.children[0].production.id]
            for param in self._params(node)
        ]
        if name == MAIN_NAME and (return_type != INT or param_types):
            self._fail("SEM013", "main must be declared as int main()",
                       name_leaf.terminal)
        function = FunctionSymbol(name, return_type, param_types, node,
                                  name_leaf.terminal.line,
                                  name_leaf.terminal.column)
        self.symbols.functions[name] = function
        self.result.function_of[node] = function

    @staticmethod
    def _params(function_node):
        # 59  ParamsOpt -> Params    60  ParamsOpt -> epsilon    61/62  Params
        params_opt = function_node.children[3]
        if not params_opt.children:
            return []
        return flatten(params_opt.children[0], "Params")

    def _function_body(self, node):
        function = self.result.function_of[node]
        self._return_type = function.return_type
        self._function_name = function.name
        self.symbols.open_scope()     # shared by parameters and outer block
        for param in self._params(node):
            # 63  Param -> Type ID
            id_node = param.children[1]
            self._reject_duplicate(id_node.lexeme, id_node)
            symbol = self.symbols.declare(
                id_node.lexeme, _P_TYPES[param.children[0].production.id],
                id_node.terminal.line, id_node.terminal.column, PARAM,
            )
            self.result.binding[id_node] = symbol
            function.symbols.append(symbol)
        self._block_items(node.children[5])
        self.symbols.close_scope()

    def _block(self, node):
        # 2  Block -> { Items }   new scope, closed when the block ends
        self.symbols.open_scope()
        self._block_items(node)
        self.symbols.close_scope()

    def _block_items(self, node):
        # 3  Items -> Items Item     4  Items -> epsilon
        # 5  Item -> Decl            6  Item -> Stmt
        self.result.block_scope[node] = self.symbols.current_scope
        for item in flatten(node.children[1], "Items"):
            child = item.children[0]
            if item.production.id == _P_ITEM_DECL:
                self._decl(child)
            else:
                self._stmt(child)

    # -- declarations ------------------------------------------------------

    def _decl(self, node):
        self._initialize(node, self._declare(node, LOCAL))

    def _declare(self, node, storage):
        # 7  Decl -> Type ID Init ;      8-10  Type
        type_node, id_node = node.children[0], node.children[1]
        self._reject_duplicate(id_node.lexeme, id_node)
        symbol = self.symbols.declare(
            id_node.lexeme, _P_TYPES[type_node.production.id],
            id_node.terminal.line, id_node.terminal.column, storage,
        )
        self.result.binding[id_node] = symbol
        return symbol

    def _initialize(self, node, symbol):
        # 11  Init -> = Expr         12  Init -> epsilon: nothing to check
        id_node, init_node = node.children[1], node.children[2]
        if init_node.production.id != _P_INIT:
            return
        # The new name is already visible and hides any outer one, but it
        # has no value yet: reading it here is SEM008.
        self._initializing = symbol
        value = self._expr(init_node.children[1])
        self._initializing = None
        symbol.has_initializer = True
        symbol.initializer_type = value.data_type
        symbol.initializer_lexeme = value.literal_lexeme
        if not assignable(symbol.data_type, value.data_type):
            self._fail("SEM004", f"cannot initialize {symbol.data_type} "
                       f"'{symbol.name}' with {value.data_type}",
                       id_node.terminal)

    def _reject_duplicate(self, name, leaf):
        previous = self.symbols.lookup_current(name)
        if previous is None and self.symbols.current_scope == 0:
            previous = self.symbols.functions.get(name)
        if previous is not None:
            self._fail("SEM001", f"'{name}' is already declared in this scope "
                       f"(line {previous.line})", leaf.terminal)

    # -- statements --------------------------------------------------------

    def _stmt(self, node):
        # Iterative over pass-through chains (Stmt -> Matched -> Simple ...)
        while node.production.id in _P_PASS_STMT:            # 13-16
            child = node.children[0]
            if child.symbol == "Block":
                self._block(child)
                return
            node = child
        pid = node.production.id
        if pid in _P_IF_ELSE:
            # 17/20  if ( Expr ) Matched else Matched|Unmatched
            self._expr(node.children[2])
            self._stmt(node.children[4])
            self._stmt(node.children[6])
        elif pid in _P_WHILE or pid == _P_IF:
            # 18/21  while ( Expr ) body     19  if ( Expr ) Stmt
            self._expr(node.children[2])
            self._stmt(node.children[4])
        elif pid == _P_EXPR_STMT:
            self._expr(node.children[0])                     # 22  Expr ;
        elif pid == _P_RETURN:
            # 23  Simple -> return Expr ;
            value = self._expr(node.children[1])
            if not assignable(self._return_type, value.data_type):
                owner = self._function_name or "the fragment"
                self._fail("SEM007", f"{owner} returns {self._return_type}, "
                           f"not {value.data_type}", node.children[0].terminal)
        elif pid != _P_EMPTY:                                # 24  Simple -> ;
            raise ValueError(f"Unexpected statement production {pid}")

    # -- expressions -------------------------------------------------------

    def _expr(self, node):
        # Pass-through chains (Expr -> Equality -> ... -> Primary), the left
        # side of binary operators, unary operators and parentheses are
        # walked with an explicit stack, so a long sum or many nested
        # parentheses do not hit Python's recursion limit.
        pending = []
        while True:
            chain = []
            while node.production.id in _P_PASS_EXPR:
                chain.append(node)
                node = node.children[0]
            chain.append(node)
            if node.production.id in _P_BINARY:
                next_node = node.children[0]
            elif node.production.id in _P_WRAPPERS:
                next_node = node.children[1]
            else:
                break
            pending.append(chain)
            node = next_node
        value = self._operand(node)
        self._note(chain, value)
        while pending:
            chain = pending.pop()
            node = chain[-1]
            if node.production.id in _P_BINARY:
                _, operator, right_node = node.children
                value = self._binary(node.production.id, value, operator,
                                     self._expr(right_node))
            else:
                value = self._wrapper(node, value)
            self._note(chain, value)
        return value

    def _note(self, nodes, value):
        for node in nodes:
            self.result.type_of[node] = value.data_type

    def _operand(self, node):
        pid = node.production.id

        if pid in _P_LITERALS:
            # 46-48  Primary -> INT | FLOAT | CHAR
            leaf = node.children[0]
            return _Expr(_LITERAL_TYPES[leaf.symbol], leaf.terminal, leaf.lexeme)

        if pid == _P_STRING:
            # 49  Primary -> STRING
            self._fail("SEM005", "strings cannot be used in expressions",
                       node.children[0].terminal)

        if pid == _P_PRIMARY_ID:
            # 45  Primary -> ID
            leaf = node.children[0]
            symbol = self._variable(leaf)
            if symbol is self._initializing:
                self._fail("SEM008", f"'{symbol.name}' is read in its own "
                           "initializer", leaf.terminal)
            return _Expr(symbol.data_type, leaf.terminal)

        if pid in _P_CALLS:
            return self._call(node)
        if pid == _P_ASSIGN:
            return self._assign(node)
        raise ValueError(f"Unexpected expression production {pid}")

    @staticmethod
    def _wrapper(node, inner):
        first = node.children[0].terminal
        if node.production.id == _P_PARENS:
            # 50  Primary -> ( Expr )   no new scope
            return _Expr(inner.data_type, first, inner.literal_lexeme)
        # 41/42  Unary -> + Unary | - Unary     43  Unary -> ! Unary
        if node.production.id == _P_NOT:
            return _Expr(INT, first)
        return _Expr(promote(inner.data_type), first)

    def _binary(self, pid, left, operator, right):
        if pid == _P_MODULO:
            # 39  Mul -> Mul % Unary     char/int only, result int
            for value in (left, right):
                if value.data_type not in INTEGRAL_TYPES:
                    self._fail("SEM005", f"operator '{operator.lexeme}' needs "
                               f"char or int, not {value.data_type}",
                               operator.terminal)
            return _Expr(INT, left.terminal)
        if pid in _P_COMPARISON:
            # 26, 27, 29-32  equality and relations: result int
            return _Expr(INT, left.terminal)
        # 34, 35, 37, 38  + - * /
        result = FLOAT if FLOAT in (left.data_type, right.data_type) else INT
        return _Expr(result, left.terminal)

    def _assign(self, node):
        # 70  Expr -> ID = Expr      the target is written, not read
        id_node, _, value_node = node.children
        symbol = self._variable(id_node)
        value = self._expr(value_node)
        if not assignable(symbol.data_type, value.data_type):
            self._fail("SEM003", f"cannot assign {value.data_type} to "
                       f"{symbol.data_type} '{symbol.name}'", id_node.terminal)
        return _Expr(symbol.data_type, id_node.terminal)

    def _call(self, node):
        # 64  Primary -> ID ( ArgsOpt )      65  Primary -> main ( ArgsOpt )
        name_leaf, _, args_opt, _ = node.children
        name = name_leaf.lexeme
        self._reject_if_constant(name_leaf)
        function = self.symbols.lookup_function(name)
        if function is None:
            self._fail("SEM009", f"'{name}' is not a visible function",
                       name_leaf.terminal)
        # 66  ArgsOpt -> Args     67  ArgsOpt -> epsilon     68/69  Args
        args = flatten(args_opt.children[0], "Args") if args_opt.children else []
        wanted = function.param_types
        if len(args) != len(wanted):
            self._fail("SEM010", f"'{name}' needs {len(wanted)} argument(s), "
                       f"not {len(args)}", name_leaf.terminal)
        for position, (arg, data_type) in enumerate(zip(args, wanted), 1):
            value = self._expr(arg)
            if not assignable(data_type, value.data_type):
                self._fail("SEM003", f"argument {position} of '{name}' must be "
                           f"{data_type}, not {value.data_type}", value.terminal)
        self.result.function_of[node] = function
        return _Expr(function.return_type, name_leaf.terminal)

    # -- helpers -----------------------------------------------------------

    def _variable(self, id_node):
        """Visible variable named by the leaf; also records the binding."""
        self._reject_if_constant(id_node)
        symbol = self.symbols.lookup(id_node.lexeme)
        if symbol is None:
            self._fail("SEM002", f"'{id_node.lexeme}' is not a declared variable",
                       id_node.terminal)
        self.result.binding[id_node] = symbol
        return symbol

    def _reject_if_constant(self, leaf):
        """Names, calls and assignments are not constant expressions."""
        if self._constant_only:
            self._fail("SEM011", "a global initializer must be a constant "
                       "expression", leaf.terminal)

    @staticmethod
    def _first_terminal(node):
        while not node.is_terminal:
            node = node.children[0]
        return node.terminal

    @staticmethod
    def _fail(code, description, terminal):
        raise SemanticError(code, description, terminal)
