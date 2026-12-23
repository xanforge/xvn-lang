"""Stage 1: bytecode compiler + stack VM for Xvn.

Full language: variables/const, numbers/strings/bools/null/bytes, lists/maps,
arithmetic, logic, ternary, interpolation, if/elif/else, while/for-in,
break/continue, functions/closures/recursion, classes/inheritance/this/super,
try/catch/throw, match, import (builtin + .xvn files), member/index access +
host methods, type annotations (checked at store/param).
Locals use numbered slots; closures capture enclosing slot arrays (upvalues).
"""
from dataclasses import dataclass, field
from . import ast_nodes as A
from .errors import XvnError
from .interpreter import Interpreter, stringify, truthy, type_name, check_type, XvnInstance, XvnFunction, XvnClass, Namespace
from .errors import ThrowSignal

class CompileError(XvnError): pass

@dataclass
class Code:
    name: str = "<main>"; params: list = field(default_factory=list)
    param_types: list = field(default_factory=list); return_type: str = ""
    consts: list = field(default_factory=list); code: list = field(default_factory=list)
    nlocals: int = 0; local_types: dict = field(default_factory=dict)


class Compiler:
    def __init__(self, name="<main>", params=(), param_types=(), return_type="", parent=None):
        self.code = Code(name, list(params), list(param_types), return_type)
        self.parent = parent
        self.scopes = [{}]  # name -> (slot, is_const); nested blocks share function slots
        self.loops = []
        for i, p in enumerate(params):
            slot = self.declare(p)
            if i < len(self.code.param_types) and self.code.param_types[i]:
                self.code.local_types[slot] = self.code.param_types[i]
    def declare(self, name, const=False):
        slot = self.code.nlocals; self.code.nlocals += 1
        self.scopes[-1][name] = (slot, const)
        return slot
    def resolve(self, name):
        for scope in reversed(self.scopes):
            if name in scope: return ("local", scope[name][0], scope[name][1])
        depth, parent = 1, self.parent
        while parent is not None:
            for scope in reversed(parent.scopes):
                if name in scope: return ("upvalue", depth, scope[name][0], scope[name][1])
            depth += 1; parent = parent.parent
        return ("global", name)
    def emit(self, op, arg=None):
        self.code.code.append([op, arg]); return len(self.code.code)-1
    def const(self, v):
        self.code.consts.append(v); return len(self.code.consts)-1
    def patch(self, idx, target=None):
        self.code.code[idx][1] = len(self.code.code) if target is None else target
    def compile_program(self, program):
        for stmt in program.body: self.stmt(stmt)
        self.emit("LOAD_CONST", self.const(None)); self.emit("RETURN")
        return self.code
    def block(self, body):
        self.scopes.append({})
        for stmt in body: self.stmt(stmt)
        self.scopes.pop()
    def stmt(self, n):
        t = type(n).__name__
        if t == "Let":
            slot = self.declare(n.name, const=n.const)
            if n.type_ann: self.code.local_types[slot] = n.type_ann
            self.emit("NEW_CELL", slot)
            if n.value is not None: self.expr(n.value)
            else: self.emit("LOAD_CONST", self.const(None))
            self.emit("STORE_LOCAL", slot)
        elif t == "FnDecl":
            slot = self.declare(n.name)
            self.emit("NEW_CELL", slot)
            self.function(n); self.emit("STORE_LOCAL", slot)
        elif t == "ExprStmt":
            self.expr(n.expr); self.emit("POP")
        elif t == "Return":
            if n.value is not None: self.expr(n.value)
            else: self.emit("LOAD_CONST", self.const(None))
            self.emit("RETURN")
        elif t == "If":
            self.expr(n.cond); jf = self.emit("JUMP_IF_FALSE")
            self.block(n.then); j = self.emit("JUMP"); self.patch(jf)
            self.block(n.otherwise); self.patch(j)
        elif t == "While":
            start = len(self.code.code); self.expr(n.cond); jf = self.emit("JUMP_IF_FALSE")
            self.loops.append({"breaks":[], "continues":[], "continue_target":start})
            self.block(n.body); loop = self.loops.pop()
            self.emit("JUMP", start); self.patch(jf)
            for b in loop["breaks"]: self.patch(b)
        elif t == "ForIn":
            self.expr(n.iterable); self.emit("TO_LIST")
            self.scopes.append({})
            iter_slot = self.declare("$iter"); self.emit("STORE_LOCAL", iter_slot)
            idx_slot = self.declare("$idx"); self.emit("LOAD_CONST", self.const(0)); self.emit("STORE_LOCAL", idx_slot)
            var_slot = self.declare(n.var)
            start = len(self.code.code)
            self.emit("LOAD_LOCAL", idx_slot); self.emit("LOAD_LOCAL", iter_slot); self.emit("LEN")
            self.emit("BINARY", "<"); jf = self.emit("JUMP_IF_FALSE")
            self.emit("LOAD_LOCAL", iter_slot); self.emit("LOAD_LOCAL", idx_slot); self.emit("INDEX")
            self.emit("NEW_CELL", var_slot)
            self.emit("STORE_LOCAL", var_slot)
            self.loops.append({"breaks":[], "continues":[], "continue_target":None})
            self.block(n.body); loop = self.loops.pop()
            inc = len(self.code.code)
            for c in loop["continues"]: self.patch(c, inc)
            self.emit("LOAD_LOCAL", idx_slot); self.emit("LOAD_CONST", self.const(1))
            self.emit("BINARY", "+"); self.emit("STORE_LOCAL", idx_slot)
            self.emit("JUMP", start); self.patch(jf)
            for b in loop["breaks"]: self.patch(b)
            self.scopes.pop()
        elif t == "Break":
            if not self.loops: raise CompileError("break outside loop", n.line, n.col)
            self.loops[-1]["breaks"].append(self.emit("JUMP"))
        elif t == "Continue":
            if not self.loops: raise CompileError("continue outside loop", n.line, n.col)
            target = self.loops[-1]["continue_target"]
            if target is not None: self.emit("JUMP", target)
            else: self.loops[-1]["continues"].append(self.emit("JUMP"))
        elif t == "Block":
            self.block(n.body)
        elif t == "ClassDecl":
            slot = self.declare(n.name)
            self.emit("NEW_CELL", slot)
            if n.superclass: self.expr(A.Var(name=n.superclass, line=n.line, col=n.col))
            else: self.emit("LOAD_CONST", self.const(None))
            for m in n.methods: self.function(m)
            self.emit("BUILD_CLASS", (n.name, tuple(m.name for m in n.methods)))
            self.emit("STORE_LOCAL", slot)
        elif t == "Try":
            setup = self.emit("SETUP_TRY")
            self.block(n.body)
            self.emit("POP_TRY"); j = self.emit("JUMP")
            self.patch(setup)
            self.scopes.append({})
            catch_slot = self.declare(n.catch_var)
            self.emit("NEW_CELL", catch_slot)
            self.emit("STORE_LOCAL", catch_slot)
            for stmt in n.catch_body: self.stmt(stmt)
            self.scopes.pop()
            self.patch(j)
        elif t == "Throw":
            self.expr(n.value); self.emit("THROW")
        elif t == "Import":
            slot = self.declare(n.alias)
            self.emit("NEW_CELL", slot)
            self.emit("IMPORT", (n.path, n.alias)); self.emit("STORE_LOCAL", slot)
        else:
            raise CompileError(f"VM subset: {t} not supported yet (use tree-walker)", n.line, n.col)
    def function(self, n):
        sub = Compiler(getattr(n,"name","") or "<fn>", n.params, getattr(n,"param_types",[]),
                       getattr(n,"return_type",""), parent=self)
        sub.block(n.body)
        sub.emit("LOAD_CONST", sub.const(None)); sub.emit("RETURN")
        self.emit("MAKE_FUNCTION", self.const(sub.code))
    def expr(self, n):
        t = type(n).__name__
        if t == "Literal": self.emit("LOAD_CONST", self.const(n.value))
        elif t == "Interpolated":
            self.emit("LOAD_CONST", self.const(""))
            for part in n.parts:
                if isinstance(part, str): self.emit("LOAD_CONST", self.const(part))
                else: self.expr(part); self.emit("TO_STRING")
                self.emit("BINARY", "+")
        elif t == "ListLit":
            for item in n.items: self.expr(item)
            self.emit("BUILD_LIST", len(n.items))
        elif t == "MapLit":
            for k, v in n.pairs:
                self.emit("LOAD_CONST", self.const(k)); self.expr(v)
            self.emit("BUILD_MAP", len(n.pairs))
        elif t == "Var":
            r = self.resolve(n.name)
            if r[0] == "local": self.emit("LOAD_LOCAL", r[1])
            elif r[0] == "upvalue": self.emit("LOAD_UPVALUE", (r[1], r[2]))
            else: self.emit("LOAD_GLOBAL", r[1])
        elif t == "Binary":
            self.expr(n.left); self.expr(n.right); self.emit("BINARY", n.op)
        elif t == "Logical":
            self.expr(n.left); self.emit("DUP")
            j = self.emit("JUMP_IF_TRUE" if n.op=="or" else "JUMP_IF_FALSE")
            self.emit("POP"); self.expr(n.right); self.patch(j)
        elif t == "Unary":
            self.expr(n.operand); self.emit("UNARY", n.op)
        elif t == "Ternary":
            self.expr(n.cond); jf = self.emit("JUMP_IF_FALSE")
            self.expr(n.then); j = self.emit("JUMP"); self.patch(jf)
            self.expr(n.otherwise); self.patch(j)
        elif t == "This":
            self.emit("LOAD_THIS")
        elif t == "Super":
            self.emit("LOAD_SUPER")
        elif t == "Match":
            self.expr(n.subject)
            self.scopes.append({})
            tmp = self.declare("$match"); self.emit("STORE_LOCAL", tmp)
            ends = []
            for pattern, expr in n.arms:
                if pattern.kind == "lit":
                    self.emit("LOAD_LOCAL", tmp)
                    self.emit("LOAD_CONST", self.const(pattern.value))
                    self.emit("BINARY", "=="); jf = self.emit("JUMP_IF_FALSE")
                    self.expr(expr); ends.append(self.emit("JUMP")); self.patch(jf)
                elif pattern.kind == "bind":
                    self.scopes.append({})
                    slot = self.declare(pattern.value)
                    self.emit("NEW_CELL", slot)
                    self.emit("LOAD_LOCAL", tmp); self.emit("STORE_LOCAL", slot)
                    self.expr(expr); self.scopes.pop()
                    ends.append(self.emit("JUMP"))
                else:
                    self.expr(expr); ends.append(self.emit("JUMP"))
            self.emit("LOAD_CONST", self.const(None))
            for e in ends: self.patch(e)
            self.scopes.pop()
        elif t == "Call":
            if isinstance(n.callee, A.Member) and isinstance(n.callee.obj, A.Super):
                for a in n.args: self.expr(a)
                self.emit("CALL_SUPER", (n.callee.name, len(n.args))); return
            self.expr(n.callee)
            for a in n.args: self.expr(a)
            self.emit("CALL", len(n.args))
        elif t == "Index":
            self.expr(n.obj); self.expr(n.index); self.emit("INDEX")
        elif t == "Member":
            self.expr(n.obj); self.emit("MEMBER", n.name)
        elif t == "FnExpr":
            self.function(n)
        elif t == "Assign":
            if n.op != "=":
                self.expr(n.target); self.expr(n.value); self.emit("BINARY", n.op[0])
            else:
                self.expr(n.value)
            self.emit("DUP")
            target = n.target
            if isinstance(target, A.Var):
                r = self.resolve(target.name)
                if r[0] == "local":
                    if r[2]: self.emit("STORE_CONST", target.name)
                    else: self.emit("STORE_LOCAL", r[1])
                elif r[0] == "upvalue":
                    if r[3]: self.emit("STORE_CONST", target.name)
                    else: self.emit("STORE_UPVALUE", (r[1], r[2]))
                else: self.emit("STORE_GLOBAL", r[1])
            elif isinstance(target, A.Index):
                # stack: value value -> need obj,index,value: rotate via STORE_INDEX_VALUE
                self.expr(target.obj); self.expr(target.index); self.emit("STORE_INDEX")
            elif isinstance(target, A.Member):
                self.expr(target.obj); self.emit("STORE_MEMBER", target.name)
            else: raise CompileError("invalid assignment target", n.line, n.col)
        else:
            raise CompileError(f"VM subset: {t} not supported yet (use tree-walker)", n.line, n.col)

def compile_program(program):
    return Compiler().compile_program(program)

def disassemble(code, indent=0):
    lines = [f"{' '*indent}== {code.name} params={code.params} locals={code.nlocals} =="]
    for i, (op, arg) in enumerate(code.code):
        extra = ""
        if op == "LOAD_CONST":
            v = code.consts[arg]
            extra = f"  ; {v.name if isinstance(v,Code) else repr(v)}"
        lines.append(f"{' '*indent}{i:4} {op:16} {'' if arg is None else arg}{extra}")
    for v in code.consts:
        if isinstance(v, Code): lines.append(disassemble(v, indent+2))
    return "\n".join(lines)

class VMFunction:
    def __init__(self, code, upvalues, this=None, klass=None):
        self.code, self.upvalues, self.this, self.klass = code, upvalues, this, klass
        self.name = code.name
    def bind(self, this, klass): return VMFunction(self.code, self.upvalues, this, klass)
    def __repr__(self): return f"<fn {self.code.name}>"

class VMClass:
    def __init__(self, name, superclass, methods):
        self.name, self.superclass, self.methods = name, superclass, methods
    def find_method(self, name):
        if name in self.methods: return self.methods[name], self
        if self.superclass is not None and hasattr(self.superclass, "find_method"):
            return self.superclass.find_method(name)
        return None, None
    def __repr__(self): return f"<class {self.name}>"

class Frame:
    __slots__ = ("code","ip","slots","stack","upvalues","handlers","this","klass")
    def __init__(self, code, args, upvalues, this=None, klass=None):
        self.code, self.ip, self.stack, self.upvalues = code, 0, [], upvalues
        self.handlers, self.this, self.klass = [], this, klass
        self.slots = [[None] for _ in range(max(code.nlocals, len(args)))]
        for i, a in enumerate(args):
            if i < len(code.param_types): check_type(a, code.param_types[i], code.params[i])
            self.slots[i][0] = a

class VM:
    def __init__(self, output=None, sandbox=False, limits=None):
        self.sandbox=sandbox
        self.host = Interpreter("", "<vm>", output=output, sandbox=sandbox, limits=limits)
        self.host._vm_call = self.call  # host methods may call VM closures back
        self.globals = dict(self.host.globals.vars)
        self.output = self.host.output
    def run(self, code):
        return self.execute(Frame(code, [], []))
    def call(self, callee, args):
        if isinstance(callee, VMFunction):
            if len(args) != len(callee.code.params):
                raise XvnError(f"{callee.code.name} expects {len(callee.code.params)} arguments, got {len(args)}")
            return self.execute(Frame(callee.code, args, callee.upvalues, callee.this, callee.klass))
        if isinstance(callee, VMClass):
            inst = XvnInstance(callee)
            m, klass = callee.find_method("init")
            if m: self.call(m.bind(inst, klass), args)
            elif args: raise XvnError(f"{callee.name} takes no constructor arguments")
            return inst
        if isinstance(callee, (XvnFunction, XvnClass)):
            return self.host.call(callee, args)
        if callable(callee):
            return callee(*args)
        raise XvnError(f"{type_name(callee)} is not callable")
    def import_module(self, path, alias):
        if self.sandbox:
            from .limits import SANDBOX_MODULES
            if path not in SANDBOX_MODULES:
                raise XvnError(f"sandbox: import '{path}' denied")
        from .stdlib import builtin_module
        mod = builtin_module(path, self.host)
        if mod is not None: return mod
        import os
        from .parser import parse
        rel = path if path.endswith(".xvn") else path + ".xvn"
        candidates = [rel, os.path.join(os.path.dirname(__file__), "lib", rel),
                      os.path.join(os.path.expanduser("~/.xvn/lib"), rel)]
        full = next((c for c in candidates if os.path.exists(c)), None)
        if full is None: raise XvnError(f"module not found: {path}")
        with open(full, encoding="utf-8") as f: src = f.read()
        sub = Interpreter(src, full, self.output, os.path.dirname(os.path.abspath(full)), sandbox=self.sandbox, limits=self.host.gov.limits)
        sub.gov = self.host.gov
        sub.run(parse(src, full))
        return Namespace(alias, dict(sub.globals.vars))
    def execute(self, frame):
        while True:
            try:
                return self._execute_inner(frame)
            except ThrowSignal as e:
                if not frame.handlers: raise
                addr, depth = frame.handlers.pop()
                del frame.stack[depth:]; frame.stack.append(e.value); frame.ip = addr
            except XvnError as e:
                if not frame.handlers: raise
                addr, depth = frame.handlers.pop()
                del frame.stack[depth:]; frame.stack.append(e.message); frame.ip = addr
    def _execute_inner(self, frame):
        code = frame.code
        while frame.ip < len(code.code):
            self.host.gov.tick()
            op, arg = code.code[frame.ip]; frame.ip += 1
            st = frame.stack
            if op == "LOAD_CONST": st.append(code.consts[arg])
            elif op == "LOAD_LOCAL": st.append(frame.slots[arg][0])
            elif op == "NEW_CELL": frame.slots[arg] = [None]
            elif op == "STORE_LOCAL":
                v = st.pop(); check_type(v, code.local_types.get(arg,""), "variable")
                frame.slots[arg][0] = v
            elif op == "STORE_CONST":
                st.pop(); raise XvnError(f"cannot reassign const '{arg}'")
            elif op == "LOAD_UPVALUE": st.append(frame.upvalues[arg[0]-1][arg[1]][0])
            elif op == "STORE_UPVALUE": frame.upvalues[arg[0]-1][arg[1]][0] = st.pop()
            elif op == "LOAD_GLOBAL":
                if arg not in self.globals: raise XvnError(f"undefined variable '{arg}'")
                st.append(self.globals[arg])
            elif op == "STORE_GLOBAL":
                if arg not in self.globals:
                    raise XvnError(f"undefined variable '{arg}' (use let to declare)")
                self.globals[arg] = st.pop()
            elif op == "POP": st.pop()
            elif op == "DUP": st.append(st[-1])
            elif op == "TO_STRING": st.append(stringify(st.pop()))
            elif op == "TO_LIST":
                v = st.pop()
                st.append(self.host.gov.check_size(list(v.keys()) if isinstance(v,dict) else list(range(int(v))) if isinstance(v,(int,float)) and int(v) <= self.host.gov.limits.max_list else list(v)))
            elif op == "LEN": st.append(len(st.pop()))
            elif op == "BUILD_LIST":
                items = st[len(st)-arg:] if arg else []; del st[len(st)-arg:]
                st.append(list(items))
            elif op == "BUILD_MAP":
                pairs = st[len(st)-2*arg:] if arg else []; del st[len(st)-2*arg:]
                st.append({pairs[i]: pairs[i+1] for i in range(0, len(pairs), 2)})
            elif op == "INDEX":
                idx, obj = st.pop(), st.pop()
                try:
                    st.append(obj.get(idx) if isinstance(obj,dict) else obj[idx])
                except Exception:
                    raise XvnError(f"index {stringify(idx)} out of range / invalid")
            elif op == "MEMBER":
                st.append(self.host.get_member(st.pop(), arg, None))
            elif op == "STORE_INDEX":
                idx, obj, v = st.pop(), st.pop(), st.pop(); obj[idx] = v
            elif op == "STORE_MEMBER":
                obj, v = st.pop(), st.pop()
                if isinstance(obj, dict): obj[arg] = v
                elif isinstance(obj, XvnInstance): obj.fields[arg] = v
                else: raise XvnError(f"cannot set member on {type_name(obj)}")
            elif op == "BUILD_CLASS":
                name, method_names = arg
                fns = st[len(st)-len(method_names):] if method_names else []
                del st[len(st)-len(method_names):]
                superclass = st.pop()
                st.append(VMClass(name, superclass, dict(zip(method_names, fns))))
            elif op == "SETUP_TRY": frame.handlers.append((arg, len(st)))
            elif op == "POP_TRY": frame.handlers.pop()
            elif op == "THROW": raise ThrowSignal(st.pop())
            elif op == "IMPORT": st.append(self.import_module(arg[0], arg[1]))
            elif op == "LOAD_THIS":
                if frame.this is None: raise XvnError("'this' used outside a method")
                st.append(frame.this)
            elif op == "LOAD_SUPER":
                if frame.klass is None or frame.klass.superclass is None:
                    raise XvnError("'super' used outside a subclass method")
                st.append(frame.klass.superclass)
            elif op == "CALL_SUPER":
                name, argc = arg
                args = st[len(st)-argc:] if argc else []; del st[len(st)-argc:]
                if frame.klass is None or frame.klass.superclass is None:
                    raise XvnError("'super' used outside a subclass method")
                m, klass = frame.klass.superclass.find_method(name)
                if not m: raise XvnError(f"superclass has no method '{name}'")
                st.append(self.call(m.bind(frame.this, klass), list(args)))
            elif op == "UNARY":
                v = st.pop()
                if arg == "-" and (not isinstance(v,(int,float)) or isinstance(v,bool)):
                    raise XvnError("cannot negate non-number")
                st.append(-v if arg=="-" else not truthy(v))
            elif op == "BINARY":
                r, l = st.pop(), st.pop()
                try:
                    st.append(self.binary(arg, l, r))
                except XvnError:
                    raise
                except Exception as e:
                    raise XvnError(f"invalid operation {type_name(l)} {arg} {type_name(r)}: {e}")
            elif op == "JUMP": frame.ip = arg
            elif op == "JUMP_IF_FALSE":
                if not truthy(st.pop()): frame.ip = arg
            elif op == "JUMP_IF_TRUE":
                if truthy(st.pop()): frame.ip = arg
            elif op == "MAKE_FUNCTION":
                sub = code.consts[arg]
                # capture chain: snapshot of current cell refs + current upvalues,
                # so a fresh cell next loop iteration does not leak into old closures
                st.append(VMFunction(sub, [list(frame.slots)] + list(frame.upvalues)))
            elif op == "CALL":
                args = st[len(st)-arg:] if arg else []; del st[len(st)-arg:]
                callee = st.pop(); st.append(self.call(callee, list(args)))
            elif op == "RETURN":
                v = st.pop() if st else None
                check_type(v, code.return_type, "return value")
                return v
            else: raise XvnError(f"unknown opcode {op}")
        return None
    def binary(self, op, l, r):
        gov = self.host.gov
        if op == "+":
            if isinstance(l,bytes) and isinstance(r,bytes): return gov.check_size(l+r)
            if isinstance(l,str) or isinstance(r,str): return gov.check_size(stringify(l)+stringify(r))
            return gov.check_size(l+r)
        if op == "-": return gov.check_size(l-r)
        if op == "*":
            if isinstance(l,(str,list,bytes)) and isinstance(r,int) and len(l)*max(r,0) > gov.limits.max_list:
                raise XvnError("resource limit: repeat result too large")
            if isinstance(r,(str,list,bytes)) and isinstance(l,int) and len(r)*max(l,0) > gov.limits.max_list:
                raise XvnError("resource limit: repeat result too large")
            return gov.check_size(l*r)
        if op == "/":
            if r == 0: raise XvnError("division by zero")
            q = l/r
            return int(q) if isinstance(l,int) and isinstance(r,int) and q.is_integer() else q
        if op == "%":
            if r == 0: raise XvnError("modulo by zero")
            return l%r
        if op == "**":
            gov.check_pow(l, r); return gov.check_size(l**r)
        if op == "==": return l==r
        if op == "!=": return l!=r
        if op == "<": return l<r
        if op == "<=": return l<=r
        if op == ">": return l>r
        if op == ">=": return l>=r
        raise XvnError(f"unknown operator {op}")
