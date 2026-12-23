class XvnError(Exception):
    def __init__(self, message, line=1, col=1, source="", filename="<xvn>"):
        super().__init__(message)
        self.message, self.line, self.col = message, line, col
        self.source, self.filename = source, filename
    def format(self):
        lines = self.source.splitlines()
        out = [f"{self.filename}:{self.line}:{self.col}: error: {self.message}"]
        if 1 <= self.line <= len(lines):
            out.append(lines[self.line-1])
            out.append(" "*(self.col-1) + "^")
        return "\n".join(out)
    __str__ = format

class ReturnSignal(Exception):
    def __init__(self, value): self.value = value
class BreakSignal(Exception): pass
class ContinueSignal(Exception): pass
class ThrowSignal(Exception):
    def __init__(self, value, line=1, col=1, filename="<xvn>"):
        self.value, self.line, self.col, self.filename = value, line, col, filename
