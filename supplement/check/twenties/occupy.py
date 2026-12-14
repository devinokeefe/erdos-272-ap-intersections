"""Costs of crooked rows avoiding a prescribed repeated triple.

All bit masks below are actual sets of sites. A pair P of labels must
occur in every omitted row. A is the prescribed triple that they miss.
"""

from functools import lru_cache

from board import bits, pitch


def partition(legal, rows):
    classes = []
    for r in rows:
        for group in classes:
            if all(r & s not in legal for s in group):
                group.append(r)
                break
        else:
            classes.append([r])
    return classes


class Occupation:
    """Lower bounds for s_A = min(n-3, n-5+k_P-m_A).

    Here d = n-5 is the number of possible private sites and
    K = k_P is the number of classes in the union partition.
    """

    def __init__(self, board):
        self.B = board
        self.d = board.n - 5
        for name in ("unions", "profile", "occupied", "singles"):
            f = getattr(self, name)
            setattr(self, name, lru_cache(None)(f))

    def unions(self, P):
        B = self.B
        items = {P}
        for H in {B.hull[P | 1 << i] for i in bits((B.N - 1) ^ P)}:
            items.update([x | H for x in items])
        return sorted(items, key=lambda x: (x.bit_count(), x))

    def profile(self, P, A):
        # The full partition, its size, and the set of possible nonprivate sites.
        legal = self.B.legal
        C = P
        bare = []
        for W in self.unions(P):
            if not W & A:
                C |= W
                if W not in legal:
                    bare.append(W)
        K = len(partition(legal, bare))
        return K, C, bare

    def occupied(self, P, A):
        # U is the union of the AP parts of the omitted rows.
        # Record how many colours have a representative inside U.
        legal, d = self.B.legal, self.d
        K, C, bare = self.profile(P, A)
        possible = [W for W in self.unions(P) if not W & A]
        flags = dict.fromkeys(possible, 0)
        steps = [W for W in possible if W in legal]
        for i, group in enumerate(partition(legal, bare)):
            for W in group:
                flags[W] |= 1 << i
        best = 0
        for U in possible:
            count = flags[U].bit_count()
            spare = d - (U ^ P).bit_count()
            best = max(best, count + spare // (2 if U == P else 1))
            for H in steps:
                flags[U | H] |= flags[U]
        return min(d + 2, d + K - best)

    def singles(self, P, A):
        B = self.B
        # All ways to use a single private site outside a union.
        work = [W for W in self.unions(P) if not W & A and W != P]
        return tuple(
            tuple(
                W | 1 << i
                for W in work
                if not W >> i & 1 and B.hull[P | 1 << i] & ~(W | 1 << i)
            )
            for i in bits((B.N - 1) ^ P ^ A)
        )

    def interval(self, P, A, R):
        B, d = self.B, self.d
        K, C, bare = self.profile(P, A)
        groups = partition(B.legal, (W for W in bare if W & R in B.legal))
        choices = sum(any(X & R in B.legal for X in group) for group in self.singles(P, A))
        held = (R & ~A).bit_count() - 2 if R & P == P else 0
        return min(d + 2, d + K - min(K, len(groups)) - (d - held + choices) // 2)

    def conditional(self, P, A, R):
        d = self.d
        K, C, _ = self.profile(P, A)
        ap = R in self.B.legal
        a = (R & ~A).bit_count()
        value = self.occupied(P, A)
        if not R & C:
            value = max(value, d + K - a)
        if R & P == P and (ap or R & A):
            # A nonempty collection of crooked unions needs at least
            # one site outside R. Otherwise all K classes are unused.
            value = max(value, a - 2 + (K > 0))
        if value >= d + 2:
            return d + 2
        if ap and R.bit_count() >= 6 and pitch(R) == 1:
            value = max(value, self.interval(P, A, R))
        return min(d + 2, value)
