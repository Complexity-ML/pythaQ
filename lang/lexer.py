"""PythaQ Language - Lexer (Tokenizer).

Lit le code source caractere par caractere et produit des tokens.
Supporte Unicode natif (|0⟩, →, π) et fallback ASCII (|0>, ->, pi).
"""

from .tokens import (
    Token, TokenType, KEYWORDS, GATE_NAMES, UNICODE_CONSTANTS
)
from .errors import SourceLocation, PythaQLexerError


class Lexer:
    """Tokenizer pour le langage PythaQ."""

    def __init__(self, source: str, filename: str = "<stdin>"):
        self.source = source
        self.filename = filename
        self.pos = 0
        self.line = 1
        self.column = 1
        self.tokens = []

    def tokenize(self) -> list:
        """Tokenize tout le source et retourne la liste de tokens."""
        self.tokens = []
        while not self._at_end():
            self._skip_whitespace()
            if self._at_end():
                break
            token = self._next_token()
            if token:
                self.tokens.append(token)

        self.tokens.append(Token(TokenType.EOF, "", self._loc()))
        return self.tokens

    def _next_token(self) -> Token:
        c = self._peek()

        # Newline
        if c == '\n':
            loc = self._loc()
            self._advance()
            self.line += 1
            self.column = 1
            return Token(TokenType.NEWLINE, "\\n", loc)

        # Carriage return
        if c == '\r':
            self._advance()
            if self._peek() == '\n':
                self._advance()
            loc_prev = SourceLocation(self.line, self.column, self.filename)
            self.line += 1
            self.column = 1
            return Token(TokenType.NEWLINE, "\\n", loc_prev)

        # Comment //
        if c == '/' and self._peek_at(1) == '/':
            return self._read_comment()

        # String
        if c == '"':
            return self._read_string()

        # Ket literal : |...⟩ ou |...>
        if c == '|':
            return self._read_ket_or_pipe()

        # Number
        if c.isdigit():
            return self._read_number()

        # Unicode arrow →
        if c == '\u2192':
            loc = self._loc()
            self._advance()
            return Token(TokenType.ARROW, "\u2192", loc)

        # ASCII arrow ->
        if c == '-' and self._peek_at(1) == '>':
            loc = self._loc()
            self._advance()
            self._advance()
            return Token(TokenType.ARROW, "->", loc)

        # Unicode constants
        if c in UNICODE_CONSTANTS:
            loc = self._loc()
            self._advance()
            return Token(UNICODE_CONSTANTS[c], c, loc)

        # Unicode √ (sqrt)
        if c == '\u221A':
            loc = self._loc()
            self._advance()
            # Check for √2
            if self._peek() == '2':
                self._advance()
                return Token(TokenType.SQRT2, "\u221A2", loc)
            return Token(TokenType.SQRT2, "\u221A", loc)

        # Operators
        if c == '=':
            loc = self._loc()
            self._advance()
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.EQ, "==", loc)
            return Token(TokenType.EQUALS, "=", loc)

        if c == '!':
            loc = self._loc()
            self._advance()
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.NEQ, "!=", loc)
            raise PythaQLexerError(
                "Caractere inattendu '!'", loc, self._current_line()
            )

        if c == '<':
            loc = self._loc()
            self._advance()
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.LE, "<=", loc)
            return Token(TokenType.LT, "<", loc)

        if c == '>':
            loc = self._loc()
            self._advance()
            if self._peek() == '=':
                self._advance()
                return Token(TokenType.GE, ">=", loc)
            return Token(TokenType.GT, ">", loc)

        if c == '+':
            loc = self._loc()
            self._advance()
            return Token(TokenType.PLUS, "+", loc)

        if c == '-':
            loc = self._loc()
            self._advance()
            return Token(TokenType.MINUS, "-", loc)

        if c == '*':
            loc = self._loc()
            self._advance()
            return Token(TokenType.STAR, "*", loc)

        if c == '/':
            loc = self._loc()
            self._advance()
            return Token(TokenType.SLASH, "/", loc)

        if c == '%':
            loc = self._loc()
            self._advance()
            return Token(TokenType.PERCENT, "%", loc)

        # Delimiters
        if c == '(':
            loc = self._loc()
            self._advance()
            return Token(TokenType.LPAREN, "(", loc)
        if c == ')':
            loc = self._loc()
            self._advance()
            return Token(TokenType.RPAREN, ")", loc)
        if c == '{':
            loc = self._loc()
            self._advance()
            return Token(TokenType.LBRACE, "{", loc)
        if c == '}':
            loc = self._loc()
            self._advance()
            return Token(TokenType.RBRACE, "}", loc)
        if c == '[':
            loc = self._loc()
            self._advance()
            return Token(TokenType.LBRACKET, "[", loc)
        if c == ']':
            loc = self._loc()
            self._advance()
            return Token(TokenType.RBRACKET, "]", loc)
        if c == ',':
            loc = self._loc()
            self._advance()
            return Token(TokenType.COMMA, ",", loc)
        if c == '.':
            loc = self._loc()
            self._advance()
            if self._peek() == '.':
                self._advance()
                return Token(TokenType.DOTDOT, "..", loc)
            return Token(TokenType.DOT, ".", loc)

        # Identifier or keyword
        if c.isalpha() or c == '_':
            return self._read_identifier()

        # Unknown character
        loc = self._loc()
        raise PythaQLexerError(
            f"Caractere inattendu '{c}' (U+{ord(c):04X})",
            loc, self._current_line()
        )

    def _read_comment(self) -> Token:
        """Lit un commentaire // jusqu'a la fin de ligne."""
        loc = self._loc()
        self._advance()  # skip /
        self._advance()  # skip /
        start = self.pos
        while not self._at_end() and self._peek() != '\n':
            self._advance()
        return Token(TokenType.COMMENT, self.source[start:self.pos].strip(), loc)

    def _read_string(self) -> Token:
        """Lit une chaine "..."."""
        loc = self._loc()
        self._advance()  # skip "
        start = self.pos
        while not self._at_end() and self._peek() != '"':
            if self._peek() == '\n':
                raise PythaQLexerError(
                    "Chaine non terminee", loc, self._current_line()
                )
            if self._peek() == '\\':
                self._advance()  # skip escape char
            self._advance()
        if self._at_end():
            raise PythaQLexerError(
                "Chaine non terminee", loc, self._current_line()
            )
        value = self.source[start:self.pos]
        self._advance()  # skip closing "
        # Process escape sequences
        value = value.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
        return Token(TokenType.STRING, value, loc)

    def _read_ket_or_pipe(self) -> Token:
        """Lit un ket |...⟩ ou |...>."""
        loc = self._loc()
        self._advance()  # skip |

        # Lire le contenu du ket
        start = self.pos
        while not self._at_end():
            c = self._peek()
            if c in ('\u27E9', '>'):  # ⟩ ou >
                value = self.source[start:self.pos]
                self._advance()  # skip closing
                return Token(TokenType.KET, value, loc)
            if c in (' ', '\n', '\t', '{', '}', '(', ')'):
                break
            self._advance()

        raise PythaQLexerError(
            "Ket non termine (attendu \u27E9 ou >)", loc, self._current_line()
        )

    def _read_number(self) -> Token:
        """Lit un entier ou flottant."""
        loc = self._loc()
        start = self.pos
        is_float = False

        while not self._at_end() and (self._peek().isdigit() or self._peek() == '.'):
            if self._peek() == '.':
                # Check for .. (range)
                if self._peek_at(1) == '.':
                    break
                if is_float:
                    break
                is_float = True
            self._advance()

        value = self.source[start:self.pos]

        if is_float:
            return Token(TokenType.FLOAT, value, loc)
        return Token(TokenType.INT, value, loc)

    def _read_identifier(self) -> Token:
        """Lit un identifiant, mot-cle, ou nom de porte."""
        loc = self._loc()
        start = self.pos

        while not self._at_end() and (self._peek().isalnum() or self._peek() == '_'):
            self._advance()

        value = self.source[start:self.pos]

        # Check keywords
        if value in KEYWORDS:
            return Token(KEYWORDS[value], value, loc)

        # Check gate names
        if value in GATE_NAMES:
            return Token(GATE_NAMES[value], value, loc)

        # Regular identifier
        return Token(TokenType.IDENTIFIER, value, loc)

    # === Helpers ===

    def _peek(self) -> str:
        if self.pos >= len(self.source):
            return '\0'
        return self.source[self.pos]

    def _peek_at(self, offset: int) -> str:
        idx = self.pos + offset
        if idx >= len(self.source):
            return '\0'
        return self.source[idx]

    def _advance(self) -> str:
        c = self.source[self.pos]
        self.pos += 1
        self.column += 1
        return c

    def _at_end(self) -> bool:
        return self.pos >= len(self.source)

    def _skip_whitespace(self):
        """Skip espaces et tabs (pas les newlines !)."""
        while not self._at_end() and self._peek() in (' ', '\t'):
            self._advance()

    def _loc(self) -> SourceLocation:
        return SourceLocation(self.line, self.column, self.filename)

    def _current_line(self) -> str:
        """Retourne la ligne courante du source."""
        lines = self.source.split('\n')
        if 0 < self.line <= len(lines):
            return lines[self.line - 1]
        return ""
