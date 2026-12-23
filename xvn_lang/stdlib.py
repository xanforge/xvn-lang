import json as _json, math as _math, os, random as _random, sys, time as _time, urllib.request, urllib.parse
from .interpreter import stringify, type_name, truthy, Namespace, XvnFunction
from .errors import XvnError

def _call(interp, fn, args):
    return interp.call(fn, args)

def method_for(obj, name, interp):
    if isinstance(obj, str):
        m = {
            "upper": lambda: obj.upper(), "lower": lambda: obj.lower(),
            "trim": lambda: obj.strip(), "split": lambda sep=" ": obj.split(sep),
            "contains": lambda s: s in obj, "replace": lambda a,b: interp.gov.check_size(obj.replace(a,b)),
            "startsWith": lambda s: obj.startswith(s), "endsWith": lambda s: obj.endswith(s),
            "slice": lambda a,b=None: obj[int(a):(int(b) if b is not None else None)],
            "length": lambda: len(obj),
        }
        return m.get(name)
    if isinstance(obj, list):
        def sort_by(fn=None):
            if fn is None: obj.sort()
            else: obj.sort(key=lambda x: _call(interp, fn, [x]))
            return obj
        m = {
            "push": lambda v: (interp.gov.check_size(obj+[v]), obj.append(v), obj)[2],
            "pop": lambda: obj.pop() if obj else None,
            "length": lambda: len(obj), "len": lambda: len(obj),
            "map": lambda fn: [_call(interp, fn, [x]) for x in obj],
            "filter": lambda fn: [x for x in obj if truthy(_call(interp, fn, [x]))],
            "reduce": lambda fn, init=None: _reduce(interp, obj, fn, init),
            "each": lambda fn: [_call(interp, fn, [x]) for x in obj] and None,
            "sort": sort_by, "reverse": lambda: (obj.reverse(), obj)[1],
            "contains": lambda v: v in obj, "indexOf": lambda v: obj.index(v) if v in obj else -1,
            "join": lambda sep=", ": interp.gov.check_size(sep.join(stringify(x) for x in obj)),
            "slice": lambda a,b=None: obj[int(a):(int(b) if b is not None else None)],
        }
        return m.get(name)
    if isinstance(obj, dict):
        m = {
            "keys": lambda: list(obj.keys()), "values": lambda: list(obj.values()),
            "has": lambda k: k in obj, "get": lambda k, d=None: obj.get(k, d),
            "set": lambda k,v: (obj.__setitem__(k,v), obj)[1],
            "remove": lambda k: obj.pop(k, None), "length": lambda: len(obj),
        }
        return m.get(name)
    return None

def _reduce(interp, obj, fn, init):
    acc = init; start = 0
    if acc is None and obj: acc, start = obj[0], 1
    for x in obj[start:]: acc = _call(interp, fn, [acc, x])
    return acc

def install_builtins(interp):
    g = interp.globals
    def bprint(*args):
        text = " ".join(stringify(a) for a in args)
        interp.gov.add_output(text)
        interp.output.append(text); print(text); return None
    builtins = {
        "print": bprint,
        "len": lambda v: len(v),
        "type": lambda v: type_name(v),
        "str": lambda v: stringify(v),
        "int": lambda v: int(float(v)) if isinstance(v,str) else int(v),
        "float": lambda v: float(v),
        "bool": lambda v: truthy(v),
        "input": lambda prompt="": input(stringify(prompt) if prompt else ""),
        "range": lambda a,b=None,c=1: _range(interp,a,b,c),
        "assert": lambda cond, msg="assertion failed": True if truthy(cond) else (_ for _ in ()).throw(XvnError(stringify(msg))),
        "abs": abs, "min": lambda *a: min(a[0]) if len(a)==1 and isinstance(a[0],list) else min(a),
        "max": lambda *a: max(a[0]) if len(a)==1 and isinstance(a[0],list) else max(a),
        "sum": lambda v: sum(v), "sorted": lambda v: sorted(v),
        "reversed": lambda v: list(reversed(v)),
        "enumerate": lambda v: [[i,x] for i,x in enumerate(v)],
        "zip": lambda a,b: [[x,y] for x,y in zip(a,b)],
        "map": lambda fn,v: [_call(interp,fn,[x]) for x in v],
        "filter": lambda fn,v: [x for x in v if truthy(_call(interp,fn,[x]))],
        "keys": lambda v: list(v.keys()), "values": lambda v: list(v.values()),
        "json_parse": lambda s: _json.loads(s),
        "json_stringify": lambda v: _json.dumps(v, default=stringify),
        "read_file": lambda p: open(p,encoding="utf-8").read(),
        "write_file": lambda p,c: (open(p,"w",encoding="utf-8").write(stringify(c)), True)[1],
        "now": lambda: _time.time(), "sleep": lambda s: interp.gov.sleep(s),
        "random_int": lambda a,b: _random.randint(int(a),int(b)),
        "random_float": lambda: _random.random(),
        "http_get": http_get,
        "bytes": lambda v=b"": v if isinstance(v,bytes) else stringify(v).encode(),
        # host primitives used by the self-hosted implementation (selfhost/)
        "apply": lambda fn, args: interp.call(fn, list(args)),
        "call_method": lambda obj, name, args: _call_method(interp, obj, name, list(args)),
        "get_member": lambda obj, name: interp.get_member(obj, name, None),
        "argv": lambda: _argv(interp),
        "shift_argv": lambda: _shift_argv(interp),
    }
    if interp.sandbox:
        from .limits import SANDBOX_DENIED_BUILTINS
        def _denied(name):
            def f(*a, **k): raise XvnError(f"sandbox: builtin '{name}' denied")
            return f
        for name in SANDBOX_DENIED_BUILTINS:
            if name in builtins: builtins[name] = _denied(name)
    for k,v in builtins.items(): g.define(k, v)

def _range(interp, a, b=None, c=1):
    r = range(int(a)) if b is None else range(int(a), int(b), int(c))
    if len(r) > interp.gov.limits.max_list:
        raise XvnError("resource limit: range too large")
    return list(r)

def http_get(url):
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http","https"): raise XvnError("http_get: only http/https URLs allowed")
    req = urllib.request.Request(url, headers={"User-Agent":"Xvn/1.0"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.read(5_000_001).decode("utf-8", "replace")[:5_000_000]

def builtin_module(name, interp):
    if getattr(interp, "sandbox", False):
        from .limits import SANDBOX_MODULES
        from .stdlib_lib import SANDBOX_SAFE
        if name not in SANDBOX_MODULES and name not in SANDBOX_SAFE: return None
    if name == "math":
        return Namespace("math", {"pi":_math.pi,"e":_math.e,"sqrt":_math.sqrt,"floor":_math.floor,
            "ceil":_math.ceil,"abs":abs,"sin":_math.sin,"cos":_math.cos,"tan":_math.tan,
            "log":_math.log,"pow":lambda a,b:(interp.gov.check_pow(a,b), interp.gov.check_size(a**b))[1],"round":lambda v,n=0:round(v,int(n))})
    if name == "json":
        return Namespace("json", {"parse":lambda s:_json.loads(s),"stringify":lambda v:_json.dumps(v,default=stringify)})
    if name == "time":
        return Namespace("time", {"now":lambda:_time.time(),"sleep":lambda s:interp.gov.sleep(s)})
    if name == "random":
        return Namespace("random", {"int":lambda a,b:_random.randint(int(a),int(b)),
            "float":lambda:_random.random(),"choice":lambda v:_random.choice(v),
            "seed":lambda s:_random.seed(s)})
    if name == "fs":
        return Namespace("fs", {"read":lambda p:open(p,encoding="utf-8").read(),
            "write":lambda p,c:(open(p,"w",encoding="utf-8").write(stringify(c)),True)[1],
            "exists":lambda p:os.path.exists(p)})
    if name == "string":
        return Namespace("string", {"upper":lambda s:s.upper(),"lower":lambda s:s.lower(),
            "trim":lambda s:s.strip(),"split":lambda s,sep=" ":s.split(sep),
            "join":lambda sep,xs:sep.join(stringify(x) for x in xs),
            "contains":lambda s,sub:sub in s,"replace":lambda s,a,b:s.replace(a,b)})
    if name == "file":
        return Namespace("file", {"read":lambda p:open(p,encoding="utf-8").read(),
            "write":lambda p,c:(open(p,"w",encoding="utf-8").write(stringify(c)),True)[1],
            "exists":lambda p:os.path.exists(p)})
    if name == "http":
        return Namespace("http", {"get":http_get})
    from .stdlib_ext import ext_module
    mod = ext_module(name, interp)
    if mod is not None: return mod
    from .stdlib_lib import lib_module
    return lib_module(name, interp)


def _argv(interp):
    if getattr(interp, "_argv_cache", None) is None:
        args = sys.argv[1:]
        if interp.filename in args:
            args = args[args.index(interp.filename)+1:]
        interp._argv_cache = list(args)
    return list(interp._argv_cache)

def _shift_argv(interp):
    _argv(interp)
    return interp._argv_cache.pop(0) if interp._argv_cache else None

def _call_method(interp, obj, name, args):
    meth = method_for(obj, name, interp)
    if meth is None:
        member = interp.get_member(obj, name, None)
        return interp.call(member, args)
    return meth(*args)
