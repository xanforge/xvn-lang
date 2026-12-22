"""Mark-and-sweep garbage collector demo for Xvn.

The reference interpreter runs on Python, so real memory management is the
host's (CPython refcounting + cyclic GC). This module demonstrates how a
native Xvn runtime would collect: allocate objects on a heap, mark everything
reachable from roots, sweep the rest.
"""
class Heap:
    def __init__(self):
        self.objects = {}   # id -> {"refs": [ids], "marked": bool, "value": any}
        self.next_id = 1
    def alloc(self, value=None, refs=()):
        oid = self.next_id; self.next_id += 1
        self.objects[oid] = {"refs": list(refs), "marked": False, "value": value}
        return oid
    def collect(self, roots):
        for obj in self.objects.values(): obj["marked"] = False
        stack = list(roots)
        while stack:
            oid = stack.pop()
            obj = self.objects.get(oid)
            if obj is None or obj["marked"]: continue
            obj["marked"] = True
            stack.extend(obj["refs"])
        dead = [oid for oid, o in self.objects.items() if not o["marked"]]
        for oid in dead: del self.objects[oid]
        return len(dead)

if __name__ == "__main__":
    heap = Heap()
    a = heap.alloc("root"); b = heap.alloc("child"); heap.objects[a]["refs"] = [b]
    heap.alloc("garbage"); heap.alloc("more garbage")
    print(f"collected {heap.collect([a])}, live {len(heap.objects)}")
