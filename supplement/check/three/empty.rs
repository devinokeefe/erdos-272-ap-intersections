// Short rows with empty intersection. No pairs or singletons.
// No external crates. Masks grow only to the board size (at most 73).
use std::cmp::{max, min};
use std::time::Instant;
const L: usize = 73;
const D: usize = 36;
type Mask = u128;
type Sites = [usize; 6];
type Slots = [u16; D];
type Rows = [Mask; L];
fn bit(i: usize) -> Mask {
    1 << i
}
fn first(r: Mask) -> usize {
    r.trailing_zeros() as usize
}
fn last(r: Mask) -> usize {
    127 - r.leading_zeros() as usize
}
fn card(r: Mask) -> usize {
    r.count_ones() as usize
}
fn interval(a: usize, b: usize) -> Mask {
    bit(b + 1) - bit(a)
}
fn pitch(r: Mask) -> usize {
    first(r & (r - 1)) - first(r)
}
fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn hull(t: Mask) -> Mask {
    assert_eq!(card(t), 3);
    let d = gcd(pitch(t), last(t) - first(t));
    (first(t)..=last(t)).step_by(d).map(bit).sum()
}
fn width(g: usize) -> usize {
    let divs: Vec<_> = (1..=g).filter(|j| g % j == 0).collect();
    let mut ans = 0;
    for s in 1..bit(divs.len()) {
        if card(s) <= ans {
            continue;
        }
        if (0..divs.len())
            .all(|i| s & bit(i) == 0 || (0..i).all(|j| s & bit(j) == 0 || divs[i] % divs[j] != 0))
        {
            ans = card(s);
        }
    }
    ans
}

#[derive(Default, Clone, Copy)]
struct Triple {
    mask: Mask,
    lo: usize,
    hi: usize,
    is_ap: bool,
    ord: usize,
}
impl Triple {
    fn new(a: usize, b: usize, c: usize) -> Self {
        Self {
            mask: bit(a) | bit(b) | bit(c),
            lo: a,
            hi: c,
            is_ap: b - a == c - b,
            ord: 0,
        }
    }
    #[inline(always)]
    fn fits(&self, r: Mask) -> bool {
        let x = self.mask & r;
        x != 0 && (x != self.mask || self.is_ap)
    }
}
#[derive(Clone, Copy)]
struct Segment {
    mask: Mask,
    lo: usize,
    hi: usize,
}
struct Line {
    d: usize,
    residue: usize,
    slots: Vec<Segment>,
}
impl Line {
    fn new(n: usize, d: usize, residue: usize) -> Self {
        let mut slots = Vec::new();
        for a in (residue..n).step_by(d) {
            if a + 2 * d >= n {
                break;
            }
            let mut r = bit(a) | bit(a + d);
            for b in (a + 2 * d..n).step_by(d) {
                r |= bit(b);
                slots.push(Segment {
                    mask: r,
                    lo: a,
                    hi: b,
                });
            }
        }
        Self { d, residue, slots }
    }
}
#[derive(Clone, Copy, Default)]
struct Pattern {
    count: usize,
    score: usize,
    core: [Mask; 7],
    trace: [Mask; 7],
}
fn abstract_w(kind: usize) -> ([Mask; 4], [Mask; 7], usize, usize, usize) {
    match kind {
        0 => ([11, 21, 38, 0], [3, 5, 6, 33, 18, 12, 0], 3, 6, 6),
        1 => ([7, 11, 28, 0], [12, 5, 6, 9, 10, 17, 18], 3, 7, 5),
        2 => ([7, 11, 13, 14], [3, 5, 6, 9, 10, 12, 0], 4, 6, 4),
        _ => unreachable!(),
    }
}
fn pattern(n: usize, kind: usize, g: usize) -> Pattern {
    let (w, pairs, m, num, k) = abstract_w(kind);
    assert_eq!(g >> m, 0);
    let allowed = |t: Mask| (0..m).all(|i| t & w[i] != 0 && (t & w[i] != w[i] || g >> i & 1 != 0));
    for t in 0..bit(k) {
        if allowed(t) {
            assert!((kind == 0 && t == 56) || pairs[..num].iter().any(|p| t & p == *p));
        }
    }
    let mut dp = [999_999usize; 128];
    dp[0] = 0;
    let mut prev = [(0, 0); 128];
    for used in 0..1 << num {
        for j in 0..num {
            if used >> j & 1 != 0 {
                continue;
            }
            let mut u = 0;
            for t in 0..bit(k) {
                if !allowed(t) || t & pairs[j] != pairs[j] {
                    continue;
                }
                if (0..num).any(|i| used >> i & 1 != 0 && t & pairs[i] == pairs[i]) {
                    continue;
                }
                u |= t;
            }
            let fee = if u == 0 { 0 } else { n - 2 - k + card(u) };
            let v = used | (1 << j);
            if dp[used] + fee < dp[v] {
                dp[v] = dp[used] + fee;
                prev[v] = (j, u);
            }
        }
    }
    let mut used = (1 << num) - 1;
    let mut ans = Pattern::default();
    ans.score = dp[used] + m - g.count_ones() as usize;
    while used != 0 {
        let (j, u) = prev[used];
        used ^= 1 << j;
        if u != 0 {
            ans.core[ans.count] = pairs[j];
            ans.trace[ans.count] = u;
            ans.count += 1;
        }
    }
    ans
}
#[derive(Default, Clone, Copy)]
struct Group {
    core: Mask,
    domain: Mask,
    exposed: Mask,
    width: usize,
    floor: usize,
    cap: usize,
}
#[derive(Default, Clone, Copy)]
struct Bound {
    score: usize,
    groups: [Group; 7],
    num: usize,
}
impl Bound {
    fn new(n: usize, k: usize, x: Sites, g: usize, p: &Pattern, widths: &[usize; L]) -> Self {
        let (_, _, m, _, length) = abstract_w(k);
        let physical = |s: Mask| {
            (0..length)
                .filter(|i| s & bit(*i) != 0)
                .map(|i| bit(x[i]))
                .sum::<Mask>()
        };
        let blank = interval(0, n - 1) ^ physical(bit(length) - 1);
        let mut result = Self::default();
        result.score = m - g.count_ones() as usize;
        result.num = p.count + ((k == 0) as usize);
        for i in 0..result.num {
            let extra = i == p.count;
            let (core, domain, floor) = if extra {
                let xyz = physical(56);
                (hull(xyz), blank | xyz, 1)
            } else {
                (physical(p.core[i]), blank | physical(p.trace[i]), 0)
            };
            let cap = if core & !domain != 0 {
                floor
            } else {
                max(floor, card(domain) - card(core))
            };
            result.groups[i] = Group {
                core,
                domain,
                exposed: 0,
                width: widths[pitch(core)],
                floor,
                cap,
            };
            result.score += cap;
            if !extra && i + 1 == p.count {
                assert_eq!(result.score, p.score);
            }
        }
        result
    }
    fn add(&self, span: Mask) -> Self {
        let mut b = *self;
        for c in &mut b.groups[..self.num] {
            if c.core & !span != 0 {
                continue;
            }
            c.exposed |= span;
            let price = min(c.cap, max(c.floor, c.width * card(c.domain & !c.exposed)));
            b.score -= c.cap - price;
            c.cap = price;
        }
        b
    }
}
fn frontier(
    rows: &Rows,
    start: usize,
    pivot: usize,
    prior: usize,
    b: &Bound,
    mut total: usize,
    limit: usize,
) -> bool {
    if total + b.score <= limit {
        return false;
    }
    if start > pivot {
        return true;
    }
    let mut ends = rows[start] & !(bit(max(prior + 1, pivot)) - 1);
    while ends != 0 {
        let y = last(ends);
        let next = b.add(interval(start, y));
        if frontier(rows, start + 1, pivot, y, &next, total, limit) {
            return true;
        }
        total -= 1;
        if total + b.score <= limit {
            return false;
        }
        ends ^= bit(y);
    }
    frontier(rows, start + 1, pivot, prior, b, total, limit)
}

#[derive(Clone, Copy)]
struct PairCaps {
    q: [Slots; 3],
}
impl PairCaps {
    fn new(a: &[Slots; L], b: &[Slots; L], sites: [usize; 3]) -> Self {
        let mut q = [[0; D]; 3];
        for (i, v) in sites.into_iter().enumerate() {
            for d in 0..D {
                q[i][d] = min(a[v][d], b[v][d]);
            }
        }
        Self { q }
    }
    #[inline(always)]
    fn nonunit(&self) -> usize {
        let mut s = 0usize;
        for d in 0..D {
            s += max(self.q[0][d], max(self.q[1][d], self.q[2][d])) as usize;
        }
        s
    }
    #[inline(always)]
    fn third(&self, c: &[Slots; L], sites: [usize; 3]) -> usize {
        let (x, y, z) = (&c[sites[0]], &c[sites[1]], &c[sites[2]]);
        let mut s = 0u16;
        for d in 0..D {
            let a = min(self.q[0][d], x[d]);
            let b = min(self.q[1][d], y[d]);
            let c = min(self.q[2][d], z[d]);
            s += max(a, max(b, c)) as u16;
        }
        s as usize
    }
}

#[derive(Default)]
struct Stats {
    seen: u64,
    rough: u64,
    stock: u64,
    crop: u64,
    pivots: u64,
}
struct Board {
    n: usize,
    max: usize,
    ordpeak: usize,
    index: Vec<usize>,
    triples: Vec<Triple>,
    ord: Vec<Rows>,
    cap: Vec<[Slots; L]>,
    bands: Vec<Vec<Line>>,
    widths: [usize; L],
    pat: [Vec<Pattern>; 3],
    upper: [usize; 3],
    counts: [Stats; 3],
    options: [[Mask; L]; L],
}
fn key(a: usize, b: usize, c: usize) -> usize {
    (a * L + b) * L + c
}
impl Board {
    fn new(n: usize) -> Self {
        assert!((28..=L).contains(&n));
        let mut index = vec![usize::MAX; L * L * L];
        let mut triples = Vec::new();
        for a in 0..n {
            for b in a + 1..n {
                for c in b + 1..n {
                    for [x, y, z] in [
                        [a, b, c],
                        [a, c, b],
                        [b, a, c],
                        [b, c, a],
                        [c, a, b],
                        [c, b, a],
                    ] {
                        index[key(x, y, z)] = triples.len();
                    }
                    triples.push(Triple::new(a, b, c));
                }
            }
        }
        let mut widths = [0; L];
        for d in 1..n {
            widths[d] = width(d);
        }
        let mut bands = vec![];
        let mut cap = vec![[[0; D]; L]; triples.len()];
        let mut ord = vec![[0; L]; triples.len()];
        let mut ordpeak = 0;
        for d in 1..=(n - 1) / 2 {
            let mut lines = vec![];
            for r in 0..d {
                let line = Line::new(n, d, r);
                if line.slots.is_empty() {
                    continue;
                }
                if d == 1 {
                    for p in 0..n {
                        ordpeak = max(
                            ordpeak,
                            line.slots.iter().filter(|s| s.lo <= p && p <= s.hi).count(),
                        );
                    }
                }
                let mut mask = 0;
                for v in (r..n).step_by(d) {
                    mask |= bit(v);
                }
                for (i, t) in triples.iter_mut().enumerate() {
                    if t.mask & mask == 0 {
                        continue;
                    }
                    let mut changes = [0i16; L + 1];
                    for s in &line.slots {
                        if !t.fits(s.mask) {
                            continue;
                        }
                        changes[s.lo] += 1;
                        changes[s.hi + 1] -= 1;
                        if d == 1 {
                            ord[i][s.lo] |= bit(s.hi);
                        }
                    }
                    let mut val = 0;
                    let mut peak = 0;
                    for x in changes {
                        val += x;
                        peak = max(peak, val);
                    }
                    assert_eq!(val, 0);
                    if d == 1 {
                        t.ord = peak as usize;
                    } else {
                        let c = u16::try_from(peak).unwrap();
                        for v in (r..n).step_by(d) {
                            cap[i][v][d - 2] = c;
                        }
                    }
                }
                lines.push(line);
            }
            if d > 1 {
                bands.push(lines);
            }
        }
        let pat = std::array::from_fn(|k| {
            (0..if k == 2 { 16 } else { 8 })
                .map(|g| pattern(n, k, g))
                .collect::<Vec<_>>()
        });
        let upper = std::array::from_fn(|k| {
            pat[k].iter().map(|p| p.score).max().unwrap() + if k == 0 { n - 6 } else { 0 }
        });
        // Every witness containing i,j needs a third site in options[i][j].
        let target = 1 + n * (n - 1) / 2 + (n - 1) / 4;
        let mut options = [[0; L]; L];
        for (id, t) in triples.iter().enumerate() {
            let mut s = [0usize; D];
            let mut cells = t.mask;
            while cells != 0 {
                let i = first(cells);
                cells &= cells - 1;
                for j in 0..D {
                    s[j] = s[j].max(cap[id][i][j] as usize);
                }
            }
            let mut disc = 0;
            while (disc + 2) * (disc + 2) + 24 < 4 * t.ord {
                disc += 1;
            }
            if t.ord + s.iter().sum::<usize>() + 7 * n - 25 <= target + disc {
                continue;
            }
            let i = t.lo;
            let j = i + pitch(t.mask);
            let k = t.hi;
            for (a, b, c) in [(i, j, k), (j, k, i), (i, k, j)] {
                options[a][b] |= bit(c);
                options[b][a] |= bit(c);
            }
        }
        Self {
            n,
            max: target,
            options,
            ordpeak,
            index,
            triples,
            ord,
            cap,
            bands,
            widths,
            pat,
            upper,
            counts: std::array::from_fn(|_| Stats::default()),
        }
    }
    fn nonunit(&self, w: &[Triple]) -> [usize; L] {
        // Tighten the one-witness bound at the current span pivot.
        // Common residues are grouped by their reduction modulo 12.
        let n = self.n;
        let mut sum = [[0u16; L]; 12];
        for group in &self.bands {
            let g = gcd(group[0].d, 12);
            let mut peak = [[0u16; L]; 12];
            for line in group {
                let mut change = [0i16; L + 1];
                for r in &line.slots {
                    if w.iter().all(|t| t.fits(r.mask)) {
                        change[r.lo] += 1;
                        change[r.hi + 1] -= 1;
                    }
                }
                let mut value = 0;
                let profile = &mut peak[line.residue % g];
                for j in 0..n {
                    value += change[j];
                    profile[j] = max(profile[j], value as u16);
                }
            }
            for i in 0..12 {
                for j in 0..n {
                    sum[i][j] += peak[i % g][j];
                }
            }
        }
        let mut result = [0; L];
        for i in 0..12 {
            if w.iter()
                .any(|t| t.is_ap && t.lo % gcd(pitch(t.mask), 12) != i % gcd(pitch(t.mask), 12))
            {
                continue;
            }
            for j in 0..n {
                result[j] = max(result[j], sum[i][j] as usize);
            }
        }
        result
    }
    fn candidate(&mut self, k: usize, x: Sites, ids: &[usize], rough_non: usize, rough_ord: usize) {
        self.counts[k].rough += 1;
        let mut witness = [Triple::default(); 4];
        let mut g = 0;
        let mut start = 0;
        let mut end = self.n - 1;
        for (i, &id) in ids.iter().enumerate() {
            let t = self.triples[id];
            witness[i] = t;
            if t.is_ap {
                g |= 1 << i;
            }
            start = max(start, t.lo);
            end = min(end, t.hi);
        }
        assert!(start <= end);
        let ws = &witness[..ids.len()];
        let p = &self.pat[k][g];
        // For 111 the uncovered exact trace has its own AP-hull deduction.
        let bound = Bound::new(self.n, k, x, g, p, &self.widths);
        assert!(bound.score <= self.upper[k]);
        if bound.score + rough_non + rough_ord <= self.max {
            return;
        }
        let mut rows = self.ord[ids[0]];
        for &id in &ids[1..] {
            for j in 0..=end {
                rows[j] &= self.ord[id][j];
            }
        }
        let mut count = [0; L];
        let mut peak = 0;
        for pivot in start..=end {
            let mut a = 0;
            for &v in &rows[..=pivot] {
                a += card(v >> pivot);
            }
            count[pivot] = a;
            peak = max(peak, a);
        }
        assert!(peak <= rough_ord);
        if peak + bound.score + rough_non <= self.max {
            return;
        }
        self.counts[k].stock += 1;
        let non = self.nonunit(ws);
        let mut crop = false;
        for pivot in start..=end {
            let total = count[pivot] + min(non[pivot], rough_non);
            if total + bound.score <= self.max {
                continue;
            }
            crop = true;
            self.counts[k].pivots += 1;
            assert!(
                !frontier(&rows, 0, pivot, 0, &bound, total, self.max),
                "n={} case={} sites={:?} pivot={}",
                self.n,
                k,
                x,
                pivot
            );
        }
        if crop {
            self.counts[k].crop += 1;
        }
    }
    #[inline(always)]
    fn pair_rectangle(&self, a: Triple, b: Triple) -> usize {
        // Missing ordinary intervals containing a crooked witness.
        let mut area = 0;
        if !a.is_ap {
            area += (a.lo + 1) * (self.n - a.hi);
        }
        if !b.is_ap {
            area += (b.lo + 1) * (self.n - b.hi);
        }
        if !a.is_ap && !b.is_ap {
            area -= (min(a.lo, b.lo) + 1) * (self.n - max(a.hi, b.hi));
        }
        area
    }
    #[inline(always)]
    fn third_rectangle(&self, a: Triple, b: Triple, c: Triple) -> usize {
        if c.is_ap {
            return 0;
        }
        let mut extra = (c.lo + 1) * (self.n - c.hi);
        if !a.is_ap && !b.is_ap {
            extra += (min(a.lo, min(b.lo, c.lo)) + 1) * (self.n - max(a.hi, max(b.hi, c.hi)));
        }
        if !a.is_ap {
            extra -= (min(a.lo, c.lo) + 1) * (self.n - max(a.hi, c.hi));
        }
        if !b.is_ap {
            extra -= (min(b.lo, c.lo) + 1) * (self.n - max(b.hi, c.hi));
        }
        extra
    }
    fn triples(&mut self) {
        let n = self.n;
        let m = n - 1;
        for a in 0..n {
            for b in a + 1..n {
                let ab = bit(a) | bit(b);
                let mut outer = self.options[a][b];
                while outer != 0 {
                    let x = first(outer);
                    outer &= outer - 1;
                    let i = self.index[key(a, b, x)];
                    let r = self.triples[i];
                    let sites = [a, b, x];
                    let mut twins = outer;
                    while twins != 0 {
                        let y = first(twins);
                        twins &= twins - 1;
                        let j = self.index[key(a, b, y)];
                        let s = self.triples[j];
                        let caps = PairCaps::new(&self.cap[i], &self.cap[j], sites);
                        let ord = r.ord.min(s.ord);
                        if b < x && self.options[x][y] & ab == ab {
                            let k = self.index[key(a, x, y)];
                            let q = self.index[key(b, x, y)];
                            let non = caps.third(&self.cap[k], sites);
                            self.counts[2].seen += 1;
                            if ord + non + self.upper[2] > self.max {
                                self.candidate(2, [a, b, x, y, 0, 0], &[i, j, k, q], non, ord);
                            }
                        }
                        if a + b > m {
                            continue;
                        }
                        self.complete(1, [a, b, x, y, 0, 0], i, j, self.options[x][y] & !ab, &caps);
                    }
                    for c in b + 1..n {
                        if c == x || (a, b, c) > (m - c, m - b, m - a) {
                            continue;
                        }
                        let mut rest = self.options[a][c] & !r.mask;
                        while rest != 0 {
                            let y = first(rest);
                            rest &= rest - 1;
                            let z = self.options[b][c] & !(r.mask | bit(y));
                            if z == 0 {
                                continue;
                            }
                            let j = self.index[key(a, c, y)];
                            let caps = PairCaps::new(&self.cap[i], &self.cap[j], sites);
                            self.complete(0, [a, b, c, x, y, 0], i, j, z, &caps);
                        }
                    }
                }
            }
        }
    }
    fn complete(
        &mut self,
        kind: usize,
        mut x: Sites,
        i: usize,
        j: usize,
        mut more: Mask,
        caps: &PairCaps,
    ) {
        let r = self.triples[i];
        let s = self.triples[j];
        let loss = self.pair_rectangle(r, s);
        let ord = (self.ordpeak - loss).min(r.ord).min(s.ord);
        self.counts[kind].seen += card(more) as u64;
        if ord + caps.nonunit() + self.upper[kind] <= self.max {
            return;
        }
        let (a, b, len) = if kind == 0 {
            (x[1], x[2], 5)
        } else {
            (x[2], x[3], 4)
        };
        let sites = if kind == 0 {
            [x[0], x[1], x[3]]
        } else {
            [x[0], x[1], x[2]]
        };
        while more != 0 {
            let z = first(more);
            more &= more - 1;
            let k = self.index[key(a, b, z)];
            let t = self.triples[k];
            let ordinary = ord
                .min(t.ord)
                .min(self.ordpeak - loss - self.third_rectangle(r, s, t));
            let non = caps.third(&self.cap[k], sites);
            if ordinary + non + self.upper[kind] <= self.max {
                continue;
            }
            x[len] = z;
            self.candidate(kind, x, &[i, j, k], non, ordinary);
        }
    }
}
fn main() {
    for arg in std::env::args().skip(1) {
        let n = arg.parse::<usize>().unwrap();
        let start = Instant::now();
        let mut b = Board::new(n);
        b.triples();
        println!(
            "empty {n}, trials {:?}, pivots {:?}, elapsed {:.3}",
            b.counts.each_ref().map(|s| s.seen),
            b.counts.each_ref().map(|s| s.pivots),
            start.elapsed().as_secs_f64()
        );
    }
}
