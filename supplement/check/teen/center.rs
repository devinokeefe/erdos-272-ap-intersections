// Direct centering for orders 13..27, after all one- and two-rows have been excluded.
// The first screen uses sparse AP populations and maximal ordinary intervals.
// The second uses private triples and closed rows in terminal.rs.
use std::cmp::{max, min};
use std::collections::HashMap;
mod terminal;
const DIGITS: &[u8] = env!("BOARD_N").as_bytes();
const N: u32 = 10 * (DIGITS[0] - b'0') as u32 + (DIGITS[1] - b'0') as u32;
const M: u32 = N - 1;
const ALL: u32 = (1 << N) - 1;
const STRICT: u32 = N * M / 2 + 2 + M / 4;

#[derive(Clone, Copy, Default)]
struct Bits([u128; 2]);
impl Bits {
    fn single(j: usize) -> Self {
        let mut bits = [0; 2];
        bits[j / 128] = 1u128 << (j % 128);
        Self(bits)
    }
    fn count_ones(self) -> u32 {
        self.0[0].count_ones() + self.0[1].count_ones()
    }
    fn pop(&mut self) -> Option<usize> {
        for i in 0..2 {
            if self.0[i] > 0 {
                let t = self.0[i].trailing_zeros() as usize;
                self.0[i] &= self.0[i] - 1;
                return Some(i * 128 + t);
            }
        }
        None
    }
}
impl std::ops::BitAnd for Bits {
    type Output = Self;
    fn bitand(self, other: Self) -> Self {
        Self([self.0[0] & other.0[0], self.0[1] & other.0[1]])
    }
}
impl std::ops::BitOrAssign for Bits {
    fn bitor_assign(&mut self, other: Self) {
        self.0[0] |= other.0[0];
        self.0[1] |= other.0[1];
    }
}
fn gcd(mut a: u32, mut b: u32) -> u32 {
    while b != 0 {
        (a, b) = (b, a % b)
    }
    a
}
fn mark(x: u32) -> u32 {
    1 << x
}
fn left(x: u32) -> u32 {
    x.trailing_zeros()
}
fn right(x: u32) -> u32 {
    31 - x.leading_zeros()
}
fn range(a: u32, b: u32) -> u32 {
    (1 << (b + 1)) - (1 << a)
}
fn pitch(r: u32) -> u32 {
    left(r & (r - 1)) - left(r)
}
fn hull(r: u32) -> u32 {
    assert_eq!(r.count_ones(), 3);
    let d = gcd(pitch(r), right(r) - left(r));
    let mut out = 0;
    for i in (left(r)..=right(r)).step_by(d as usize) {
        out |= mark(i);
    }
    out
}

#[derive(Clone, Copy, Default)]
struct Pool {
    ord: Bits,
    low: Bits,
    high: Bits,
}
impl Pool {
    fn and(self, b: Pool) -> Pool {
        Pool {
            ord: self.ord & b.ord,
            low: self.low & b.low,
            high: self.high & b.high,
        }
    }
}

struct Stock {
    windows: Vec<(u32, u32)>,
    ok: Vec<Pool>,
    crt: [Pool; 12],
    fives: [Bits; 5],
    sevens: [Bits; 7],
}

impl Stock {
    fn new(h: u32, triples: &[u32]) -> Self {
        let mut z = Stock {
            windows: Vec::new(),
            ok: vec![Pool::default(); triples.len()],
            crt: [Pool::default(); 12],
            fives: [Bits::default(); 5],
            sevens: [Bits::default(); 7],
        };
        let mut n = [0; 3];
        for d in 1..=M / 2 {
            let j = if d == 1 {
                0
            } else if d <= 3 {
                1
            } else {
                2
            };
            for a in 0..=min(h, M - 2 * d) {
                let mut r = mark(a) | mark(a + d);
                for b in (a + 2 * d..N).step_by(d as usize) {
                    r |= mark(b);
                    if b < h {
                        continue;
                    }
                    assert!(n[j] < 256);
                    let bit = Bits::single(n[j]);
                    n[j] += 1;
                    if d == 1 {
                        z.windows.push((a, b));
                    } else if d == 5 {
                        z.fives[(a % 5) as usize] |= bit;
                    } else if d == 7 {
                        z.sevens[(a % 7) as usize] |= bit;
                    } else {
                        for u in 0..12 {
                            let k = gcd(12, d);
                            if u % k == a % k {
                                if j == 1 {
                                    z.crt[u as usize].low |= bit;
                                } else {
                                    z.crt[u as usize].high |= bit;
                                }
                            }
                        }
                    }
                    for (i, &w) in triples.iter().enumerate() {
                        let t = w & r;
                        if t == 0 || (t == w && hull(w) != w) {
                            continue;
                        }
                        match j {
                            0 => z.ok[i].ord |= bit,
                            1 => z.ok[i].low |= bit,
                            _ => z.ok[i].high |= bit,
                        }
                    }
                }
            }
        }
        z
    }
    fn best(&self, p: Pool, phase: u32) -> u32 {
        let mut peak = 0;
        let mut u = phase;
        while u > 0 {
            let mask = self.crt[left(u) as usize];
            u &= u - 1;
            peak = max(
                peak,
                (mask.low & p.low).count_ones() + (mask.high & p.high).count_ones(),
            );
        }
        peak + self
            .fives
            .iter()
            .map(|&m| (m & p.high).count_ones())
            .max()
            .unwrap()
            + self
                .sevens
                .iter()
                .map(|&m| (m & p.high).count_ones())
                .max()
                .unwrap()
    }
}

#[derive(Clone, Copy)]
struct Pattern {
    pairs: [u32; 7],
    traces: [u32; 7],
    count: usize,
}

fn pattern(kind: usize, gmask: u32) -> Pattern {
    let w = if kind == 0 { [11, 21, 38] } else { [7, 11, 28] };
    let pairs = if kind == 0 {
        [3, 5, 6, 33, 18, 12, 0]
    } else {
        [12, 5, 6, 9, 10, 17, 18]
    };
    let num = if kind == 0 { 6 } else { 7 };
    let width = if kind == 0 { 6 } else { 5 };
    let mut dp = [999; 128];
    let mut prev = [(0, 0); 128];
    dp[0] = 0;
    for used in 0..1 << num {
        for j in 0..num {
            if used >> j & 1 != 0 {
                continue;
            }
            let mut union = 0u32;
            for t in 0..1 << width {
                if t & pairs[j] != pairs[j] {
                    continue;
                }
                if (0..3).any(|i| t & w[i] == 0 || (gmask >> i & 1 == 0 && t & w[i] == w[i])) {
                    continue;
                }
                if (0..num).any(|i| used >> i & 1 != 0 && t & pairs[i] == pairs[i]) {
                    continue;
                }
                union |= t;
            }
            let cost = if union == 0 {
                0
            } else {
                N - 2 - width + union.count_ones()
            };
            let next = used | (1 << j);
            if dp[used] + cost < dp[next] {
                dp[next] = dp[used] + cost;
                prev[next] = (j, union);
            }
        }
    }
    let mut used = (1 << num) - 1;
    let mut z = Pattern {
        pairs: [0; 7],
        traces: [0; 7],
        count: 0,
    };
    while used != 0 {
        let (j, mask) = prev[used];
        used ^= 1 << j;
        if mask == 0 {
            continue;
        }
        z.pairs[z.count] = pairs[j];
        z.traces[z.count] = mask;
        z.count += 1;
    }
    for t in 0..1 << width {
        if (0..3).any(|i| t & w[i] == 0 || (gmask >> i & 1 == 0 && t & w[i] == w[i])) {
            continue;
        }
        assert!((0..num).any(|i| t & pairs[i] == pairs[i]) || (kind == 0 && t == 56));
    }
    z
}

#[derive(Clone, Copy, Default)]
struct Class {
    core: u32,
    ground: u32,
    width: u32,
    one: u32,
    cap: u32,
}
impl Class {
    fn new(core: u32, ground: u32, one: u32) -> Self {
        // Width of the positive divisors of the pitch under divisibility, pitches <=26.
        let width = if [6, 10, 12, 14, 15, 18, 20, 21, 22, 24, 26].contains(&pitch(core)) {
            2
        } else {
            1
        };
        let cap = if core & !ground != 0 {
            one
        } else {
            max(one, ground.count_ones() - core.count_ones())
        };
        Class {
            core,
            ground,
            width,
            one,
            cap,
        }
    }
    fn crop(&self, interval: u32) -> u32 {
        min(
            self.cap,
            max(
                self.one,
                self.width * (self.ground & !interval).count_ones(),
            ),
        )
    }
}

#[derive(Clone, Copy)]
struct Bound {
    classes: [Class; 7],
    num: usize,
    exp: [u32; 7],
    score: u32,
}
impl Bound {
    fn new(kind: usize, p: &Pattern, x: &[u32; 6], g: u32) -> Bound {
        let mut z = Bound {
            classes: [Class::default(); 7],
            num: p.count,
            exp: [0; 7],
            score: 3 - g.count_ones(),
        };
        let physical = |t: u32| {
            (0..6)
                .filter(|i| t >> i & 1 != 0)
                .fold(0, |r, i| r | mark(x[i]))
        };
        let unused = ALL ^ physical(if kind == 0 { 63 } else { 31 });
        for i in 0..p.count {
            z.classes[i] = Class::new(physical(p.pairs[i]), unused | physical(p.traces[i]), 0);
        }
        if kind == 0 {
            z.classes[z.num] = Class::new(hull(physical(56)), unused | physical(56), 1);
            z.num += 1;
        }
        z.score += z.classes[..z.num].iter().map(|p| p.cap).sum::<u32>();
        z
    }
    fn donor(&self, i: u32) -> Bound {
        let mut z = *self;
        for j in 0..self.num {
            let p = &self.classes[j];
            if p.core & !i != 0 {
                continue;
            }
            z.exp[j] |= i;
            let cap = p.crop(z.exp[j]);
            z.score -= p.cap - cap;
            z.classes[j].cap = cap;
        }
        z
    }
}

// Rows consist of right endpoints of ordinary slots at fixed starts.
fn frontier(
    rows: &[u32; N as usize],
    start: u32,
    pivot: u32,
    prior: u32,
    b: &Bound,
    total: u32,
) -> bool {
    if total + b.score < STRICT {
        return false;
    }
    if start > pivot {
        return true;
    }
    let mut ends = rows[start as usize] & !((1 << (prior + 1)) - 1);
    let mut available = total;
    while ends != 0 {
        let y = right(ends);
        let updated = b.donor(range(start, y));
        if frontier(rows, start + 1, pivot, y, &updated, available) {
            return true;
        }
        available -= 1;
        if available + b.score < STRICT {
            return false;
        }
        ends ^= mark(y);
    }
    frontier(rows, start + 1, pivot, prior, b, available)
}

struct Cases {
    map: HashMap<u32, usize>,
    stocks: Vec<Stock>,
    pat: Vec<Pattern>,
    seen: [[u64; 4]; 2],
    difficult: [[u64; 4]; 2],
    open: [[u64; 4]; 2],
    tail: Vec<(usize, [u32; 6], u32)>,
}
impl Cases {
    fn new() -> Self {
        let triples = (0u32..=ALL)
            .filter(|r| r.count_ones() == 3)
            .collect::<Vec<_>>();
        let map = triples
            .iter()
            .enumerate()
            .map(|(i, &w)| (w, i))
            .collect::<HashMap<_, _>>();
        let stocks = (0..N).map(|h| Stock::new(h, &triples)).collect();
        let pat = (0..16).map(|j| pattern(j / 8, j as u32 % 8)).collect();
        Cases {
            map,
            stocks,
            pat,
            seen: [[0; 4]; 2],
            difficult: [[0; 4]; 2],
            open: [[0; 4]; 2],
            tail: Vec::new(),
        }
    }

    fn test(&mut self, kind: usize, x: [u32; 6]) {
        let [a, b, c, d, e, f] = x.map(mark);
        let ws = if kind == 0 {
            [a | b | d, a | c | e, b | c | f]
        } else {
            [a | b | c, a | b | d, c | d | e]
        };
        let mut first = 0;
        let mut last = M;
        let mut g = 0u32;
        let mut phase = 4095;
        for (j, &w) in ws.iter().enumerate() {
            assert_eq!(w.count_ones(), 3);
            first = max(first, left(w));
            last = min(last, right(w));
            if hull(w) == w {
                g |= 1 << j;
                let h = gcd(pitch(w), 12);
                for u in 0..12 {
                    if u % h != left(w) % h {
                        phase &= !mark(u);
                    }
                }
            }
        }
        assert!(first <= last && phase != 0);
        let genuine = g.count_ones() as usize;
        self.seen[kind][genuine] += 1;
        let ids = ws.map(|x| self.map[&x]);
        let limit = Bound::new(kind, &self.pat[kind * 8 + g as usize], &x, g);
        let mut hard = false;
        let mut pivots = 0;
        for h in first..=last {
            let stock = &self.stocks[h as usize];
            let p = stock.ok[ids[0]].and(stock.ok[ids[1]]).and(stock.ok[ids[2]]);
            let total = p.ord.count_ones() + stock.best(p, phase);
            if total + limit.score < STRICT {
                continue;
            }
            hard = true;
            let mut rows = [0; N as usize];
            let mut r = p.ord;
            while let Some(j) = r.pop() {
                let (a, b) = stock.windows[j];
                rows[a as usize] |= mark(b);
            }
            if frontier(&rows, 0, h, 0, &limit, total) {
                pivots |= mark(h);
            }
        }
        if hard {
            self.difficult[kind][genuine] += 1;
        }
        if pivots != 0 {
            self.open[kind][genuine] += 1;
            self.tail.push((kind, x, pivots));
        }
    }

    fn enumerate(&mut self, end: u32) {
        for a in 0..end {
            for b in a + 1..N {
                for c in b + 1..N {
                    if (a, b, c) > (M - c, M - b, M - a) {
                        continue;
                    }
                    for d in 0..N {
                        if [a, b, c].contains(&d) {
                            continue;
                        }
                        for e in 0..N {
                            if [a, b, c, d].contains(&e) {
                                continue;
                            }
                            for f in 0..N {
                                if (a, b, c) == (M - c, M - b, M - a)
                                    && (d, e, f) > (M - f, M - e, M - d)
                                {
                                    continue;
                                }
                                if ![a, b, c, d, e].contains(&f) {
                                    self.test(0, [a, b, c, d, e, f]);
                                }
                            }
                        }
                    }
                }
                if a + b > M {
                    continue;
                }
                for c in 0..N {
                    if [a, b].contains(&c) {
                        continue;
                    }
                    for d in c + 1..N {
                        if [a, b].contains(&d) {
                            continue;
                        }
                        for e in 0..N {
                            if [a, b, c, d].contains(&e) {
                                continue;
                            }
                            if a + b == M && (c, d, e) > (M - d, M - c, M - e) {
                                continue;
                            }
                            self.test(1, [a, b, c, d, e, 0]);
                        }
                    }
                }
            }
        }
        eprintln!(
            "n={} total={:?} frontier={:?} remaining={:?}",
            N, self.seen, self.difficult, self.open
        );
    }
}
fn main() {
    assert_eq!(DIGITS.len(), 2);
    assert!((13..=27).contains(&N));
    if std::env::args().nth(1).as_deref() == Some("tetra") {
        assert!(N <= 19);
        terminal::tetra();
        return;
    }
    let mut z = Cases::new();
    z.enumerate(N / 2);
    let five = (N - 4..=N).product::<u32>() as u64;
    let fixed = if N % 2 == 1 { (N / 2) * (N / 2 - 1) } else { 0 };
    assert_eq!(z.seen[0].iter().sum::<u64>(), five * (N - 5) as u64 / 12);
    assert_eq!(z.seen[1].iter().sum::<u64>(), (five / 4 + fixed as u64) / 2);
    terminal::finish(&z.tail);
}
