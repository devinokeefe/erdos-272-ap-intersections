//! Projection at the site common to the short prefix.
//! Positions are actual board indices. All arithmetic is integral.
use std::collections::HashMap;
use std::io::{self, BufRead};
type Z = i64;

fn tri(x: Z) -> Z {
    if x <= 0 {
        0
    } else {
        x * (x + 1) / 2
    }
}
fn cells(a: Z, b: Z, k: Z) -> Z {
    if a <= 0 || b <= 0 {
        return 0;
    }
    a * b - tri(k - 1) + tri(k - 1 - a) + tri(k - 1 - b) - tri(k - 1 - a - b)
}
fn nonap(a: Z, b: Z) -> Z {
    tri(a + b - 1) - a / 2 - b / 2 - a.min(b)
}
fn line(n: Z, k: Z, d: Z, r: Z, h: Z, c: Z) -> Z {
    if h < r {
        return 0;
    }
    let i = (h - r) / d;
    let j = (c - r + d - 1) / d;
    cells(i + 1, 1 + (n - 1 - r) / d - j, k - j + i)
}

struct Position {
    w: usize,
    head: Z,
    tail: Z,
    other: Z,
    base: Z,
    extra: Z,
}

fn positions(n: Z, m: Z, l: Z) -> Vec<Position> {
    let mut data = Vec::new();
    for c in 0..n {
        let mut lines = Vec::new();
        for d in 2..=(n - 1) / (m - 1) {
            let a = if d % 2 == 0 { 2 } else { 1 };
            let g = if d % 3 == 0 { 3 * a } else { a };
            let mut best = [0; 6];
            for r in 0..d {
                let v = line(n, l, d, r, c, c);
                for z in 0..6 {
                    if (r - z) % g == 0 {
                        best[z as usize] = v.max(best[z as usize]);
                    }
                }
            }
            lines.push((d, g, best));
        }
        for h in 0..=c {
            let mut score = [0; 6];
            for &(d, g, best) in &lines {
                let r = h % d;
                let use_h =
                    line(n, l, d, r, c, c) + line(n, m, d, r, h, c) - line(n, l, d, r, h, c);
                for z in 0..6 {
                    score[z] += best[z].max(if (h - z as Z) % g == 0 { use_h } else { 0 });
                }
            }
            let a = h;
            let b = n - 1 - h;
            data.push(Position {
                w: (c - h) as usize,
                head: line(n, m, 1, 0, h, c),
                tail: line(n, l, 1, 0, c, c) - line(n, l, 1, 0, h, c),
                other: *score.iter().max().unwrap(),
                base: nonap(a, b),
                extra: a / 4 + b / 4 + 2 * (a.min(b) / 2),
            });
        }
    }
    data
}

fn protection(n: Z, m: Z) -> Vec<Vec<Z>> {
    // At least f ordinary rows through the root. The returned
    // index is the number of already covered non-AP exterior pairs.
    let mut data = Vec::new();
    for w in 0..n {
        let mut cost = vec![4 * n * n; (1 + (n + 1) * (n + 1) / 4) as usize];
        for a in 0..n - w {
            for b in w..n - a {
                let t = cells(a + 1, b - w + 1, m - w) as usize;
                if t > 0 {
                    cost[t] = cost[t].min(nonap(a, b) - (a + 1) * (b - w + 1));
                }
            }
        }
        let mut prior = 4 * n * n;
        for f in (1..cost.len()).rev() {
            prior = prior.min(cost[f]);
            cost[f] = (prior + f as Z).max(0);
        }
        cost[0] = 0;
        data.push(cost);
    }
    data
}

fn main() {
    let mut order = 0;
    let mut shapes = HashMap::new();
    let mut prices = HashMap::new();
    for line in io::stdin().lock().lines() {
        let args: Vec<Z> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let [n, m, l, p, high, g, top, vmax, q4, q, u, v, weighted, scale, fees] =
            args.try_into().unwrap();
        assert!(scale >= 0 && scale <= 6 && fees >= 0 && fees <= 10 * n);
        assert!(n <= 249 && 4 <= m && m < l && l < n && 0 <= p && p <= high && high <= n * n);
        assert!(
            0 <= g
                && g <= top
                && top <= n * n
                && 0 <= vmax
                && vmax <= n * n
                && q4 >= 0
                && q4 <= n * n
        );
        assert!(1 <= q && q <= 5 && 0 <= u && u <= 20 && 0 <= v && v <= 20);
        if order != n {
            order = n;
            shapes.clear();
            prices.clear();
        }
        let items = shapes.entry((m, l)).or_insert_with(|| positions(n, m, l));
        let paid = prices.entry(m).or_insert_with(|| protection(n, m));
        let mut best = -1;
        let gamma = (n - 1) / 3 + 3 * ((n - 1) / 4) + 2 * ((n - 1) / 6);
        assert!((0..=2).contains(&weighted));
        for pos in items.iter() {
            let maxp = high.min(pos.head + pos.tail);
            if pos.other < g || maxp < p {
                continue;
            }
            let base = v * top.min(pos.other);
            if base + u * maxp + (1 + 3 * weighted) * q * vmax <= best {
                continue;
            }
            let high_through = (maxp - pos.tail).max(0);
            let f = (p - pos.tail).max(0);
            for y in f..=high_through {
                let left = pos.base - paid[pos.w][y as usize];
                let stock = u * maxp.min(y + pos.tail);
                if weighted == 2 {
                    let cap = vmax.min((left + fees).div_euclid(scale));
                    best = best.max(base + stock + q * cap);
                    if u == 0 {
                        break;
                    }
                    continue;
                }
                let mut cap = vmax.min((left + pos.extra).div_euclid(2));
                if m >= 5 {
                    cap = cap.min((left + gamma).div_euclid(3));
                } else {
                    cap = cap.min((left + gamma + q4 + pos.extra).div_euclid(3));
                }
                if scale > 0 {
                    cap = cap.min((left + fees).div_euclid(scale));
                }
                if cap < 0 {
                    break;
                }
                if weighted == 1 {
                    let exception = if m >= 5 { 0 } else { 2 * q4 + pos.extra };
                    cap = (4 * cap).min(left + gamma + exception);
                    if scale > 0 {
                        cap = cap.min((3 * (left + fees)).div_euclid(scale));
                    }
                }
                best = best.max(base + stock + q * cap);
                if u == 0 {
                    break;
                }
            }
        }
        println!("{}", best);
    }
}
