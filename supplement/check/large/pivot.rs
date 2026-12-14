//! Integer prices for the ordinary endpoint rectangle.
//! Unsigned indices locate tables. All prices are signed 64-bit integers.
use std::cmp::{max, min};
use std::io::{self, BufRead};
type N = i64;
const MODES: usize = 12;
const TAG4: [(N, N, N); 3] = [(1, 4, 1), (1, 6, 1), (-1, 2, 1)];
const TAG5: [(N, N, N); 4] = [(-2, 3, 1), (-1, 4, 1), (1, 6, 1), (3, 4, 1)];
fn plus(x: N) -> N {
    max(x, 0)
}
fn tri(x: N) -> N {
    plus(x) * (plus(x) + 1) / 2
}

#[derive(Clone, Copy)]
struct Mode {
    active: u8,
    phase: N,
}
fn modes() -> [Mode; MODES] {
    // The phase is relative to the ordinary pivot.
    std::array::from_fn(|i| {
        let active = if i == 0 {
            0
        } else if i < 3 {
            1
        } else if i < 6 {
            2
        } else {
            3
        };
        let phase = i as N - [0, 1, 3, 6][active as usize];
        Mode { active, phase }
    })
}
impl Mode {
    fn mismatch(&self, x: N) -> usize {
        let mut bad = 0;
        for (bit, d) in [(1, 2), (2, 3)] {
            if self.active & bit != 0 && (x - self.phase) % d != 0 {
                bad += bit;
            }
        }
        bad as usize
    }
}

#[derive(Clone, Copy)]
struct Shape {
    x: N,
    y: N,
    w: N,
    z: N,
}
impl Shape {
    fn mirror(self) -> Self {
        Self {
            x: self.y,
            y: self.x,
            w: self.z,
            z: self.w,
        }
    }
    fn u(self) -> N {
        self.x - self.w
    }
    fn v(self) -> N {
        self.y - self.z
    }
}

// Count endpoints in [0,x] x [0,y], distances r,-r modulo d.
fn native(x: N, y: N, k: N, d: N, r: N) -> N {
    let j = (d - r) % d;
    if x < r || y < j {
        return 0;
    }
    let a = (x - r) / d + 1;
    let b = (y - j) / d + 1;
    let t = k - 1 - (r + j) / d;
    a * b - tri(t) + tri(t - a) + tri(t - b) - tri(t - a - b)
}
fn stocks(sh: Shape, k: N, l: N, h: N) -> [N; MODES] {
    let (u, v) = (sh.u(), sh.v());
    let mut sums = [0; MODES];
    for d in 2..=(sh.x + sh.y) / (k - 1) {
        let mut best = [0; MODES];
        for r in 0..d {
            let total = native(sh.x, sh.y, k, d, r);
            let bans = native(l - 1, v, k, d, r) + native(u, h - 1, k, d, r)
                - native(l - 1, h - 1, k, d, r);
            let inner = if d <= 3 { native(u, v, k, d, r) } else { 0 };
            for (i, m) in modes().iter().enumerate() {
                if d % 2 == 0 && m.active & 1 != 0 && (r + m.phase) % 2 != 0 {
                    continue;
                }
                if d % 3 == 0 && m.active & 2 != 0 && (r + m.phase) % 3 != 0 {
                    continue;
                }
                let inactive = (d == 2 && m.active & 1 == 0) || (d == 3 && m.active & 2 == 0);
                best[i] = max(best[i], total - if inactive { inner } else { bans });
            }
        }
        for i in 0..MODES {
            sums[i] += best[i];
        }
    }
    sums
}

// Prefix counts of distances divisible by four or by three.
fn blocked(n: N, mask: usize) -> N {
    match mask {
        0 => 0,
        1 => n / 4,
        2 => n / 3,
        _ => n / 4 + n / 3 - n / 12,
    }
}
struct Credits {
    same_left: Vec<N>,
    same_right: Vec<N>,
    mixed: Vec<N>,
}
impl Credits {
    // Anchor at distance i towards the x end. Other sites on the
    // y side are strictly beyond the pivot.
    fn new(x: N, y: N, i: N, limit: N, tags: &[(N, N, N)]) -> Self {
        let a = x - i;
        let mut same_left = vec![0; (a + 1) as usize];
        let mut same_right = vec![0; (y + 1) as usize];
        let mut mixed = vec![0; (limit + 1) as usize];
        for &(p, q, price) in tags {
            if p > 0 {
                for d in 1..=a / q {
                    same_left[(a + 1 - d * q) as usize] += price;
                }
                for d in 1 + i / p..=(y + i) / q {
                    same_right[(y + i + 1 - d * q) as usize] += price;
                }
            } else {
                for (u, v) in [(-p, q), (q, -p)] {
                    for d in 1 + i / v..=min(a / u, (y + i) / v) {
                        let cost = (a + 1 - d * u) * (y + i + 1 - d * v);
                        if cost <= limit {
                            mixed[cost as usize] += price;
                        }
                    }
                }
            }
        }
        for a in [&mut same_left, &mut same_right, &mut mixed] {
            for j in 1..a.len() {
                a[j] += a[j - 1];
            }
        }
        Self {
            same_left,
            same_right,
            mixed,
        }
    }
    fn cost(&self, t: N, f: N, g: N) -> N {
        self.same_left[f as usize] + self.same_right[g as usize] + self.mixed[t as usize]
    }
}

struct Anchor {
    i: N,
    first: Credits,
    add: Credits,
}
#[derive(Clone, Copy, Default)]
struct Price {
    count: [N; MODES],
    five: N,
    peak: N,
}
impl Price {
    fn merge(self, rhs: Self) -> Self {
        Self {
            count: std::array::from_fn(|u| self.count[u] + rhs.count[u]),
            five: self.five + rhs.five,
            peak: max(self.peak, rhs.peak),
        }
    }
}
impl Anchor {
    fn new(x: N, y: N, i: N, limit: N) -> Self {
        Self {
            i,
            first: Credits::new(x, y, i, limit, &TAG4),
            add: Credits::new(x, y, i, limit, &TAG5),
        }
    }
    fn values(&self, sh: Shape, t: N, sign: N) -> Price {
        let (i, u, v) = (self.i, sh.u(), sh.v());
        let (a, b) = (sh.x - i, sh.y);
        let mut counts = [0; 4];
        let bad: [(N, N); 4] =
            std::array::from_fn(|j| (blocked(u - i, j), blocked(i + v, j) - blocked(i, j)));
        let mut five = 0;
        let available = t - sh.w * sh.z;
        for f in 0..=min(sh.w, available / (v + 1)) {
            let highest = min(sh.z, (available - f * (v + 1)) / (u - i + 1));
            // Below the cutoff each candidate is nondecreasing in g.
            let cutoff = max(0, b - bad[3].0 - bad[3].1 - 1);
            for g in min(cutoff, highest)..=highest {
                let bonus = self.first.cost(t, f, g);
                for (j, &(l, r)) in bad.iter().enumerate() {
                    let mixed = min((a - l) * (b - r), t - f - g - f * r - g * l);
                    let normal = mixed + f * (a - l) - tri(f) + g * (b - r) - tri(g);
                    counts[j] = max(counts[j], normal + bonus);
                    if j == 0 {
                        five = max(five, normal + bonus + self.add.cost(t, f, g));
                    }
                }
            }
        }
        let m = modes();
        Price {
            count: std::array::from_fn(|j| counts[m[j].mismatch(sign * i)] / 2),
            five,
            peak: five / 2,
        }
    }
}

// Remaining bracket prices in units of one mark.
fn marks(sh: Shape, l: N, h: N, count: N, t: N) -> [N; 4] {
    let (a, b) = (sh.u() - l, sh.v() - h);
    let (w, z) = (sh.w, sh.z);
    let left = t - w * z;
    let mut cap = count * (w + z);
    if a <= b {
        cap = min(
            cap,
            count * min(left, a * z) / a + count * plus(left - a * z) / b + 1,
        );
    } else {
        cap = min(
            cap,
            count * min(left, b * w) / b + count * plus(left - b * w) / a + 1,
        );
    }
    cap = min(cap, count * left / min(a, b));
    let (small, big) = (min(a + w, b + z), max(a + w, b + z));
    let area = if t <= small * (big - small) {
        count * t / small
    } else {
        count * (small + big) - (4 * count * count * plus(small * big - t)).isqrt()
    };
    cap = min(cap, area);
    let edge = z * b + w * a;
    let both = w + z;
    let even = min(cap, (3 * cap + edge + left + both) / 4);
    let third = min(cap, (7 * cap + 2 * edge + 4 * (left + both)) / 9);
    let joint = min(
        min(even, third),
        (21 * cap + 15 * edge + 19 * left + 22 * both) / 36,
    );
    [cap, even, third, joint]
}

const EMPTY: N = 1_000_000_000;
fn evaluate(n: N, p: N, flag: N, g: N, low_g: N, stride: N, ray: N) -> (N, [N; 13]) {
    assert!((28..=375).contains(&n) && p > n && p <= (n + 1) * (n + 1) / 4 - 6);
    assert!((0..=3).contains(&flag) && stride > 0 && stride <= n && g >= low_g);
    let mut best = 0;
    let mut diagnostic = [0; 13];
    for x in (1..=(n - 1) / 2).rev() {
        let y = n - 1 - x;
        let missing = (x + 1) * (y + 1) - p;
        if missing < 0 {
            break;
        }
        let mut left = vec![];
        let mut right = vec![];
        for z in 0..y {
            let w = z * x / y;
            if w * z > missing {
                break;
            }
            let sh = Shape { x, y, w, z };
            let (u, v) = (sh.u(), sh.v());
            let (lx, ly) = ((missing - w * z) / (v + 1), (missing - w * z) / (u + 1));
            if lx >= u || ly >= v {
                return (EMPTY, [0; 13]);
            }
            while left.len() <= lx as usize {
                left.push(Anchor::new(x, y, left.len() as N, missing));
            }
            while right.len() < ly as usize {
                right.push(Anchor::new(y, x, 1 + right.len() as N, missing));
            }
            let mut choices = vec![];
            for l in 0..=lx {
                for h in 0..=ly {
                    let spend = l * (v + 1) + h * (u + 1 - l);
                    if spend + w * z > missing {
                        break;
                    }
                    let stock = stocks(sh, 4, l, h);
                    choices.push((l, h, spend, stock));
                }
            }
            let mut lower = w * z;
            while lower <= missing {
                let t = min(missing, lower + stride - 1);
                let mut west = vec![];
                let mut east = vec![Price::default()];
                let mut sum = Price::default();
                for a in &left[..=lx as usize] {
                    sum = sum.merge(a.values(sh, t, -1));
                    west.push(sum);
                }
                sum = Price::default();
                for a in &right[..ly as usize] {
                    sum = sum.merge(a.values(sh.mirror(), t, 1));
                    east.push(sum);
                }
                for &(l, h, spend, stock) in &choices {
                    let raw = missing - lower - spend;
                    if raw < 0 {
                        continue;
                    }
                    let residual = marks(sh, l, h, min(raw, (u - l) * (v - h)), t);
                    let amount = west[l as usize].merge(east[h as usize]);
                    let mut stars = (l + h + 1) * ray;
                    if flag > 0 {
                        let q = match flag {
                            1 => n - 2,
                            2 => 0,
                            3 => (l + h) * (n - 2) + amount.peak,
                            _ => unreachable!(),
                        };
                        stars = min(stars, (amount.five + q) / 3);
                    }
                    for (i, m) in modes().iter().enumerate() {
                        if stock[i] < low_g {
                            continue;
                        }
                        let genuine = min(stock[i], g);
                        let roots = min(stars, amount.count[i]);
                        let fee = residual[m.active as usize];
                        let cost = roots + genuine + fee;
                        if cost > best {
                            best = cost;
                            diagnostic =
                                [x, y, lower, t, z, w, l, h, raw, i as N, genuine, roots, fee];
                        }
                    }
                }
                lower = t + 1;
            }
        }
    }
    (best, diagnostic)
}
fn main() {
    for line in io::stdin().lock().lines() {
        let v: Vec<N> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        assert_eq!(v.len(), 7);
        let (b, at) = evaluate(v[0], v[1], v[2], v[3], v[4], v[5], v[6]);
        print!("{b}");
        for v in at {
            print!(" {v}");
        }
        println!();
    }
}
