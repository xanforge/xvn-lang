import os, sys
from .errors import XvnError, ReturnSignal, BreakSignal, ContinueSignal, ThrowSignal
from . import ast_nodes as A
from .parser import parse

class LengthInt(int):
    """Length that works as both property (.length) and call (.length())."""
    def __call__(self): return int(self)
def truthy(v): return not (v is None or v is False or v == 0 or v == "")
def stringify(v):
    if v is None: return "null"
    if v is True: return "true"
    if v is False: return "false"
    if isinstance(v, float) and v.is_integer(): return str(int(v))
    if isinstance(v, list): return "[" + ", ".join(stringify(x) for x in v) + "]"
    if isinstance(v, dict): return "{" + ", ".join(f"{k}: {stringify(x)}" for k,x in v.items()) + "}"
    if isinstance(v, bytes): return "b\"" + v.decode("utf-8","replace") + "\""
    if isinstance(v, (XvnFunction, XvnClass)): return repr(v)
    if callable(v) and not isinstance(v, (int, float, str, list, dict, bytes)): return "<function>"
    return str(v)
def type_name(v):
    if v is None: return "null"
    if isinstance(v, bool): return "bool"
    if isinstance(v, (int,float)): return "number"
    if isinstance(v, str): return "string"
    if isinstance(v, bytes): return "bytes"
    if isinstance(v, list): return "list"
    if isinstance(v, dict): return "map"
    if isinstance(v, XvnClass): return "class"
    if isinstance(v, XvnInstance): return v.klass.name
    if callable(v) or isinstance(v, XvnFunction): return "function"
    return type(v).__name__

def check_type(value, ann, what="value"):
    """Runtime check for optional type annotations (shared by interp + VM)."""
    if not ann: return
    ok = {"int": isinstance(value,int) and not isinstance(value,bool),
          "float": isinstance(value,(int,float)) and not isinstance(value,bool),
          "number": isinstance(value,(int,float)) and not isinstance(value,bool),
          "string": isinstance(value,str), "bool": isinstance(value,bool),
          "list": isinstance(value,list), "map": isinstance(value,dict)}.get(ann, True)
    if not ok: raise XvnError(f"type error: {what} annotated {ann}, got {type_name(value)}")

class Environment:
    def __init__(self, parent=None):
        self.vars = {}; self.consts = set(); self.types = {}; self.parent = parent
    def define(self, name, value, const=False, type_ann=""):
        check_type(value, type_ann, name)
        self.vars[name] = value
        if const: self.consts.add(name)
        if type_ann: self.types[name] = type_ann
        elif name in self.types: del self.types[name]
        return value
    def lookup_env(self, name):
        env = self
        while env:
            if name in env.vars: return env
            env = env.parent
        return None
    def get(self, name, node, interp):
        env = self.lookup_env(name)
        if env is None: interp.error(f"undefined variable '{name}'", node)
        return env.vars[name]
    def assign(self, name, value, node, interp):
        env = self.lookup_env(name)
        if env is None: interp.error(f"undefined variable '{name}' (use let to declare)", node)
        if name in env.consts: interp.error(f"cannot reassign const '{name}'", node)
        check_type(value, env.types.get(name, ""), name)
        env.vars[name] = value; return value

class XvnFunction:
    def __init__(self, params, body, closure, name="", this=None, klass=None,
                 param_types=None, return_type="", source="", filename="<xvn>",
                 base_dir=None):
        self.params, self.body, self.closure, self.name = params, body, closure, name
        self.this, self.klass = this, klass
        self.param_types, self.return_type = param_types or [], return_type
        # Origin module: errors/imports inside the body must resolve
        # against the file that defined the function, not the caller.
        self.source, self.filename, self.base_dir = source, filename, base_dir
    def bind(self, this, klass):
        return XvnFunction(self.params, self.body, self.closure, self.name, this, klass,
                           self.param_types, self.return_type,
                           self.source, self.filename, self.base_dir)
    def __repr__(self): return f"<fn {self.name or 'anonymous'}>"

class XvnClass:
    def __init__(self, name, superclass, methods):
        self.name, self.superclass, self.methods = name, superclass, methods
    def find_method(self, name):
        if name in self.methods: return self.methods[name], self
        if self.superclass: return self.superclass.find_method(name)
        return None, None
    def __repr__(self): return f"<class {self.name}>"

class XvnInstance:
    def __init__(self, klass): self.klass = klass; self.fields = {}
    def __repr__(self):
        m, _ = self.klass.find_method("toString")
        return f"<{self.klass.name} {self.fields}>"

class Namespace:
    def __init__(self, name, values): self.name, self.values = name, values
    def __repr__(self): return f"<module {self.name}>"

class Interpreter:
    def __init__(self, source="", filename="<xvn>", output=None, base_dir=None,
                 sandbox=False, limits=None):
        from .limits import Limits, Governor
        self.sandbox = sandbox
        if limits is None and sandbox: limits = Limits.sandbox()
        self.gov = Governor(limits)
        self.gov.filename = filename; self.gov.source = source
        self.source, self.filename = source, filename
        self.output = output if output is not None else []
        self.base_dir = base_dir or os.getcwd()
        self.globals = Environment()
        self.trace_fn = None; self.profile = {}; self._script_args = []
        self._call_depth = 0; self.max_call_depth = self.gov.limits.max_call_depth
        from .stdlib import install_builtins
        install_builtins(self)
        decl = parse("class Error { init(message) { this.message = message; } toString() { return this.message; } }").body[0]
        methods = {m.name: XvnFunction(m.params, m.body, self.globals, m.name) for m in decl.methods}
        self.globals.define("Error", XvnClass("Error", None, methods))
    def error(self, msg, node=None):
        raise XvnError(msg, getattr(node,"line",1), getattr(node,"col",1), self.source, self.filename)
    def run(self, program, env=None):
        env = env or self.globals; result = None
        for stmt in program.body: result = self.exec(stmt, env)
        return result
    def run_source(self, source, filename="<xvn>"):
        old_s, old_f = self.source, self.filename
        self.source, self.filename = source, filename
        try: return self.run(parse(source, filename))
        finally: self.source, self.filename = old_s, old_f
    def exec_block(self, body, env):
        result = None
        for stmt in body: result = self.exec(stmt, env)
        return result
    def exec(self, node, env):
        self.gov.tick(node)
        if self.trace_fn: self.trace_fn(node)
        m = getattr(self, "exec_" + type(node).__name__, None)
        if m: return m(node, env)
        return self.eval(node, env)
    # statements
    def exec_Let(self, n, env):
        return env.define(n.name, self.eval(n.value, env) if n.value is not None else None,
                          n.const, getattr(n, "type_ann", ""))
    def exec_FnDecl(self, n, env):
        return env.define(n.name, XvnFunction(n.params, n.body, env, n.name,
                          param_types=getattr(n, "param_types", []),
                          return_type=getattr(n, "return_type", ""),
                          source=self.source, filename=self.filename,
                          base_dir=self.base_dir))
    def exec_ClassDecl(self, n, env):
        superclass = None
        if n.superclass:
            superclass = env.get(n.superclass, n, self)
            if not isinstance(superclass, XvnClass): self.error(f"'{n.superclass}' is not a class", n)
        methods = {m.name: XvnFunction(m.params, m.body, env, m.name,
                   param_types=getattr(m, "param_types", []),
                   return_type=getattr(m, "return_type", ""),
                   source=self.source, filename=self.filename,
                   base_dir=self.base_dir) for m in n.methods}
        return env.define(n.name, XvnClass(n.name, superclass, methods))
    def exec_If(self, n, env):
        if truthy(self.eval(n.cond, env)): return self.exec_block(n.then, Environment(env))
        return self.exec_block(n.otherwise, Environment(env))
    def exec_While(self, n, env):
        result = None
        while truthy(self.eval(n.cond, env)):
            try: result = self.exec_block(n.body, Environment(env))
            except BreakSignal: break
            except ContinueSignal: continue
        return result
    def exec_ForIn(self, n, env):
        iterable = self.eval(n.iterable, env)
        if isinstance(iterable, dict): iterable = list(iterable.keys())
        if isinstance(iterable, (int,float)): iterable = range(int(iterable))
        if not hasattr(iterable, "__iter__"): self.error(f"cannot iterate over {type_name(iterable)}", n)
        result = None
        for item in iterable:
            child = Environment(env); child.define(n.var, item)
            try: result = self.exec_block(n.body, child)
            except BreakSignal: break
            except ContinueSignal: continue
        return result
    def exec_Return(self, n, env):
        raise ReturnSignal(self.eval(n.value, env) if n.value is not None else None)
    def exec_Break(self, n, env): raise BreakSignal()
    def exec_Continue(self, n, env): raise ContinueSignal()
    def exec_Try(self, n, env):
        try: return self.exec_block(n.body, Environment(env))
        except ThrowSignal as e:
            child = Environment(env); child.define(n.catch_var, e.value)
            return self.exec_block(n.catch_body, child)
        except XvnError as e:
            child = Environment(env); child.define(n.catch_var, e.message)
            return self.exec_block(n.catch_body, child)
    def exec_Throw(self, n, env):
        raise ThrowSignal(self.eval(n.value, env), n.line, n.col, self.filename)
    def _module_candidates(self, path):
        """Yield candidate files for an import: relative to the importing
        file, bundled lib, installed packages ($XVN_HOME/lib, incl.
        multi-file package dirs with xvn.json), then $XVN_PATH."""
        import json as _json
        rel = path if path.endswith(".xvn") else path + ".xvn"
        roots = []
        if os.path.isabs(rel):
            roots = [None]
        else:
            roots = [self.base_dir, os.path.join(os.path.dirname(__file__), "lib"),
                     os.path.join(os.path.expanduser(
                         os.environ.get("XVN_HOME", "~/.xvn")), "lib")]
            roots += [d for d in os.environ.get("XVN_PATH", "").split(os.pathsep) if d]
        for root in roots:
            yield rel if root is None else os.path.join(root, rel)
            # Multi-file source package: <root>/<name>/xvn.json -> main
            if root is not None and "/" not in path and "\\" not in path:
                pkg_dir = os.path.join(root, path)
                manifest = os.path.join(pkg_dir, "xvn.json")
                if os.path.isfile(manifest):
                    try:
                        with open(manifest, encoding="utf-8") as f:
                            main = str(_json.load(f).get("main", "main.xvn"))
                    except Exception:
                        main = "main.xvn"
                    main = os.path.normpath(main)
                    if not main.startswith("..") and main.endswith(".xvn"):
                        yield os.path.join(pkg_dir, main)
                yield os.path.join(pkg_dir, "main.xvn")
                yield os.path.join(pkg_dir, path + ".xvn")

    def load_module(self, path, alias, node=None):
        """Import a .xvn module (shared by interpreter + VM): cached so
        repeated imports share state, cycles are a clean error."""
        if self.sandbox:
            from .limits import SANDBOX_MODULES
            from .stdlib_lib import SANDBOX_SAFE
            if path not in SANDBOX_MODULES and path not in SANDBOX_SAFE:
                self.error(f"sandbox: import '{path}' denied (pure modules only; see docs/STDLIB.md)", node)
        from .stdlib import builtin_module
        mod = builtin_module(path, self)
        if mod is not None: return mod
        full = next((c for c in self._module_candidates(path)
                     if os.path.isfile(c)), None)
        src = None
        if full is None:
            # Bundled library inside a zipapp / frozen binary: no real file.
            try:
                import pkgutil
                data = pkgutil.get_data(__package__, "lib/" + os.path.basename(
                    path if path.endswith(".xvn") else path + ".xvn"))
            except Exception:
                data = None
            if data is None: self.error(f"module not found: {path}", node)
            src = data.decode("utf-8")
            full = "lib/" + os.path.basename(path if path.endswith(".xvn") else path + ".xvn")
            key = "bundled:" + full
        else:
            key = os.path.realpath(full)
        cache = getattr(self.gov, "module_cache", None)
        if cache is None:
            cache = self.gov.module_cache = {}
            self.gov.import_stack = []
        if key in cache:
            return Namespace(alias, cache[key])
        stack = self.gov.import_stack
        if any(k == key for k, _ in stack):
            chain = " -> ".join([d for _, d in stack] + [path])
            self.error(f"circular import: {chain}", node)
        if src is None:
            try:
                with open(full, encoding="utf-8") as f: src = f.read()
            except (OSError, UnicodeDecodeError) as e:
                self.error(f"cannot read module '{path}': {e}", node)
        base = (os.path.dirname(os.path.abspath(full))
                if os.path.isfile(full) else self.base_dir)
        sub = Interpreter(src, full, self.output, base,
                          sandbox=self.sandbox, limits=self.gov.limits)
        sub.gov = self.gov
        sub._script_args = self._script_args
        sub._call_depth = self._call_depth
        stack.append((key, path))
        try:
            sub.run(parse(src, full))
        finally:
            stack.pop()
        values = dict(sub.globals.vars)
        # Keep the live globals dict so module state is shared, not copied.
        values = sub.globals.vars
        cache[key] = values
        return Namespace(alias, values)

    def exec_Import(self, n, env):
        return env.define(n.alias, self.load_module(n.path, n.alias, n))

    def exec_ExprStmt(self, n, env): return self.eval(n.expr, env)
    def exec_Block(self, n, env): return self.exec_block(n.body, Environment(env))
    # expressions
    def eval(self, node, env):
        self.gov.tick(node)
        m = getattr(self, "eval_" + type(node).__name__, None)
        if not m: self.error(f"cannot evaluate {type(node).__name__}", node)
        return m(node, env)
    def eval_Literal(self, n, env): return n.value
    def eval_Interpolated(self, n, env):
        return self.gov.check_size("".join(p if isinstance(p,str) else stringify(self.eval(p, env)) for p in n.parts), n)
    def eval_ListLit(self, n, env): return self.gov.check_size([self.eval(i, env) for i in n.items], n)
    def eval_MapLit(self, n, env): return self.gov.check_size({k: self.eval(v, env) for k,v in n.pairs}, n)
    def eval_Var(self, n, env): return env.get(n.name, n, self)
    def eval_This(self, n, env):
        e = env.lookup_env("this")
        if e is None: self.error("'this' used outside a method", n)
        return e.vars["this"]
    def eval_Super(self, n, env):
        e = env.lookup_env("__super__")
        if e is None: self.error("'super' used outside a subclass method", n)
        return e.vars["__super__"]
    def eval_Logical(self, n, env):
        left = self.eval(n.left, env)
        if n.op == "or": return left if truthy(left) else self.eval(n.right, env)
        return self.eval(n.right, env) if truthy(left) else left
    def eval_Ternary(self, n, env):
        return self.eval(n.then if truthy(self.eval(n.cond, env)) else n.otherwise, env)
    def eval_Unary(self, n, env):
        v = self.eval(n.operand, env)
        if n.op == "-":
            if not isinstance(v,(int,float)) or isinstance(v,bool): self.error("cannot negate non-number", n)
            return -v
        return not truthy(v)
    def eval_Binary(self, n, env):
        l, r = self.eval(n.left, env), self.eval(n.right, env); op = n.op
        try:
            if op == "+":
                if isinstance(l,bytes) and isinstance(r,bytes): return self.gov.check_size(l + r, n)
                if isinstance(l,str) or isinstance(r,str): return self.gov.check_size(stringify(l) + stringify(r), n)
                return self.gov.check_size(l + r, n)
            if op == "-": return l - r
            if op == "*":
                if isinstance(l,(str,list,bytes)) and isinstance(r,int) \
                        and len(l) * max(r,0) > self.gov.limits.max_list:
                    self.error("resource limit: repeat result too large", n)
                if isinstance(r,(str,list,bytes)) and isinstance(l,int) \
                        and len(r) * max(l,0) > self.gov.limits.max_list:
                    self.error("resource limit: repeat result too large", n)
                return self.gov.check_size(l * r, n)
            if op == "/":
                if r == 0: self.error("division by zero", n)
                q = l / r
                return int(q) if isinstance(l,int) and isinstance(r,int) and q.is_integer() else q
            if op == "%":
                if r == 0: self.error("modulo by zero", n)
                return l % r
            if op == "**":
                self.gov.check_pow(l, r, n); return self.gov.check_size(l ** r, n)
            if op == "==": return l == r
            if op == "!=": return l != r
            if op == "<": return l < r
            if op == "<=": return l <= r
            if op == ">": return l > r
            if op == ">=": return l >= r
        except XvnError: raise
        except Exception as e: self.error(f"invalid operation {type_name(l)} {op} {type_name(r)}: {e}", n)
        self.error(f"unknown operator {op}", n)
    def eval_Assign(self, n, env):
        value = self.eval(n.value, env)
        if n.op != "=":
            cur = self.eval(n.target, env)
            value = self.eval_Binary(A.Binary(op=n.op[0], left=A.Literal(value=cur), right=A.Literal(value=value), line=n.line, col=n.col), env)
        t = n.target
        if isinstance(t, A.Var): return env.assign(t.name, value, n, self)
        if isinstance(t, A.Member):
            obj = self.eval(t.obj, env)
            if isinstance(obj, XvnInstance): obj.fields[t.name] = value; return value
            if isinstance(obj, dict): obj[t.name] = value; return value
            self.error(f"cannot set member on {type_name(obj)}", n)
        if isinstance(t, A.Index):
            obj = self.eval(t.obj, env); idx = self.eval(t.index, env)
            try: obj[idx] = value
            except Exception as e: self.error(f"cannot assign index: {e}", n)
            return value
        self.error("invalid assignment target", n)
    def eval_Index(self, n, env):
        obj = self.eval(n.obj, env); idx = self.eval(n.index, env)
        try:
            if isinstance(obj, dict): return obj.get(idx)
            return obj[idx]
        except Exception: self.error(f"index {stringify(idx)} out of range / invalid", n)
    def eval_Member(self, n, env):
        obj = self.eval(n.obj, env)
        return self.get_member(obj, n.name, n)
    def get_member(self, obj, name, node):
        from .stdlib import method_for
        if hasattr(obj, "xvn_methods"):
            meth = obj.xvn_methods().get(name)
            if meth: return meth
            self.error(f"{type_name(obj)} has no member '{name}'", node)
        if isinstance(obj, bytes):
            from .stdlib_ext import bytes_method
            meth = bytes_method(obj, name)
            if meth: return meth
            if name == "length": return len(obj)
            self.error(f"bytes has no member '{name}'", node)
        if isinstance(obj, XvnInstance):
            if name in obj.fields: return obj.fields[name]
            m, klass = obj.klass.find_method(name)
            if m: return m.bind(obj, klass)
            self.error(f"{obj.klass.name} has no member '{name}'", node)
        if isinstance(obj, Namespace):
            if name in obj.values: return obj.values[name]
            self.error(f"module '{obj.name}' has no member '{name}'", node)
        if isinstance(obj, dict):
            if name in obj: return obj[name]
            meth = method_for(obj, name, self)
            if meth: return meth
            return None
        if isinstance(obj, (str, list)) and name == "length": return LengthInt(len(obj))
        meth = method_for(obj, name, self)
        if meth: return meth
        self.error(f"{type_name(obj)} has no member '{name}'", node)
    def eval_FnExpr(self, n, env):
        return XvnFunction(n.params, n.body, env, n.name,
                           param_types=getattr(n, "param_types", []),
                           return_type=getattr(n, "return_type", ""),
                           source=self.source, filename=self.filename,
                           base_dir=self.base_dir)
    def eval_Match(self, n, env):
        subject = self.eval(n.subject, env)
        for pattern, expr in n.arms:
            if pattern.kind == "wild": return self.eval(expr, env)
            if pattern.kind == "lit" and subject == pattern.value: return self.eval(expr, env)
            if pattern.kind == "bind":
                child = Environment(env); child.define(pattern.value, subject)
                return self.eval(expr, child)
        return None
    def eval_Call(self, n, env):
        # super.method(...) handling
        if isinstance(n.callee, A.Member) and isinstance(n.callee.obj, A.Super):
            this = self.eval_This(n, env)
            sup = self.eval_Super(n, env)  # XvnClass
            m, klass = sup.find_method(n.callee.name)
            if not m: self.error(f"superclass has no method '{n.callee.name}'", n)
            args = [self.eval(a, env) for a in n.args]
            return self.call(m.bind(this, klass), args, n)
        callee = self.eval(n.callee, env)
        args = [self.eval(a, env) for a in n.args]
        return self.call(callee, args, n)
    def call(self, callee, args, node=None):
        # Bounded recursion: clean XvnError instead of a raw Python
        # RecursionError traceback (or C-stack exhaustion via the CLI's
        # raised recursion limit).
        if isinstance(callee, (XvnFunction, XvnClass)):
            if self._call_depth >= self.max_call_depth:
                self.error(f"maximum call depth ({self.max_call_depth}) "
                           "exceeded - infinite recursion?", node)
            self._call_depth += 1
            try:
                return self._call_inner(callee, args, node)
            finally:
                self._call_depth -= 1
        return self._call_inner(callee, args, node)

    def _call_inner(self, callee, args, node=None):
        vm_call = getattr(self, "_vm_call", None)
        if vm_call is not None and type(callee).__name__ in ("VMFunction", "VMClass"):
            return vm_call(callee, args)
        if isinstance(callee, XvnClass):
            inst = XvnInstance(callee)
            m, klass = callee.find_method("init")
            if m: self.call(m.bind(inst, klass), args, node)
            elif args: self.error(f"{callee.name} takes no constructor arguments", node)
            return inst
        if isinstance(callee, XvnFunction):
            import time as _t; _start = _t.perf_counter()
            _rec = self.profile.setdefault(callee.name or "<anonymous>", [0, 0.0]); _rec[0] += 1
            try:
                return self._call_xvn(callee, args, node)
            finally:
                _rec[1] += _t.perf_counter() - _start
        if callable(callee):
            try: return callee(*args)
            except XvnError: raise
            except ThrowSignal: raise
            except SystemExit: raise
            except Exception as e: self.error(str(e), node)
        self.error(f"{type_name(callee)} is not callable", node)
    def _call_xvn(self, callee, args, node=None):
        if len(args) != len(callee.params):
            self.error(f"{callee.name or 'function'} expects {len(callee.params)} arguments, got {len(args)}", node)
        env = Environment(callee.closure)
        for i, (p, a) in enumerate(zip(callee.params, args)):
            ann = callee.param_types[i] if i < len(callee.param_types) else ""
            env.define(p, a, type_ann=ann)
        if callee.this is not None:
            env.define("this", callee.this)
            if callee.klass and callee.klass.superclass:
                env.define("__super__", callee.klass.superclass)
        old = (self.source, self.filename, self.base_dir)
        if callee.filename:
            self.source, self.filename = callee.source, callee.filename
            if callee.base_dir: self.base_dir = callee.base_dir
            self.gov.source, self.gov.filename = self.source, self.filename
        try:
            try: result = self.exec_block(callee.body, env)
            except ReturnSignal as r: result = r.value
        finally:
            self.source, self.filename, self.base_dir = old
            self.gov.source, self.gov.filename = old[0], old[1]
        check_type(result, callee.return_type, "return value")
        return result
