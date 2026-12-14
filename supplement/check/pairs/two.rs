//! Short witness systems containing actual pairs on orders 13..27.
use std::cmp::max;
const MAX: usize = 27;
const GROUPS: usize = 91; // 2+...+13, and unused group 0

fn pop(r: u32) -> usize {
    r.count_ones() as usize
}
fn low(r: u32) -> usize {
    r.trailing_zeros() as usize
}
fn high(r: u32) -> usize {
    31 - r.leading_zeros() as usize
}
fn atom(r: u32) -> u32 {
    r & r.wrapping_neg()
}
fn pick(mut r: u32) -> impl Iterator<Item = u32> {
    std::iter::from_fn(move || {
        if r == 0 {
            None
        } else {
            let b = atom(r);
            r ^= b;
            Some(b)
        }
    })
}
fn interval(x: usize, y: usize) -> u32 {
    (2u32 << y) - (1u32 << x)
}
fn prime_width(d: usize) -> usize {
    // The divisor poset is a chain, or two chains covering all divisors.
    if [6, 10, 12, 14, 15, 18, 20, 21, 22, 24, 26].contains(&d) {
        2
    } else {
        1
    }
}
fn genuine(t: u32) -> bool {
    pop(t) == 2 || low(t) + high(t) == 2 * low(t & (t - 1))
}

#[derive(Clone)]
struct Stock {
    starts: [u32; MAX],
    residues: [u64; GROUPS],
}
impl Stock {
    fn build(n: usize, p: usize, triples: &[u32]) -> Vec<Stock> {
        let mut available = vec![
            Stock {
                starts: [0; MAX],
                residues: [0; GROUPS]
            };
            triples.len()
        ];
        for d in 1..=(n - 1) / 2 {
            for r in 0..d {
                let id = d * (d - 1) / 2 + r;
                let mut used = 0;
                for x in (r..=p).step_by(d) {
                    let mut m = 0;
                    for y in (x..n).step_by(d) {
                        m |= 1 << y;
                        if y < p || y < x + 2 * d {
                            continue;
                        }
                        if d > 1 {
                            assert!(used < 64);
                        }
                        for (w, slot) in triples.iter().zip(&mut available) {
                            if m & w == 0 || (m & w == *w && !genuine(*w)) {
                                continue;
                            }
                            if d == 1 {
                                slot.starts[y] |= 1 << x;
                            } else {
                                slot.residues[id] |= 1 << used;
                            }
                        }
                        used += 1;
                    }
                }
            }
        }
        available
    }

    // Each genuine pitch has a unique residue. Combine exactly by CRT.
    #[inline]
    fn nonunit(a: &Self, b: &Self, c: &Self) -> usize {
        let f = |d: usize, r: usize| {
            let j = d * (d - 1) / 2 + r;
            (a.residues[j] & b.residues[j] & c.residues[j]).count_ones() as usize
        };
        let seven = (0..7).map(|r| f(7, r)).max().unwrap();
        let eleven = (0..11).map(|r| f(11, r)).max().unwrap();
        let mut even = [0usize; 2];
        for r in 0..10 {
            even[r % 2] = max(even[r % 2], f(5, r % 5) + f(10, r));
        }
        even[0] += f(2, 0);
        even[1] += f(2, 1);
        let mut four = [0; 4];
        for i in 0..4 {
            four[i] = f(4, i) + max(f(8, i), f(8, i + 4)) + even[i % 2];
        }
        let mut three = [0; 3];
        for j in 0..3 {
            three[j] = f(3, j) + max(f(9, j), max(f(9, j + 3), f(9, j + 6)));
        }
        let mut peak = 0;
        for r in 0..12 {
            peak = max(peak, f(12, r) + f(6, r % 6) + four[r % 4] + three[r % 3]);
        }
        let thirteen = (0..13).map(|r| f(13, r)).max().unwrap();
        seven + eleven + thirteen + peak
    }
}

// k=0: actual ab, acx, bcy with x=y allowed and ab unique.
// k=1: actual ab, ac, bcx. At most one extra pair (bc or ax).
// k=2: actual ab, ac, bc. No other pair is possible.
fn assess(
    n: usize,
    stock: &[Vec<Stock>],
    map: &std::collections::HashMap<u32, usize>,
    ab: u32,
    t: u32,
    u: u32,
    k: usize,
) -> usize {
    let all = (1u32 << n) - 1;
    let witnesses = [ab, t, u];
    let g = [true, genuine(t), genuine(u)];
    let marked = ab | t | u;
    let mut pairs = vec![];
    for x in pick(marked) {
        for y in pick(marked) {
            if x < y && witnesses.iter().all(|&w| w & (x | y) != 0) {
                pairs.push(x | y);
            }
        }
    }
    assert_eq!(pairs.len(), [5, 4, 3][k]);
    let mut areas = [0; 5];
    let mut trace = marked;
    while trace > 0 {
        if (0..3)
            .all(|j| trace & witnesses[j] != 0 && (g[j] || trace & witnesses[j] != witnesses[j]))
        {
            let first = pairs.iter().position(|&p| p & trace == p).unwrap();
            areas[first] |= trace;
        }
        trace = (trace - 1) & marked;
    }
    let mut crop = [Crop::default(); 5];
    for j in 0..pairs.len() {
        let core = pairs[j];
        let uncovered = areas[j] | (all ^ marked);
        assert!(core & uncovered == core);
        crop[j] = Crop {
            core,
            uncovered,
            width: prime_width(high(core) - low(core)),
            value: pop(uncovered ^ core),
        };
    }
    let initial = [1, 3, 3][k]
        + (!g[1]) as usize
        + (!g[2]) as usize
        + crop.iter().map(|p| p.value).sum::<usize>();
    let mut survivors = 0;
    let spare = (k == 1) as usize;
    let [i, j, k] = witnesses.map(|w| map[&w]);
    let lo = witnesses.iter().map(|&w| low(w)).max().unwrap();
    let hi = witnesses.iter().map(|&w| high(w)).min().unwrap();
    for p in lo..=hi {
        let (a, b, c) = (&stock[p][i], &stock[p][j], &stock[p][k]);
        let mut starts = [0; MAX];
        let mut total = initial + Stock::nonunit(a, b, c);
        for y in p..n {
            starts[y] = a.starts[y] & b.starts[y] & c.starts[y];
            total += pop(starts[y]);
        }
        let target = n * (n - 1) / 2 + 2 + (n - 1) / 4;
        if total >= target
            && visit(&starts, p, n - 1, p + 1, crop, total - target)
            && !full_color(n, witnesses, p, target - 1 - 3 - spare)
        {
            survivors |= 1u32 << p;
        }
    }

    pop(survivors)
}

fn full_color(n: usize, witnesses: [u32; 3], pivot: usize, budget: usize) -> bool {
    let mut ap = vec![false; 1 << n];
    for i in 0..n {
        for d in 1..n {
            let mut s = 0;
            for j in (i..n).step_by(d) {
                s |= 1 << j;
                ap[s] = true;
            }
        }
    }
    let mut masks = ((1u32 << pivot)..(1u32 << n))
        .filter(|&x| {
            pop(x) >= 3
                && low(x) <= pivot
                && !witnesses.contains(&x)
                && witnesses.iter().all(|&w| ap[(w & x) as usize])
        })
        .collect::<Vec<_>>();
    for k in 0..4 {
        match k {
            0 | 1 => masks.reverse(),
            2 => masks.sort_unstable_by_key(|&x| (pop(x), !x)),
            _ => masks.sort_unstable_by_key(|&x| (high(x) - low(x), !x)),
        }
        let mut classes = Vec::<Vec<u32>>::new();
        for &x in &masks {
            if let Some(c) = classes
                .iter_mut()
                .find(|c| c.iter().all(|&y| !ap[(y & x) as usize]))
            {
                c.push(x)
            } else {
                classes.push(vec![x]);
                if classes.len() > budget {
                    break;
                }
            }
        }
        if classes.len() <= budget {
            return true;
        }
    }
    false
}

#[derive(Clone, Copy, Default)]
struct Crop {
    core: u32,
    uncovered: u32,
    width: usize,
    value: usize,
}
// Descend by right endpoint. Earlier selected intervals already pay for any
// subinterval, so only starts strictly smaller than the current minimum matter.
fn visit(
    starts: &[u32; MAX],
    p: usize,
    hi: usize,
    lim: usize,
    z: [Crop; 5],
    surplus: usize,
) -> bool {
    if hi < p {
        return true;
    }
    let mut options = starts[hi] & ((1 << lim) - 1);
    let mut spare = surplus;
    while options != 0 {
        let a = low(options);
        let window = interval(a, hi);
        let mut next = z;
        let mut saved = 0;
        for q in &mut next {
            if q.core == 0 || q.core & window != q.core {
                continue;
            }
            q.uncovered &= !window;
            let cap = max((pop(q.core) > 2) as usize, pop(q.uncovered) * q.width);
            if cap < q.value {
                saved += q.value - cap;
                q.value = cap;
            }
        }
        if saved <= spare && (a == 0 || hi == p || visit(starts, p, hi - 1, a, next, spare - saved))
        {
            return true;
        }
        if spare == 0 {
            return false;
        }
        spare -= 1;
        options &= options - 1;
    }
    hi == p || visit(starts, p, hi - 1, lim, z, spare)
}

fn main() {
    let n: usize = std::env::args().nth(1).unwrap().parse().unwrap();
    assert!((13..=27).contains(&n));
    let all = (1u32 << n) - 1;
    let mut sets = vec![];
    for x in 0..n {
        for y in 0..x {
            let p = (1 << x) | (1 << y);
            sets.push(p);
            for z in 0..y {
                let t = p | (1 << z);
                sets.push(t);
            }
        }
    }
    let map = sets.iter().enumerate().map(|(i, &t)| (t, i)).collect();
    let stock = (0..n)
        .map(|p| Stock::build(n, p, &sets))
        .collect::<Vec<_>>();
    let mut total = [0usize; 2];
    let mut hard = [0usize; 2];
    let mut pivots = 0;
    for (&ab, a) in sets.iter().filter(|&&t| pop(t) == 2).map(|p| (p, atom(*p))) {
        let b = ab ^ a;
        for c in pick(all ^ ab) {
            for x in pick(all ^ ab ^ c) {
                for y in pick(all ^ ab ^ c) {
                    if x == y && x < c {
                        continue;
                    }
                    let k = (x == y) as usize;
                    total[k] += 1;
                    let m = assess(n, &stock, &map, ab, a | c | x, b | c | y, 0);
                    pivots += m;
                    if m > 0 {
                        hard[k] += 1;
                    }
                }
            }
        }
    }
    let mut extra = [0; 2];
    let mut visited = [0; 2];
    for a in pick(all) {
        for b in pick(all ^ a) {
            for c in pick(all ^ a ^ b) {
                if b > c {
                    continue;
                }
                for x in pick(all ^ a ^ b ^ c) {
                    visited[0] += 1;
                    extra[0] += assess(n, &stock, &map, a | b, a | c, b | c | x, 1);
                }
                if a < b {
                    visited[1] += 1;
                    extra[1] += assess(n, &stock, &map, a | b, a | c, b | c, 2);
                }
            }
        }
    }
    assert_eq!(visited[0], n * (n - 1) * (n - 2) * (n - 3) / 2);
    assert_eq!(visited[1], n * (n - 1) * (n - 2) / 6);
    assert_eq!(extra, [0, 0]);
    assert_eq!(total[0], n * (n - 1) * (n - 2) * (n - 3) * (n - 4) / 2);
    assert_eq!(total[1], n * (n - 1) * (n - 2) * (n - 3) / 4);
    assert_eq!(hard, [0, 0]);
    assert_eq!(pivots, 0);
    eprintln!("n={n} exclusive={total:?} multiple={visited:?} failed={pivots}");
}
