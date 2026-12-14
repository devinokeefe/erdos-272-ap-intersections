// Capacity of the genuine intervals at each nonunit pitch.
// Input contains the already checked prices of marked lists.
// No floating point operations, external crates or precomputed data.
use std::io::{self, BufRead};

type Z = i64;
fn tri(x: Z) -> Z {
    if x <= 0 {
        0
    } else {
        x * (x + 1) / 2
    }
}
fn gcd(mut a: Z, mut b: Z) -> Z {
    while b > 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn split(d: Z, h: Z) -> Z {
    let mut v = d;
    while gcd(v, h) > 1 {
        v /= gcd(v, h);
    }
    v
}
fn stock(t: Z, k: Z) -> Z {
    tri(t - k + 1) - tri(t / 2 - k + 1) - tri((t - 1) / 2 - k + 1)
}
fn balance(t: Z, k: Z, z: Z) -> Z {
    (t + 2 - z) * (t + 2 - z) / 4 - tri(k - z)
}
fn omitted(n: Z, k: Z, p: Z, x: Z) -> Z {
    if p > x {
        return omitted(n, k, n - 1 - p, n - 1 - x);
    }
    // Count c<=p<=t<x with t-c+1>=k.
    tri(x + 1 - k) - tri(x - k - p) - tri(p + 1 - k)
}

struct Prices {
    n: Z,
    k: Z,
    p: Z,
    q: Z,
    w: Z,
    // each z-entry: raw upper, grid upper, supported grid upper and its
    // width plus the second surplus, and one price if this is a cover.
    hit: Vec<[Z; 4]>,
    cover: Vec<Vec<Z>>,
    correction: Vec<[Z; 2]>,
    inside: Vec<Vec<Z>>,
    stock: Z,
}

impl Prices {
    fn through(&self, d: Z, z: Z, left: Z) -> Z {
        let i = z as usize;
        let [raw, grid, base, h] = self.hit[i];
        let mut cross = grid;
        if h > 0 && self.p > 0 {
            let mut save = self.n * z;
            for pivot in left..=left + d * (z - 1) {
                let mut value = 0;
                for j in 0..z {
                    let p = self.p - omitted(self.n, self.k, pivot, left + j * d);
                    if 4 * p > h * h {
                        value += ((4 * p - h * h - 1).isqrt() + 1 - h).max(0);
                    }
                }
                save = save.min(value);
            }
            cross = cross.min(base - save);
        }
        raw.min(cross.max(self.cover[d as usize][i]))
    }

    fn slots(&self, d: Z, z: Z, left: Z, a: Z, b: Z, limit: Z, target: Z) -> Z {
        // If there is a feasible deficit in [0,limit], return a lower
        // bound on it. Otherwise a number > limit is also permissible.
        let n = self.n;
        let k = self.k;
        let q = self.q;
        let right = left + d * (z - 1);
        let mut free = 0;
        let mut charged = Vec::new();
        for h in z + 1..=(a + b + z - 1).min(k.max(z) + limit) {
            let v = split(d, h);
            let step = d * h / v;
            let [bonus, inside] = self.correction[v as usize];
            let mut best = 0;
            let mut fees = Vec::new();
            for i in (h + 1 - z - b).max(1)..=(h - z).min(a) {
                let j = h + 1 - z - i;
                let absent =
                    i * j - tri(k - z) + tri(k - z - i) + tri(k - z - j) - tri(k - z - i - j);
                if absent > limit {
                    continue;
                }
                let x = left - d * i;
                let y = right + d * j;
                let t = 1 + x / step + (n - 1 - x) / step;
                let rem = limit - absent + tri(k - h - 1);
                let l = (a - i - rem / (b - j + 1)).max(0);
                let r = (b - j - rem / (a - i + 1)).max(0);
                let unavailable = h - 1 + l - l / h + r - r / h;
                let e = n - self.inside[x as usize][y as usize];
                let reserve = (k - 2 - q).max(0);
                let mut score = (n - 2 - unavailable - reserve + bonus).max(0);
                if e < n {
                    score = score.min(e + inside);
                }
                if k > t {
                    score = score.min(q * (e.min(n - t - unavailable).max(0) / (k - t)));
                }
                let mut small = q * (1 + (n - 1) / step + e.isqrt());
                small = small.min(q * (e / step + 2 + e.isqrt()));
                best = best.max(score);
                fees.push(score.min(small));
            }
            if !fees.is_empty() {
                let idx = fees.iter().enumerate().min_by_key(|(_, a)| *a).unwrap().0;
                fees[idx] = best;
            }
            if h <= k {
                free += fees.iter().sum::<Z>();
                if free >= target {
                    return 0;
                }
            } else {
                charged.extend_from_slice(&fees);
            }
        }
        charged.sort_unstable_by(|u, v| v.cmp(u));
        for (i, &v) in charged.iter().take(limit as usize).enumerate() {
            free += v;
            if free >= target {
                return (i + 1) as Z;
            }
        }
        limit + 1
    }
    // A position-free relaxation. "budget" counts deficits from the
    // largest balanced rectangle having z central points.
    fn possible(&self, d: Z, z: Z, budget: Z, need: Z) -> bool {
        let n = self.n;
        let k = self.k;
        let q = self.q;
        let t = (n - 1) / d + 1;
        let arm = (t - z - ((t - z) % 2 + 4 * budget).isqrt() + 1) / 2;
        let mut charged = Vec::new();
        let mut free = 0;
        for h in z + 1..=(t - 1).min(k.max(z) + budget) {
            let v = split(d, h);
            let step = d * h / v;
            let [bonus, inside] = self.correction[v as usize];
            let length = (n - 1) / step + 1;
            let x = (d * (arm - h + z)).max(0);
            let y = x + d * h;
            if x + y >= n {
                continue;
            }
            let e = n - self.inside[x as usize][y as usize];
            let mut score = (n - 1 - h - (k - 2 - q).max(0) + bonus).max(0);
            if e < n {
                score = score.min(e + inside);
            }
            if k > length {
                score = score.min(q * (e / (k - length)));
            }
            let small = score.min(q * (length.min(e / step + 2) + e.isqrt()));
            if h <= k {
                free += score + (h - z - 1) * small;
                if free >= need {
                    return true;
                }
            } else {
                charged.push((score, 1));
                if h - z >= 2 {
                    charged.push((small, h - z - 1));
                }
            }
        }
        charged.sort_unstable_by(|u, v| v.0.cmp(&u.0));
        let mut used = 0;
        for (price, mult) in charged {
            let take = mult.min(budget - used);
            free += price * take;
            used += take;
            if free >= need {
                return true;
            }
            if used == budget {
                break;
            }
        }
        false
    }

    fn quick(&self, d: Z) -> Z {
        let t = (self.n - 1) / d + 1;
        let k = self.k;
        let low = (2 * k - t).max(1);
        let last = t.min(self.hit.len() as Z - 1);
        let mut best = if last < t {
            balance(t, k, low.max(last + 1))
        } else {
            0
        };
        for z in (low..=last).rev() {
            let area = balance(t, k, z);
            if area <= best {
                continue;
            }
            let [raw, grid, _, _] = self.hit[z as usize];
            let need = self.w - raw.min(grid.max(self.cover[d as usize][z as usize]));
            if need <= 0 {
                best = area;
                continue;
            }
            let mut lo = 0;
            let mut hi = area - best;
            while lo < hi {
                let mid = (lo + hi) / 2;
                if self.possible(d, z, mid, need) {
                    hi = mid;
                } else {
                    lo = mid + 1;
                }
            }
            best = best.max(area - hi);
        }
        stock(t, k) - best
    }

    fn pitch(&self, d: Z) -> Z {
        let n = self.n;
        let k = self.k;
        let t = (n - 1) / d + 1;
        let low = (2 * k - t).max(1);
        let last = t.min(self.hit.len() as Z - 1);
        let mut best = if last < t {
            balance(t, k, low.max(last + 1))
        } else {
            0
        };
        for z in (low..=last).rev() {
            let end = n - 1 - d * (z - 1);
            for x in (d * (k - z).max(0)..=end / 2).rev() {
                // This bound remains valid for all subsequent x.
                let a = x / d;
                if (a + 1) * (t - z - a + 1) - tri(k - z) <= best {
                    break;
                }
                let b = (end - x) / d;
                let area = (a + 1) * (b + 1) - tri(k - z);
                if area <= best {
                    continue;
                }
                let need = self.w - self.through(d, z, x);
                if need <= 0 {
                    best = area;
                    continue;
                }
                let mut cap = area - best - 1;
                loop {
                    let payment = self.slots(d, z, x, a, b, cap, need);
                    if payment > cap {
                        break;
                    }
                    best = best.max(area - cap);
                    // An improved upper bound on the feasible area
                    // is area-payment. Recompute at a smaller cap.
                    if payment == 0 || cap - payment <= 4 {
                        best = best.max(area - payment);
                        break;
                    }
                    let probe = payment + (cap - payment) / 2;
                    let fresh = self.slots(d, z, x, a, b, probe, need);
                    if fresh > probe {
                        // No smaller deficit than probe+1 is possible.
                        best = best.max(area - probe - 1);
                        break;
                    }
                    cap = probe;
                }
            }
        }
        stock(t, k) - best
    }
}

fn main() {
    let input = io::stdin();
    for line in input.lock().lines() {
        let line = line.unwrap();
        let mut it = line.split_whitespace().map(|s| s.parse::<Z>().unwrap());
        let mut take = || it.next().unwrap();
        let (n, k, p, q, w) = (take(), take(), take(), take(), take());
        let (level, last, bound) = (take(), take(), take());
        let mut s = Prices {
            n,
            k,
            p,
            q,
            w,
            stock: stock(n, k),
            hit: vec![[0; 4]; last as usize + 1],
            cover: vec![vec![0; last as usize + 1]; bound as usize + 1],
            correction: vec![[0; 2]; bound as usize + 1],
            inside: vec![vec![0; n as usize]; n as usize],
        };
        for i in 1..=last as usize {
            s.hit[i] = [take(), take(), take(), take()];
        }
        for i in 1..=bound as usize {
            s.correction[i] = [take(), take()];
        }
        for d in 2..=bound as usize {
            for i in 1..=last as usize {
                s.cover[d][i] = take();
            }
        }
        let extra = it.next().unwrap_or(0);
        assert!(0 <= extra && p + extra <= stock(n, k) && it.next().is_none());
        for x in 0..n {
            for y in x + 1..n {
                let missing = s.stock - (x + 1) * (n - y) + tri(k - (y - x) - 1);
                if p + extra > missing {
                    s.inside[x as usize][y as usize] =
                        y - x + (4 * (p + extra - missing) - 1).isqrt();
                }
            }
        }
        for d in 2..=bound {
            print!("{} ", if level == 0 { s.quick(d) } else { s.pitch(d) });
        }
        println!();
    }
}
