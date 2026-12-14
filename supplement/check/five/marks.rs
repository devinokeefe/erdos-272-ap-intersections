//! Covered ordinary cells, strip roots and charges at all other brackets.
//! The driver passes the rooted weights explicitly. All divisions used to
//! bound the bracket means round up at scale SCALE.

use std::io::{self, BufRead};

const SCALE: i64 = 10000;

fn ratio(a: i64, b: i64) -> i64 {
    assert!(a >= 0 && b > 0);
    (SCALE * a + b - 1) / b
}

#[derive(Clone, Copy)]
struct Tag { x: i64, y: i64, value: i64, union: i64 }

#[derive(Clone, Copy, Default)]
struct Bonus { value: i64, union: i64, peak: i64 }

// Prefix sums for roots -1 through -i, plus one column for the origin.
fn tags(x: i64, y: i64, r: i64, premiums: &[Tag]) -> Vec<Bonus> {
    let mut result = Vec::new();
    for i in 0..=r {
        let mut cost = if i <= 1 { Bonus::default() } else { result[(i-1) as usize] };
        let before = cost.union;
        for &t in premiums {
            let a = t.x - i;
            let b = t.y - i;
            if a.min(b) < -x || a.max(b) > y {continue}
            if a.abs().max(b.abs()) <= r {continue}
            if (-i < a && a <= 0) || (-i < b && b <= 0) {continue}
            cost.value += t.value;
            cost.union += t.union;
        }
        cost.peak = cost.peak.max(cost.union - before);
        result.push(cost);
    }
    result
}

#[derive(Clone, Copy)]
struct Geometry {
    k: i64, l: i64, short: i64, r: i64,
    x: i64, y: i64, a: i64, b: i64,
    t: i64, h: i64
}

fn wing(x: i64, f: i64) -> i64 {
    // Same-side pairs, less the unavailable f cells on the axis.
    f * (2 * x - 3 - f) / 2
}

impl Geometry {
    fn reflected(self) -> Geometry {
        Geometry { x: self.y, y: self.x, a: self.b, b: self.a, ..self }
    }

    fn centre(self) -> i64 {
        self.t + wing(self.x, self.b / (self.r + 1))
            + wing(self.y, self.a / (self.r + 1))
    }

    fn strip(self, u: i64) -> i64 {
        if u == 0 {return 0}
        let f = self.b / (self.r + 1);
        let g = (self.a * u / self.r).min(u * (self.y - self.r));
        u * (self.t + wing(self.x, f)) - f * u * (u + 1) / 2
            + (g * (2 * self.y - 3) - g * g / u) / 2
    }

    fn peak(self, u: i64) -> i64 {
        let f = self.b / (self.r + 1);
        let g = (self.a / (self.r + 1 - u)).min(self.y - self.r);
        self.t + wing(self.x, f) + wing(self.y, g)
    }

    // Every far bracket uses a row of positive vacancies unless its
    // lower neighbor to the upper right belongs to the uncovered band.
    fn far(self, u: i64, spare: i64) -> Far {
        if u == 0 {return Far::default()}
        let extent = self.y - self.r;
        assert!(extent > 0);
        let mut budget = 0;
        let mut free = 0;
        for i in 1..=u {
            let w = extent.min(self.a / (self.r + 2 - i));
            if spare >= i * (extent - w) {
                free += (w - 1).max(0);
            }
            budget = budget.max(i * self.a / (self.r + 1 - u + i) - i);
        }
        let cap = u * extent;
        let initial = cap.min(u + free.min(budget));
        let rate = ratio(self.a, self.r).min(SCALE * extent)
            + SCALE * (self.x - self.r) + ratio(self.a, extent);
        Far { initial, room: cap - initial, rate }
    }

    fn rate(self, u: i64) -> i64 {
        if u == self.r {return 0}
        ratio(self.a, self.r - u).min(SCALE * (self.y - self.r))
    }
}

#[derive(Clone, Copy, Default)]
struct Far { initial: i64, room: i64, rate: i64 }

#[derive(Clone, Copy, Default)]
struct Bound { w: i64, q: i64 }

impl Bound {
    fn combine(&mut self, b: Self) {
        self.w = self.w.max(b.w);
        self.q = self.q.max(b.q);
    }

    fn cheaper(&mut self, b: Self) {
        self.w = self.w.min(b.w);
        self.q = self.q.min(b.q);
    }
}

impl Geometry {
    fn price(self, u: i64, v: i64, left: &[Bonus], right: &[Bonus], marks: i64) -> Bound {
        let t = self.reflected();
        let b0 = left[0];
        let b1 = left[u as usize];
        let b2 = right[v as usize];
        let base = self.centre() + self.strip(u) + t.strip(v);
        let d = base + b0.value + if u == 0 {0} else {b1.value}
                             + if v == 0 {0} else {b2.value};
        let mut w = d / (self.k - 3);
        if self.l > self.k {
            let tall = base + b0.union + if u == 0 {0} else {b1.union}
                                + if v == 0 {0} else {b2.union};
            // At most one root can coincide with the common point h.
            let peak = self.peak(u).max(t.peak(v))
                + b0.peak.max(b1.peak).max(b2.peak);
            let small = (u + v) * self.short + peak / (self.k - 3);
            w = w.min((tall + (self.l - self.k) * small) / (self.l - 3));
        }
        Bound {w: w + marks, q: d + (self.k - 2) * marks}
    }

    fn mark_cost(self, i: i64, j: i64, inside: i64, mut spare: i64,
                 mut left: Far, mut right: Far) -> i64 {
        let rate = self.rate(i) + self.reflected().rate(j);
        let mut result = rate * (inside - (i + j) * self.r + i * j);

        if left.rate < right.rate {std::mem::swap(&mut left, &mut right);}
        for side in [left, right] {
            result += side.initial * side.rate;
            if side.rate > rate {
                let inc = spare.min(side.room);
                result += inc * side.rate;
                spare -= inc;
            }
        }
        (result + spare * rate) / SCALE
    }

    fn test(self, left: &[Bonus], right: &[Bonus], best: &mut Bound) {
        let r = self.r;
        let t = self.reflected();
        let nil = Far::default();
        let stop = r.min(self.h / (r + 1));
        for u in 0..=if self.y == r {0} else {stop} {
            for v in 0..=if self.x == r {0} else {stop} {
                let inside = (u + v) * r - u * v;
                let spare = self.h - inside - u - v;
                if spare < 0 {break}
                let marks = self.mark_cost(u, v, inside, spare, nil, nil);
                let mut val = self.price(u, v, left, right, marks);
                if val.w <= best.w && val.q <= best.q {continue}
                let first = self.far(u, spare);
                let last = t.far(v, spare);
                if u != 0 && v != 0 {
                    let m = self.mark_cost(u, 0, inside, spare, nil, last);
                    val.cheaper(self.price(u, 0, left, right, m));
                    let m = self.mark_cost(0, v, inside, spare, first, nil);
                    val.cheaper(self.price(0, v, left, right, m));
                }

                if u + v > 0 {
                    let m = self.mark_cost(0, 0, inside, spare, first, last);
                    val.cheaper(self.price(0, 0, left, right, m));
                }
                best.combine(val);
            }
        }
    }
}

fn evaluate(row: &[i64], extras: &[Tag]) -> Bound {
    let [n, k, l, short, p, lower, upper, step]: [i64; 8] = row.try_into().unwrap();
    assert!((20..=200).contains(&n) && (5..=9).contains(&k) && k <= l && l <= 9);
    assert!(8 * p > (n + 1).pow(2) && p <= (n + 1).pow(2) / 4);
    assert!((1..=n).contains(&step) && lower >= 0 && lower <= upper);
    let mut best = Bound::default();
    for x in (0..=(n - 1) / 2).rev() {
        let y = n - 1 - x;
        let missing = (x + 1) * (y + 1) - p;
        if missing < lower {break}
        for r in (0..=x).rev() {
            let corner = (x - r) * (y - r);
            let limit = missing - lower - corner;
            if limit < 0 {break}
            assert!(r >= 3 && missing - corner < (r + 1).pow(2));
            let left = tags(x, y, r, extras);
            let right = tags(y, x, r, extras);
            let ax = (r + 1) * (y - r);
            let bx = (r + 1) * (x - r);

            // For H in [lower,upper] and P >= p one may increase a+b
            // to the smaller of the full area and the area at H=upper.
            // Rounding a and b upwards only weakens the estimates.
            let start = (missing - upper - corner).min(ax + bx).max(0);
            for i in (0..=limit.min(ax)).step_by(step as usize) {
                let a = (i + step - 1).min(ax);
                let begin = (start - a).max(0);
                for j in (begin..=(limit - i).min(bx)).step_by(step as usize) {
                    let b = (j + step - 1).min(bx);
                    let h = upper.min(missing - corner - i - j);
                    let t = corner + a + b;
                    Geometry {k, l, short, r, x, y, a, b, t, h}
                        .test(&left, &right, &mut best);
                }
            }
        }
    }
    best
}

fn main() {
    for line in io::stdin().lock().lines() {
        let input: Vec<i64> = line.unwrap().split_whitespace()
            .map(|s| s.parse().unwrap()).collect();
        let slice = &input[8..];
        assert_eq!(slice.len() % 4, 0);
        let extras: Vec<Tag> = slice.chunks_exact(4)
            .map(|p| Tag { x:p[0], y:p[1], value:p[2], union:p[3] }).collect();
        let best = evaluate(&input[..8], &extras);
        println!("{} {}", best.w, best.q);
    }
}
