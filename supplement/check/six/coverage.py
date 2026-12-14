"""Disjoint parameter ranges and the corresponding choices of subfamily."""
from .bands import Case, sweep
from .prefix import allowance


def short(n):
    """Original minimum 4 with r >= 7, or 5 with r >= 7 and s >= 8."""
    assert 50 <= n <= 79
    # Larger r are already excluded in prefix.check().
    for a in (4, 5):
        for r in range(7, 8 if n <= 65 else 9):
            loss = allowance(n, r, a)
            for s in (r, r+1, 15):
                if a == 5 and s < 8:
                    continue
                # For s>=r+2 use the first r+1 levels only.
                yield Case(n, r, a, r, s, loss, min(s,r+2), r, 'cross')

def upper(n):
    """After the common-pair bounds, all cases with a >= 7 or r >= 8."""
    assert 50 <= n <= 79
    if n >= 73:
        yield Case(n,8,8,8,8,method='split')
        yield Case(n,9,8,8,8,57,method='class')
        yield Case(n,8,8,15,15,common=9)
    if n >= 66:
        for a in (6,7):
            loss = allowance(n,8,a)
            fewer = 8 + allowance(n,8,a+1)
            yield Case(n,8,a,8,8,loss,pair=8,method='split')
            yield Case(n,8,a,8,8,min(loss,fewer),pair=8,method='cross')
            yield Case(n,8,a,8,15,loss,common=9,pair=8,method='cross')
    yield Case(n,7,7,7,8,common=8,method='split')
    yield Case(n,8,7,7,8,8,common=8,method='class')
    yield Case(n,7,7,9,9,common=9)
    yield Case(n,7,7,15,15,common=10)
    yield Case(n,8,7,7,7,43,method='class')
    if n >= 68:
        yield Case(n,7,7,7,7,method='split')
    else:
        yield Case(n,7,7,7,7,method='split',first=3,last=5)
        yield Case(n,7,7,7,7,method='edge')


def test(case, width=4):
    from .area import refine

    states = sweep(case,64,width,2)
    final, calls = refine(case,states)
    assert not final, (case, final[0], len(final))
    return calls

def tall(n):
    """Minimum six with longer witnesses, plus the undistinguished cases."""
    assert 39 <= n <= 79
    top = 7 if n <= 40 else 8 if n <= 50 else 9 if n <= 61 else 10 if n <= 73 else 11
    for t in range(top, 12):
        s = t if t <= 10 else 15
        yield Case(n,6,6,s,s,common=t)

    for s in range(7,top):
        if n >= 50 and s >= 8:
            X = allowance(n,7,6)
            yield Case(n,7,6,7,s,X,common=s,pair=7,method='split')
            yield Case(n,7,6,7,s,1,common=s,pair=7,method='cross')
        yield Case(n,7,6,6,s,s,common=s,method='class')
        if s >= 8 or n >= 62:
            yield Case(n,6,6,6,s,common=s,method='split')
    if n >= 60:
        yield Case(n,6,6,6,6,method='split')
    yield Case(n,7,6,6,6,31,method='class')
