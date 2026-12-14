"""Parity count on crooked quartets through h with a rooted AP triple."""
import subprocess

from four import geometry, meter
from four.contacts import INF, target


class Counter:
    def __init__(self, exe):
        self.proc = subprocess.Popen([str(exe)], text=True, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE)

    def close(self):
        self.proc.stdin.close()
        extra = self.proc.stdout.read()
        self.proc.wait()
        self.proc.stdout.close()
        assert self.proc.returncode == 0 and not extra

    def ask(self, n, h, c, s, p, g):
        print(n, h, c, s, p, g, p+g, file=self.proc.stdin, flush=True)
        value = int(self.proc.stdout.readline())
        assert value >= 0
        return value


def trim(counter, n, s, boxes, width=12):
    """Return enclosures for V. A test at every (c,h) is required."""
    ask = meter.charge_limit
    tasks = {}
    for p, q, g, G in boxes:
        for a in range(g, G+1, width):
            U, D, f, o = geometry.envelope(n, 4, s, 4, p, a)
            b = min(a+width-1, G, U)
            if b < a:
                continue
            L = meter.prices(n, 4, s, s, p, a, 0)
            if ask(n, s, 'V', p, D, f, o, INF, L) < target(n)-q-b:
                continue
            J = meter.prices(n, 4, s, 5, p, a, 1)
            tasks[p, q, a, b] = (J, L)
    keep = set()
    for c in range((n+1)//2):
        for h in range(n):
            if len(keep) == len(tasks):
                return tuple(sorted(keep))
            F, O, U = geometry.inventory(n, 4, c, h, s)
            need = []
            for box, (J, L) in tasks.items():
                p, q, g, G = box
                if box in keep or p > F+O or g > U:
                    continue
                D, f, o = geometry.located(n, 4, 4, p, c, h, F, O)
                Z = target(n)-min(q, F+O)-min(G, U)
                if ask(n, s, 'V', p, D, f, o, INF, L) < Z:
                    continue
                if ask(n, s, 'V', p, D, f, o, J, L, 0) >= Z:
                    keep.add(box)
                else:
                    need.append((box, D, f, o, Z, J, L))
            if need:
                first = counter.ask(n, h, c, s, min(v[0][0] for v in need),
                                    min(v[0][2] for v in need))
                for box, D, f, o, Z, J, L in need:
                    p, q, g, G = box
                    if ask(n, s, 'V', p, D, f, o, J+first, L, first) < Z:
                        continue
                    E = counter.ask(n, h, c, s, p, g)
                    if ask(n, s, 'V', p, D, f, o, J+E, L, E) >= Z:
                        keep.add(box)
    return tuple(sorted(keep))
