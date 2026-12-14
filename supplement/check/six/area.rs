//! Distinct labels forced outside simultaneous occupied areas.
//! For each reflected pivot c and congruence z modulo 6, report
//! an upper on the sum of distinct destination labels and an upper
//! on the number of sources of any one label at each pitch.
use std::io::{self, Read};
type Mask = u128;
const N: usize = 80;
const D: usize = 28;
const Z: usize = 6;
const INF: u8 = 255;
fn gcd(x: usize, y: usize) -> usize {
    if y == 0 {
        x
    } else {
        gcd(y, x % y)
    }
}
// A nonempty trace forms an AP iff each term after the first has a predecessor.
fn ap(v: Mask) -> bool {
    if v == 0 {
        return false;
    }
    let s = v & (v - 1);
    s == 0 || s & !(v << (s.trailing_zeros() - v.trailing_zeros())) == 0
}
// Height of the necessary missing rectangle, before clipping at c.
// The two terms to the right of the label must give unequal gaps.
fn need(n: usize, d: usize, q: usize, x: usize, row: Mask) -> u8 {
    let mut a = 0;
    for j in (x + q..n).step_by(q) {
        if row >> j & 1 != 0 {
            if a == 0 {
                a = j - x;
                continue;
            }
            if j - x == 2 * a && a > d {
                return 0;
            }
            return ((n - 1 - j) / q + 1) as u8;
        }
    }
    0
}
#[derive(Copy, Clone)]
struct Rep {
    dir: u32,
    s: [u8; 3],
}
impl Rep {
    const EMPTY: Self = Self {
        dir: 0,
        s: [INF; 3],
    };
    fn add(&mut self, d: u32, v: [u8; 3]) {
        self.dir |= d;
        for j in 0..3 {
            self.s[j] = self.s[j].min(v[j]);
        }
    }
}
fn combine(a: Rep, b: Rep) -> [u8; 3] {
    [a.s[0].max(b.s[0]), a.s[1].max(b.s[1]), a.s[2].max(b.s[2])]
}
// The axes are endpoint trims. A cell is valid if their sum is < height.
struct Grid {
    x: usize,
    y: usize,
    height: usize,
    stock: usize,
}
impl Grid {
    fn new(n: usize, m: usize, q: usize, c: usize, z: usize) -> Self {
        let r = z % q;
        let size = 1 + (n - 1 - r) / q;
        let x = (c + q - r) / q;
        let y = size - (c + q - 1 - r) / q;
        let height = size + 1 - m;
        let stock = (0..x).map(|i| y.min(height.saturating_sub(i))).sum();
        Self {
            x,
            y,
            height,
            stock,
        }
    }
    // For each multiplier, maximize 100 times profit less the
    // multiplier times area. Include invalid cells at zero cost.
    fn score(
        &self,
        budget: usize,
        items: &[(usize, usize)],
        fees: &mut [usize],
        params: &[usize],
    ) -> usize {
        if items.is_empty() {
            return 0;
        }
        let mut cash = vec![vec![0i32; self.y + 1]; self.x + 1];
        for &(i, j) in items {
            cash[i][j] += 1;
        }
        let mut upper = items.len();
        for (dst, &slope) in fees.iter_mut().zip(params) {
            let rate = slope as i32;
            let mut dp = vec![0i32; self.y + 1];
            for i in 1..=self.x {
                let mut tot = 0;
                let valid = self.height.saturating_sub(i - 1);
                for j in 0..=self.y {
                    tot += cash[i][j] * 100;
                    if j > 0 && j <= valid {
                        tot -= rate;
                    }
                    dp[j] += tot;
                }
                for j in (0..self.y).rev() {
                    dp[j] = dp[j].max(dp[j + 1]);
                }
            }
            *dst = dp[0] as usize;
            upper = upper.min((*dst + rate as usize * budget) / 100);
        }
        upper
    }
}
fn main() {
    let mut s = String::new();
    io::stdin().read_to_string(&mut s).unwrap();
    let mut tok = s.split_whitespace().map(|x| x.parse::<usize>().unwrap());
    let n = tok.next().unwrap();
    let m = tok.next().unwrap();
    let k = tok.next().unwrap();
    let p = tok.next().unwrap();
    let p2 = tok.next().unwrap();
    let g = tok.next().unwrap();
    assert!(m >= 5 && m <= k && k <= n && n <= 79 && n >= 3 * m);
    assert!(p <= p2 && p2 <= n * n);
    let dmax = (n - 1) / (k - 2);
    let qmax = (n - 1) / (m - 1);
    let caps = (0..qmax)
        .map(|_| u16::try_from(tok.next().unwrap()).unwrap())
        .collect::<Vec<_>>();
    let cap = (0..dmax).map(|_| tok.next().unwrap()).collect::<Vec<_>>();
    assert!(tok.next().is_none());
    assert!(caps.iter().all(|&x| x <= 9999) && cap.iter().all(|&x| x <= n));
    // All intervals able to meet the pivot test, grouped by pitch and residue.
    let mut lines = vec![];
    for d in 1..=qmax {
        let mut v = vec![];
        for r in 0..d {
            let mut a = vec![];
            for i in (r..=(n - 1) / 2).step_by(d) {
                let mut b = 0;
                for j in (i..n).step_by(d) {
                    b |= 1 << j;
                    if j >= i + (m - 1) * d {
                        a.push((b, i, j));
                    }
                }
            }
            v.push(a);
        }
        lines.push(v);
    }
    // Index by pivot, phase, destination pitch and physical label.
    let mut registry = vec![vec![vec![vec![Rep::EMPTY; n]; dmax + 1]; Z]; n];
    let deficit = caps[1..].iter().map(|&c| c as usize).sum::<usize>() - g;
    for d in 1..=dmax {
        for x in 0..n {
            let mut ends = vec![[[Rep::EMPTY; Z]; N]; N];
            let mut starts = ends.clone();
            for a in 0..n {
                if a + (k - 2) * d >= n {
                    break;
                }
                if a == x + d {
                    continue;
                }
                let mut core = 0u128;
                for b in (a..n).step_by(d) {
                    core |= 1 << b;
                    if b < a + (k - 2) * d || x == b + d || core >> x & 1 != 0 {
                        continue;
                    }
                    let row = core | (1 << x);
                    let l = a.min(x);
                    let r = b.max(x).min((n - 1) / 2);
                    if l > r {
                        continue;
                    }
                    let mut up = [[0u16; Z]; N];
                    let mut ok = [false; N];
                    for (qq, lines) in lines.iter().enumerate() {
                        let div = gcd(qq + 1, Z);
                        let mut group = [[0u16; Z]; N];
                        for (residue, t) in lines.iter().enumerate() {
                            // Difference arrays count compatible intervals at every pivot.
                            let mut diff = [0i16; N + 1];
                            // Empty traces may also occur among the covered ordinary intervals.
                            let mut hole = [0i16; N + 1];
                            for &(mask, i, j) in t {
                                if ap(mask & row) {
                                    diff[i] += 1;
                                    diff[j + 1] -= 1;
                                } else if qq == 0 && mask & row == 0 {
                                    hole[i] += 1;
                                    hole[j + 1] -= 1;
                                }
                            }
                            let mut v = 0;
                            let mut h = 0;
                            for i in 0..=r {
                                v += diff[i];
                                h += hole[i];
                                group[i][residue % div] = group[i][residue % div].max(v as u16);
                                if qq == 0 {
                                    ok[i] = v >= p as i16 && h + v >= p2 as i16;
                                }
                            }
                        }
                        if qq == 0 {
                            if ok[l..=r].iter().all(|x| !*x) {
                                break;
                            }
                            continue;
                        }
                        for i in l..=r {
                            for z in 0..Z {
                                up[i][z] += group[i][z % div].min(caps[qq]);
                            }
                        }
                    }
                    let mut left = [0u8; 3];
                    let mut right = left;
                    let inv = row.reverse_bits() >> (128 - n);
                    for q in 1..=3 {
                        left[q - 1] = need(n, d, q, x, row);
                        right[q - 1] = need(n, d, q, n - 1 - x, inv);
                    }
                    for i in l..=r {
                        if !ok[i] {
                            continue;
                        }
                        let v = if x <= i { left } else { right };
                        let src = 1 << (a % d);
                        for z in 0..Z {
                            if up[i][z] >= g as u16 {
                                registry[i][z][d][x].add(src, v);
                                if 2 * d <= dmax {
                                    starts[a][i][z].add(src, v);
                                    ends[b][i][z].add(src, v);
                                }
                            }
                        }
                    }
                }
            }
            if 2 * d <= dmax {
                // Two possible owners touching at w can supply an incoming label.
                // Their sources are equal. Record in the upper half of the bits
                // so reduction modulo d recovers this residue at destination 2d.
                for w in 0..n {
                    for c in 0..=(n - 1) / 2 {
                        for z in 0..Z {
                            let a = starts[w][c][z];
                            let b = ends[w][c][z];
                            if a.dir > 0 && b.dir > 0 {
                                registry[c][z][2 * d][x].add(a.dir << d, combine(a, b));
                            }
                        }
                    }
                }
            }
        }
    }
    // If the current result is already small, one may stop improving it.
    let mut stop = 0;
    for c in 0..=(n - 1) / 2 {
        'z: for z in 0..Z {
            let ids = &registry[c][z];
            let mut limits = vec![];
            let mut occ = vec![];
            for d in 1..=dmax {
                let e = if d % 2 == 0 { d / 2 } else { d };
                let direct = (1u32 << d) - 1;
                occ.push(
                    ids[d]
                        .iter()
                        .map(|v| (v.dir & direct).count_ones())
                        .max()
                        .unwrap(),
                );
                // Residue sets of size at most two form a star or a triangle.
                let mut star = [0usize; D];
                let mut tri = vec![0usize; e];
                for x in 0..n {
                    let w = ids[d][x].dir;
                    if w == 0 {
                        continue;
                    }
                    let u = x % e;
                    tri[u] += 1;
                    for j in 0..e {
                        if j == u || w >> j & 1 != 0 || (d % 2 == 0 && w >> (j + e) & 1 != 0) {
                            star[j] += 1;
                        }
                    }
                }
                tri.sort_unstable();
                limits.push(
                    cap[d - 1].min(
                        star.iter()
                            .max()
                            .copied()
                            .unwrap()
                            .max(tri.iter().rev().take(3).sum::<usize>()),
                    ),
                );
            }
            // Count individually or use one or more native grids.
            let mut bound = limits.iter().sum::<usize>();
            let grids = (1..=3)
                .map(|q| Grid::new(n, m, q, c, z))
                .collect::<Vec<_>>();
            let mut budget = [0usize; 3];
            for j in 0..3 {
                let need = if j == 0 {
                    p2
                } else {
                    (caps[j] as usize).saturating_sub(deficit)
                };
                if grids[j].stock < need {
                    continue 'z;
                }
                budget[j] = grids[j].stock - need;
            }
            if grids[1].stock + grids[2].stock + deficit < (caps[1] as usize) + (caps[2] as usize) {
                continue 'z;
            }
            let lists: &[&[usize]] = &[&[0], &[1, 0], &[2, 0], &[1, 2, 0], &[2, 1, 0]];
            'trials: for first in 0..=5.min(dmax) {
                for &qlist in lists {
                    let mut items = [vec![], vec![], vec![]];
                    let mut free = limits[..first].iter().sum::<usize>();
                    for d in first + 1..=dmax {
                        'x: for x in 0..n {
                            let rep = ids[d][x];
                            if rep.dir == 0 {
                                continue;
                            }
                            for &j in qlist {
                                if x % (j + 1) != z % (j + 1) || rep.s[j] == 0 {
                                    continue;
                                }
                                let h = rep.s[j] as usize;
                                let a = &grids[j];
                                let cell = if x <= c {
                                    (x / (1 + j) + 1, a.y.min(h))
                                } else {
                                    (a.x.min(h), (n - 1 - x) / (1 + j) + 1)
                                };
                                if cell.0 == 0 || cell.1 == 0 {
                                    continue;
                                }
                                items[j].push(cell);
                                continue 'x;
                            }
                            free += 1;
                        }
                    }
                    let fees = [
                        2, 4, 6, 8, 10, 12, 15, 17, 19, 22, 25, 30, 35, 40, 50, 60, 70, 80, 100,
                        120, 150, 200, 240, 300, 400, 500, 700,
                    ];
                    let mut area = [[0; 27]; 3];
                    let mut val = [0; 3];
                    for i in 0..3 {
                        val[i] = grids[i].score(budget[i], &items[i], &mut area[i], &fees);
                    }
                    free += val[0];
                    let mut best = val[1] + val[2];
                    if !items[1].is_empty() && !items[2].is_empty() {
                        // The deficits of pitches two and three share one budget.
                        let spend = grids[1].stock + grids[2].stock + deficit
                            - (caps[1] as usize)
                            - (caps[2] as usize);
                        for j in 0..fees.len() {
                            best = best.min((area[1][j] + area[2][j] + fees[j] * spend) / 100);
                        }
                    }
                    free += best;
                    bound = bound.min(free);
                    if bound <= stop {
                        break 'trials;
                    }
                }
            }
            println!(
                "{c} {z} {bound} {}",
                occ.iter()
                    .map(|x| x.to_string())
                    .collect::<Vec<_>>()
                    .join(" ")
            );
            stop = stop.max(bound.saturating_sub(60));
        }
    }
}
