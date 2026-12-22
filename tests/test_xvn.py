import io, os, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from xvn_lang import Interpreter, parse, XvnError
from xvn_lang.cli import main

def run(src):
    out = []
    interp = Interpreter(src, "<test>", output=out)
    # silence print builtin duplication: capture via output list only is fine, stdout noise ok
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        result = interp.run(parse(src, "<test>"))
    return result, out, interp

def val(src):
    return run("let __r = (" + src + ");")[2].globals.vars["__r"]

class TestExpressions(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(val("1 + 2 * 3"), 7); self.assertEqual(val("(1+2)*3"), 9)
        self.assertEqual(val("2 ** 10"), 1024); self.assertEqual(val("10 % 3"), 1)
        self.assertEqual(val("10 / 4"), 2.5); self.assertEqual(val("-5 + 3"), -2)
    def test_comparison_logic(self):
        self.assertTrue(val("1 < 2 and 3 >= 3")); self.assertTrue(val("not false"))
        self.assertTrue(val("true || false")); self.assertEqual(val("1 == 1.0"), True)
    def test_ternary_pipe(self):
        self.assertEqual(val("true ? 1 : 2"), 1)
        _, out, _ = run("fn dbl(x){return x*2;} print(21 |> dbl);")
        self.assertEqual(out, ["42"])
    def test_strings(self):
        self.assertEqual(val('"a" + "b"'), "ab"); self.assertEqual(val('"x" * 3'), "xxx")
        _, out, _ = run('let n = "Xvn"; print("hi {n} {1+1}");')
        self.assertEqual(out, ["hi Xvn 2"])
        self.assertEqual(val('"Hello".lower()'), "hello")
        self.assertEqual(val('"a,b".split(",")'), ["a","b"])
    def test_lists_maps(self):
        self.assertEqual(val("[1,2,3][1]"), 2); self.assertEqual(val("{a: 5}.a"), 5)
        self.assertEqual(val('{"k": 9}["k"]'), 9)
        _, out, _ = run("let xs=[3,1,2]; xs.push(4); print(xs.sort()); print(xs.map(fn(x){return x*2;}));")
        self.assertEqual(out, ["[1, 2, 3, 4]", "[2, 4, 6, 8]"])

class TestStatements(unittest.TestCase):
    def test_let_const(self):
        _, out, _ = run("let x=1; x+=4; print(x);")
        self.assertEqual(out, ["5"])
        with self.assertRaises(XvnError): run("const PI=3; PI=4;")
    def test_if_while_for(self):
        _, out, _ = run("let s=0; for i in range(5){ if(i==3){continue;} s+=i; } print(s);")
        self.assertEqual(out, ["7"])
        _, out, _ = run("let i=0; while(true){ i+=1; if(i>=3){break;} } print(i);")
        self.assertEqual(out, ["3"])
        _, out, _ = run('if (1>2){print("a");} else if (2>1){print("b");} else {print("c");}')
        self.assertEqual(out, ["b"])
    def test_functions_closures_recursion(self):
        _, out, _ = run("fn fib(n){ if(n<2){return n;} return fib(n-1)+fib(n-2);} print(fib(10));")
        self.assertEqual(out, ["55"])
        _, out, _ = run("fn counter(){let n=0; return fn(){n+=1; return n;};} let c=counter(); c(); print(c());")
        self.assertEqual(out, ["2"])
    def test_classes_inheritance(self):
        src = """class A { init(n){this.n=n;} hi(){return "A"+this.n;} }
                 class B extends A { hi(){return super.hi()+"B";} }
                 print(B("x").hi());"""
        self.assertEqual(run(src)[1], ["AxB"])
    def test_try_catch_throw(self):
        _, out, _ = run('try { throw "boom"; } catch(e) { print(e); }')
        self.assertEqual(out, ["boom"])
        _, out, _ = run("try { print(1/0); } catch(e) { print(e); }")
        self.assertEqual(out, ["division by zero"])
    def test_match(self):
        _, out, _ = run('let x=2; print(match x { 1 => "one", 2 => "two", _ => "other" });')
        self.assertEqual(out, ["two"])
        _, out, _ = run('print(match 99 { 1 => "one", y => y + 1 });')
        self.assertEqual(out, ["100"])
    def test_comments(self):
        self.assertEqual(run("// hi\n/* block */ print(1);")[1], ["1"])
    def test_modules(self):
        _, out, _ = run("import math; print(math.floor(3.7)); print(math.sqrt(16));")
        self.assertEqual(out, ["3", "4"])
        _, out, _ = run('import json; let d=json.parse("{\\"a\\": 1}"); print(d.a);')
        self.assertEqual(out, ["1"])
    def test_file_import(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d,"util.xvn"),"w") as f: f.write("fn double(x){return x*2;}\nlet VERSION=1;")
            out=[]; interp=Interpreter("", "<t>", output=out, base_dir=d)
            import contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                interp.run(parse('import "util.xvn" as util; print(util.double(21)); print(util.VERSION);'))
            self.assertEqual(out, ["42","1"])
    def test_builtins(self):
        self.assertEqual(val("len([1,2])"), 2); self.assertEqual(val("type(1)"), "number")
        self.assertEqual(val('int("42")'), 42); self.assertEqual(val("str(4.0)"), "4")
        self.assertEqual(val("sum([1,2,3])"), 6); self.assertEqual(val("range(3)"), [0,1,2])
    def test_errors_have_position(self):
        try:
            run("let x = ;"); self.fail("should error")
        except XvnError as e:
            self.assertIn("^", e.format()); self.assertEqual(e.line, 1)
        with self.assertRaises(XvnError): run("print(nope);")

class TestCLI(unittest.TestCase):
    def test_version_check_run(self):
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            self.assertEqual(main(["--version"]), 0)
        self.assertIn("Xvn", buf.getvalue())
        with tempfile.NamedTemporaryFile("w", suffix=".xvn", delete=False) as f:
            f.write('print("cli ok");'); path = f.name
        try:
            with contextlib.redirect_stdout(io.StringIO()) as buf:
                self.assertEqual(main(["check", path]), 0)
                self.assertEqual(main(["run", path]), 0)
            self.assertIn("cli ok", buf.getvalue())
        finally: os.unlink(path)
    def test_examples_parse(self):
        ex = os.path.join(os.path.dirname(__file__), "..", "examples")
        for name in [n for n in os.listdir(ex) if n.endswith(".xvn")]:
            with open(os.path.join(ex,name)) as f: parse(f.read(), name)

if __name__ == "__main__":
    unittest.main()
