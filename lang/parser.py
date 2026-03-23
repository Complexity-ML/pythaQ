"""PythaQ Language - Parser (descente recursive).

Transforme une sequence de tokens en AST.
Grammaire PEG du langage PythaQ.
"""

from .tokens import Token, TokenType, ALL_GATES, PARAMETERIZED_GATES
from .ast_nodes import *
from .errors import PythaQSyntaxError


class Parser:
    """Parser descente recursive pour PythaQ."""

    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0

    def parse(self) -> Program:
        """Parse le programme complet."""
        program = Program(location=self._loc())
        program.statements = self._parse_statements()
        self._expect(TokenType.EOF)
        return program

    def _parse_statements(self, until=None) -> list:
        """Parse une sequence de statements jusqu'au token 'until'."""
        statements = []
        while not self._at_end():
            self._skip_newlines()
            if self._at_end():
                break
            if until and self._check(until):
                break
            stmt = self._parse_statement()
            if stmt:
                statements.append(stmt)
        return statements

    def _parse_statement(self):
        """Parse un seul statement."""
        self._skip_newlines()
        if self._at_end():
            return None

        tok = self._peek()

        # Skip comments
        if tok.type == TokenType.COMMENT:
            self._advance()
            return None

        if tok.type == TokenType.QUBIT:
            return self._parse_qubit_decl()
        if tok.type == TokenType.REGISTER:
            return self._parse_register_decl()
        if tok.type in (TokenType.LET, TokenType.CONST):
            return self._parse_let_decl()
        if tok.type == TokenType.APPLY:
            return self._parse_apply()
        if tok.type == TokenType.MEASURE:
            return self._parse_measure()
        if tok.type == TokenType.IF:
            return self._parse_if()
        if tok.type == TokenType.FOR:
            return self._parse_for()
        if tok.type == TokenType.FN:
            return self._parse_fn_decl()
        if tok.type == TokenType.RETURN:
            return self._parse_return()
        if tok.type == TokenType.VERIFY:
            return self._parse_verify()
        if tok.type == TokenType.MANDALA:
            return self._parse_mandala()
        if tok.type == TokenType.PRINT:
            return self._parse_print()

        # Assignment ou expression statement
        if tok.type == TokenType.IDENTIFIER:
            # Lookahead pour savoir si c'est un assignment
            if self._peek_at(1) and self._peek_at(1).type == TokenType.EQUALS:
                return self._parse_assignment()
            return self._parse_expr_stmt()

        # Expression statement
        return self._parse_expr_stmt()

    # === Declarations ===

    def _parse_qubit_decl(self) -> QubitDecl:
        """qubit name = |ket⟩"""
        loc = self._loc()
        self._expect(TokenType.QUBIT)
        name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.EQUALS)
        ket = self._parse_ket()
        return QubitDecl(location=loc, name=name, initial_state=ket)

    def _parse_register_decl(self) -> RegisterDecl:
        """register name[size] = |ket⟩"""
        loc = self._loc()
        self._expect(TokenType.REGISTER)
        name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.LBRACKET)
        size = int(self._expect(TokenType.INT).value)
        self._expect(TokenType.RBRACKET)
        init_state = None
        if self._check(TokenType.EQUALS):
            self._advance()
            init_state = self._parse_ket()
        return RegisterDecl(location=loc, name=name, size=size, initial_state=init_state)

    def _parse_let_decl(self) -> LetDecl:
        """let name = expr  /  const name = expr"""
        loc = self._loc()
        is_const = self._peek().type == TokenType.CONST
        self._advance()  # skip let/const
        name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.EQUALS)
        value = self._parse_expression()
        return LetDecl(location=loc, name=name, value=value, is_const=is_const)

    # === Statements quantiques ===

    def _parse_apply(self) -> ApplyGate:
        """apply GATE(params) → target(s)"""
        loc = self._loc()
        self._expect(TokenType.APPLY)

        # Gate name
        gate_tok = self._peek()
        if gate_tok.type not in ALL_GATES:
            raise PythaQSyntaxError(
                f"Porte quantique attendue, re\u00E7u '{gate_tok.value}'",
                gate_tok.location, self._source_line(gate_tok)
            )
        gate_name = gate_tok.value
        self._advance()

        # Optional parameters : RY(π/4)
        params = []
        if self._check(TokenType.LPAREN):
            self._advance()
            if not self._check(TokenType.RPAREN):
                params.append(self._parse_expression())
                while self._check(TokenType.COMMA):
                    self._advance()
                    params.append(self._parse_expression())
            self._expect(TokenType.RPAREN)

        # Arrow →
        self._expect(TokenType.ARROW)

        # Target(s)
        targets = self._parse_targets()

        return ApplyGate(
            location=loc, gate_name=gate_name,
            gate_params=params, targets=targets
        )

    def _parse_targets(self) -> list:
        """Parse les cibles : q  ou  (q, r)"""
        if self._check(TokenType.LPAREN):
            self._advance()
            targets = [self._expect(TokenType.IDENTIFIER).value]
            while self._check(TokenType.COMMA):
                self._advance()
                targets.append(self._expect(TokenType.IDENTIFIER).value)
            self._expect(TokenType.RPAREN)
            return targets
        return [self._expect(TokenType.IDENTIFIER).value]

    def _parse_measure(self) -> MeasureStmt:
        """measure target → result"""
        loc = self._loc()
        self._expect(TokenType.MEASURE)
        target = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.ARROW)
        result = self._expect(TokenType.IDENTIFIER).value
        return MeasureStmt(location=loc, target=target, result_name=result)

    def _parse_verify(self) -> VerifyStmt:
        """verify target"""
        loc = self._loc()
        self._expect(TokenType.VERIFY)
        target = self._expect(TokenType.IDENTIFIER).value
        return VerifyStmt(location=loc, target=target)

    def _parse_mandala(self) -> MandalaStmt:
        """mandala target"""
        loc = self._loc()
        self._expect(TokenType.MANDALA)
        target = self._expect(TokenType.IDENTIFIER).value
        return MandalaStmt(location=loc, target=target)

    def _parse_print(self) -> PrintStmt:
        """print expr, expr, ..."""
        loc = self._loc()
        self._expect(TokenType.PRINT)
        exprs = [self._parse_expression()]
        while self._check(TokenType.COMMA):
            self._advance()
            exprs.append(self._parse_expression())
        return PrintStmt(location=loc, expressions=exprs)

    # === Controle de flux ===

    def _parse_if(self) -> IfStmt:
        """if condition { body } else { else_body }"""
        loc = self._loc()
        self._expect(TokenType.IF)
        condition = self._parse_expression()
        self._skip_newlines()
        self._expect(TokenType.LBRACE)
        body = self._parse_statements(until=TokenType.RBRACE)
        self._expect(TokenType.RBRACE)

        else_body = []
        self._skip_newlines()
        if self._check(TokenType.ELSE):
            self._advance()
            self._skip_newlines()
            self._expect(TokenType.LBRACE)
            else_body = self._parse_statements(until=TokenType.RBRACE)
            self._expect(TokenType.RBRACE)

        return IfStmt(location=loc, condition=condition, body=body, else_body=else_body)

    def _parse_for(self) -> ForLoop:
        """for i in start..end { body }"""
        loc = self._loc()
        self._expect(TokenType.FOR)
        var_name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.IN)
        start = self._parse_expression()
        self._expect(TokenType.DOTDOT)
        end = self._parse_expression()
        self._skip_newlines()
        self._expect(TokenType.LBRACE)
        body = self._parse_statements(until=TokenType.RBRACE)
        self._expect(TokenType.RBRACE)
        return ForLoop(location=loc, var_name=var_name, start=start, end=end, body=body)

    def _parse_return(self) -> ReturnStmt:
        """return expression"""
        loc = self._loc()
        self._expect(TokenType.RETURN)
        value = None
        if not self._check(TokenType.NEWLINE) and not self._check(TokenType.RBRACE) and not self._at_end():
            value = self._parse_expression()
        return ReturnStmt(location=loc, value=value)

    # === Fonctions ===

    def _parse_fn_decl(self) -> FnDecl:
        """fn name(params) → type { body }"""
        loc = self._loc()
        self._expect(TokenType.FN)
        name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.LPAREN)

        params = []
        if not self._check(TokenType.RPAREN):
            params.append(self._parse_fn_param())
            while self._check(TokenType.COMMA):
                self._advance()
                params.append(self._parse_fn_param())
        self._expect(TokenType.RPAREN)

        # Optional return type
        return_type = ""
        if self._check(TokenType.ARROW):
            self._advance()
            return_type = self._parse_type_name()

        self._skip_newlines()
        self._expect(TokenType.LBRACE)
        body = self._parse_statements(until=TokenType.RBRACE)
        self._expect(TokenType.RBRACE)

        return FnDecl(location=loc, name=name, params=params,
                      return_type=return_type, body=body)

    def _parse_fn_param(self) -> FnParam:
        """Parse un parametre de fonction."""
        loc = self._loc()
        name = self._expect(TokenType.IDENTIFIER).value
        return FnParam(location=loc, name=name)

    def _parse_type_name(self) -> str:
        """Parse un nom de type : qubit, int, float, (qubit, qubit), etc."""
        if self._check(TokenType.LPAREN):
            self._advance()
            types = [self._parse_type_name()]
            while self._check(TokenType.COMMA):
                self._advance()
                types.append(self._parse_type_name())
            self._expect(TokenType.RPAREN)
            return f"({','.join(types)})"
        if self._check(TokenType.QUBIT):
            self._advance()
            return "qubit"
        tok = self._expect(TokenType.IDENTIFIER)
        return tok.value

    # === Assignment ===

    def _parse_assignment(self) -> AssignStmt:
        """name = expression"""
        loc = self._loc()
        name = self._expect(TokenType.IDENTIFIER).value
        self._expect(TokenType.EQUALS)
        value = self._parse_expression()
        return AssignStmt(location=loc, name=name, value=value)

    def _parse_expr_stmt(self) -> ExprStmt:
        """Expression comme statement."""
        loc = self._loc()
        expr = self._parse_expression()
        return ExprStmt(location=loc, expression=expr)

    # === Expressions (par precedence) ===

    def _parse_expression(self):
        """Point d'entree pour les expressions."""
        return self._parse_or()

    def _parse_or(self):
        left = self._parse_and()
        while self._check(TokenType.OR):
            op = self._advance().value
            right = self._parse_and()
            left = BinaryOp(location=left.location, left=left, op=op, right=right)
        return left

    def _parse_and(self):
        left = self._parse_comparison()
        while self._check(TokenType.AND):
            op = self._advance().value
            right = self._parse_comparison()
            left = BinaryOp(location=left.location, left=left, op=op, right=right)
        return left

    def _parse_comparison(self):
        left = self._parse_addition()
        if self._peek().type in (TokenType.EQ, TokenType.NEQ, TokenType.LT,
                                  TokenType.GT, TokenType.LE, TokenType.GE):
            op = self._advance().value
            right = self._parse_addition()
            left = BinaryOp(location=left.location, left=left, op=op, right=right)
        return left

    def _parse_addition(self):
        left = self._parse_multiplication()
        while self._peek().type in (TokenType.PLUS, TokenType.MINUS):
            op = self._advance().value
            right = self._parse_multiplication()
            left = BinaryOp(location=left.location, left=left, op=op, right=right)
        return left

    def _parse_multiplication(self):
        left = self._parse_unary()
        while self._peek().type in (TokenType.STAR, TokenType.SLASH, TokenType.PERCENT):
            op = self._advance().value
            right = self._parse_unary()
            left = BinaryOp(location=left.location, left=left, op=op, right=right)
        return left

    def _parse_unary(self):
        if self._check(TokenType.MINUS):
            loc = self._loc()
            self._advance()
            operand = self._parse_unary()
            return UnaryOp(location=loc, op="-", operand=operand)
        if self._check(TokenType.NOT):
            loc = self._loc()
            self._advance()
            operand = self._parse_unary()
            return UnaryOp(location=loc, op="not", operand=operand)
        return self._parse_primary()

    def _parse_primary(self):
        tok = self._peek()

        if tok.type == TokenType.INT:
            self._advance()
            return IntLiteral(location=tok.location, value=int(tok.value))

        if tok.type == TokenType.FLOAT:
            self._advance()
            return FloatLiteral(location=tok.location, value=float(tok.value))

        if tok.type == TokenType.STRING:
            self._advance()
            return StringLiteral(location=tok.location, value=tok.value)

        if tok.type == TokenType.KET:
            return self._parse_ket()

        if tok.type in (TokenType.TRUE, TokenType.FALSE):
            self._advance()
            return BoolLiteral(location=tok.location, value=tok.type == TokenType.TRUE)

        if tok.type == TokenType.PI:
            self._advance()
            return ConstantRef(location=tok.location, name="pi")

        if tok.type == TokenType.SQRT2:
            self._advance()
            return ConstantRef(location=tok.location, name="sqrt2")

        if tok.type == TokenType.PHI_CONST:
            self._advance()
            return ConstantRef(location=tok.location, name="phi")

        if tok.type == TokenType.IDENTIFIER:
            self._advance()
            # Function call ?
            if self._check(TokenType.LPAREN):
                return self._parse_fn_call(tok)
            return Identifier(location=tok.location, name=tok.value)

        if tok.type == TokenType.LPAREN:
            self._advance()
            # Tuple or grouped expression
            expr = self._parse_expression()
            if self._check(TokenType.COMMA):
                # Tuple
                elements = [expr]
                while self._check(TokenType.COMMA):
                    self._advance()
                    elements.append(self._parse_expression())
                self._expect(TokenType.RPAREN)
                return TupleLiteral(location=tok.location, elements=elements)
            self._expect(TokenType.RPAREN)
            return expr

        raise PythaQSyntaxError(
            f"Expression attendue, re\u00E7u '{tok.value}' ({tok.type.name})",
            tok.location, self._source_line(tok)
        )

    def _parse_ket(self) -> KetLiteral:
        """Parse un ket literal."""
        tok = self._expect(TokenType.KET)
        return KetLiteral(location=tok.location, bits=tok.value)

    def _parse_fn_call(self, name_tok: Token) -> FnCall:
        """Parse un appel de fonction: name(args)."""
        self._expect(TokenType.LPAREN)
        args = []
        if not self._check(TokenType.RPAREN):
            args.append(self._parse_expression())
            while self._check(TokenType.COMMA):
                self._advance()
                args.append(self._parse_expression())
        self._expect(TokenType.RPAREN)
        return FnCall(location=name_tok.location, name=name_tok.value, args=args)

    # === Helpers ===

    def _peek(self) -> Token:
        if self.pos >= len(self.tokens):
            return self.tokens[-1]  # EOF
        return self.tokens[self.pos]

    def _peek_at(self, offset: int) -> Token:
        idx = self.pos + offset
        if idx >= len(self.tokens):
            return None
        return self.tokens[idx]

    def _advance(self) -> Token:
        tok = self.tokens[self.pos]
        self.pos += 1
        return tok

    def _check(self, token_type: TokenType) -> bool:
        return self._peek().type == token_type

    def _expect(self, token_type: TokenType) -> Token:
        tok = self._peek()
        if tok.type != token_type:
            raise PythaQSyntaxError(
                f"Attendu {token_type.name}, re\u00E7u '{tok.value}' ({tok.type.name})",
                tok.location, self._source_line(tok)
            )
        return self._advance()

    def _at_end(self) -> bool:
        return self._peek().type == TokenType.EOF

    def _skip_newlines(self):
        while self._peek().type in (TokenType.NEWLINE, TokenType.COMMENT):
            self._advance()

    def _loc(self) -> SourceLocation:
        return self._peek().location

    def _source_line(self, tok: Token) -> str:
        return ""
