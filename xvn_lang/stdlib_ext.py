"""Xvn extended stdlib (v2): net, crypto, os, sys, thread, regex, csv,
sqlite, bytes, struct, dns. Host wrappers expose xvn_methods() so Xvn code
calls sock.send(...), db.query(...) etc. like native objects.
"""
import base64, binascii, csv as _csv, hashlib, hmac as _hmac, io, os, platform
import re as _re, socket, sqlite3, struct as _struct, subprocess, sys, threading
import time as _time, urllib.request, urllib.error
from .interpreter import stringify, truthy, Namespace
from .errors import XvnError


def _b(v):
    if isinstance(v, bytes): return v
    return stringify(v).encode("utf-8")


class HostObject:
    _type = "object"
    def xvn_methods(self): return {}
    def __repr__(self): return f"<{self._type}>"


class XvnSocket(HostObject):
    _type = "socket"
    def __init__(self, sock): self.sock = sock
    def xvn_methods(self):
        return {
            "send": lambda data: self.sock.sendall(_b(data)) or len(_b(data)),
            "recv": lambda n=4096: self.sock.recv(int(n)),
            "recv_all": self._recv_all,
            "recv_text": lambda n=4096: self.sock.recv(int(n)).decode("utf-8", "replace"),
            "close": lambda: self.sock.close() or True,
            "set_timeout": lambda s: self.sock.settimeout(float(s)) or True,
            "peer": lambda: list(self.sock.getpeername()[:2]),
        }
    def _recv_all(self, timeout=2.0):
        self.sock.settimeout(float(timeout)); chunks = []
        try:
            while True:
                data = self.sock.recv(65536)
                if not data: break
                chunks.append(data)
        except (socket.timeout, TimeoutError):
            pass
        return b"".join(chunks)


class XvnServer(HostObject):
    _type = "server"
    def __init__(self, sock): self.sock = sock
    def xvn_methods(self):
        return {
            "accept": lambda: XvnSocket(self.sock.accept()[0]),
            "port": lambda: self.sock.getsockname()[1],
            "close": lambda: self.sock.close() or True,
            "set_timeout": lambda s: self.sock.settimeout(float(s)) or True,
        }


class XvnThread(HostObject):
    _type = "thread"
    def __init__(self, thread, box): self.thread, self.box = thread, box
    def xvn_methods(self):
        return {
            "join": self._join,
            "alive": lambda: self.thread.is_alive(),
        }
    def _join(self, timeout=None):
        self.thread.join(float(timeout) if timeout is not None else None)
        if "error" in self.box: raise XvnError(f"thread error: {self.box['error']}")
        return self.box.get("result")


class XvnDB(HostObject):
    _type = "sqlite"
    def __init__(self, path):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
    def xvn_methods(self):
        return {"execute": self._execute, "query": self._query,
                "close": lambda: self.conn.close() or True}
    def _execute(self, sql, params=None):
        cur = self.conn.execute(sql, list(params or [])); self.conn.commit()
        return cur.rowcount
    def _query(self, sql, params=None):
        cur = self.conn.execute(sql, list(params or []))
        return [dict(row) for row in cur.fetchall()]


def _http_request(method, url, headers=None, body=None, timeout=15):
    req = urllib.request.Request(url, method=method.upper(),
        data=_b(body) if body is not None else None,
        headers=dict(headers or {}, **{"User-Agent": "Xvn/2.0"}))
    try:
        with urllib.request.urlopen(req, timeout=float(timeout)) as r:
            return {"status": r.status, "headers": dict(r.headers),
                    "body": r.read().decode("utf-8", "replace")}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "headers": dict(e.headers or {}),
                "body": e.read().decode("utf-8", "replace")}


def _connect(host, port, timeout=5):
    return XvnSocket(socket.create_connection((host, int(port)), timeout=float(timeout)))


def _listen(port, host="127.0.0.1"):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind((host, int(port))); s.listen(64); return XvnServer(s)


def _port_open(host, port, timeout=1.0):
    try:
        with socket.create_connection((host, int(port)), timeout=float(timeout)):
            return True
    except OSError:
        return False


def _http_serve(interp, port, handler, max_requests=1, host="127.0.0.1"):
    server = _listen(port, host); served = 0
    try:
        while served < int(max_requests):
            conn, _ = server.sock.accept(); served += 1
            with conn:
                raw = conn.recv(65536).decode("utf-8", "replace")
                lines = raw.splitlines()
                method, path = (lines[0].split() + ["", ""])[:2] if lines else ("GET", "/")
                result = interp.call(handler, [{"method": method, "path": path, "raw": raw}])
                body = stringify(result)
                conn.sendall(f"HTTP/1.1 200 OK\r\nContent-Type: text/plain\r\n"
                             f"Content-Length: {len(body.encode())}\r\n\r\n{body}".encode())
    finally:
        server.sock.close()
    return served


def _exec(cmd, timeout=30):
    if os.environ.get("XVN_ALLOW_EXEC") != "1":
        raise XvnError("os.exec is guarded: set XVN_ALLOW_EXEC=1 to allow shell execution")
    p = subprocess.run(stringify(cmd), shell=True, capture_output=True,
                       text=True, timeout=float(timeout))
    return {"stdout": p.stdout, "stderr": p.stderr, "code": p.returncode}


def _spawn(interp, fn, args=None):
    box = {}
    def run():
        try: box["result"] = interp.call(fn, list(args or []))
        except Exception as e: box["error"] = str(e)
    t = threading.Thread(target=run, daemon=True); t.start()
    return XvnThread(t, box)


def ext_module(name, interp):
    if getattr(interp, "sandbox", False):
        from .limits import SANDBOX_MODULES
        from .stdlib_lib import SANDBOX_SAFE
        if name not in SANDBOX_MODULES and name not in SANDBOX_SAFE: return None
    if name == "crypto":
        h = lambda algo: (lambda data: hashlib.new(algo, _b(data)).hexdigest())
        return Namespace("crypto", {
            "sha256": h("sha256"), "sha1": h("sha1"), "md5": h("md5"), "sha512": h("sha512"),
            "hash": lambda algo, data: hashlib.new(algo, _b(data)).hexdigest(),
            "hmac_sha256": lambda key, msg: _hmac.new(_b(key), _b(msg), hashlib.sha256).hexdigest(),
            "base64_encode": lambda data: base64.b64encode(_b(data)).decode(),
            "base64_decode": lambda s: base64.b64decode(s),
            "hex_encode": lambda data: binascii.hexlify(_b(data)).decode(),
            "hex_decode": lambda s: binascii.unhexlify(s),
            "random_bytes": lambda n: os.urandom(min(int(n), 1_000_000)),
            "pbkdf2": lambda pw, salt, iters=100000: hashlib.pbkdf2_hmac(
                "sha256", _b(pw), _b(salt), min(int(iters), 2_000_000)).hex(),
        })
    if name == "bytes":
        return Namespace("bytes", {
            "from_string": lambda s: stringify(s).encode(),
            "to_string": lambda b: _b(b).decode("utf-8", "replace"),
            "hex": lambda b: _b(b).hex(), "from_hex": lambda s: bytes.fromhex(s),
            "length": lambda b: len(_b(b)), "concat": lambda a, b: _b(a) + _b(b),
            "slice": lambda b, a, z=None: _b(b)[int(a):(int(z) if z is not None else None)],
            "at": lambda b, i: _b(b)[int(i)],
        })
    if name == "struct":
        return Namespace("struct", {
            "pack": lambda fmt, values: _struct.pack(fmt, *values),
            "unpack": lambda fmt, data: list(_struct.unpack(fmt, _b(data))),
            "size": lambda fmt: _struct.calcsize(fmt),
        })
    if name == "regex":
        from .limits import check_regex as _cr
        def _rx(fn):
            def f(pat, *a):
                _cr(pat, a[-1] if a else "")
                return fn(pat, *a)
            return f
        return Namespace("regex", {
            "test": _rx(lambda pat, s: bool(_re.search(pat, s))),
            "search": _rx(lambda pat, s: (lambda m: m.group(0) if m else None)(_re.search(pat, s))),
            "groups": _rx(lambda pat, s: (lambda m: list(m.groups()) if m else None)(_re.search(pat, s))),
            "findall": _rx(lambda pat, s: _re.findall(pat, s)),
            "replace": _rx(lambda pat, repl, s: _re.sub(pat, repl, s)),
            "split": _rx(lambda pat, s: _re.split(pat, s)),
        })
    if name == "csv":
        return Namespace("csv", {
            "parse": lambda text: list(_csv.reader(io.StringIO(text))),
            "parse_map": lambda text: list(_csv.DictReader(io.StringIO(text))),
            "stringify": lambda rows: _csv_stringify(rows),
        })
    if name == "dns":
        return Namespace("dns", {
            "lookup": lambda host: sorted({i[4][0] for i in socket.getaddrinfo(host, None)}),
            "resolve": lambda host: socket.gethostbyname(host),
            "reverse": lambda ip: socket.gethostbyaddr(ip)[0],
        })
    if name == "net":
        return Namespace("net", {
            "connect": _connect, "listen": _listen, "port_open": _port_open,
            "resolve": lambda host: socket.gethostbyname(host),
            "http_get": lambda url, headers=None: _http_request("GET", url, headers),
            "http_post": lambda url, body=None, headers=None: _http_request("POST", url, headers, body),
            "request": lambda method, url, headers=None, body=None: _http_request(method, url, headers, body),
            "http_serve": lambda port, handler, max_requests=1: _http_serve(interp, port, handler, max_requests),
        })
    if name == "os":
        return Namespace("os", {
            "args": lambda: list(getattr(interp, "_script_args", [])),
            "env": lambda k, d=None: os.environ.get(k, d),
            "cwd": os.getcwd, "listdir": lambda p=".": sorted(os.listdir(p)),
            "exists": lambda p: os.path.exists(p), "is_dir": lambda p: os.path.isdir(p),
            "mkdir": lambda p: os.makedirs(p, exist_ok=True) or True,
            "remove": lambda p: os.remove(p) or True,
            "path_join": lambda *parts: os.path.join(*[stringify(p) for p in parts]),
            "exec": _exec, "platform": lambda: platform.system(),
        })
    if name == "sys":
        return Namespace("sys", {
            "argv": lambda: list(getattr(interp, "_script_args", [])),
            "exit": lambda code=0: (_ for _ in ()).throw(SystemExit(int(code))),
            "platform": sys.platform, "version": lambda: "2.2.0",
            "python": lambda: platform.python_version(),
        })
    if name == "thread":
        return Namespace("thread", {
            "spawn": lambda fn, args=None: _spawn(interp, fn, args),
            "sleep": lambda s: interp.gov.sleep(s),
            "parallel_map": lambda fn, items: _parallel_map(interp, fn, items),
        })
    if name == "sqlite":
        return Namespace("sqlite", {"open": lambda path=":memory:": XvnDB(path)})
    return None


def _parallel_map(interp, fn, items):
    threads = [_spawn(interp, fn, [x]) for x in items]
    return [t.xvn_methods()["join"]() for t in threads]


def _csv_stringify(rows):
    out = io.StringIO(); _csv.writer(out).writerows(rows); return out.getvalue()


def bytes_method(obj, name):
    m = {
        "hex": lambda: obj.hex(), "decode": lambda: obj.decode("utf-8", "replace"),
        "length": lambda: len(obj), "len": lambda: len(obj),
        "slice": lambda a, b=None: obj[int(a):(int(b) if b is not None else None)],
        "contains": lambda v: _b(v) in obj,
    }
    return m.get(name)
