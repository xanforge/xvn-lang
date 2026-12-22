import io, os, sys, unittest, contextlib
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from xvn_lang import Interpreter, parse
from xvn_lang.gc_demo import Heap
def run(src):
    out=[]; interp=Interpreter(src,"<t>",output=out)
    with contextlib.redirect_stdout(io.StringIO()):
        interp.run(parse(src,"<t>"))
    return out
class TestChecklist(unittest.TestCase):
    def test_elif_self_except_custom_error(self):
        src='''class MyError extends Error {}
        class A { init(n){self.name=n;} speak(){return self.name;} }
        print(A("Rex").speak());
        let x=2; if(x==1){print("one");} elif(x==2){print("two");} else {print("other");}
        try { throw MyError("boom"); } except(e) { print(e.message); }'''
        self.assertEqual(run(src), ["Rex","two","boom"])
    def test_stdlib_modules(self):
        src='''import string; import math; import random; import time; import file; import json;
        print(string.upper("xvn")); print(math.sqrt(9)); print(type(random.int(1,6)));
        print(type(time.now())); print(file.exists("README.md"));'''
        # file.exists relative to cwd of test runner; just check first outputs shape
        out = run(src)
        self.assertEqual(out[:2], ["XVN","3"]); self.assertEqual(out[2:4], ["number","number"])
    def test_gc_demo(self):
        heap=Heap(); a=heap.alloc("root"); b=heap.alloc("child")
        heap.objects[a]["refs"]=[b]; heap.alloc("garbage")
        self.assertEqual(heap.collect([a]),1); self.assertEqual(len(heap.objects),2)
    def test_types(self):
        out=run('print(type(1)); print(type(1.5)); print(type(true)); print(type(null));')
        self.assertEqual(out, ["number","number","bool","null"])
if __name__=="__main__": unittest.main()
