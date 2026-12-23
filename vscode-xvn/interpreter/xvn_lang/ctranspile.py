"""Stage 3: transpile an Xvn subset to C.

Subset: int/string/list-of-int values with type inference (+ annotations),
functions (int/string/list returns), let/const, arithmetic/comparison/logic,
string concat + interpolation + equality, list literals/index/push/len,
if/elif/else, while, for-in-range and for-in-list, return, break/continue,
print(int|string|list), recursion. Classes/maps/closures/match/try/import
raise CompileError honestly instead of emitting wrong C.
"""
from . import ast_nodes as A
from .bytecode import CompileError

HEADER = r'''
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdbool.h>
#include <stdarg.h>
static char* xvn_concat(const char* a, const char* b) {
    char* r = malloc(strlen(a) + strlen(b) + 1);
    strcpy(r, a); strcat(r, b); return r;
}
static char* xvn_str_int(long long v) {
    char buf[32]; snprintf(buf, sizeof buf, "%lld", v);
    char* r = malloc(strlen(buf) + 1); strcpy(r, buf); return r;
}
typedef struct { long long* data; long long len; long long cap; } XvnList;
static XvnList* xvn_list_new(void) {
    XvnList* l = malloc(sizeof(XvnList));
    l->cap = 8; l->len = 0; l->data = malloc(sizeof(long long) * l->cap);
    return l;
}
static XvnList* xvn_list_push(XvnList* l, long long v) {
    if (l->len == l->cap) { l->cap *= 2; l->data = realloc(l->data, sizeof(long long) * l->cap); }
    l->data[l->len++] = v; return l;
}
static XvnList* xvn_list_of(long long n, ...) {
    XvnList* l = xvn_list_new(); va_list ap; va_start(ap, n);
    for (long long i = 0; i < n; i++) xvn_list_push(l, va_arg(ap, long long));
    va_end(ap); return l;
}
static void xvn_print_list(XvnList* l) {
    printf("[");
    for (long long i = 0; i < l->len; i++) printf("%s%lld", i ? ", " : "", l->data[i]);
    printf("]\n");
}
'''

C_TYPE = {"int": "long long", "number": "long long", "bool": "long long",
          "string": "char*", "list": "XvnList*", "void": "void"}


class CTranspiler:
    def __init__(self):
        self.functions = []; self.main = []
        self.fn_sigs = {}
        self.scopes = [{}]

    def transpile(self, program):
        for stmt in program.body:
            if isinstance(stmt, A.FnDecl):
                ptypes = [t or "int" for t in (stmt.param_types + [""] * len(stmt.params))[:len(stmt.params)]]
                self.fn_sigs[stmt.name] = (ptypes, stmt.return_type or self._infer_return(stmt, ptypes))
        for stmt in program.body:
            if isinstance(stmt, A.FnDecl):
                self.functions.append(self.fn(stmt))
            else:
                self.main.append(self.stmt(stmt, 1))
        out = [HEADER.strip(), ""]
        for name, (ptypes, rtype) in self.fn_sigs.items():
            params = ", ".join(C_TYPE[t] for t in ptypes) or "void"
            out.append(f"{C_TYPE[rtype]} {name}({params});")
        out.append("")
        out += self.functions
        out.append("int main(void) {")
        out += self.main
        out.append("    return 0;")
        out.append("}")
        return "\n".join(out) + "\n"

    def _infer_return(self, fn, ptypes):
        self.scopes.append(dict(zip(fn.params, ptypes)))
        rtype = "int"
        def walk(body):
            nonlocal rtype
            for s in body:
                if isinstance(s, A.Let) and s.value is not None:
                    self.scopes[-1][s.name] = s.type_ann or self.type_of(s.value)
                if isinstance(s, A.Return) and s.value is not None:
                    try: rtype = self.type_of(s.value)
                    except CompileError: pass
                for attr in ("then", "otherwise", "body"):
                    sub = getattr(s, attr, None)
                    if isinstance(sub, list): walk(sub)
        walk(fn.body)
        self.scopes.pop()
        return rtype

    def lookup(self, name):
        for scope in reversed(self.scopes):
            if name in scope: return scope[name]
        return "int"

    def type_of(self, n):
        t = type(n).__name__
        if t == "Literal":
            return "string" if isinstance(n.value, str) else "int"
        if t == "Interpolated": return "string"
        if t == "ListLit": return "list"
        if t == "Var": return self.lookup(n.name)
        if t == "Binary":
            if n.op == "+" and "string" in (self.type_of(n.left), self.type_of(n.right)):
                return "string"
            return "int"
        if t == "Call":
            if isinstance(n.callee, A.Var):
                if n.callee.name == "str": return "string"
                if n.callee.name in self.fn_sigs: return self.fn_sigs[n.callee.name][1]
            return "int"
        if t == "Ternary": return self.type_of(n.then)
        if t == "Assign": return self.type_of(n.value)
        return "int"

    def fn(self, n):
        ptypes, rtype = self.fn_sigs[n.name]
        params = ", ".join(f"{C_TYPE[t]} {p}" for p, t in zip(n.params, ptypes)) or "void"
        self.scopes.append(dict(zip(n.params, ptypes)))
        lines = [f"{C_TYPE[rtype]} {n.name}({params}) {{"]
        for stmt in n.body: lines.append(self.stmt(stmt, 1))
        default = {"int": "0", "string": '""', "list": "xvn_list_new()"}[rtype]
        lines.append(f"    return {default};")
        lines.append("}")
        lines.append("")
        self.scopes.pop()
        return "\n".join(lines)

    def block(self, body, indent):
        self.scopes.append({})
        out = "\n".join(self.stmt(s, indent) for s in body)
        self.scopes.pop()
        return out

    def stmt(self, n, indent):
        pad = "    " * indent; t = type(n).__name__
        if t == "Let":
            vtype = n.type_ann or (self.type_of(n.value) if n.value is not None else "int")
            self.scopes[-1][n.name] = vtype
            init = self.expr(n.value) if n.value is not None else {"int": "0", "string": '""', "list": "xvn_list_new()"}[vtype]
            return f"{pad}{C_TYPE[vtype]} {n.name} = {init};"
        if t == "Return":
            return f"{pad}return {self.expr(n.value) if n.value is not None else '0'};"
        if t == "ExprStmt":
            e = n.expr
            if isinstance(e, A.Call) and isinstance(e.callee, A.Var) and e.callee.name == "print":
                parts = []
                for arg in e.args:
                    at = self.type_of(arg)
                    if at == "string": parts.append(f'{pad}printf("%s\\n", {self.expr(arg)});')
                    elif at == "list": parts.append(f"{pad}xvn_print_list({self.expr(arg)});")
                    else: parts.append(f'{pad}printf("%lld\\n", (long long)({self.expr(arg)}));')
                return "\n".join(parts)
            return f"{pad}{self.expr(e)};"
        if t == "If":
            s = f"{pad}if ({self.expr(n.cond)}) {{\n{self.block(n.then, indent+1)}\n{pad}}}"
            if n.otherwise:
                if len(n.otherwise) == 1 and isinstance(n.otherwise[0], A.If):
                    s += f" else {self.stmt(n.otherwise[0], indent).strip()}"
                else:
                    s += f" else {{\n{self.block(n.otherwise, indent+1)}\n{pad}}}"
            return s
        if t == "While":
            return f"{pad}while ({self.expr(n.cond)}) {{\n{self.block(n.body, indent+1)}\n{pad}}}"
        if t == "ForIn":
            it = n.iterable
            self.scopes.append({n.var: "int"})
            body = "\n".join(self.stmt(s, indent + 1) for s in n.body)
            self.scopes.pop()
            if isinstance(it, A.Call) and isinstance(it.callee, A.Var) and it.callee.name == "range":
                lo = self.expr(it.args[0]) if len(it.args) > 1 else "0"
                hi = self.expr(it.args[1]) if len(it.args) > 1 else self.expr(it.args[0])
                return (f"{pad}for (long long {n.var} = {lo}; {n.var} < {hi}; {n.var}++) {{\n"
                        f"{body}\n{pad}}}")
            if self.type_of(it) == "list":
                lst = self.expr(it)
                return (f"{pad}{{ XvnList* _it = {lst};\n"
                        f"{pad}for (long long _i = 0; _i < _it->len; _i++) {{\n"
                        f"{pad}    long long {n.var} = _it->data[_i];\n{body}\n{pad}}} }}")
            raise CompileError("C subset: for-in only over range() or int list", n.line, n.col)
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
                return '"' + n.value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
            return str(int(n.value))
        if t == "Interpolated":
            parts = []
            for part in n.parts:
                if isinstance(part, str):
                    if part: parts.append(self.expr(A.Literal(value=part)))
                elif self.type_of(part) == "string":
                    parts.append(self.expr(part))
                else:
                    parts.append(f"xvn_str_int({self.expr(part)})")
            if not parts: return '""'
            out = parts[0]
            for p in parts[1:]: out = f"xvn_concat({out}, {p})"
            return out
        if t == "ListLit":
            items = ", ".join(self.expr(i) for i in n.items)
            return f"xvn_list_of({len(n.items)}" + (f", {items}" if items else "") + ")"
        if t == "Var": return n.name
        if t == "Binary":
            lt, rt = self.type_of(n.left), self.type_of(n.right)
            if n.op == "+" and "string" in (lt, rt):
                l = self.expr(n.left) if lt == "string" else f"xvn_str_int({self.expr(n.left)})"
                r = self.expr(n.right) if rt == "string" else f"xvn_str_int({self.expr(n.right)})"
                return f"xvn_concat({l}, {r})"
            if n.op in ("==", "!=") and lt == "string" and rt == "string":
                cmp_ = f"(strcmp({self.expr(n.left)}, {self.expr(n.right)}) == 0)"
                return cmp_ if n.op == "==" else f"(!{cmp_})"
            if n.op == "**": raise CompileError("C subset: ** not supported", n.line, n.col)
            return f"({self.expr(n.left)} {n.op} {self.expr(n.right)})"
        if t == "Logical":
            op = "||" if n.op == "or" else "&&"
            return f"({self.expr(n.left)} {op} {self.expr(n.right)})"
        if t == "Unary":
            return f"({'-' if n.op == '-' else '!'}{self.expr(n.operand)})"
        if t == "Ternary":
            return f"({self.expr(n.cond)} ? {self.expr(n.then)} : {self.expr(n.otherwise)})"
        if t == "Index":
            if self.type_of(n.obj) == "list":
                return f"({self.expr(n.obj)}->data[{self.expr(n.index)}])"
            raise CompileError("C subset: index only on int lists", n.line, n.col)
        if t == "Member":
            if n.name in ("length", "len"):
                if self.type_of(n.obj) == "list": return f"({self.expr(n.obj)}->len)"
                if self.type_of(n.obj) == "string": return f"((long long)strlen({self.expr(n.obj)}))"
            raise CompileError(f"C subset: member .{n.name} not supported", n.line, n.col)
        if t == "Call":
            if isinstance(n.callee, A.Member) and n.callee.name == "push" \
                    and self.type_of(n.callee.obj) == "list":
                return f"xvn_list_push({self.expr(n.callee.obj)}, {self.expr(n.args[0])})"
            if not isinstance(n.callee, A.Var):
                raise CompileError("C subset: only named function calls", n.line, n.col)
            name = n.callee.name
            if name == "len":
                arg = n.args[0]
                if self.type_of(arg) == "list": return f"({self.expr(arg)}->len)"
                return f"((long long)strlen({self.expr(arg)}))"
            if name == "str":
                arg = n.args[0]
                return self.expr(arg) if self.type_of(arg) == "string" else f"xvn_str_int({self.expr(arg)})"
            if name == "abs": return f"llabs({self.expr(n.args[0])})"
            return f"{name}({', '.join(self.expr(a) for a in n.args)})"
        if t == "Assign":
            if isinstance(n.target, A.Index) and self.type_of(n.target.obj) == "list":
                return (f"({self.expr(n.target.obj)}->data[{self.expr(n.target.index)}] "
                        f"{n.op} {self.expr(n.value)})")
            if not isinstance(n.target, A.Var):
                raise CompileError("C subset: only variable/list-index assignment", n.line, n.col)
            if n.op == "+=" and self.lookup(n.target.name) == "string":
                return f"({n.target.name} = xvn_concat({n.target.name}, {self.expr(n.value)}))"
            return f"({n.target.name} {n.op} {self.expr(n.value)})"
        raise CompileError(f"C subset: {t} not supported", n.line, n.col)


def transpile(program):
    return CTranspiler().transpile(program)
