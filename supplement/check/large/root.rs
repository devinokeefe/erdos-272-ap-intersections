//! Occupancy at a fixed common site of a short prefix.
use std::io::{self, BufRead};
type Z = i64;

fn tri(n: Z) -> Z {
    if n < 0 {
        0
    } else {
        n * (n + 1) / 2
    }
}
fn rectangle(a: Z, b: Z, k: Z) -> Z {
    a * b - tri(k - 1) + tri(k - 1 - a) + tri(k - 1 - b) - tri(k - 1 - a - b)
}
fn step(a: Z, b: Z, k: Z, l: Z) -> Z {
    let (mut lo, mut hi) = (0, b);
    while lo < hi {
        let w = (hi + lo) / 2;
        let gain =
            (b - w - l + 1).max(0) - (w - l + 1).max(0) - (a + 1 - (k - 1 - w).max(0)).max(0);
        if gain > 0 {
            lo = w + 1;
        } else {
            hi = w;
        }
    }
    rectangle(a + 1, b - lo + 1, k - lo) + rectangle(lo, b - lo + 1, l)
}
fn genuine(n: Z, k: Z, h: Z, l: Z) -> Z {
    let mut sum = 0;
    for d in 2..=(n - 1) / (k - 1) {
        let a = h / d;
        let b = (n - 1 - h) / d;
        let t = (n - 1) / d + 1;
        let absent = rectangle((t + 1) / 2, (t + 2) / 2, l);
        sum += absent.max(step(a, b, k, l)).max(step(b, a, k, l));
    }
    sum
}

const SCALE: Z = 8;
fn area(a: Z, b: Z, w: Z, rate: Z) -> Z {
    let val = |x: Z, y: Z| SCALE * (x + 1) * (y - w + 1) - rate * tri(x + y - 1);
    let fix = |x: Z| val(x, ((SCALE * (x + 1) + rate - 1) / rate - x).clamp(w, b));
    let hold = |y: Z| val(((SCALE * (y - w + 1) + rate - 1) / rate - y).clamp(0, a), y);
    fix(0).max(fix(a)).max(hold(b)).max(hold(w)).max(0)
}
fn ordinary(a: Z, b: Z, k: Z, l: Z, v: Z) -> Z {
    let budget = tri(a + b - 1) + a / 4 + b / 4 + 2 * (a.min(b) / 2);
    let mut best = 0;
    for w in 0..=b {
        let direct = rectangle(a + 1, b - w + 1, k - w) + v;
        let omitted = rectangle(w, b - w + 1, l);
        if direct + omitted <= best {
            continue;
        }
        let mut bound = direct * SCALE;
        for rate in 1..=SCALE / 2 {
            bound = bound.min(area(a, b, w, rate) + rate * budget + (SCALE - 2 * rate) * v);
        }
        best = best.max(omitted + bound / SCALE);
    }
    best
}

fn main() {
    for line in io::stdin().lock().lines() {
        let v: Vec<Z> = line
            .unwrap()
            .split_whitespace()
            .map(|s| s.parse().unwrap())
            .collect();
        let [n, k, l, cap] = v.try_into().unwrap();
        assert!(4 <= k && k <= l && l <= n && n < 1000 && 0 <= cap && cap <= n * n);
        let mut sum = 0;
        let mut unit = 0;
        let mut nonunit = 0;
        for h in 0..=(n - 1) / 2 {
            let x = ordinary(h, n - 1 - h, k, l, cap).max(ordinary(n - 1 - h, h, k, l, cap));
            let y = genuine(n, k, h, l);
            sum = sum.max(x + y);
            unit = unit.max(x);
            nonunit = nonunit.max(y);
        }
        println!("{} {} {}", sum, unit, nonunit);
    }
}
