from dataclasses import dataclass
from .errors import XvnError

KEYWORDS = {"let","const","fn","return","if","else","while","for","in","class","extends",
 "this","super","try","catch","throw","import","as","true","false","null","and","or","not",
 "break","continue","match","elif","self","except"}
MULTI = ["**","//","==","!=","<=",">=","&&","||","|>","=>","+=","-=","*=","/="]
SINGLE = set("+-*/%<>=!(){}[],:;.?|")

@dataclass
class Token:
    type: str; value: object; line: int; col: int

class Lexer:
    def __init__(self, source, filename="<xvn>"):
        self.s, self.filename = source, filename
        self.i = 0; self.line = 1; self.col = 1
    def err(self, msg, line=None, col=None):
        raise XvnError(msg, line or self.line, col or self.col, self.s, self.filename)
    def peek(self, n=0):
        j = self.i+n
        return self.s[j] if j < len(self.s) else ""
    def adv(self):
        ch = self.peek(); self.i += 1
        if ch == "\n": self.line += 1; self.col = 1
        else: self.col += 1
        return ch
    def tokenize(self):
        toks = []
        while self.i < len(self.s):
            ch = self.peek()
            if ch in " \t\r\n": self.adv(); continue
            if self.s.startswith("//", self.i):
                while self.peek() and self.peek() != "\n": self.adv()
                continue
            if self.s.startswith("/*", self.i):
                sl, sc = self.line, self.col; self.adv(); self.adv()
                while self.i < len(self.s) and not self.s.startswith("*/", self.i): self.adv()
                if self.i >= len(self.s): self.err("unterminated block comment", sl, sc)
                self.adv(); self.adv(); continue
            line, col = self.line, self.col
            if ch.isdigit():
                start = self.i
                while self.peek().isdigit(): self.adv()
                is_float = False
                if self.peek() == "." and self.peek(1).isdigit():
                    is_float = True; self.adv()
                    while self.peek().isdigit(): self.adv()
                if self.peek() in "eE":
                    is_float = True; self.adv()
                    if self.peek() in "+-": self.adv()
                    while self.peek().isdigit(): self.adv()
                text = self.s[start:self.i]
                toks.append(Token("NUMBER", float(text) if is_float else int(text), line, col)); continue
            if ch in "\"'":
                toks.append(self.string(ch, line, col)); continue
            if ch.isalpha() or ch == "_":
                start = self.i
                while self.peek().isalnum() or self.peek() == "_": self.adv()
                word = self.s[start:self.i]
                toks.append(Token("KW" if word in KEYWORDS else "IDENT", word, line, col)); continue
            matched = False
            for m in MULTI:
                if self.s.startswith(m, self.i):
                    for _ in m: self.adv()
                    toks.append(Token("SYM", m, line, col)); matched = True; break
            if matched: continue
            if ch in SINGLE:
                self.adv(); toks.append(Token("SYM", ch, line, col)); continue
            self.err(f"unexpected character {ch!r}")
        toks.append(Token("EOF", None, self.line, self.col))
        return toks
    def string(self, quote, line, col):
        self.adv(); parts = []; buf = ""
        while True:
            ch = self.peek()
            if not ch: self.err("unterminated string", line, col)
            if ch == quote: self.adv(); break
            if ch == "\\":
                self.adv(); e = self.adv()
                buf += {"n":"\n","t":"\t","r":"\r","\\":"\\",'"':'"',"'":"'","{":"{","}":"}"}.get(e, e); continue
            if ch == "{" and quote == '"':
                # interpolation only if closing brace exists on logical scan
                depth = 1; j = self.i+1
                while j < len(self.s) and depth:
                    if self.s[j] == "{": depth += 1
                    elif self.s[j] == "}": depth -= 1
                    j += 1
                inner = self.s[self.i+1:j-1]
                if depth == 0 and '"' not in inner and "'" not in inner and ":" not in inner:
                    if buf: parts.append(("lit", buf)); buf = ""
                    self.adv(); expr = self.s[self.i:j-1]
                    for _ in expr: self.adv()
                    self.adv()  # }
                    parts.append(("expr", expr)); continue
            buf += self.adv()
        if buf or not parts: parts.append(("lit", buf))
        return Token("STRING", parts, line, col)
