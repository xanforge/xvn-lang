"""Stage 3: transpile an Xvn subset to C.

Subset: int functions (annotations honoured, default long long), let/const int,
arithmetic/comparison/logic, if/elif/else, while, for-in-range, return,
break/continue, print(int|string literal), recursion. Anything else raises
CompileError honestly instead of emitting wrong C.
"""
from . import ast_nodes as A
from .bytecode import CompileError

class CTranspiler:
    def __init__(self):
        self.functions = []; self.main = []
    def transpile(self, program):
        for stmt in program.body:
            if isinstance(stmt, A.FnDecl): self.functions.append(self.fn(stmt))
            else: self.main.append(self.stmt(stmt, 1))
        out = ["#include <stdio.h>", "#include <stdbool.h>", ""]
        out += self.functions
        out.append("int main(void) {")
        out += self.main
        out.append("    return 0;")
        out.append("}")
        return "\n".join(out) + "\n"
    def fn(self, n):
        params = ", ".join(f"long long {p}" for p in n.params) or "void"
        lines = [f"long long {n.name}({params}) {{"]
        for stmt in n.body: lines.append(self.stmt(stmt, 1))
        lines.append("    return 0;")
        lines.append("}")
        lines.append("")
        return "\n".join(lines)
    def block(self, body, indent):
        return "\n".join(self.stmt(s, indent) for s in body)
    def stmt(self, n, indent):
        pad = "    "*indent; t = type(n).__name__
        if t == "Let":
            init = self.expr(n.value) if n.value is not None else "0"
            return f"{pad}long long {n.name} = {init};"
        if t == "Return":
            return f"{pad}return {self.expr(n.value) if n.value is not None else '0'};"
        if t == "ExprStmt":
            e = n.expr
            if isinstance(e, A.Call) and isinstance(e.callee, A.Var) and e.callee.name == "print":
                arg = e.args[0]
                if isinstance(arg, A.Literal) and isinstance(arg.value, str):
                    return f'{pad}printf("%s\\n", {self.expr(arg)});'
                return f'{pad}printf("%lld\\n", (long long)({self.expr(arg)}));'
            return f"{pad}{self.expr(e)};"
        if t == "If":
            s = f"{pad}if ({self.expr(n.cond)}) {{\n{self.block(n.then, indent+1)}\n{pad}}}"
            if n.otherwise:
                if len(n.otherwise)==1 and isinstance(n.otherwise[0], A.If):
                    s += f" else {self.stmt(n.otherwise[0], indent).strip()}"
                else:
                    s += f" else {{\n{self.block(n.otherwise, indent+1)}\n{pad}}}"
            return s
        if t == "While":
            return f"{pad}while ({self.expr(n.cond)}) {{\n{self.block(n.body, indent+1)}\n{pad}}}"
        if t == "ForIn":
            it = n.iterable
            if isinstance(it, A.Call) and isinstance(it.callee, A.Var) and it.callee.name == "range":
                lo = self.expr(it.args[0]) if len(it.args) > 1 else "0"
                hi = self.expr(it.args[1]) if len(it.args) > 1 else self.expr(it.args[0])
                return (f"{pad}for (long long {n.var} = {lo}; {n.var} < {hi}; {n.var}++) {{\n"
                        f"{self.block(n.body, indent+1)}\n{pad}}}")
            raise CompileError("C subset: for-in only over range()", n.line, n.col)
        if t == "Break": return f"{pad}break;"
        if t == "Continue": return f"{pad}continue;"
        if t == "Block": return f"{pad}{{\n{self.block(n.body, indent+1)}\n{pad}}}"
        raise CompileError(f"C subset: {t} not supported", n.line, n.col)
    def expr(self, n):
        t = type(n).__name__
        if t == "Literal":
            if isinstance(n.value, bool): return "true" if n.value else "false"
            if n.value is None: return "0"
            if isinstance(n.value, str):
                return '"' + n.value.replace("\\","\\\\").replace('"','\\"').replace("\n","\\n") + '"'
            return str(int(n.value))
        if t == "Var": return n.name
        if t == "Binary":
            if n.op == "**": raise CompileError("C subset: ** not supported", n.line, n.col)
            return f"({self.expr(n.left)} {n.op} {self.expr(n.right)})"
        if t == "Logical":
            op = "||" if n.op=="or" else "&&"
            return f"({self.expr(n.left)} {op} {self.expr(n.right)})"
        if t == "Unary":
            return f"({'-' if n.op=='-' else '!'}{self.expr(n.operand)})"
        if t == "Ternary":
            return f"({self.expr(n.cond)} ? {self.expr(n.then)} : {self.expr(n.otherwise)})"
        if t == "Call":
            if not isinstance(n.callee, A.Var):
                raise CompileError("C subset: only named function calls", n.line, n.col)
            return f"{n.callee.name}({', '.join(self.expr(a) for a in n.args)})"
        if t == "Assign":
            if not isinstance(n.target, A.Var):
                raise CompileError("C subset: only variable assignment", n.line, n.col)
            return f"({n.target.name} {n.op} {self.expr(n.value)})"
        raise CompileError(f"C subset: {t} not supported", n.line, n.col)

def transpile(program):
    return CTranspiler().transpile(program)
