// The individual-position bounds. One request covers every h,c for
// a fixed (r,s), type and interval of ordinary counts.
use std::cmp::{max, min};
use std::io::{self, BufRead};

type I = i64;
const PHASES: usize = 12;

fn gcd(mut a: I, mut b: I) -> I {
    while b != 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn pos(x: I) -> I {
    max(0, x)
}
fn tri(t: I) -> I {
    pos(t) * (pos(t) + 1) / 2
}
fn rect(a: I, b: I, k: I) -> I {
    if a <= 0 || b <= 0 {
        return 0;
    }
    a * b - tri(k - 1) + tri(k - 1 - a) + tri(k - 1 - b) - tri(k - 1 - a - b)
}
fn v(n: I, a: I, i: I) -> I {
    a * (n - 2 - i) - tri(a - 1)
}
fn sqrtup(x: I) -> I {
    if x > 0 {
        (x - 1).isqrt() + 1
    } else {
        0
    }
}
fn disc(a: I, p: I) -> I {
    pos(sqrtup(4 * (p - a + 1)) - 2)
}
fn covered(n: I, h: I, c: I, f: I) -> I {
    if f <= 0 {
        return 0;
    }
    let w = c - h;
    let d = min(h + 1, n - c);
    let mut t = max(3, sqrtup(4 * f) + w - 2);
    if f > d * d {
        t = max(t, w - 2 + d + (f + d - 1) / d);
    }
    let a = min(d, (t + 2 - w) / 2);
    tri(t - 1) - a * (t + 2 - w - a) + f
}
// Rectangles with left and right ends at or on opposite sides of c.
fn on_line(n: I, c: I, k: I, d: I, b: I) -> I {
    if b > c {
        return 0;
    }
    let i = (c - b) / d;
    let j = (c - b + d - 1) / d;
    rect(i + 1, (n - 1 - b) / d + 1 - j, k + i - j)
}
struct Shape {
    h: I,
    c: I,
    f: I,
    o: I,
    exceptions: I,
    stock: Vec<[I; PHASES]>,
}

impl Shape {
    fn new(n: I, s: I, h: I, c: I) -> Self {
        let w = c - h;
        let f = rect(h + 1, n - c, 4 - w);
        let o = rect(w, n - c, s);
        let mut stock = vec![[0; PHASES]; (s + 1) as usize];
        for d in 2..=(n - 1) / 3 {
            let group = gcd(PHASES as I, d);
            let mut base = [0; PHASES];
            for b in 0..min(d, c + 1) {
                let i = (b % group) as usize;
                base[i] = max(base[i], on_line(n, c, s, d, b));
            }
            let i = h / d;
            let e = (w + d - 1) / d;
            let b = (n - 1 - h) / d + 1 - e;
            for k in 4..=s {
                let short = rect(i + 1, b, k - e) - rect(i + 1, b, s - e);
                let through = on_line(n, c, s, d, h % d) + short;
                for z in 0..PHASES {
                    let mut value = base[z % group as usize];
                    if (z as I - h) % group == 0 {
                        value = max(value, through);
                    }
                    stock[k as usize][z] += value;
                }
            }
        }
        let r = n - 1 - h;
        let exceptions = if w == 0 {
            0
        } else {
            r / 4 + (1..=r / 3).map(|k| r / (3 * k) - 1).sum::<I>()
        };
        Self {
            h,
            c,
            f,
            o,
            exceptions,
            stock,
        }
    }
    // Total over the nonunit lines, before and after a separate
    // allowance for the rows of sizes below r. Use the same phase.
    fn other(&self, r: I, allow: I) -> I {
        (0..PHASES)
            .map(|j| min(self.stock[4][j], self.stock[r as usize][j] + allow))
            .max()
            .unwrap()
    }
    fn error(&self, n: I, p: I) -> I {
        let Self {
            h, c, exceptions, ..
        } = *self;
        let w = c - h;
        let mut e = exceptions;
        for x in w / 2 + 1..=min(w - 1, (n - 1 - h) / 2) {
            if (c + 1) * (n - c) - (h + x + 1) * (n - h - 2 * x) >= p {
                e += x - 1;
            }
        }
        e
    }
}
struct Input {
    n: I,
    r: I,
    s: I,
    kind: I,
    p: I,
    q: I,
    g: I,
    hi: I,
    allow: I,
    goal: I,
    jr: I,
    js: I,
    interval: I,
    one: I,
    two: I,
    rebate: I,
    later: I,
    more: I,
    debit: I,
    cost: I,
    bonus: I,
    a: I,
    j: I,
    v2: I,
    u2: I,
    avg: I,
    avg_y: I,
    block: I,
    width: I,
    five_fee: I,
    single: I,
}
impl Input {
    fn parse(line: &[I]) -> Self {
        let [n,r,s,kind,p,q,g,hi,allow,goal,jr,js,interval,one,two,rebate,
             later,more,debit,cost,bonus,a,j,v2,u2,avg,avg_y,
             block,width,five_fee,single]:[I;31]=line.try_into().unwrap();
        assert!(4 <= r && r <= s && s <= n - 3 && n <= 105 && (0..=3).contains(&kind));
        assert!(p <= q && g <= hi && one <= two && later <= more && one <= later && two <= more);
        Self {
            n,
            r,
            s,
            kind,
            p,
            q,
            g,
            hi,
            allow,
            goal,
            jr,
            js,
            interval,
            one,
            two,
            rebate,
            later,
            more,
            debit,
            cost,
            bonus,
            a,
            j,
            v2,
            u2,
            avg,
            avg_y,
            block,
            width,
            five_fee,
            single,
        }
    }
    // Invert the length saving in the block price for the omitters.
    fn paid(&self, p: I) -> I {
        if self.width == 0 {
            return self.block;
        }
        let w = self.width;
        let mut lo = 0;
        let mut hi = self.n;
        while lo < hi {
            let v = (lo + hi) / 2;
            let price = if v <= w {
                tri(w) + tri(v)
            } else {
                (w + 1 + v).pow(2) / 4
            };
            if price - tri(self.s - 1) < p {
                lo = v + 1;
            } else {
                hi = v;
            }
        }
        self.block - lo
    }

    fn bound(&self, site: &Shape) -> Option<[I; 6]> {
        let Input {
            n,
            r,
            s,
            p,
            q,
            kind,
            allow,
            one,
            two,
            later,
            more,
            rebate,
            debit,
            interval,
            goal,
            hi,
            jr,
            js,
            cost,
            bonus,
            j,
            a,
            v2,
            u2,
            avg,
            avg_y,
            ..
        } = *self;
        let Shape { h, c, f, o, .. } = *site;
        if f + o < p {
            return None;
        }
        let cap = min(hi, site.other(r, allow));
        let high = min(q, f + o);
        let need = goal - high - cap;
        let first = v(n, s, 0);
        let omit = v(n, j, 1) + v(n, a, 2);
        let extra = I::from(kind == 1);
        let short = if r == 4 { 0 } else { n - 2 };
        let fee = disc(s + j + a + extra, p);
        let p0 = pos(p - o);
        let p1 = pos(p - f);
        let d0 = max(disc(s, p0), disc(2, p0) - 1);
        let d1 = disc(j + a + extra, p1);
        // z bounds C + y in the sole case, C + y - lambda otherwise.
        let mut z = min(first + omit - fee, (v2 + u2 - fee + jr + short) / 2);
        z = min(z, (avg + jr) / 2 + short);
        if z < need || cap < self.g {
            return None;
        }
        let free = tri(n - 2) - covered(n, h, c, p0);
        let adjust = h / 4 + (n - 1 - h) / 4 + 2 * (min(h, n - 1 - h) / 2);
        let mut x = min(first - d0, (free + adjust) / 2);
        if cost > 0 {
            x = min(x, (free + bonus) / cost + short);
        }
        x = min(x, (v2 - d0 + short + jr) / 2);
        let mut charge = min(u2 - d1, avg_y);
        charge = min(charge, self.paid(if kind == 1 { 0 } else { p1 }));
        let y = min(omit - d1, (charge + js) / 2);
        z = min(z, min(x + y, (v2 - d0 + charge + jr + short) / 2));
        if z < need {
            return None;
        }
        // The two payments in the radial estimate.
        let missed = tri(n - 1) - covered(n, c, c, p) - pos(sqrtup(4 * p) - 2);
        if 2 * x > first + missed {
            x = min(x, (first + missed + site.error(n, p)) / 2);
        }
        z = min(z, x + y);
        // With a sole triple, r=4, retain the worse of the five-slot
        // alternative and the bound on single deletions from quartets.
        if kind == 0 {
            assert!(r == 4);
            let five = 5 * (n - 2) - 11;
            let mut fork = first + five - disc(s + 5, p);
            let lone = min(
                (v2 + u2 - fee + self.single) / 2,
                (v2 - d0 + u2 - d1 + self.single) / 2,
            );
            let mut exception = lone;
            if s > 4 {
                let d = disc(5, p1);
                let price = min(five - d, (five + self.five_fee - d + js) / 2);
                fork = min(fork, x + price);
                exception = min(exception, (v2 - d0 + charge + self.single) / 2);
            }
            z = min(z, max(fork, exception));
        }
        if z < need {
            return None;
        }
        // Total intrinsic triples, with separate allowances for
        // short rows, rows through h and rows missing h.
        z = min(z, (interval + rebate + (one - 2) * short) / one);
        z = min(
            z,
            (interval + rebate + (two - 2) * short + (two - one) * jr) / two,
        );
        z = min(
            z,
            (interval + rebate + debit + (one - 2) * short + (later - one) * x) / later,
        );
        z = min(
            z,
            (interval
                + rebate
                + debit
                + (two - 2) * short
                + (more - two) * x
                + (two - one) * jr
                + pos(more - later - two + one) * js)
                / more,
        );
        z = min(z, x + (interval + debit) / later);
        z = min(z, x + (interval + debit + (more - later) * js) / more);
        if z < need {
            return None;
        }
        let floor = max(self.g, goal - high - z);
        Some([h, c, floor, cap, x, z])
    }
}

#[derive(Copy, Clone, Eq, Ord, PartialEq, PartialOrd, Debug)]
struct Case {
    h: I,
    c: I,
    s: I,
    r: I,
    kind: I,
    p: I,
    g: I,
    cap: I,
    x: I,
    z: I,
    goal: I,
}
