//! Joint distinct-label bound from the missing ordinary cells.
//! All endpoints below are trim coordinates, with exclusive upper ends.
//! Build with optimization and integer overflow checks enabled.

use std::cmp::{max, min};
use std::io::{self, BufRead, Write};

fn tri(x: i32) -> i32 {
    let y = x.max(0);
    y * (y + 1) / 2
}
fn area(w: i32, h: i32, q: i32) -> i32 {
    if w <= 0 || h <= 0 {
        return 0;
    }
    if w + h <= q + 2 {
        return w * h;
    }
    tri(q + 1) - tri(q + 1 - w) - tri(q + 1 - h) + tri(q + 1 - w - h)
}

#[derive(Clone, Copy)]
struct Rect {
    i: i32,
    end_i: i32,
    j: i32,
    end_j: i32,
}
impl Rect {
    fn count(&self, t: i32, q: i32) -> i32 {
        area(
            t.min(self.end_i) - self.i,
            t.min(self.end_j) - self.j,
            q - self.i - self.j,
        )
    }
}

struct Pattern {
    // Three disjoint rectangles, less one rectangle inside the third.
    through: Rect,
    left: Rect,
    miss: Rect,
    gap: Rect,
}
impl Pattern {
    fn count(&self, t: i32, q: i32) -> i32 {
        self.through.count(t, q) + self.left.count(t, q) + self.miss.count(t, q)
            - self.gap.count(t, q)
    }
}

// One destination and label. Reflect first if the label is right of c.
// Across all representative blocks, take the minimum paid height at
// each possible first occupied shell. A height above n means no block.
fn heights(n: i32, q: i32, p: i32, k: i32, d: i32, c: i32, x: i32, bank: &mut [i32]) {
    bank.fill(n + 1);
    let mut free = 0;
    let y = n - c;
    for transfer in [false, true] {
        if transfer && d % 2 == 1 {
            continue;
        }
        let (len, step) = if transfer { (2 * k - 1, d / 2) } else { (k, d) };
        let span = (len - 1) * step;
        for a in 0..n - span {
            // Exclude terms and one-step extensions on both sides.
            if (x - a) % step == 0 && a - step <= x && x <= a + span + step {
                continue;
            }
            let i = ((x - a + step - 1) / step).clamp(0, len);
            let b = a + i * step;
            let l1 = if i >= 1 { b - step } else { -1 };
            let l2 = if i >= 2 { b - 2 * step } else { -1 };
            let r1 = if i < len { b } else { n };
            let r2 = if i + 1 < len { b + step } else { n };
            let g = y.min(n - r2);
            let bisects = l1 >= 0 && r1 < n && l1 + r1 == 2 * x;
            let through = Rect {
                i: l1 + 1,
                end_i: x + 1,
                j: n - r2,
                end_j: y,
            };
            let left = Rect {
                i: l2 + 1,
                end_i: l1 + 1,
                j: n - if bisects { r2 } else { r1 },
                end_j: y,
            };
            let mut gap = Rect {
                i: 0,
                end_i: 0,
                j: 0,
                end_j: 0,
            };
            let miss = if transfer || i + 1 >= len {
                // Reaching the common endpoint, or the only possible
                // right term. The sentinel n excludes the empty case.
                let y0 = if transfer { a + span / 2 } else { r1 };
                Rect {
                    i: x + 1,
                    end_i: 1 + min(y0, c),
                    j: 0,
                    end_j: n - max(y0, c),
                }
            } else {
                if r1 <= c {
                    let v = c - (c - r1) % d;
                    gap = Rect {
                        i: v + 1,
                        end_i: c + 1,
                        j: max(0, n - v - d),
                        end_j: y,
                    };
                }
                Rect {
                    i: x + 1,
                    end_i: c + 1,
                    j: 0,
                    end_j: n - max(c, r1),
                }
            };
            let candidate = Pattern {
                through,
                left,
                miss,
                gap,
            };
            let total = candidate.count(n, q);
            if total < p {
                continue;
            }
            let mut prior = 0;
            for (t, h) in bank.iter_mut().enumerate() {
                if total - prior < p {
                    break;
                }
                let now = candidate.count(1 + t as i32, q);
                if now > prior && *h > g {
                    *h = g;
                    if g == 0 {
                        free += 1;
                    }
                }
                prior = now;
            }
            if free == bank.len() {
                return;
            }
        }
    }
}

// For fee f, maximize 1000*profit - f*cost. Track the cost of one
// maximizing ideal to choose the next trial fee.
fn support(
    profit: &[i32],
    x: usize,
    y: usize,
    q: usize,
    t: usize,
    f: i32,
    dp: &mut [(i32, i32)],
) -> (i32, i32) {
    dp.fill((0, 0));
    let mut prev_lo = 0;
    let mut prev_hi = y;
    for i in 0..x {
        let lo = if i < t { t } else { 0 };
        let hi = if i >= t || i + 1 == x { t } else { y };
        let mut best = (i32::MIN, 0);
        for w in (lo..=prev_hi).rev() {
            if w >= prev_lo {
                best = max(best, dp[w]);
            }
            if w <= hi {
                let occupied = min(w, (q + 1).saturating_sub(i)) as i32;
                let reward = profit[i * (y + 1) + w];
                assert_ne!(best.0, i32::MIN);
                dp[w] = (best.0 + 1000 * reward - f * occupied, best.1 + occupied);
            }
        }
        prev_lo = lo;
        prev_hi = hi;
    }
    *dp[prev_lo..=prev_hi].iter().max().unwrap()
}

fn price(n: i32, m: i32, p: i32, k: i32, start: i32, step: i32, credit: i32) -> i32 {
    assert!(4 <= m && m <= k + 1 && k >= 4 && k < n && n <= 150);
    assert!(0 < p && 0 <= credit && p + credit <= area((n + 1) / 2, (n + 2) / 2, n - m));
    assert!(step == 25 || step == 100);
    let last = (n - 1) / (k - 1);
    assert!(start >= 1 && start <= last);
    let q = n - m;
    let mut best = 0;
    let mut trial = 750 / step;
    for c in (0..(n + 1) / 2).rev() {
        // A covered vacancy is above an occupied cell, so is not
        // available to the downward closed region of omissions.
        let slack = area(c + 1, n - c, q) - p - credit;
        if slack < 0 {
            continue;
        }
        let (x, y) = ((c + 1) as usize, (n - c) as usize);
        let shells = (0..n - c)
            .take_while(|&t| area(min(t, c + 1), t, q) <= slack)
            .count();
        let mut profit = vec![vec![0; x * (y + 1)]; shells];
        let mut free = vec![0; shells];
        let mut bound = vec![0; shells];
        let mut bank = vec![0; shells];
        for d in start..=last {
            for label in 0..n {
                let mirror = label > c;
                let (z, l) = if mirror {
                    (n - 1 - c, n - 1 - label)
                } else {
                    (c, label)
                };
                heights(n, q, p, k, d, z, l, &mut bank);
                for (t, &g) in bank.iter().enumerate() {
                    if g > n {
                        continue;
                    }
                    bound[t] += 1;
                    if g == 0 {
                        free[t] += 1;
                        continue;
                    }
                    let (i, j) = if mirror { (g - 1, l) } else { (l, g - 1) };
                    assert!(i >= 0 && i <= c && j >= 0 && j < n - c);
                    profit[t][(i as usize) * (y + 1) + 1 + j as usize] += 1;
                }
            }
        }
        let mut dp = vec![(0, 0); y + 1];
        for t in 0..shells {
            if bound[t] <= best {
                continue;
            }
            for row in profit[t].chunks_mut(y + 1) {
                for w in 1..=y {
                    row[w] += row[w - 1];
                }
            }
            let mut l = 0;
            let mut h = 1500 / step;
            let mut this = bound[t];
            while l <= h {
                let z = if l <= trial && trial <= h {
                    trial
                } else {
                    (l + h) / 2
                };
                let f = step * z;
                let (v, cost) = support(&profit[t], x, y, q as usize, t, f, &mut dp);
                assert!(v + f * slack >= 0);
                let cap = free[t] + (v + f * slack) / 1000;
                if cap <= this {
                    this = cap;
                    trial = z;
                }
                if this <= best || cost == slack {
                    break;
                }
                if cost > slack {
                    l = z + 1;
                } else {
                    h = z - 1;
                }
            }
            best = max(best, this);
        }
    }
    best
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let args: Vec<i32> = line
            .split_whitespace()
            .map(|v| v.parse().unwrap())
            .collect();
        assert!(args.len() == 6 || args.len() == 7);
        let credit = args.get(6).copied().unwrap_or(0);
        let [n, m, p, k, start, step]: [i32; 6] = args[..6].try_into().unwrap();
        println!("{}", price(n, m, p, k, start, step, credit));
        io::stdout().flush().unwrap();
    }
}
