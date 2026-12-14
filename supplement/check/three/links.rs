//! Members of size at most three have exactly one common site.
//! Positions relative to that site are -l,...,r.  The pivot w is
//! in [0,r] by reflection.  Every calculation is an upper bound or
//! a necessary lower bound applied to a subrange.  No witness file.
use std::cmp::{max, min};
type I = i32;
fn c(x: I) -> I {
    x * (x - 1) / 2
}
fn tri(x: I) -> I {
    c(x.max(0) + 1)
}
fn stock(n: I, k: I) -> I {
    let j = n - k + 1;
    if j <= 0 {
        0
    } else {
        ((n + 1) * (n + 1) / 4 - c(k)).max((j * (j + 1)) / 2 * ((2 * k >= n + 1) as I))
    }
}
fn area(x: I, y: I, m: I) -> I {
    if x < 0 || y < 0 {
        0
    } else {
        x * y - tri(m) + tri(m - x) + tri(m - y) - tri(m - x - y)
    }
}
fn through(l: I, r: I, w: I, k: I) -> I {
    area(l + 1, r - w + 1, k - 1 - w)
}
fn omit(w: I, r: I, k: I) -> I {
    area(w, r - w + 1, k - 1)
}
fn target(n: I) -> I {
    c(n) + 1 + (n - 1) / 4
}
// Inverse of the balanced sum of binomial coefficients.
fn inv(m: I, u: I) -> I {
    let p = |q| {
        let a = q / m;
        m * c(a) + a * (q % m)
    };
    let (mut lo, mut hi) = (0, 1 + m + u);
    while hi > lo + 1 {
        let v = (lo + hi) / 2;
        if p(v) <= u {
            lo = v
        } else {
            hi = v
        }
    }
    lo
}
fn disc(b: I, f: I) -> I {
    let mut d = 0;
    while (d + 2) * (d + 2) + 4 * b - 4 < 4 * f {
        d += 1
    }
    d
}
fn girth(n: I, s: I) -> I {
    let mut best = 0;
    for a in 0..=c(s) {
        let x = 2 * a / s;
        let q = c(s) - (s * c(x) + x * ((2 * a) % s));
        if q < 0 {
            break;
        }
        best = max(best, a + inv(n - s, q));
    }
    min(best, inv(n, c(n)) / 2)
}
// Uniform bounds for all slots and the gap-dependent improvement.
// Checked against the general grid calculation by check.py.
fn bft(n: I, s: I) -> I {
    if n > 64 {
        return 0;
    }
    (s - 3
        - if n >= 37 {
            4
        } else if s < 8 {
            1
        } else if s < 14 {
            2
        } else {
            3
        })
    .max(0)
}
fn pairb(n: I, s: I, d: I) -> I {
    assert!(n <= 64 && d > 0 && d < n);
    if s >= 16 {
        return bft(n, s);
    }
    let p = if n >= 37 {
        4
    } else if d == 6 || d == 10 {
        2
    } else if d == 12 {
        3
    } else {
        0
    };
    bft(n, s).max(s - 3 - p)
}
// Number of actual exterior links incident to any s vertices.
fn edge(n: I, s: I, z: I, b: I) -> I {
    let mut best = 0i64;
    for j in 1..=s {
        let u = z as u64;
        let t = (u
            + (u * u + 4 * u * (j as u64) * ((j - 1) as u64) * ((n - 2 - b) as u64)).isqrt())
            / 2;
        best = max(best, (j * (n - 1 - z)) as i64 + t as i64);
    }
    min(best as I + s, c(n) - c(n - s))
}
#[derive(Clone)]
/// Mandatory s, number r of slots, retained minimum k, link caps by y.
struct Links {
    n: I,
    r: I,
    k: I,
    top: Vec<I>,
    s: I,
    ymax: I,
    single: bool,
}
impl Links {
    fn new(n: I, s: I, r: I) -> Self {
        let k = if r == 4 { 4 } else { 3 };
        let b = bft(n, s);
        let ymax = r * (n - 3 - b) - 2 * (r - 2);
        let mut t = match r {
            4 => s,
            3 => girth(n - 1, s),
            _ => c(n - 1),
        };
        let top = (0..=ymax)
            .map(|z| {
                t = t.min(edge(n - 1, s, z, b));
                t
            })
            .collect();
        Self {
            r,
            s,
            k,
            ymax,
            single: false,
            top,
            n,
        }
    }
    // H bounds W and J bounds twice W less the retained triples.
    fn passes(&self, need: I, h: I, j: I, o: I) -> bool {
        let put = if self.r == 4 { self.s } else { 0 };
        let y0 = max(0, need - h - o - put);
        let b = bft(self.n, self.s);
        let room = (self.r - 1) * ((b + 2) * (b + 2) / 4);
        let y1 = self.ymax - (disc(1, (o - room).max(0)) - b).max(0);
        if y0 > y1 {
            return true;
        }
        let z = self.top[y0 as usize] * (self.k - 2);
        if 2 * need > 2 * (o + y1) + j + z {
            return true;
        }
        (y0..=y1).all(|y| 2 * need > 2 * (o + y) + j + self.top[y as usize] * (self.k - 2))
    }
}
#[derive(Default, Clone, Copy, Debug)]
struct Cell {
    gain: I,
    twice: I,
}
impl Cell {
    fn join(self, b: Self) -> Self {
        Self {
            gain: self.gain.max(b.gain),
            twice: self.twice.max(b.twice),
        }
    }
    fn add(self, b: I) -> Self {
        Self {
            gain: self.gain + b,
            twice: self.twice + b,
        }
    }
    fn sum(self, v: Self) -> Self {
        Self {
            gain: self.gain + v.gain,
            twice: self.twice + v.twice,
        }
    }
}
fn gcd(a: I, b: I) -> I {
    if b == 0 {
        a
    } else {
        gcd(b, a % b)
    }
}
struct Table {
    width: usize,
    cost: Vec<Cell>,
}
fn count_ap(a: I, b: I) -> I {
    a / 2 + b / 2 + min(a, b)
}
// Missing cells and primitive labels at one pitch, by ordinary extents.
struct Native {
    table: Table,
    off: I,
    away: I,
}
impl Native {
    fn new(x: I, y: I, d: I, w: I, k: I, s: I, shifted: bool) -> Self {
        let l = x / d;
        let r = y / d;
        let t = (w + d - 1) / d;
        let alpha = w / d;
        let off = (1 + (x + y) / d) - ((x % d == 0 && (x + y) % d == 0) as I);
        let away = area(alpha, r - t + 1, s - 1 - t + alpha);
        let off = stock(off, s);
        let width = (r + 1) as usize;
        let at = |i: I, j: I| (i as usize) * width + j as usize;
        let len = (l + 1) as usize * width;
        let mut prim = vec![0; len];
        let mut cost = vec![Cell::default(); len];
        for i in 0..=l {
            for j in 0..=r {
                let q = at(i, j);
                let a = through(i, j, t, k);
                let b = through(i, j, t, 4);
                let u = if i > 0 { prim[at(i - 1, j)] } else { 0 };
                let v = if j > 0 { prim[at(i, j - 1)] } else { 0 };
                let z = if i * j > 0 {
                    (gcd(i, j) == 1) as I - prim[at(i - 1, j - 1)]
                } else {
                    if i + j >= 3 {
                        (1..i + j)
                            .filter(|u| {
                                gcd(*u, i + j) == 1
                                    && !(shifted
                                        && j > 0
                                        && *u * d < w
                                        && w < j * d
                                        && (j - *u) * d >= s + 1)
                            })
                            .count() as I
                    } else {
                        0
                    }
                };
                // At i=1,j=1 the pair is the AP triple symmetric about zero.
                prim[q] = u + v + z - ((i == 1 && j == 1) as I);
                cost[q] = Cell {
                    gain: a,
                    twice: a + b,
                }
                .add(-prim[q]);
            }
        }
        for i in (0..=l).rev() {
            for j in (0..=r).rev() {
                let q = at(i, j);
                if i < l {
                    cost[q] = cost[q].join(cost[q + width]);
                }
                if j < r {
                    cost[q] = cost[q].join(cost[q + 1]);
                }
            }
        }
        for i in 0..=l {
            for j in 0..=r {
                let q = at(i, j);
                cost[q] = cost[q].add(prim[q]);
                if i > 0 {
                    cost[q] = cost[q].join(cost[q - width]);
                }
                if j > 0 {
                    cost[q] = cost[q].join(cost[q - 1]);
                }
            }
        }
        Self {
            table: Table { width, cost },
            off,
            away,
        }
    }
    fn get(&self, a: I, b: I) -> Cell {
        self.table.cost[a as usize * self.table.width + b as usize]
            .sum(Cell {
                gain: self.away,
                twice: 2 * self.away,
            })
            .join(Cell {
                gain: self.off,
                twice: 2 * self.off,
            })
    }
}

// Single-deficiency exceptions with their label outside the ordinary arms.
fn extra(a: I, b: I, l: I, r: I) -> I {
    let line = |a: I, l: I| l / 4 - max(0, min(l / 6, a / 6) + max(0, a / 4 - l / 6));
    let mixed = |a: I, b: I, l: I, r: I| min(l / 2, r / 2) - min(a / 2, b).min(r / 2);
    line(a, l) + line(b, r) + mixed(a, b, l, r) + mixed(b, a, r, l)
}
fn degree(n: I, l: I, x: I) -> I {
    assert!(n <= 51 && x != 0);
    let r = n - 1 - l;
    let (a, b) = if x < 0 { (l, r) } else { (r, l) };
    b.max(x.abs() - 1).max(a - x.abs()).max((n + 1) / 2)
}
// Use the largest s degree bounds for a vertex cover of size s.
fn neighbors(l: I, r: I, s: I) -> I {
    assert!(l + r + 1 <= 51);
    let mut d = Vec::new();
    for j in 1..=l {
        d.push((j - 1).max(l - j).max(r).max((l + r + 2) / 2));
    }
    for j in 1..=r {
        d.push((j - 1).max(r - j).max(l).max((l + r + 2) / 2));
    }
    d.sort_unstable();
    (d.iter().sum::<I>() / 2).min(d.iter().rev().take(s as usize).sum())
}
// Positive labels paid by two nested omitting intervals.
fn shift(w: I, r: I, b: I, s: I) -> I {
    if w == 0 {
        return 0;
    }
    let y = b.max(w);
    let mut ans = area(w - 1, r - y, s - 1 - y + w);
    let hi = (r / 2).min(w - 1);
    let lo = (y / 2 + 1).max(s + 1);
    ans -= (hi - lo + 1).max(0);
    ans
}
#[derive(Clone, Copy, Debug)]
/// Simultaneous floors on the two kinds of omitters, actual links,
/// ordinary through count and nonunit count, respectively.
struct Need {
    o: I,
    y: I,
    t: I,
    f: I,
    g: I,
}
impl Need {
    fn empty() -> Self {
        Self {
            o: 1000000,
            y: 1000000,
            t: 1000000,
            f: 1000000,
            g: 1000000,
        }
    }
    fn add(&mut self, o: I, y: I, t: I, f: I, g: I) {
        self.o = self.o.min(o.max(0));
        self.y = self.y.min(y.max(0));
        self.t = self.t.min(t.max(0));
        self.f = self.f.min(f.max(0));
        self.g = self.g.min(g.max(0));
    }
}
#[derive(Clone, Copy)]
struct Range {
    h: I,
    j: I,
    jshift: I,
    fr: I,
    root: I,
    fa: I,
    bprof: I,
    a: I,
    b: I,
    raw: I,
    mandatory: I,
}
impl Links {
    // Relaxed tests, enumerating y. Extra iterations only improve the floors.
    fn scan(
        &self,
        w: I,
        rs: &[Range],
        need: I,
        gross: I,
        o: I,
        lo: I,
        hi: I,
        th: I,
        mut yh: I,
    ) -> Need {
        let mut z = Need::empty();
        let b = bft(self.n, self.s);
        let room = (self.r - 1) * ((b + 2) * (b + 2) / 4);

        yh = yh.min(self.ymax - (disc(1, (lo - room).max(0)) - b).max(0));
        let put = if self.r == 4 { self.s.min(th) } else { 0 };
        for r in rs {
            let first = (need - r.h - hi - put).max(0);
            for y in first..=yh {
                let t = self.top[y as usize].min(th);
                let d = self.ymax + b - y + 2;
                let om = hi.min(room + d * d / 4);
                let ttl = 2 * (need - y) - (self.k - 2) * t;
                if o * 2 + r.jshift < ttl {
                    continue;
                }
                let ol = max(need - y - r.h - put, (ttl - r.j + 1).div_euclid(2));
                if ol > om {
                    continue;
                }
                let tt = (2 * (need - y) - (om * 2 + r.j).min(o * 2 + r.jshift) + (self.k - 3))
                    .div_euclid(self.k - 2);
                let mut fl = need - y - om - r.fr - gross - put;
                for _ in 0..2 {
                    fl = need - y - om - r.fr - gross - put + (disc(2, fl) - 1).max(r.mandatory);
                }
                let mut gl = need - y - om - r.root - put;
                if r.bprof < 100000 {
                    let lower = (ttl - 2 * om - r.bprof + 1).div_euclid(2);
                    gl = gl.max(lower - r.fa);
                    fl = fl.max(lower - gross);
                }
                let mut lost = r.fa;
                let slack = r.raw + 2 * om - ttl;
                for _ in 0..3 {
                    let mut count = 0;
                    for d in 1..=r.a.max(r.b) {
                        for (x, y) in [(2 * d, d), (d, 2 * d)] {
                            if x <= r.a && y <= r.b && housed(r.a, w, r.b, self.k, -x, y) <= lost {
                                count += 1;
                            }
                        }
                    }
                    lost = lost.min(slack + count);
                }
                fl = fl.max(r.fa - lost);
                z.add(ol.max(lo), y, tt, fl, gl);
            }
        }
        z
    }
}
fn both(w: I, r: I, s: I, a: I, b: I) -> I {
    if a <= 0 || b <= 0 {
        return 0;
    }
    let i = w.min(a).min(b);
    let j = w.max(a).max(b);
    area(i, r - j + 1, s - 1 - j + i)
}
fn housed(l: I, w: I, r: I, k: I, a: I, b: I) -> I {
    let i = 0.min(a).min(b);
    let j = w.max(a).max(b);
    area(l + i + 1, r - j + 1, k - 1 - j + i)
}
fn collision(g: I) -> I {
    let mut t = 0;
    for i in 2..g {
        if g % i == 0 {
            for j in i + 1..g {
                if g % j == 0 && j % i > 0 {
                    t += 1;
                }
            }
        }
    }
    t
}
fn ap(x: I, y: I) -> bool {
    x + y == 0 || 2 * x == y || 2 * y == x
}
type Mask = u128;
fn bit(i: I) -> Mask {
    1u128 << i
}
fn next(m: &mut Mask) -> I {
    let i = m.trailing_zeros();
    *m &= *m - 1;
    i as I
}
fn price(t: I, p: I) -> I {
    min(2 * t, t + p)
}
struct Costs {
    hi: I,
    ymax: I,
    single: bool,
    n: I,
    l: I,
    r: I,
    w: I,
    k: I,
    s: I,
}
impl Costs {
    fn count(&self, a: I, b: I, home: bool) -> I {
        if home {
            housed(self.l, self.w, self.r, self.k, a, b)
        } else {
            both(self.w, self.r, self.s, a, b)
        }
    }
    fn tagged(&self, a: I, d: I, len: I, z: I, home: bool) -> I {
        // Number of incompatible ordinary candidates among the through
        // or omitting intervals, for one AP plus a single outsider.
        let b = a + (len - 1) * d;
        let pos = if z < a { 0 } else { (1 + (z - a) / d).min(len) };
        let mut loss = 0;
        let mut prev = -10000;
        for i in (pos - 2).max(0)..=pos.min(len - 2) {
            let x = a + i * d;
            let y = x + d;
            if x + y == z + z {
                continue;
            }
            let lo = min(x, z);
            let hi = max(y, z);
            if prev == lo {
                continue;
            }
            loss += self.count(lo, hi, home);
            if prev != -10000 {
                loss -= self.count(prev, hi, home);
            }
            prev = lo;
        }
        if !home {
            let left = if self.w < a {
                0
            } else {
                (a + (self.w - a) / d * d).min(b).max(0)
            };
            let right = if self.w > b {
                self.r + 1
            } else {
                a + ((self.w - a + d - 1).max(0) / d) * d
            };
            if left < self.w && self.w < right {
                let mut u = left;
                let mut v = right;
                if z <= self.w {
                    u = max(u, z)
                }
                if z >= self.w {
                    v = min(v, z)
                }
                loss += area(self.w - u, v - self.w, self.s - 1);
            }
        }
        if home && (z < 0 || z > self.w) {
            let idx = if a >= 0 {
                0
            } else {
                ((d - 1 - a) / d).min(len)
            };
            let mut left = if idx == 0 {
                -self.l - 1
            } else {
                a + (idx - 1) * d
            };
            let mut right = if idx == len { self.r + 1 } else { a + idx * d };
            if z < 0 {
                left = left.max(z)
            } else {
                right = right.min(z)
            }
            if right > self.w {
                loss += area(-left, right - self.w, self.k - 1 - self.w);
            }
        }
        loss
    }
    // For each charged slot, the possible single deletion sites.
    fn marks(&self, z: Need, home: bool) -> Vec<Mask> {
        let Self {
            n, l, r, w, k, s, ..
        } = *self;
        let missing = omit(w, r, s) - z.o;
        let missing_f = through(l, r, w, k) - z.f;
        let mut masks = vec![0u128; (n * n) as usize];
        let length = if home { 3 } else { s - 1 };
        for d in 1..=(n - 1) / (length - 1) {
            for a in -l..=r - (length - 1) * d {
                let mut q = 0;
                for i in 1..=1 + (r - a) / d {
                    let b = a + d * (i - 1);
                    q |= bit(b + l);
                    if i < length || (q & bit(l) != 0) != home {
                        continue;
                    }
                    let mut rem = bit(n) - 1 - q;
                    if a - d >= -l {
                        rem &= !bit(a - d + l)
                    }
                    if b + d <= r {
                        rem &= !bit(b + d + l)
                    }
                    if !home {
                        rem &= !bit(l)
                    }
                    if b < w {
                        rem &= !(bit(w + l) - 1)
                    }
                    if a > w {
                        rem &= bit(w + l + 1) - 1
                    }
                    let mut good = 0;
                    while rem != 0 {
                        let h = next(&mut rem);
                        let t = h - l;
                        if z.o > 0 && self.tagged(a, d, i, t, false) > missing {
                            continue;
                        }
                        if z.f > 0 && self.tagged(a, d, i, t, true) > missing_f {
                            continue;
                        }
                        good |= bit(h);
                    }
                    if home {
                        let mut sites = q;
                        while sites != 0 {
                            let ix = next(&mut sites);
                            masks[ix as usize] |= good;
                        }
                    } else {
                        let mut sites = q;
                        while sites != 0 {
                            let x = next(&mut sites);
                            let mut tail = sites;
                            while tail != 0 {
                                let y = next(&mut tail);
                                masks[(x * n + y) as usize] |= good;
                            }
                        }
                    }
                }
            }
        }
        masks
    }
    // Among all size s witnesses and also among possibly actual intervals.
    fn root(&self, z: Need, grids: &[I]) -> I {
        let Self { n, l, r, w, s, .. } = *self;
        let a = self.marks(z, true);
        let mut sites = Vec::new();
        for x in -l..=r {
            if x == 0 {
                continue;
            }
            sites.push((
                a[(l + x) as usize].count_ones() as I + grids[x.abs() as usize],
                x,
            ));
        }
        sites.sort_unstable_by_key(|(a, _)| *a);
        let mut top = sites[sites.len() - s as usize..]
            .iter()
            .map(|e| e.0)
            .collect::<Vec<_>>();
        for side in [false, true] {
            let g = sites
                .iter()
                .filter(|(_, x)| if side { *x <= w } else { *x >= w })
                .map(|e| e.0)
                .max()
                .unwrap_or(0);
            top[0] = top[0].min(g);
        }
        let mut best = top
            .iter()
            .enumerate()
            .map(|(i, &p)| price(n - 2 - i as I, p))
            .sum::<I>();
        if z.o > 0 {
            let mut costs = Vec::new();
            for i in 1..=w {
                for j in w.max(i + s - 1)..=r {
                    let mut a = 0;
                    let mut t = 0;
                    for &(p, x) in &sites {
                        if x >= i && x <= j {
                            a += price(n - 2 - t, p);
                            t += 1;
                        }
                    }
                    costs.push(a);
                }
            }
            costs.sort_unstable();
            best = best.min(costs[costs.len() - z.o as usize]);
        }
        best
    }
}

// Price at q=2 on the weighted exterior board. Checked by check.py.
fn grids(n: I) -> Vec<I> {
    assert!(n <= 96);
    let mut x = vec![0; n as usize];
    for (a, b) in [
        (6, 3),
        (10, 1),
        (12, 3),
        (18, 3),
        (20, 1),
        (24, 3),
        (30, 7),
        (36, 1),
        (42, 1),
    ] {
        if a < n {
            x[a as usize] = b
        }
    }
    x
}
fn nonunit(l: I, r: I, w: I, s: I, k: I, x: I, y: I) -> I {
    // Maximum nonunit stock compatible with the exterior link [x,y].
    let mut val = 0;
    for d in 2..=(l + r) / (k - 1) {
        let e = x.rem_euclid(d);
        let f = y.rem_euclid(d);
        let t = (w + d - 1) / d;

        let mut home = through(l / d, r / d, t, k);
        if e == 0 && f == 0 && !ap(x, y) {
            home -= housed(l / d, t, r / d, k, x / d, y / d)
        }
        if d > (l + r) / (s - 1) {
            val += home;
            continue;
        }
        let single = |v: I| {
            let u = v.rem_euclid(d);
            let a = (u - w.rem_euclid(d)).rem_euclid(d);
            let lw = v.min(w - (d - a) % d);
            let rw = v.max(w + a);
            let lower = if u == 0 { 1 } else { -l };
            if lw < lower || rw > r {
                return 0;
            }
            area(
                1 + (lw - lower) / d,
                1 + (r - rw) / d,
                s - 1 - (rw - lw) / d,
            )
        };
        let first = single(x);
        let second = single(y);
        if e == f {
            let cost = if x <= 0 && e == 0 {
                0
            } else {
                let a = (e - w.rem_euclid(d)).rem_euclid(d);
                let lw = x.min(w - (d - a) % d);
                let rw = y.max(w + a);
                let lower = if e == 0 { 1 } else { -l };
                if lw < lower || rw > r {
                    0
                } else {
                    area(
                        1 + (lw - lower) / d,
                        1 + (r - rw) / d,
                        s - 1 - (rw - lw) / d,
                    )
                }
            };
            let other = first + second - cost;
            val += if e == 0 {
                home + other
            } else {
                home.max(other)
            };
        } else {
            val += if e == 0 {
                (home + first).max(second)
            } else if f == 0 {
                (home + second).max(first)
            } else {
                home.max(first).max(second)
            };
        }
    }
    val
}
// The actual intersection of the o ordinary omitters covers all
// links except the crossing pairs. h is a lower bound on o.
fn interval_links(n: I, r: I, s: I, w: I, h: I, y: I, premium: I) -> I {
    if h <= 0 {
        return c(n - 1);
    }
    let mut answer = 0;
    for k in 1..=r {
        let b = r - k;

        let order = |j: I| (j - 1).max(r - j).max((n + 1) / 2).max(n - 1 - r);
        for x in (w - k).max(0)..=(w - 1).min(b) {
            if area(x + 1, b - x + 1, s - k) < h {
                continue;
            }
            let cross = x * (b - x) - (h - 1 - b).max(0);
            let mass = (x + 1..=x + k).map(order).sum::<I>();
            answer = max(
                answer,
                cross
                    + if n >= 52 {
                        edge(n - 1, k, y, premium)
                    } else {
                        min(edge(n - 1, k, y, premium), mass)
                    },
            );
        }
    }
    answer
}
// Each price split is admissible. The updates only select the next split.
fn weighed(n: I, l: I, s: I, steps: I, adj: &[Mask]) -> I {
    assert!(n <= 51);
    let mut lines = vec![];
    for a in 0..n {
        let mut choices = Vec::<Mask>::new();
        if a != l {
            for d in 1..n {
                for x in 0..n {
                    if x == l || x == a || x >= d && x - d != l && x - d != a {
                        continue;
                    }
                    let mut mask = 0;
                    for b in (x..n).step_by(d as usize) {
                        if b == l || b == a {
                            break;
                        }
                        if adj[a as usize] & bit(b) != 0 {
                            mask |= bit(b);
                        }
                    }
                    if mask > 0 && !choices.iter().any(|q| q & mask == mask) {
                        choices.push(mask)
                    }
                }
            }
        }
        choices.push(0);
        lines.push(choices);
    }
    let n = n as usize;
    let mut p = vec![100i32; n * n];
    let mut d = lines
        .iter()
        .map(|z| z.iter().map(|t| t.count_ones() as I).max().unwrap())
        .collect::<Vec<_>>();
    d.sort_unstable();
    let mut best = d[n - s as usize..].iter().sum::<I>();
    for turn in 0..steps {
        let mut total = 0;
        let mut hit = vec![false; n * n];
        for a in 0..n {
            let mut choice = (0, 0);
            for &mask in &lines[a] {
                let mut b = mask;
                let mut cost = 0;
                while b != 0 {
                    cost += p[a * n + next(&mut b) as usize];
                }
                if cost > choice.0 {
                    choice = (cost, mask)
                }
            }
            total += choice.0;
            while choice.1 != 0 {
                hit[a * n + next(&mut choice.1) as usize] = true;
            }
        }
        best = best.min(total / 200);
        let unit = 15 * steps / (steps + 6 * turn);
        for i in 0..n {
            for j in 0..n {
                let x = i * n + j;
                let y = j * n + i;
                p[x] = (p[x] + unit * (hit[y] as I - hit[x] as I)).clamp(0, 200);
            }
        }
    }
    if n <= 32 {
        let mut p = vec![0i32; n * n];
        for turn in 0..200 {
            let mut fees = Vec::new();
            let mut total = 0;
            for i in 0..n {
                let mut lo = (0, 0);
                let mut hi = (0, 0);
                for &t in &lines[i] {
                    let mut q = t;
                    let (mut a, mut b) = (0, 0);
                    while q != 0 {
                        let j = next(&mut q) as usize;
                        a += p[i * n + j];
                        b += 200 - p[j * n + i];
                    }
                    lo = lo.max((a, t));
                    hi = hi.max((b, t));
                }
                total += lo.0;
                fees.push((hi.0 - lo.0, i, hi.1, lo.1));
            }
            fees.sort_unstable();
            let mut delta = vec![0; n * n];
            for (index, (lift, i, hi, lo)) in fees.into_iter().rev().enumerate() {
                let selected = index < s as usize;
                let mut q = if selected {
                    total += lift;
                    hi
                } else {
                    lo
                };
                while q != 0 {
                    let j = next(&mut q) as usize;
                    if selected {
                        delta[j * n + i] += 1
                    } else {
                        delta[i * n + j] -= 1
                    }
                }
            }
            best = best.min(total / 200);
            for i in 0..n {
                for j in 0..i {
                    let a = n * i + j;
                    let b = n * j + i;
                    let step = 400 / (20 + turn);
                    let aa = (p[a] + step * delta[a]).clamp(0, 200);
                    let bb = (p[b] + step * delta[b]).clamp(0, 200);
                    let e = (aa + bb - 200).max(0);
                    p[a] = aa - e / 2;
                    p[b] = bb - (e - e / 2);
                }
            }
        }
    }
    best
}
type Pair = (I, I);
fn span(a: I, b: I) -> Pair {
    (a.min(b), a.max(b))
}
fn combined(l: I, r: I, w: I, d: I, k: I, slots: &[Pair], away: bool) -> I {
    // Endpoints of eligible segments containing a contact pair, grouped by residue.
    // Through rows have an additional required point at 0.
    let mut pieces = [(0, 0, 0); 4];
    let mut num = 0;
    for &(a, b) in slots {
        if (a - b) % d != 0 {
            continue;
        }
        let h = a.rem_euclid(d);
        if !away && (h != 0 || ap(a, b)) {
            continue;
        }
        let mut u = a.min(b).min(w - (w - h).rem_euclid(d));
        let v = a.max(b).max(w + (h - w).rem_euclid(d));
        let lower = if away && h == 0 { 1 } else { -l };
        if !away {
            u = u.min(0)
        }
        if u < lower || v > r {
            continue;
        }
        pieces[num] = (h, u, v);
        num += 1;
    }
    pieces[..num].sort_unstable();
    let mut peak = 0;
    let mut q = 0;
    let mut old = -1;
    let mut low = -10000;
    for &(h, u, v) in pieces[..num].iter().rev() {
        if h != old {
            old = h;
            q = 0;
            low = r + d + 1
        }
        if v >= low {
            continue;
        }
        let bot = if away && h == 0 { 1 } else { -l };
        q += area(1 + (u - bot) / d, 1 + (r - v) / d, k - 1 - (v - u) / d);
        if low <= r {
            q -= area(1 + (u - bot) / d, 1 + (r - low) / d, k - 1 - (low - u) / d);
        }
        low = v;
        peak = peak.max(q);
    }
    peak
}
// Necessary tests with a specified list of true links and a cover
// of the omitters by slots. Missing intervals can be charged separately
// for each slot, even when several slots have the same support.
fn joint(cs: &Costs, z: Need, edges: &[Pair], slots: &[Pair], y: I, full: I, tmax: I) -> bool {
    let Costs {
        l, r, w, k, s, n, ..
    } = *cs;
    let y = y.min(cs.ymax);
    if y < z.y {
        return false;
    }
    let o = combined(l, r, w, 1, s, slots, true);
    let f = through(l, r, w, k) - combined(l, r, w, 1, k, edges, false);
    if o < z.o || f < z.f {
        return false;
    }
    let mut g = 0;
    for d in 2..=(n - 1) / (k - 1) {
        let h = through(l / d, r / d, (w + d - 1) / d, k);
        let h = h - combined(l, r, w, d, k, edges, false);
        let plain = combined(l, r, w, d, s, slots, true);
        let mut home = [(0, 0); 4];
        let mut cnt = 0;
        for &(a, b) in slots {
            if a % d == 0 && b % d == 0 {
                home[cnt] = (a, b);
                cnt += 1;
            }
        }
        let h = h + combined(l, r, w, d, s, &home[..cnt], true);
        g += h.max(plain);
    }
    if g < z.g {
        return false;
    }
    let need = target(n) + 1 - cs.single as I;
    let cheap = if k == 4 { s.min(tmax) } else { 0 };
    let fee = if k == 4 { 2 * s.min(tmax) } else { tmax };
    let bonus = if n <= 39 && f > 0 {
        (w + (f - 1) / (l + 1) - 5).max(0)
    } else {
        0
    };
    let ceiling = s * (n - 2) - c(s) - (disc(2, f) - 1).max(bonus.min(f)) + cheap;
    let ceiling = ceiling.min((full + fee) / 2);
    if o.min(cs.hi) + y + f + g + ceiling < need {
        return false;
    }
    if k != 4 {
        return true;
    }
    let mut g2 = 0;
    let mut native = Vec::new();
    let mut modulus = 1;
    for d in 2..=(n - 1) / 3 {
        let mut stock = vec![0; d as usize];
        let h = through(l / d, r / d, (w + d - 1) / d, k) - combined(l, r, w, d, k, edges, false);
        for a in 0..d {
            let mut rows = [(0, 0); 4];
            let mut at = 0;
            for &p in slots {
                if p.0.rem_euclid(d) == a && p.1.rem_euclid(d) == a {
                    rows[at] = p;
                    at += 1;
                }
            }
            stock[a as usize] =
                combined(l, r, w, d, s, &rows[..at], true) + if a == 0 { h } else { 0 };
        }
        let m = gcd(d, 120);
        modulus = modulus / gcd(modulus, m) * m;
        let mut bins = vec![0; m as usize];
        for (a, &z) in stock.iter().enumerate() {
            let q = &mut bins[a % (m as usize)];
            *q = (*q).max(z);
        }
        native.push(bins);
    }
    for i in 0..modulus as usize {
        g2 = g2.max(native.iter().map(|v| v[i % v.len()]).sum::<I>());
    }
    if g2 < z.g {
        return false;
    }
    let required = need - f - g2 - ceiling;
    if required > o.min(cs.hi) + y {
        return false;
    }
    let mut ymax = y;
    for _ in 0..10 {
        let bottom = z.o.max(required - ymax);
        if bottom > o.min(cs.hi) {
            return false;
        }
        let mut sum = 0;
        for &(a, b) in slots {
            let (a, b) = span(a, b);
            let mut fee = n - 3 - pairb(n, s, b - a);
            let m = bottom - o + both(w, r, s, a, b);
            if m > 0 {
                let span = b.max(w) - a.min(w) + 1 + disc(1, m);
                fee = fee
                    .min(n - 1 - span + (2 * collision(b - a)).min(if n <= 39 { 4 } else { 100 }));
            }
            sum += fee.max(0);
        }
        if sum >= ymax {
            break;
        }
        ymax = sum;
    }
    if ymax < z.y || ymax + o.min(cs.hi) < required {
        return false;
    }
    true
}

// Try every off-edge of each potential fork. For a fixed off-edge
// the first passing neighbor pair attains the largest available capacity.
fn path(
    cs: &Costs,
    z: Need,
    edges: &[Pair],
    nb: &[Vec<I>],
    v: &dyn Fn(I, I) -> I,
    fee: I,
    upper: I,
) -> (I, I) {
    let &Costs { n, l, .. } = cs;
    let mut ymax = -1;
    let mut tmax = 0;
    let mut gain = 0;
    for x in -l..n - l {
        let outer = &nb[(x + l) as usize];
        if outer.len() < 2 {
            continue;
        }
        let mut choices = 0;

        let mut cross = vec![];
        for (i, &y) in outer.iter().enumerate() {
            for &w in &outer[..i] {
                let u = v(y, w);
                cross.push((u, y, w));
            }
        }
        cross.sort_unstable_by(|p, q| q.cmp(p));

        'off: for &(a, b) in edges {
            if a == x || b == x {
                continue;
            }
            let slots = v(a, x) + v(b, x);

            for &(u, y, w) in &cross {
                if slots + u < z.y {
                    break;
                }
                let anchors = &[(a, x), (b, x), (y, w)];
                let required = &[(x, y), (x, w), (a, b)];
                gain += 1;
                if gain > 150000 {
                    return (upper, 100000);
                }
                if !joint(cs, z, required, anchors, slots + u, fee, upper) {
                    continue;
                }
                ymax = ymax.max(slots + u);
                choices += 1;
                continue 'off;
            }
        }
        if choices > 0 {
            tmax = tmax.max(choices + degree(n, l, x).min(outer.len() as I));
        }
    }
    (tmax, ymax)
}

fn geometry(
    l: I,
    r: I,
    w: I,
    lv: &Links,
    z: Need,
    full: I,
    th: I,
    strong: bool,
    hi: I,
    ymax: I,
) -> (I, I) {
    let n = l + r + 1;
    let s = lv.s;
    let k = lv.k;
    let o = omit(w, r, s);
    let f = through(l, r, w, k);
    let mut edges = vec![];
    let m = Costs {
        single: lv.single,
        n,
        l,
        r,
        w,
        k,
        s,
        hi,
        ymax,
    };
    let tags = m.marks(z, false);
    let grid = grids(n);
    let mut neigh = vec![vec![]; n as usize];
    let mut price = vec![0; (n * n) as usize];
    let id = |x: I, y: I| ((x + l) * n + (y + l)) as usize;
    let mut exp = vec![0; n as usize];
    for g in 1..n {
        exp[g as usize] = collision(g);
    }
    for a in -l..r {
        if a == 0 {
            continue;
        }
        for b in a + 1..=r {
            if b == 0 {
                continue;
            }
            let mb = both(w, r, s, a, b);
            let hb = housed(l, w, r, k, a, b);
            let mut pr = n - 3 - pairb(n, s, b - a);
            let m = mb - o + z.o;
            let j = hb - f + z.f;
            let g = b - a;
            let boost = (2 * exp[g as usize]).min(if n <= 39 { 4 } else { 100 });
            if m > 0 {
                let span = b.max(w) - a.min(w) + 1 + disc(1, m);
                pr = pr.min(n - 1 - span + boost);
            }
            if j > 0 {
                let span = (b.max(w) - a.min(0) + 1 + disc(1, j))
                    .max(b.max(w) - a.min(w) + 1 + disc(1, j + m.max(0)));
                pr = pr.min(n - span + boost);
            }
            pr = pr.min((n - 3 + grid[g as usize] + tags[id(a, b)].count_ones() as I) / 2);
            price[id(a, b)] = pr.max(0);
            price[id(b, a)] = pr.max(0);
            // At w = 0, a link with both exterior sites negative
            // also spans the pivot through its site at 0.
            if b.max(0) < w {
                continue;
            }
            if !ap(a, b) && j > 0 {
                continue;
            }
            if both(w, r, s, a, a) + both(w, r, s, b, b) - mb < z.o {
                continue;
            }
            if z.g > 0 && nonunit(l, r, w, s, k, a, b) < z.g {
                continue;
            }
            edges.push((a, b));
            neigh[(a + l) as usize].push(b);
            neigh[(b + l) as usize].push(a);
        }
    }
    let v = |x: I, y: I| price[id(x, y)];
    let mut yy = -1;
    let mut tt = 0;
    if lv.single {
        // A unique pair 0x. Every link avoiding x forces the two
        // slots xa, xb on the omitters. Ignore links incident to x
        // when testing the AP neighbourhoods and the cover of size s-1.
        for x in -l..=r {
            if x == 0 || x.max(0) < w || both(w, r, s, x, x) < z.o {
                continue;
            }
            let mut adj = vec![0; n as usize];
            let mut on = 0;
            let mut off = 0;
            for &(a, b) in &edges {
                if a == x || b == x {
                    on += 1;
                    continue;
                }
                let ycap = v(x, a) + v(x, b);
                if joint(&m, z, &[(a, b)], &[(x, a), (x, b)], ycap, full, th) {
                    yy = yy.max(ycap);
                    off += 1;
                    adj[(a + l) as usize] |= bit(b + l);
                    adj[(b + l) as usize] |= bit(a + l);
                }
            }
            if off > 0 && on + off > tt {
                tt = tt.max(on + weighed(n, l, s - 1, 20, &adj));
            }
        }
        return (tt, yy);
    }
    match lv.r {
        2 | 4 => {
            let mut total = 0;
            let mut reach = vec![false; (n * n) as usize];
            for &(x, y) in &edges {
                reach[id(x, y)] = true;
                reach[id(y, x)] = true;
            }
            'pairs: for (i, &(x, y)) in edges.iter().enumerate() {
                for &(u, vv) in &edges[..i] {
                    if [x, y].contains(&u) || [x, y].contains(&vv) {
                        continue;
                    }
                    if lv.r == 4 {
                        let q = |a: I, b: I, prior: Mask| {
                            let (a, b) = span(a, b);
                            let cnt = prior.count_ones() as I;
                            let good = (tags[id(a, b)] & !prior).count_ones() as I;
                            v(a, b)
                                .min(n - 3 - cnt - pairb(n, s, b - a))
                                .min((n - 3 - cnt + grid[(b - a) as usize] + good) / 2)
                        };
                        let mut ycap = 100000;
                        for (a, b) in [(x, y), (y, x)] {
                            for (c, d) in [(u, vv), (vv, u)] {
                                let i = bit(a + l);
                                let j = bit(c + l);
                                ycap =
                                    ycap.min(q(a, c, 0) + q(a, d, j) + q(b, c, i) + q(b, d, i | j));
                            }
                        }
                        if joint(
                            &m,
                            z,
                            &[(x, y), (u, vv)],
                            &[(x, u), (x, vv), (y, u), (y, vv)],
                            ycap,
                            full,
                            th,
                        ) {
                            yy = max(yy, ycap);
                            total += 1;
                        }
                    } else {
                        if reach[id(x, u)] && reach[id(y, vv)] {
                            let ycap = v(x, vv) + v(y, u);
                            let pick = &[(x, y), (u, vv), (x, u), (y, vv)];
                            if joint(&m, z, pick, &[(x, vv), (y, u)], ycap, full, th) {
                                yy = max(yy, ycap);
                            }
                        }
                        if reach[id(x, vv)] && reach[id(y, u)] {
                            let ycap = v(x, u) + v(y, vv);
                            let pick = &[(x, y), (u, vv), (x, vv), (y, u)];
                            if joint(&m, z, pick, &[(x, u), (y, vv)], ycap, full, th) {
                                yy = max(yy, ycap);
                            }
                        }
                    }
                    if yy >= z.y
                        && (!strong || n >= 32 || lv.r == 2)
                        && (n >= 30 || lv.r == 2 || total >= c(s))
                    {
                        yy = lv.ymax;
                        break 'pairs;
                    }
                }
            }
            tt = edges.len() as I;
            if n <= 29 && lv.r == 4 {
                tt = tt.min(s);
                while c(tt) > total {
                    tt -= 1;
                }
            }
            if tt < 2 {
                yy = -1;
            }
        }
        3 => {
            for x in -l..=r {
                if x == 0 {
                    continue;
                }
                let nb = &neigh[(x + l) as usize];
                if nb.len() < 2 {
                    continue;
                }
                let mut best = -1;
                for (i, &a) in nb.iter().enumerate() {
                    for &b in &nb[..i] {
                        best = max(best, v(a, b));
                    }
                }
                let mut ok = 0;
                for &(a, b) in &edges {
                    if x != a && x != b {
                        let q = v(x, a) + v(x, b) + best;
                        yy = yy.max(q);
                        if q >= z.y {
                            ok += 1;
                        }
                    }
                }
                if ok > 0 {
                    tt = max(tt, ok + degree(n, l, x).min(nb.len() as I));
                }
            }
        }
        _ => unreachable!(),
    }
    if lv.r == 3 && tt >= z.t && yy >= z.y && n <= 41 && strong {
        let (u, v) = path(&m, z, &edges, &neigh, &v, full, th);
        tt = tt.min(u);
        yy = yy.min(v);
    }
    if tt >= z.t && yy >= z.y && lv.r == 2 && z.t > 0 {
        let mut adj = vec![0; n as usize];
        for &(x, y) in &edges {
            adj[(x + l) as usize] |= bit(y + l);
            adj[(y + l) as usize] |= bit(x + l);
        }
        tt = min(tt, weighed(n, l, s, 80, &adj));
    }
    (tt, yy)
}
fn beta(i: I, j: I, u: I, v: I, x: I, y: I) -> I {
    let one = |len: I, a: I, q: I| ((len >= 4) && a.max(q) < (if len >= 6 { 6 } else { 4 })) as I;
    let cross = |i: I, j: I, x: I, y: I| ((i < 2 || j < 1) && (x < 2 || y < 1)) as I;
    one(u, i, x)
        + one(v, j, y)
        + if u >= 2 && v >= 2 {
            cross(i, j, x, y) + cross(j, i, y, x)
        } else {
            0
        }
}
fn off_count(l: I, r: I, d: I, w: I, s: I, e: I) -> I {
    let i = w - (w - e).rem_euclid(d);
    let j = w + (e - w).rem_euclid(d);
    if i < -l || j > r {
        return 0;
    }
    area(1 + (l + i) / d, 1 + (r - j) / d, s - 1 - (j - i) / d)
}
// Optional refinement. Impose a common CRT phase and deduct inside
// exceptional labels in every native rectangle.
fn phases(cs: &Costs, a: I, b: I) -> (I, I, I) {
    let &Costs {
        l, r, w, k, s, n, ..
    } = cs;
    let mut modulus = 1;
    let mut val = Vec::new();
    for d in 2..=(n - 1) / (k - 1) {
        let u = l / d;
        let v = r / d;
        let f = (w + d - 1) / d;
        let i = a / d;
        let j = b / d;
        let away = area(w / d, v - f + 1, s - 1 - f + w / d);
        let mut gross = 0;
        let mut single = 0;
        let mut dual = 0;
        for x in 0..=u {
            for y in 0..=v {
                let p = through(x, y, f, k);
                let q = through(x, y, f, 4);
                let mut taken = 0;
                for t in 3..=x {
                    if t > i {
                        for z in 1..t {
                            taken += (gcd(z, t) == 1) as I;
                        }
                    }
                }
                for t in 3..=y {
                    if t > j {
                        for z in 1..t {
                            taken += (gcd(z, t) == 1) as I;
                        }
                    }
                }
                for left in 1..=x {
                    for right in 1..=y {
                        if left + right > 2 && (left > i || right > j) {
                            taken += (gcd(left, right) == 1) as I;
                        }
                    }
                }
                gross = gross.max(p + away);
                single = single.max(p - taken + away);
                dual = dual.max(p + q - taken + 2 * away + beta(i, j, u, v, x, y));
            }
        }
        let mut choices = vec![(gross, single, dual)];
        for e in 1..d {
            let count = off_count(l, r, d, w, s, e);
            choices.push((count, count, 2 * count + beta(i, j, u, v, 0, 0)));
        }
        let degree = if (n - 1) / (s - 1) < d {
            1
        } else {
            gcd(5040, d)
        };
        let mut best = vec![(0, 0, 0); degree as usize];
        for (z, &(g, h, j)) in choices.iter().enumerate() {
            let tmp = &mut best[z % degree as usize];
            *tmp = (tmp.0.max(g), tmp.1.max(h), tmp.2.max(j));
        }
        modulus = modulus / gcd(degree, modulus) * degree;
        val.push(best);
    }
    let mut out = (0, 0, 0);
    for z in 0..modulus as usize {
        let (mut g, mut h, mut j) = (0, 0, 0);
        for piece in &val {
            let q = piece[z % piece.len()];
            g += q.0;
            h += q.1;
            j += q.2;
        }
        out = (out.0.max(g), out.1.max(h), out.2.max(j));
    }
    out
}
fn cost_contact(cs: &Costs, a: I, b: I) -> I {
    let &Costs { l, r, s, n, .. } = cs;
    let mut top = vec![];
    for v in -l..=r {
        if v == 0 {
            continue;
        }
        let arm = if v < 0 { a } else { b };
        let charge = if v.abs() <= arm {
            (n - arm - 1 + 2 * collision(v.abs())).min(n - 2)
        } else {
            n - 2
        };
        top.push(charge);
    }
    top.sort_unstable();
    top[(n - 1 - s) as usize..]
        .iter()
        .enumerate()
        .map(|(i, &v)| v.min(n - 2 - i as I))
        .sum()
}

fn refine(
    l: I,
    r: I,
    w: I,
    lv: &Links,
    rs: &[Range],
    need: I,
    gross: I,
    lo: I,
    hi: I,
) -> Option<Need> {
    let z = settle(l, r, w, lv, rs, need, gross, lo, hi)?;
    if z.o == hi && lo == hi {
        if w > 3 {
            return Some(z);
        }
        let mut rem = vec![];
        let cs = Costs {
            single: lv.single,
            l,
            r,
            n: l + r + 1,
            w,
            k: lv.k,
            s: lv.s,
            hi,
            ymax: lv.ymax,
        };
        let t = l + r;
        for &row in rs {
            let Range { a, b, fa, .. } = row;
            let (g, h, j) = phases(&cs, a, b);
            let beta1 = beta(a, b, l, r, 0, 0);
            let trace = c(t) - c(a + b) - count_ap(l, r) + count_ap(a, b);
            let contact = cost_contact(&cs, a, b).min(row.fr - (disc(2, fa) - 1).max(0));
            let mut q = row;
            q.h = q.h.min(fa + g + contact).min(fa + h + trace);
            q.raw = q.raw.min(fa + through(a, b, w, 4) + trace + j + beta1);
            q.j = q.j.min(q.raw);
            if !lv.passes(need, q.h, q.j, hi) {
                rem.push(q);
            }
        }
        if rem.is_empty() {
            return None;
        }
        return settle(l, r, w, lv, &rem, need, gross, hi, hi);
    }
    if z.o == hi {
        return refine(l, r, w, lv, rs, need, gross, hi, hi);
    }
    let m = (z.o + hi) / 2;
    refine(l, r, w, lv, rs, need, gross, z.o, m)
        .or_else(|| refine(l, r, w, lv, rs, need, gross, m + 1, hi))
}
fn settle(
    l: I,
    r: I,
    w: I,
    lv: &Links,
    rs: &[Range],
    need: I,
    gross: I,
    lo: I,
    hi: I,
) -> Option<Need> {
    let mut th = 100000;
    let mut yh = lv.ymax;
    let o = omit(w, r, lv.s);
    let mut start = lo;
    let cs = Costs {
        single: lv.single,
        n: l + r + 1,
        l,
        r,
        w,
        k: lv.k,
        s: lv.s,
        hi,
        ymax: lv.ymax,
    };
    let mut rs = rs.to_vec();
    for _ in 0..5 {
        let z = lv.scan(w, &rs, need, gross, o, start, hi, th, yh);
        if z.o > hi {
            return None;
        }
        let fee = if l + r + 1 <= 96 {
            cs.root(z, &grids(l + r + 1))
        } else {
            1000000
        };
        let secondary = (2..=(l + r) / 3)
            .map(|d| {
                let t = (w + d - 1) / d;
                let a = w / d;
                let off = 1 + (l + r) / d - ((l % d == 0 && (l + r) % d == 0) as I);
                let o = area(a, r / d - t + 1, lv.s - 1 - t + a);
                max(stock(off, lv.s), through(l / d, r / d, t, 4) + o)
            })
            .sum::<I>();
        for row in rs.iter_mut() {
            row.bprof = fee;
            row.j = row
                .j
                .min(fee + row.fa + row.fa.min(through(l, r, w, 4)) + gross + secondary);
        }
        let (mut t, y) = if l + r + 1 <= 51 || lv.r == 4 && l + r + 1 <= 60 {
            geometry(
                l,
                r,
                w,
                lv,
                z,
                fee,
                th.min(lv.top[z.y as usize]),
                start == hi,
                hi,
                yh.min(
                    lv.ymax
                        - (disc(
                            1,
                            z.o - (lv.r - 1) * (bft(lv.n, lv.s) + 2).pow(2).div_euclid(4),
                        ) - bft(lv.n, lv.s))
                        .max(0),
                ),
            )
        } else {
            (th, yh)
        };
        if !lv.single && (lv.r == 2 || lv.r == 3 && l + r <= 30) {
            t = t.min(interval_links(
                l + r + 1,
                r,
                lv.s,
                w,
                z.o,
                z.y,
                bft(lv.n, lv.s),
            ));
        }
        if t < z.t || y < z.y {
            return None;
        }
        if t >= th && y >= yh && start == z.o {
            return Some(z);
        }
        start = z.o;
        th = th.min(t);
        yh = yh.min(y);
    }
    let q = lv.scan(w, &rs, need, gross, o, start, hi, th, yh);
    if q.o > hi {
        None
    } else {
        Some(q)
    }
}
// Coarse estimates allowing a separate pivot on each native line.
fn upper(l: I, r: I, s: I) -> I {
    let mut g = 0;
    let n = l + r;
    for d in 2..=n / 2 {
        let a = l / d;
        let b = r / d;
        let mut best = through(a, b, 0, 3);
        if d <= n / (s - 1) {
            best = best.max(stock(1 + n / d, s));
            for (i, j) in [(a, b), (b, a)] {
                for w in 1..=j {
                    best = best.max(through(i, j, w, 3) + omit(w, j, s));
                }
            }
        }
        g += best;
    }
    g
}
fn coarse(n: I, lo: I, hi: I) -> I {
    let mut top = 0;
    let m = n - 1;
    let v = hi * (m - 1) - c(hi);
    for l in 0..=m / 2 {
        let r = m - l;
        let g = upper(l, r, lo);
        for (l, r) in [(l, r), (r, l)] {
            for w in 0..=r {
                let a = 2 + (m - hi - w).max(0);
                let i = (l + 1).min(r + 1 - w).min(a / 2);
                let score = omit(w, r, lo) + i * (a - i) + v + g + 4 * (m - 1);
                top = top.max(score);
            }
        }
    }
    top
}
fn bybins(n: I, tgt: I, lo: I, hi: I) -> bool {
    if coarse(n, lo, hi) <= target(tgt) {
        return true;
    }
    if lo == hi {
        return false;
    }
    let mid = (lo + hi) / 2;
    bybins(n, tgt, lo, mid) && bybins(n, tgt, mid + 1, hi)
}
fn coarse_at(n: I, lo: I, hi: I, l: I, w: I, global: I) -> bool {
    let r = n - 1 - l;
    let a = 2 + (n - 1 - hi - w).max(0);
    let i = (l + 1).min(r + 1 - w).min(a / 2);
    let v = hi * (n - 2) - c(hi);
    let f = i * (a - i);
    let o = omit(w, r, lo);
    let test = |g: I| o + g + v + f + 4 * (n - 3);
    if test(global) <= target(n) {
        return true;
    }
    let mut gross = 0;
    let mut secondary = 0;
    for d in 2..=(n - 1) / 2 {
        let t = (w + d - 1) / d;
        let alpha = w / d;
        let away = area(alpha, r / d - t + 1, lo - 1 - t + alpha);
        let off = 1 + (n - 1) / d - ((l % d == 0 && (n - 1) % d == 0) as I);
        let free = if d <= (n - 1) / (lo - 1) {
            stock(off, lo)
        } else {
            0
        };
        gross += max(free, through(l / d, r / d, t, 3) + away);
        secondary += max(free, through(l / d, r / d, t, 4) + away);
    }
    if test(gross) <= target(n) {
        return true;
    }

    let b = l / 4 + r / 4 + 2 * (l / 2).min(r / 2);
    let mut both = 2;
    for t in w..=n - 1 {
        let z = t - w + 2;
        let x = (z / 2).min(l + 1).min(r + 1 - w);
        both = both.max(2 * x * (z - x) - c(t));
    }
    let j = c(n - 1) + gross + secondary + both + b;
    let y = |r: I| r * (n - 3) - 2 * (r - 2) - disc(r, o);
    let mut s = v + 2 * (hi + y(2));
    s = s
        .max(inv(n - 1, c(n - 1)) / 2 + 2 * y(3))
        .max(2 * hi + 2 * y(4));
    j + s + 2 * o <= 2 * target(n)
}
fn main() {
    if std::env::args().nth(1).as_deref() == Some("short") {
        for n in 13..=27 {
            let one = inspect(n, n - 3, true);
            let several = if n < 20 { 0 } else { inspect(n, n - 3, false) };
            println!("end {n} {one} {several}");
        }
        return;
    }
    let mut groups = 0;
    let mut begin = 240;
    for stop in [299, 499, 999] {
        while begin <= stop {
            let mut end = (begin + begin / 40).min(stop);
            loop {
                let v = if end < 300 {
                    (7 * (end - 1) - 1) / 50
                } else if end < 500 {
                    (3 * (end - 1) - 1) / 25
                } else {
                    (end - 2) / 10
                };
                if bybins(end, begin, 4, v) {
                    break;
                }
                assert!(end > begin);
                end -= 1;
            }
            groups += 1;
            begin = end + 1;
        }
    }
    assert_eq!(begin, 1000);
    println!("One common site, 240..999: {groups} groups");
    let mut hits = 0;
    let mut n = 28;
    for arg in std::env::args().skip(1) {
        let lim = arg.parse::<I>().unwrap();
        assert!(4 <= lim && lim <= n - 3);
        hits += inspect(n, lim, false);
        if [29, 51, 96, 239].contains(&n) {
            println!("Through {n}, {hits} detailed extent tests");
        }
        n += 1;
    }
    assert_eq!(n, 240);
}
fn inspect(n: I, lim: I, single: bool) -> i64 {
    let mut hits = 0;

    let z = n - 1;

    for s in 4..=lim {
        let mut links = (2..=4).map(|r| Links::new(n, s, r)).collect::<Vec<_>>();
        links[0].single = single;
        let v = s * (n - 2) - c(s);
        for l in 0..=z {
            let r = z - l;
            let global = upper(l, r, s);
            if !single && n <= 51 {
                let q = neighbors(l, r, s);
                links[0] = Links::new(n, s, 2);
                for t in links[0].top.iter_mut() {
                    *t = min(*t, q)
                }
            }
            for w in 0..=r {
                if w == 0 && l > r || !single && coarse_at(n, s, s, l, w, global) {
                    continue;
                }
                let o = omit(w, r, s);
                for k in 3..=4 {
                    let goal = target(n) + 1
                        - if single {
                            1
                        } else if k == 3 && n >= 52 {
                            s
                        } else {
                            0
                        };
                    let f = through(l, r, w, k);
                    let gross = (2..=z / (k - 1))
                        .map(|d| {
                            let t = (w + d - 1) / d;
                            let alpha = w / d;
                            let away = area(alpha, r / d - t + 1, s - 1 - t + alpha);
                            let off = 1 + z / d - ((l % d == 0 && z % d == 0) as I);
                            max(stock(off, s), through(l / d, r / d, t, k) + away)
                        })
                        .sum::<I>();
                    // Through 23 a separate small-row argument excludes matchings.
                    // At 24..27 five triples require s >= 5 in the matching case.
                    let ok = |link: &Links| {
                        if single {
                            link.k == k && link.r == 2
                        } else {
                            link.k == k && (n >= 28 || k != 4 || (n >= 24 && s >= 5))
                        }
                    };
                    if links
                        .iter()
                        .filter(|t| ok(t))
                        .all(|t| t.passes(goal, v + gross + f - (disc(2, f) - 1).max(0), 100000, o))
                    {
                        continue;
                    }
                    let beta = l / 4 + r / 4 + 2 * (l / 2).min(r / 2);
                    if (0..=z).all(|t| {
                        if t > 0 && t < w {
                            return true;
                        }
                        let q = t - w + 2;
                        let x = (q / 2).min(l + 1).min(r + 1 - w);
                        let f = if t == 0 { 0 } else { f.min(x * (q - x)) };
                        let g = f + gross;
                        let h = g + min(v - (disc(2, f) - 1).max(0), c(z) - c(t));
                        let j = 2 * g + c(z) - c(t) + beta;
                        links
                            .iter()
                            .filter(|t| ok(t))
                            .all(|t| t.passes(goal, h, j, o))
                    }) {
                        continue;
                    }
                    hits += 1;
                    let data = (2..=z / (k - 1))
                        .map(|d| (d, Native::new(l, r, d, w, k, s, false)))
                        .collect::<Vec<_>>();
                    let shiftdat = (2..=z / (k - 1))
                        .map(|d| (d, Native::new(l, r, d, w, k, s, true)))
                        .collect::<Vec<_>>();
                    let mut costs = [vec![], vec![], vec![]];

                    for a in (0..=l).rev() {
                        for b in (0..=r).rev() {
                            if b < w && (a != 0 || b != 0) {
                                continue;
                            }
                            let f = through(a, b, w, k);
                            let occupied = if n <= 39 && (a + b > 0) {
                                (b.max(a + w) - 5).max(0)
                            } else {
                                0
                            };
                            let h = v + gross + f - occupied.max(disc(2, f) - 1);
                            if h + o + 4 * z + s < goal {
                                continue;
                            }
                            let mut price = Cell {
                                gain: f,
                                twice: f + through(a, b, w, 4) + extra(a, b, l, r),
                            }
                            .add(c(z) - c(a + b) - count_ap(l, r) + count_ap(a, b));
                            let mut shiftv = price.twice - shift(w, r, b, s);
                            for (d, f) in &shiftdat {
                                shiftv += f.get(a / d, b / d).twice;
                            }
                            for (d, data) in &data {
                                price = price.sum(data.get(a / d, b / d));
                            }

                            for t in links.iter().filter(|t| ok(t)) {
                                if !t.passes(goal, min(h, price.gain), price.twice, o)
                                    && !t.passes(
                                        goal,
                                        100000,
                                        price.twice,
                                        o - ((price.twice - shiftv).max(0) / 2).min(o),
                                    )
                                {
                                    let d = (t.r - 2) as usize;
                                    costs[d].push(Range {
                                        h: min(h, price.gain),
                                        j: price.twice,
                                        jshift: shiftv,
                                        fr: v,
                                        mandatory: occupied,
                                        root: h - gross,
                                        fa: f,
                                        bprof: 1000000,
                                        a,
                                        b,
                                        raw: price.twice,
                                    });
                                }
                            }
                        }
                    }
                    for t in links.iter().filter(|t| ok(t)) {
                        let d = (t.r - 2) as usize;
                        let rs = &costs[d];
                        if rs.is_empty() {
                            continue;
                        }
                        let goal = if d == 0 { goal } else { target(n) + 1 };
                        let get = |need| {
                            if n >= 52 {
                                settle(l, r, w, t, rs, need, gross, 0, o)
                            } else {
                                if n <= 29 && t.r == 4 && s == 4 {
                                    rs.iter().find_map(|row| {
                                        refine(
                                            l,
                                            r,
                                            w,
                                            t,
                                            std::slice::from_ref(row),
                                            need,
                                            gross,
                                            0,
                                            o,
                                        )
                                    })
                                } else {
                                    refine(l, r, w, t, rs, need, gross, 0, o)
                                }
                            }
                        };
                        if let Some(q) = get(goal) {
                            if d == 0 && n >= 52 && q.y > n - 3 && get(target(n)).is_none() {
                                continue;
                            }
                            if n <= 27 && (!single || n < 20) {
                                // Use joint floors on the whole range. The bisection
                                // in refine may have returned a single subcase.
                                let a = settle(l, r, w, t, rs, goal, gross, 0, o).unwrap();
                                println!("rank {n} {s} {l} {w} {} {} {} {} {}", usize::from(single), t.r, a.o, a.f, a.g);
                                continue;
                            }
                            panic!("survivor n={n} s={s} l={l} w={w} slots={} {q:?}", t.r);
                        }
                    }
                }
            }
        }
    }
    hits
}
