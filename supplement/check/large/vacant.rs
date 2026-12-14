//! Integer loops for the vacancy test of six/holes.py.
use std::io::{self, BufRead};
type Z = i64;
fn pairs(x: Z) -> Z {
    x * (x - 1) / 2
}

struct Test {
    n: Z,
    k: Z,
    extra: Z,
    p: Z,
    w: Z,
    step: Z,
    cut: Z,
}
impl Test {
    fn root(&self, x: Z, y: Z, r: Z, i: Z, budget: Z) -> Z {
        let a = x - i;
        let t = budget + (x - r) * (y - r);
        let same = pairs(a) + pairs(y);
        let mut best = 0;
        for f in 0..=(x - r).min(budget / (r + 1)) {
            let g = (y - r).min((budget - (r + 1) * f) / (r + 1 - i));
            let missing = same - pairs(a - f) - pairs(y - g) + (a * y).min(t - f - g);
            best = best.max(missing);
        }
        (best + self.extra) / (self.k - 3)
    }

    fn charge(&self, x: Z, y: Z, r: Z, budget: Z, h: Z) -> bool {
        if h >= r * (r + 1) {
            return true;
        }
        let mut right = [0; 241];
        for j in 1..=h / (r + 1) {
            right[j as usize] = right[(j - 1) as usize] + self.root(y, x, r, j, budget);
        }
        let mut left = 0;
        for u in 0..=h / (r + 1) {
            left += self.root(x, y, r, u, budget);
            let rest = h - (r + 1) * u;
            for v in 0..=rest / (r + 1 - u) {
                let count = rest - (r + 1 - u) * v;
                let (a, b, c, d) = if v > u {
                    (r - v, r - u, x - r, y - r)
                } else {
                    (r - u, r - v, y - r, x - r)
                };
                let marks = if budget <= a * c {
                    count * budget / a
                } else {
                    count * c + (count * d).min(count * (budget - a * c) / b)
                };
                if left + right[v as usize] + marks >= self.w {
                    return true;
                }
            }
        }
        false
    }

    fn possible(&self, lo: Z, hi: Z) -> bool {
        for x in (0..=(self.n - 1) / 2).rev() {
            let y = self.n - 1 - x;
            let t = (x + 1) * (y + 1) - self.p - lo;
            if t < 0 {
                break;
            }
            let first = ((self.n - ((x - y) * (x - y) + 4 * t).isqrt()) / 2).max(0);
            for r in first..=x {
                let budget = t - (x - r) * (y - r);
                if self.charge(x, y, r, budget, hi.min(lo + budget)) {
                    return true;
                }
            }
        }
        false
    }
    fn visit(&self, a: Z, b: Z) -> Z {
        if !self.possible(a * self.step, (b * self.step).min(self.cut) - 1) {
            return self.cut;
        }
        if a + 1 == b {
            return a * self.step;
        }
        let mid = (a + b) / 2;
        let first = self.visit(a, mid);
        if first < self.cut {
            first
        } else {
            self.visit(mid, b)
        }
    }
}
fn main() {
    for line in io::stdin().lock().lines() {
        let args: Vec<Z> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let [n, k, extra, p, w, step] = args.try_into().unwrap();
        let cut = (n + 1) * (n + 1) / 4 - p + 1;
        assert!(n <= 240 && 5 <= k && k <= 9 && 0 <= extra && extra <= 10 * n);
        assert!(0 < p && cut > 0 && 0 < w && w <= 2 * n * n && 1 <= step && step <= n);
        let test = Test {
            n,
            k,
            extra,
            p,
            w,
            step,
            cut,
        };
        println!("{}", test.visit(0, (cut + step - 1) / step));
    }
}
