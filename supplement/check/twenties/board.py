"""Finite board arithmetic. All rankings and order restrictions are exact."""

import os
import struct
import subprocess
import sys
from collections import Counter
from contextlib import contextmanager
from functools import lru_cache
from itertools import combinations
from math import gcd
from pathlib import Path

HERE = Path(__file__).resolve().parent


def rust(name, work):
    out = Path(work) / (name + (".exe" if sys.platform == "win32" else ""))
    env = dict(os.environ, RAYON_NUM_THREADS="1")
    subprocess.run(
        [
            "rustc",
            "--edition=2021",
            "-O",
            "-C",
            "codegen-units=1",
            "-C",
            "overflow-checks=yes",
            HERE / (name + ".rs"),
            "-o",
            out,
        ],
        env=env,
        check=True,
    )
    return out


def bits(r):
    while r:
        z = r & -r
        yield z.bit_length() - 1
        r ^= z


def mask(sites):
    return sum(1 << i for i in sites)


def first(r):
    assert r > 0
    return (r & -r).bit_length() - 1


def pitch(r):
    return first(r & (r - 1)) - first(r)


def span(r, lo, hi):
    return r.bit_length() > lo and r & ((2 << hi) - 1)


class Board:
    def __init__(self, n, exe=None):
        assert 20 <= n <= 27
        self.n, self.X, self.N, self.exe = n, range(n), 1 << n, exe
        self.B = 1 + n * (n - 1) // 2 + (n - 1) // 4
        self.hull = {
            mask((i, j, k)): mask(range(i, k + 1, gcd(j - i, k - j)))
            for i, j, k in combinations(self.X, 3)
        }
        # An AP with three or more sites is the hull of its first,
        # second and last sites.
        self.legal = set(self.hull.values()) | {
            mask(S) for k in (1, 2) for S in combinations(self.X, k)
        }
        self.stream = None

    def reflect(self, r):
        return int(f"{r:0{self.n}b}"[::-1], 2)

    def weights(self, weight):
        cost = Counter()
        for t, h in self.hull.items():
            if t != h:
                w = weight(t)
                assert type(w) is int and w >= 0
                cost[h] += w
        return cost

    def intrinsic(self, r):
        for t in combinations(bits(r), 3):
            u = mask(t)
            if self.hull[u] & ~r:
                yield u

    def read(self, kind, lim):
        """Read complete lists of rows, recalculated from n on every invocation."""
        data = subprocess.check_output([self.exe, str(self.n), kind, str(lim)])
        table = {}
        for (encoded,) in struct.iter_unpack("<I", data):
            if encoded:
                r, q = encoded & (self.N - 1), encoded >> self.n
                assert r and r not in table and q < lim
                table[r] = q
            else:
                yield table
                table = {}
        assert not table

    def ordinary(self, lim):
        (table,) = self.read("all", lim)
        for r, q in table.items():
            assert r.bit_count() >= 3
            yield r, q

    def marked(self, lim=10):
        return Marked(self, lim)

    @contextmanager
    def edge_check(self):
        """Batch the ordinary incompatible sets through a local Rust checker."""
        assert self.stream is None
        proc = subprocess.Popen(
            [self.exe, str(self.n), "edges"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            bufsize=1 << 20,
        )
        try:
            self.stream, self.reply = proc.stdin, proc.stdout
            yield
            self.stream.write(b"\x00" * 4)
            self.stream.close()
            assert proc.wait() == 0 and not self.reply.read()
        finally:
            self.stream = self.reply = None
            if proc.poll() is None:
                proc.kill()
                proc.wait()

    def expand(self, rec, gains=None):
        """Greedily complete compressed cliques. These lists still go
        through exactly the same checks as uncompressed proposals.
        """
        if not rec.get("fill"):
            return
        if rec["fill"] == 2:
            rows = sorted({r for r in rec["dictionary"] if 0 < r < self.N})
        else:
            assert rec["fill"] == 1 and gains is not None
            rows = sorted(gains, key=lambda r: (-gains[r], r))
        assert len(rows) <= 20000 and all(0 < r < self.N for r in rows)
        index = {r: i for i, r in enumerate(rows)}
        groups = [
            p
            for w, b, p, q in rec["rules"]
            if b == 1 and not q and all(-self.N < r < self.N for r in p)
        ]
        data = [0xFFFFFFFF, len(rows), len(groups), *rows]
        for plus in groups:
            h = [-r for r in plus if r < 0]
            assert len(h) <= 1
            data.extend([sum(h), len(plus) - len(h)])
            data.extend(index[r] for r in plus if r >= 0)
        self.stream.write(struct.pack(f"<{len(data)}I", *data))
        self.stream.flush()
        (size,) = struct.unpack("<I", self.reply.read(4))
        items = iter(struct.unpack(f"<{size}I", self.reply.read(4 * size)))
        for plus in groups:
            plus.extend(next(items) for _ in range(next(items)))
        assert next(items, None) is None

    def incompatible(self, rows):
        if len(rows) < 2:
            return
        if self.stream is not None and len(rows) >= 6:
            self.stream.write(struct.pack(f"<{len(rows)+1}I", len(rows), *rows))
        else:
            assert all(r != s and r & s not in self.legal for r, s in combinations(rows, 2))


class Marked:
    def __init__(self, board, lim):
        self.board, self.lim, self.low = board, lim, {}
        for i, t in enumerate(board.read("anchor", lim)):
            assert all(r >> i & 1 and r.bit_count() >= 4 for r in t)
            self.low[i] = t
            j = board.n - i - 1
            if i < j:
                self.low[j] = {board.reflect(r): q for r, q in t.items()}
        assert sorted(self.low) == list(board.X)
        self.costs = lru_cache(None)(self._costs)

    def _costs(self, active):
        """Intrinsic triples through both fixed sites and separately through each."""
        a, b = active
        assert a != b
        H = self.board.hull
        P = (1 << a) | (1 << b)
        result = []
        for r in self.low[a].keys() & self.low[b].keys():
            shared = sum(bool(H[P | (1 << i)] & ~r) for i in bits(r ^ P))
            x = self.low[a][r] - shared
            y = self.low[b][r] - shared
            assert min(x, y) >= 0
            result.append((r, shared, (x, y)))
        return result
