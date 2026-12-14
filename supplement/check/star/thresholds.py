"""Least required size of an omitter in the unrestricted lemma."""
from fractions import Fraction as Q

ENDS = (
    (32,21), (33,20), (38,21), (40,22), (41,23), (44,22), (47,23),
    (48,21), (50,24), (51,21), (52,19), (54,18), (60,19), (66,20),
    (72,21), (79,22), (85,23), (93,24), (102,25), (108,26), (115,27),
    (123,28), (130,29), (138,30), (144,31), (152,32), (160,33),
    (168,34), (176,35), (184,36), (192,37), (200,38), (208,39),
    (216,40), (225,41), (234,42), (239,43),
)
RATIOS = ((240,Q(7,50)), (300,Q(3,25)), (500,Q(1,10)), (1000,Q(3,40)))


def threshold(n):
    assert n >= 15
    if n < 32:
        return (2*n+2)//3
    if n < 240:
        return next(t for stop,t in ENDS if n <= stop)
    ratio = min(t for start,t in RATIOS if n >= start)
    return -((1-n)*ratio//1)
