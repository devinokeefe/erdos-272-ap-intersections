//! Graphs of feasible members. Rows are u64 masks, flags are bit vectors
//! over the full list of possible genuine members. All costs are counts.
//!
//! Input n m c z s H t p g k mix limit quick (decimal integers).
//! An optional 14th field restricts the complete list to rows meeting its mask.
//! A positive limit requests all rows instead of the one-deletion list.
//! Output 0 0 means an aborted search, giving no information. Otherwise
//! output 1, total colors, and (rank of first vertex, number of colors)
//! for consecutive colors with equal initial rank.
//! A positive 15th field q (only with limit and field 14 zero)
//! asks for a scalar upper bound on the one-deletion count
//! conditional on q quartets sharing some AP triple.
use std::cmp::Reverse;
type Row = u64;
type Flags = Vec<u64>;

fn ap(x: Row) -> bool {
    if x == 0 {
        return false;
    }
    let rest = x & (x - 1);
    rest == 0 || x & (x << (rest.trailing_zeros() - x.trailing_zeros())) == rest
}

#[derive(Clone)]
struct Line {
    first: usize,
    last: usize,
    lo: u64,
    hi: u64,
}
impl Line {
    fn new(i: usize, j: usize) -> Line {
        // At an end pivot both phase-selected residues of pitches
        // two and three can be empty. The ordinary list is nonempty.
        if i == j {
            return Line {
                first: 0,
                last: 0,
                lo: 0,
                hi: 0,
            };
        }
        assert!(i < j);
        Line {
            first: i / 64,
            last: (j - 1) / 64,
            lo: u64::MAX << (i % 64),
            hi: u64::MAX >> (63 - (j - 1) % 64),
        }
    }
    #[inline(always)]
    fn both(&self, x: &[u64], y: &[u64]) -> usize {
        let (i, j) = (self.first, self.last);
        let a = x[i] & y[i] & self.lo;
        if i == j {
            return (a & self.hi).count_ones() as usize;
        }
        let mut z = a.count_ones() + (x[j] & y[j] & self.hi).count_ones();
        for k in i + 1..j {
            z += (x[k] & y[k]).count_ones()
        }
        z as usize
    }
}
struct Cell {
    n: usize,
    m: usize,
    c: usize,
    z: usize,
    low: usize,
    prefix: usize,
    bins: Vec<Vec<Line>>,
    runs: Vec<Row>,
    by_site: Vec<Vec<usize>>,
    full: Flags,
}
fn build(n: usize, m: usize, c: usize, z: usize) -> Cell {
    assert!(3 <= m && m <= n && n <= 62 && c < n && z <= 6);
    let mut q = Cell {
        n,
        m,
        c,
        z,
        low: 0,
        prefix: 0,
        bins: vec![],
        runs: vec![],
        by_site: vec![vec![]; n],
        full: vec![],
    };
    for d in 1..=(n - 1) / (m - 1) {
        let h = if z == 6 {
            1
        } else if d % 6 == 0 {
            6
        } else if d % 3 == 0 {
            3
        } else if d % 2 == 0 {
            2
        } else {
            1
        };
        let mut bin = vec![];
        for r in (z % h..d).step_by(h) {
            let i = q.runs.len();
            for a in (r..=c).step_by(d) {
                let mut s = 0;
                for b in (a..n).step_by(d) {
                    s |= 1 << b;
                    if b < c || b - a < (m - 1) * d {
                        continue;
                    }
                    for j in (a..=b).step_by(d) {
                        q.by_site[j].push(q.runs.len());
                    }
                    q.runs.push(s)
                }
            }
            if q.runs.len() > i {
                bin.push(Line::new(i, q.runs.len()));
            }
        }
        if d == 1 {
            q.low = q.runs.len()
        }
        if d == 1 || (z != 6 && d <= 3) {
            q.prefix = q.runs.len()
        } else if !bin.is_empty() {
            q.bins.push(bin)
        }
    }
    q.full = vec![0; q.runs.len().div_ceil(64)];
    for i in 0..q.runs.len() {
        q.full[i / 64] |= 1 << (i % 64)
    }
    q
}
#[derive(Clone)]
struct Candidate {
    row: Row,
    bits: Flags,
    other: usize,
    ordinary: usize,
    total: usize,
}
impl Cell {
    #[inline]
    // All genuine intervals, then pitches two and three (one residue
    // each by the phase), then one maximum per remaining pitch.
    // For z=6 the first two nonunit pitches join this last group.
    fn rank(&self, x: &[u64], y: &[u64]) -> (usize, usize) {
        let p = Line::new(0, self.low).both(x, y);
        let mut t = p;
        if self.prefix > self.low {
            t += Line::new(self.low, self.prefix).both(x, y);
        }
        for b in &self.bins {
            t += b.iter().map(|e| e.both(x, y)).max().unwrap();
        }
        (p, t)
    }
    fn admit(&self, s: Row) -> bool {
        if self.z == 6 {
            return true;
        }
        let d = (s & (s - 1)).trailing_zeros() - s.trailing_zeros();
        let a = s.trailing_zeros() as usize;
        !(d % 2 == 0 && a % 2 != self.z % 2 || d % 3 == 0 && a % 3 != self.z % 3)
    }
    // Expose sites in a growing interval. Only runs containing the new
    // site can fail for the first time, hence the by_site index.
    fn extend(
        &self,
        walk: &[usize],
        flags: Flags,
        row: Row,
        seen: Row,
        t: usize,
        cap: usize,
        h: Row,
        s: usize,
        pm: usize,
        gm: usize,
        out: &mut Vec<Candidate>,
    ) -> bool {
        let (p, r) = self.rank(&flags, &flags);
        if r < t || p < pm || r - p < gm {
            return true;
        }
        if walk.is_empty() {
            if (row & h != 0 || row.count_ones() as usize >= s)
                && row.count_ones() as usize >= self.m
                && row >> self.c != 0
                && row & ((2 << self.c) - 1) != 0
                && (!ap(row) || self.admit(row))
            {
                out.push(Candidate {
                    row,
                    bits: flags,
                    other: 0,
                    ordinary: p,
                    total: r,
                });
            }
            return out.len() <= cap;
        }
        let j = walk[0];
        let bit = 1 << j;
        let seen = seen | bit;
        let mut yes = flags.clone();
        let mut no = flags;
        for &k in &self.by_site[j] {
            let s = self.runs[k];
            let old = s & row;
            if old == 0 {
                if s & !seen == 0 {
                    no[k / 64] &= !(1 << (k % 64));
                }
            } else if !ap(old | bit) {
                yes[k / 64] &= !(1 << (k % 64));
            }
        }
        self.extend(&walk[1..], yes, row | bit, seen, t, cap, h, s, pm, gm, out)
            && self.extend(&walk[1..], no, row, seen, t, cap, h, s, pm, gm, out)
    }
    fn add(&self, out: &mut Vec<Candidate>, s: Row) {
        if s >> self.c == 0 || s & ((2 << self.c) - 1) == 0 {
            return;
        }
        let mut f = self.full.clone();
        for (i, &r) in self.runs.iter().enumerate() {
            if !ap(s & r) {
                f[i / 64] &= !(1 << (i % 64));
            }
        }
        let (p, t) = self.rank(&f, &f);
        out.push(Candidate {
            row: s,
            bits: f,
            other: 0,
            ordinary: p,
            total: t,
        });
    }
    // For each possible AP core, compute forbidden genuine members
    // for every label. A core trace itself is empty or an AP.
    fn labels(&self) -> Vec<Candidate> {
        let mut out = vec![];
        let mut seen = std::collections::HashSet::new();
        for d in 1..=(self.n - 1) / (self.m - 2) {
            for a in 0..self.n - (self.m - 2) * d {
                let mut run = 0;
                for b in (a..self.n).step_by(d) {
                    run |= 1 << b;
                    if b - a < (self.m - 2) * d {
                        continue;
                    }
                    let len = self.full.len();
                    let mut masks = vec![vec![0u64; len]; self.n];
                    for (i, &r) in self.runs.iter().enumerate() {
                        let y = r & run;
                        if y == 0 {
                            for j in 0..self.n {
                                if r >> j & 1 == 0 {
                                    masks[j][i / 64] |= 1 << (i % 64);
                                }
                            }
                        } else if y & (y - 1) != 0 {
                            let mut z = r & !run;
                            while z != 0 {
                                let k = z.trailing_zeros() as usize;
                                z &= z - 1;
                                if !ap(y | 1 << k) {
                                    masks[k][i / 64] |= 1 << (i % 64);
                                }
                            }
                        }
                    }
                    for (x, mut f) in masks.into_iter().enumerate() {
                        let row = run | (1 << x);
                        if row == run
                            || ap(row)
                            || row >> self.c == 0
                            || row & ((2 << self.c) - 1) == 0
                            || !seen.insert(row)
                        {
                            continue;
                        }
                        for i in 0..len {
                            f[i] ^= self.full[i]
                        }
                        let (p, t) = self.rank(&f, &f);
                        out.push(Candidate {
                            row,
                            bits: f,
                            other: 0,
                            ordinary: p,
                            total: t,
                        });
                    }
                }
            }
        }
        for &r in &self.runs {
            self.add(&mut out, r);
        }
        out
    }
    fn mask(&self, h: Row, s: usize) -> Flags {
        let mut f = self.full.clone();
        for (i, &r) in self.runs.iter().enumerate() {
            if r & h == 0 && (r.count_ones() as usize) < s {
                f[i / 64] &= !(1 << (i % 64));
            }
        }
        f
    }
    fn active(
        &self,
        out: &[Candidate],
        h: Row,
        s: usize,
        t: usize,
        p: usize,
        g: usize,
    ) -> Vec<Candidate> {
        let f = self.mask(h, s);
        let mut v = vec![];
        for x in out {
            if x.total < t || x.ordinary < p || x.total - x.ordinary < g {
                continue;
            }
            if x.row & h == 0 && (x.row.count_ones() as usize) < s {
                continue;
            }
            let (a, b) = self.rank(&x.bits, &f);
            if b < t || a < p || b - a < g {
                continue;
            }
            let o = Line::new(self.low, self.prefix).both(&x.bits, &f);
            let bits = x.bits.iter().zip(f.iter()).map(|(u, v)| u & v).collect();
            v.push(Candidate {
                row: x.row,
                bits,
                other: b - a - o,
                ordinary: a,
                total: b,
            });
        }
        v
    }

    #[inline]
    // The quick version uses the smaller of the two tail capacities
    // instead of reranking pitches >=4 on joint survivors. Shortcut tests
    // returning true only add edges. Every rejection is a necessary test.
    fn edge(
        &self,
        a: &Candidate,
        b: &Candidate,
        t: usize,
        p: usize,
        g: usize,
        mode: usize,
    ) -> bool {
        if !ap(a.row & b.row) {
            return false;
        }

        let own = a.ordinary + b.ordinary;
        let rem = a.other.min(b.other);
        if own >= p + self.low && own + rem >= t + self.low && rem >= g && mode > 0 {
            return true;
        }
        let c = Line::new(self.low, self.prefix).both(&a.bits, &b.bits);
        if c + rem < g {
            return false;
        }
        if own >= p + self.low && own + c + rem >= t + self.low && mode > 0 {
            return true;
        }
        let x = Line::new(0, self.low).both(&a.bits, &b.bits);
        if x < p || x + c + rem < t {
            return false;
        }
        if mode > 0 || (x + c >= t && c >= g) {
            return true;
        }
        let mut total = c;
        for b0 in &self.bins {
            total += b0.iter().map(|e| e.both(&a.bits, &b.bits)).max().unwrap();
        }
        total + x >= t && total >= g
    }
    fn color(
        &self,
        vertices: &[Candidate],
        t: usize,
        p: usize,
        g: usize,
        k: usize,
        mix: bool,
        mode: usize,
        h: Row,
        s: usize,
    ) -> Vec<usize> {
        // Sorted by decreasing rank, then by size and bit mask. Each
        // set is one color. A new color records its greatest rank.
        let mut sets: Vec<Vec<usize>> = vec![];
        let mut front = vec![];
        'v: for (i, a) in vertices.iter().enumerate() {
            if a.total < t {
                break;
            }
            if a.ordinary < p
                || a.total - a.ordinary < g
                || (a.row.count_ones() as usize) < s && a.row & h == 0
            {
                continue;
            }
            if ap(a.row) {
                if !mix {
                    continue;
                }
            } else if (a.row.count_ones() as usize) < k {
                continue;
            }
            'c: for set in &mut sets {
                for &j in set.iter() {
                    if self.edge(a, &vertices[j], t, p, g, mode) {
                        continue 'c;
                    }
                }
                set.push(i);
                continue 'v;
            }
            sets.push(vec![i]);
            front.push(a.total);
        }
        front
    }
}
fn sort(v: &mut [Candidate]) {
    v.sort_unstable_by_key(|x| (Reverse(x.total), x.row.count_ones(), x.row));
}

// Supplementary test with at least q members F+x, for one AP triple F.
// Use the existing graph on genuine and one-deletion rows. For any
// retained row the returned mask lists its individually possible x.
fn possible_labels(mut r: Row, f: Row, labels: Row) -> Row {
    let core = r & f;
    if core == 0 {
        return r & labels;
    }
    if core.is_power_of_two() {
        return labels;
    }
    let mut answer = labels;
    r &= labels;
    while r > 0 {
        let x = r & r.wrapping_neg();
        r ^= x;
        if !ap(core | x) {
            answer ^= x;
        }
    }
    answer
}

impl Cell {
    // Return an upper bound on the one-deletion count. No interval
    // restrictions involving a common site are imposed here.
    fn common_triple(&self, pool: &[Candidate], t: usize, p: usize, g: usize, q: u32) -> usize {
        let mut upper = 0;
        for d in 1..=(self.n - 1) / 2 {
            for a in 0..self.n - 2 * d {
                let b = a + 2 * d;
                let f = (1 << a) | (1 << (a + d)) | (1 << b);
                let mut labels: Row = ((1 << self.n) - 1) ^ f;
                if a > self.c {
                    labels &= (2 << self.c) - 1;
                }
                if b < self.c {
                    labels &= !((1 << self.c) - 1);
                }
                if labels.count_ones() < q {
                    continue;
                }
                let options: Vec<_> = self
                    .runs
                    .iter()
                    .map(|&r| possible_labels(r, f, labels))
                    .collect();
                let mut available = self.full.clone();
                for (i, v) in options.iter().enumerate() {
                    if v.count_ones() < q {
                        available[i / 64] &= !(1 << (i % 64));
                    }
                }
                let (ordinary, total) = self.rank(&available, &available);
                if ordinary < p || total < t || total - ordinary < g {
                    continue;
                }
                let mut list = Vec::new();
                for x in pool {
                    if x.total < t || x.ordinary < p || x.total - x.ordinary < g {
                        continue;
                    }
                    let allowed = possible_labels(x.row, f, labels);
                    if allowed.count_ones() < q {
                        continue;
                    }
                    let mut bits: Flags =
                        x.bits.iter().zip(&available).map(|(a, b)| a & b).collect();
                    if allowed != labels {
                        for (i, word) in bits.iter_mut().enumerate() {
                            let mut left = *word;
                            while left != 0 {
                                let j = left.trailing_zeros() as usize;
                                if (options[64 * i + j] & allowed).count_ones() < q {
                                    *word &= !(1 << j);
                                }
                                left &= left - 1;
                            }
                        }
                    }
                    let (o, v) = self.rank(&bits, &bits);
                    if o >= p && v >= t && v - o >= g {
                        let other = v - o - Line::new(self.low, self.prefix).both(&bits, &bits);
                        list.push(Candidate {
                            row: x.row,
                            bits,
                            ordinary: o,
                            total: v,
                            other,
                        });
                    }
                }
                sort(&mut list);
                let mut j = self
                    .color(&list, t, p, g, 5, true, 0, 0, 5)
                    .len()
                    .saturating_sub(t);
                if j > upper {
                    j = j.min(self.color(&list, t, p, g, 5, false, 0, 0, 5).len());
                }
                upper = upper.max(j);
            }
        }
        upper
    }
}

fn main() {
    let mut cached = None;
    for line in std::io::stdin().lines() {
        let mut v: Vec<Row> = line
            .unwrap()
            .split_whitespace()
            .map(|v| v.parse().unwrap())
            .collect();
        if v.is_empty() {
            continue;
        }
        let common = if v.len() == 15 { v.pop().unwrap() } else { 0 };
        let guard = if v.len() == 14 { v.pop().unwrap() } else { 0 };
        let [n, m, c, z, s, h, t, p, g, k, mix, lim, mode] = v[..] else {
            panic!()
        };
        let [n, m, c, z, s, t, p, g, k, mix, lim, mode] =
            [n, m, c, z, s, t, p, g, k, mix, lim, mode].map(|x| usize::try_from(x).unwrap());
        assert!(m <= s && s <= n && m <= k && k <= n && p + g <= t);
        assert!(h < (1 << n) && mix <= 1 && mode <= 1);
        assert!(guard == 0 || lim > 0 && guard < 1 << n);
        if lim > 0 {
            assert!(mix == 1 && k == m);
        }
        let key = (n, m, c, z);
        if !matches!(&cached,Some((w,_,_))if *w==key) {
            let q = build(n, m, c, z);
            cached = Some((key, q, vec![]));
        }
        let (_, q, pool) = cached.as_mut().unwrap();
        let mut owners = vec![];
        let f = q.mask(h, s);
        let mut ok = true;
        let list = if lim > 0 {
            let mut walk: Vec<_> = (0..q.n).collect();
            walk.sort_by_key(|&x| x.abs_diff(c));
            ok = q.extend(&walk, f.clone(), 0, 0, t, lim, h, s, p, g, &mut owners);
            if ok {
                if guard != 0 {
                    owners.retain(|r| r.row & guard != 0);
                }
                for r in &mut owners {
                    r.other =
                        r.total - r.ordinary - Line::new(q.low, q.prefix).both(&r.bits, &r.bits);
                }
                sort(&mut owners)
            }
            &owners[..]
        } else {
            if pool.is_empty() {
                *pool = q.labels();
                for r in pool.iter_mut() {
                    r.other =
                        r.total - r.ordinary - Line::new(q.low, q.prefix).both(&r.bits, &r.bits);
                }
                sort(pool);
            }
            if f == q.full {
                &pool[..]
            } else {
                owners = q.active(pool, h, s, t, p, g);
                sort(&mut owners);
                &owners[..]
            }
        };
        if common != 0 {
            assert!(m == 5 && k == 5 && s == 5 && h == 0 && lim == 0 && common <= n as Row);
            println!("{}", q.common_triple(pool, t, p, g, common as u32));
            continue;
        }
        let front = if ok {
            q.color(list, t, p, g, k, mix > 0, mode, h, s)
        } else {
            vec![]
        };
        let mut last = usize::MAX;
        let mut run = 0;
        let mut packed = vec![];
        for a in &front {
            if *a != last {
                if run > 0 {
                    packed.push((last, run));
                }
                run = 0;
                last = *a;
            }
            run += 1;
        }
        if run > 0 {
            packed.push((last, run));
        }
        print!("{} {}", if ok { 1 } else { 0 }, front.len());
        for (a, b) in packed {
            print!(" {} {}", a, b);
        }
        println!();
    }
}
