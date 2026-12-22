from .lexer import Lexer
from .errors import XvnError
from . import ast_nodes as A

class Parser:
    def __init__(self, source, filename="<xvn>"):
        self.source, self.filename = source, filename
        self.toks = Lexer(source, filename).tokenize(); self.pos = 0
    def peek(self): return self.toks[self.pos]
    def prev(self): return self.toks[self.pos-1]
    def advance(self):
        t = self.toks[self.pos]
        if t.type != "EOF": self.pos += 1
        return t
    def check(self, value): return self.peek().value == value and self.peek().type in ("SYM","KW")
    def match(self, *values):
        if self.peek().value in values and self.peek().type in ("SYM","KW"):
            self.advance(); return True
        return False
    def expect(self, value, msg=None):
        if self.check(value): return self.advance()
        t = self.peek(); self.err(msg or f"expected '{value}', got {t.value!r}", t)
    def expect_ident(self, msg="expected name"):
        t = self.peek()
        if t.type == "IDENT": return self.advance()
        self.err(msg, t)
    def err(self, msg, tok=None):
        t = tok or self.peek()
        raise XvnError(msg, t.line, t.col, self.source, self.filename)
    def node(self, cls, tok, **kw): return cls(line=tok.line, col=tok.col, **kw)

    def parse(self):
        body = []
        while self.peek().type != "EOF":
            if self.match(";"): continue
            body.append(self.statement())
        return A.Program(body=body)
    def block(self):
        self.expect("{"); body = []
        while not self.check("}"):
            if self.peek().type == "EOF": self.err("unterminated block, expected '}'")
            if self.match(";"): continue
            body.append(self.statement())
        self.expect("}"); return body
    def statement(self):
        t = self.peek()
        if t.type == "KW":
            kw = t.value
            if kw in ("let","const"):
                self.advance(); name = self.expect_ident("expected variable name")
                type_ann = ""
                if self.match(":"): type_ann = self.expect_ident("expected type").value
                value = None
                if self.match("="): value = self.expression()
                self.match(";")
                return self.node(A.Let, t, name=name.value, value=value, const=(kw=="const"), type_ann=type_ann)
            if kw == "fn" and self.toks[self.pos+1].type == "IDENT":
                self.advance(); name = self.advance(); params, body, ptypes, rtype = self.fn_rest()
                return self.node(A.FnDecl, t, name=name.value, params=params, body=body, param_types=ptypes, return_type=rtype)
            if kw == "class": return self.class_decl()
            if kw == "if":
                self.advance(); self.expect("("); cond = self.expression(); self.expect(")")
                then = self.block(); otherwise = []
                if self.check("elif"):
                    otherwise = [self.statement_elif()]
                elif self.match("else"):
                    otherwise = [self.statement()] if self.check("if") else self.block()
                return self.node(A.If, t, cond=cond, then=then, otherwise=otherwise)
            if kw == "while":
                self.advance(); self.expect("("); cond = self.expression(); self.expect(")")
                return self.node(A.While, t, cond=cond, body=self.block())
            if kw == "for":
                self.advance(); var = self.expect_ident("expected loop variable")
                self.expect("in"); iterable = self.expression()
                return self.node(A.ForIn, t, var=var.value, iterable=iterable, body=self.block())
            if kw == "return":
                self.advance()
                value = None if self.check(";") or self.check("}") or self.peek().type=="EOF" else self.expression()
                self.match(";"); return self.node(A.Return, t, value=value)
            if kw == "break": self.advance(); self.match(";"); return self.node(A.Break, t)
            if kw == "continue": self.advance(); self.match(";"); return self.node(A.Continue, t)
            if kw == "try":
                self.advance(); body = self.block();
                if not self.match("catch"): self.expect("except")
                self.expect("("); var = self.expect_ident(); self.expect(")")
                return self.node(A.Try, t, body=body, catch_var=var.value, catch_body=self.block())
            if kw == "throw":
                self.advance(); v = self.expression(); self.match(";")
                return self.node(A.Throw, t, value=v)
            if kw == "import":
                self.advance()
                if self.peek().type == "STRING":
                    parts = self.advance().value
                    path = "".join(p[1] for p in parts if p[0]=="lit")
                else:
                    path = self.expect_ident("expected module name").value
                alias = path.split("/")[-1].replace(".xvn","")
                if self.match("as"): alias = self.expect_ident().value
                self.match(";"); return self.node(A.Import, t, path=path, alias=alias)
        if self.check("{"):
            return self.node(A.Block, t, body=self.block())
        expr = self.expression(); self.match(";")
        return self.node(A.ExprStmt, t, expr=expr)
    def statement_elif(self):
        t = self.expect("elif"); self.expect("("); cond = self.expression(); self.expect(")")
        then = self.block(); otherwise = []
        if self.check("elif"): otherwise = [self.statement_elif()]
        elif self.match("else"): otherwise = [self.statement()] if self.check("if") else self.block()
        return self.node(A.If, t, cond=cond, then=then, otherwise=otherwise)
    def class_decl(self):
        t = self.expect("class"); name = self.expect_ident("expected class name")
        superclass = None
        if self.match("extends"): superclass = self.expect_ident("expected superclass").value
        self.expect("{"); methods = []
        while not self.check("}"):
            if self.peek().type == "EOF": self.err("unterminated class body")
            self.match("fn")
            m = self.expect_ident("expected method name")
            params, body, ptypes, rtype = self.fn_rest()
            methods.append(self.node(A.FnDecl, m, name=m.value, params=params, body=body, param_types=ptypes, return_type=rtype))
        self.expect("}")
        return self.node(A.ClassDecl, t, name=name.value, superclass=superclass, methods=methods)
    def fn_rest(self):
        self.expect("("); params = []; ptypes = []
        if not self.check(")"):
            while True:
                params.append(self.expect_ident("expected parameter").value)
                ptypes.append(self.expect_ident("expected type").value if self.match(":") else "")
                if not self.match(","): break
        self.expect(")")
        rtype = ""
        if self.match("-"):
            self.expect(">"); rtype = self.expect_ident("expected return type").value
        return params, self.block(), ptypes, rtype
    # expressions
    def expression(self): return self.pipe()
    def pipe(self):
        left = self.ternary()
        while self.check("|>"):
            t = self.advance(); right = self.ternary()
            # value |> f  == f(value); value |> f(a) == f(value, a)
            if isinstance(right, A.Call):
                right.args.insert(0, left); left = right
            else:
                left = self.node(A.Call, t, callee=right, args=[left])
        return left
    def ternary(self):
        cond = self.logic_or()
        if self.check("?"):
            t = self.advance(); then = self.expression(); self.expect(":")
            return self.node(A.Ternary, t, cond=cond, then=then, otherwise=self.ternary())
        return cond
    def logic_or(self):
        left = self.logic_and()
        while self.peek().value in ("or","||"):
            t = self.advance(); left = self.node(A.Logical, t, op="or", left=left, right=self.logic_and())
        return left
    def logic_and(self):
        left = self.equality()
        while self.peek().value in ("and","&&"):
            t = self.advance(); left = self.node(A.Logical, t, op="and", left=left, right=self.equality())
        return left
    def _bin(self, sub, ops):
        left = sub()
        while self.peek().value in ops and self.peek().type == "SYM":
            t = self.advance(); left = self.node(A.Binary, t, op=t.value, left=left, right=sub())
        return left
    def equality(self): return self._bin(self.comparison, ("==","!="))
    def comparison(self): return self._bin(self.additive, ("<","<=",">",">="))
    def additive(self): return self._bin(self.multiplicative, ("+","-"))
    def multiplicative(self): return self._bin(self.power, ("*","/","%"))
    def power(self):
        left = self.unary()
        if self.check("**"):
            t = self.advance(); return self.node(A.Binary, t, op="**", left=left, right=self.power())
        return left
    def unary(self):
        t = self.peek()
        if t.value in ("-","!","not"):
            self.advance(); return self.node(A.Unary, t, op=t.value, operand=self.unary())
        return self.postfix()
    def postfix(self):
        expr = self.primary()
        while True:
            t = self.peek()
            if self.match("("):
                args = []
                if not self.check(")"):
                    while True:
                        args.append(self.expression())
                        if not self.match(","): break
                self.expect(")"); expr = self.node(A.Call, t, callee=expr, args=args)
            elif self.match("["):
                idx = self.expression(); self.expect("]")
                expr = self.node(A.Index, t, obj=expr, index=idx)
            elif self.match("."):
                name = self.expect_ident("expected member name")
                expr = self.node(A.Member, t, obj=expr, name=name.value)
            elif t.value in ("=","+=","-=","*=","/="):
                self.advance(); value = self.expression()
                expr = self.node(A.Assign, t, target=expr, value=value, op=t.value)
            else: break
        return expr
    def primary(self):
        t = self.peek()
        if t.type == "NUMBER": self.advance(); return self.node(A.Literal, t, value=t.value)
        if t.type == "STRING":
            self.advance()
            if all(p[0]=="lit" for p in t.value):
                return self.node(A.Literal, t, value="".join(p[1] for p in t.value))
            parts = []
            for kind, val in t.value:
                if kind == "lit": parts.append(val)
                else: parts.append(Parser(val, self.filename).expression())
            return self.node(A.Interpolated, t, parts=parts)
        if t.type == "IDENT": self.advance(); return self.node(A.Var, t, name=t.value)
        if t.type == "KW":
            if t.value == "true": self.advance(); return self.node(A.Literal, t, value=True)
            if t.value == "false": self.advance(); return self.node(A.Literal, t, value=False)
            if t.value == "null": self.advance(); return self.node(A.Literal, t, value=None)
            if t.value in ("this","self"): self.advance(); return self.node(A.This, t)
            if t.value == "super": self.advance(); return self.node(A.Super, t)
            if t.value == "fn":
                self.advance(); params, body, ptypes, rtype = self.fn_rest()
                return self.node(A.FnExpr, t, params=params, body=body, param_types=ptypes, return_type=rtype)
            if t.value == "match": return self.match_expr()
            self.err(f"unexpected keyword '{t.value}'", t)
        if self.match("("):
            expr = self.expression(); self.expect(")"); return expr
        if self.check("["):
            self.advance(); items = []
            if not self.check("]"):
                while True:
                    items.append(self.expression())
                    if not self.match(","): break
                    if self.check("]"): break
            self.expect("]"); return self.node(A.ListLit, t, items=items)
        if self.check("{"):
            self.advance(); pairs = []
            if not self.check("}"):
                while True:
                    k = self.peek()
                    if k.type == "STRING":
                        self.advance(); key = "".join(p[1] for p in k.value if p[0]=="lit")
                    elif k.type == "IDENT": key = self.advance().value
                    else: self.err("expected map key", k)
                    self.expect(":"); pairs.append((key, self.expression()))
                    if not self.match(","): break
                    if self.check("}"): break
            self.expect("}"); return self.node(A.MapLit, t, pairs=pairs)
        self.err(f"unexpected token {t.value!r}", t)
    def match_expr(self):
        t = self.expect("match"); subject = self.expression(); self.expect("{"); arms = []
        while not self.check("}"):
            p = self.peek()
            if p.type == "IDENT" and p.value == "_":
                self.advance(); pattern = self.node(A.Pattern, p, kind="wild")
            elif p.type == "IDENT":
                self.advance(); pattern = self.node(A.Pattern, p, kind="bind", value=p.value)
            elif p.type in ("NUMBER","STRING") or p.value in ("true","false","null","-"):
                neg = self.match("-"); lit = self.primary()
                pattern = self.node(A.Pattern, p, kind="lit", value=(-lit.value if neg else lit.value))
            else: self.err("invalid match pattern", p)
            self.expect("=>"); arms.append((pattern, self.expression()))
            self.match(","); self.match(";")
        self.expect("}")
        return self.node(A.Match, t, subject=subject, arms=arms)

def parse(source, filename="<xvn>"):
    try:
        return Parser(source, filename).parse()
    except RecursionError:
        raise XvnError("program nested too deeply (parser recursion limit)",
                       1, 1, source, filename)
