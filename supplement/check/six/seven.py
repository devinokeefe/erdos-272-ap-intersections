"""Sevens after removing sixes, with a conditional catalogue price."""
from dataclasses import replace
from subprocess import check_output
from . import area, bands, prices
from .prefix import allowance


def locate(n, k, p, q, groups, six=None):
    """One simultaneous bound for the debit in each group of states."""
    assert 6 <= k <= n <= 79
    lines = [f"{n} {k} {len(groups)}"]
    for sts in groups:
        L = min(x.lo for x in sts)
        covered = min(x.lo + x.extra for x in sts)
        g = min(x.g for x in sts)
        caps = tuple(map(max, zip(*(x.ceilings for x in sts))))
        assert len(caps) == (n-1)//(k-1)-1
        lines.append(" ".join(map(str,[L,covered,g,*caps])))
    assert 0 <= q <= p
    def rows(t, price):
        return prices.catalogue(prices.executable("shapes"), 79, t, price)
    entries = []
    if six is not None:
        assert k == 6 and q <= six <= p
        for a,f,j in rows(6,six):
            if a.bit_count() == 6 and (w := (q if j == 1 else six) - f) > 0:
                entries.append(f"{a} {w}")
        k += 1
    for a,f,j in rows(k,p):
        if (w := (q if j == 1 else p) - f) > 0:
            entries.append(f"{a} {w}")
    data = "\n".join([*lines,str(len(entries)),*entries]) + "\n"
    result = check_output([prices.executable("located")], input=data, text=True)
    values = list(map(int,result.split()))
    assert len(values) == len(groups)
    return values


class Remove:
    def __init__(self, split):
        self.split = split
        self.values = {}

    def __call__(self, case, L):
        if self.split:
            all_sizes = replace(case, k=6, method='split')
            return max(0, bands.contact(all_sizes, L) - (case.n - 2))
        return bands.contact(replace(case, method='cross'), L)

    def offers(self, case, L, J, w):
        credit = 6*(case.n-2) if self.split else 0
        yield 21,15,bands.debit(case.n,7,21,15) - credit
        if L in self.values:
            yield 24,15,self.values[L] - credit


def check_order(n, trace=False):
    assert 50 <= n <= 79
    work = []
    queries = []
    for split in (True, False):
        X = allowance(n,7,6) if split else 7
        case = bands.Case(n,7,6,7,7,X,method=Remove(split))
        states = bands.sweep(case,64,4,2)
        work.append((case,states))
        queries.extend(states[i:i+3] for i in range(0,len(states),3))
    if not queries:
        return 0
    bounds = iter(locate(n,7,24,15,queries))
    total = 0
    for case,states in work:
        for j in range(0,len(states),3):
            value = next(bounds)
            for x in states[j:j+3]:
                for t in range(x.lo,x.hi+1):
                    case.method.values[t] = value
        survivors = [u for x in states if (u := bands.remaining(case,x.lo,x.hi,2,x))]
        final,calls = area.refine(case,survivors)
        if trace:
            print(n,case.method.split,len(states),len(survivors),calls,len(final),final[:1],flush=True)
        assert not final, (n,case.method.split,final[0])
        total += calls
    assert next(bounds,None) is None
    return total


def check():
    rows = prices.catalogue(prices.executable('shapes'),79,6,6)
    assert not rows
    for n in range(50,80):
        print('Sevens',n,'area bounds',check_order(n),flush=True)
