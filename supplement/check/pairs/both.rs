// Two common endpoints in the short layer. All inputs are loop indices.
include!("stock.rs");

// Additional weight for a private deficiency. The first line is for the
// individual-pair test only. The pooled rate at four also uses a conflict.
fn labels(k: Z) -> &'static [(Z, Z, Z)] {
    match min(k, 9) {
        4 => &[(1, 4, 1), (1, 6, 1), (-1, 2, 1)],
        5 => &[(-2, 3, 1), (-1, 4, 1), (1, 4, 1), (1, 6, 2), (3, 4, 1)],
        6 => &[(-2, 3, 1), (-1, 4, 1), (1, 6, 2)],
        7 => &[
            (-1, 4, 1),
            (-2, 5, 1),
            (1, 6, 2),
            (1, 8, 1),
            (1, 10, 1),
            (1, 12, 1),
        ],
        8 => &[
            (-1, 4, 2),
            (-2, 5, 1),
            (-2, 3, 1),
            (1, 6, 3),
            (1, 8, 2),
            (1, 9, 1),
            (1, 10, 2),
            (1, 12, 2),
        ],
        9 => &[
            (-3, 4, 2),
            (-2, 7, 2),
            (1, 6, 4),
            (1, 8, 2),
            (1, 9, 1),
            (1, 10, 3),
            (1, 12, 3),
            (1, 14, 1),
            (1, 18, 1),
        ],
        _ => unreachable!(),
    }
}
fn rates(n: Z) -> [(Z, Z); 10] {
    let r = n - 1;
    let mut fees = [(1, 0); 10];
    fees[4] = (2, 3 * r / 4);
    for k in 5..=9 {
        let e = labels(k).iter().map(|&(_, v, j)| j * (r / v)).sum::<Z>();
        fees[k as usize] = (max(3, k - 3), e);
    }
    fees
}

// Upper bound on F + C for a given range of F=f+t. A value of
// NEG means that the range is empty. The union has length len.
const NEG: Z = -1_000_000_000;
fn profile(n: Z, w: Z, m: Z, common: Z, low: Z, high: Z, base: Z, rate: Z) -> Z {
    let mut best = if low == 0 { base / rate } else { NEG };
    for len in max(m, w + 1)..=n - 1 + common {
        let a = (len - w) / 2 + 1;
        let b = (len - w + 1) / 2;
        let opt = rect(a, b, m - w);
        if low > opt {
            continue;
        }
        let f_total = min(high, opt);
        if f_total == 0 {
            continue;
        }
        let loss = tr(len - 2 - common) - rect(a, b, 3 - w) + f_total;
        best = max(best, f_total + (base - loss).div_euclid(rate));
    }
    best
}
// Refine C for fixed f,t with f+t>0, by exact left and right arms.
fn arms(n: Z, x: Z, g: Z, w: Z, k: Z, f: Z, t: Z) -> Z {
    // Upper for C at the first end, with ordered minima and displacement w.
    let rate = if k == 4 { 2 } else { max(3, min(9, k) - 3) };
    let mut best = -1;
    for l in 0..=x {
        for r in w..n - x {
            if (r >= g) != (t > 0) {
                continue;
            }
            let m = (min(g, r + 1) - w).max(0);
            let c = (r - g + 1).max(0);
            if f > rect(l + 1, m, k - w) || t > rect(l + 1, c, 3 - g) {
                continue;
            }
            let absent_first = rect(l + 1, m, 3 - w) - f;
            let absent_both = rect(l + 1, c, 3 - g) - t;
            let missed = min(absent_first, l * (min(r, g - 1) - w).max(0))
                + min(absent_both, l * (r - g).max(0));
            // Pay for all pairs inside the union except the allowed omissions.
            let mut z = tr(n - 3) - tr(l + r - 1 - Z::from(t > 0)) + missed;
            // A pair making an AP with the root is never deficient.
            for d in 1..n {
                for (i, j) in [(-2 * d, -d), (-d, d), (d, 2 * d)] {
                    if i >= -x && j < n - x && i != g && j != g && (i < -l || j > r) {
                        z -= 1;
                    }
                }
            }
            // Tags inside the union require all spanning slots to be absent.
            for &(a, b, cost) in labels(k) {
                for scale in -(x / b)..=(n - x - 1) / b {
                    if scale == 0 {
                        continue;
                    }
                    let i = min(scale * a, scale * b);
                    let j = max(scale * a, scale * b);
                    if i < -x || j >= n - x || i == g || j == g {
                        continue;
                    }
                    if i >= -l && j <= r {
                        if i >= 0 || j <= w {
                            continue;
                        }
                        if (l + 1 + i) * (r + 1 - max(g, j)) > absent_both {
                            continue;
                        }
                        if (l + 1 + i) * (min(g, r + 1) - j) > absent_first {
                            continue;
                        }
                    }
                    z += cost;
                }
            }
            best = best.max(z.div_euclid(rate));
        }
    }
    best
}
fn run(n: Z, count: &mut [Z; 8]) {
    let r = n - 1;
    let tar = 1 + tr(r) + r / 4;
    let bgt = tr(n - 3);
    let fee = rates(n);
    let v = |a: Z| (a - 1) * (n - 3) - tr(a - 2);

    let first = 4;
    // Twice the number of incomparable pairs of divisors.
    let mut corr = vec![0; n as usize];
    for g in 1..n {
        for i in 1..=g {
            if g % i != 0 {
                continue;
            }
            for j in 1..i {
                if g % j == 0 && i % j != 0 {
                    corr[g as usize] += 2;
                }
            }
        }
    }
    for b in first..=r {
        // At pitch j, the floor-k span count is constant for each block
        // w in [(k-1)j+1,kj]. Form the aggregate nonunit price by differences.
        let mut add = vec![0; n as usize + 2];
        for j in 2..=r / 2 {
            let h = r / j + 1;
            let cell = |k: Z, m: Z| rect((h - k) / 2 + 1, (h - k + 1) / 2, m - k);
            add[0] += cell(0, 3);
            let mut prev = cell(0, 3) - cell(0, b);
            for k in 1..=min(h, b) {
                let curr = if k == h { 0 } else { cell(k, 3) - cell(k, b) };
                let j0 = 1 + (k - 1) * j;
                if j0 < n {
                    add[j0 as usize] += curr - prev
                }
                prev = curr;
                if prev == 0 {
                    break;
                }
            }
        }
        let mut price = 0;
        for w in 0..n {
            price += add[w as usize];
            let cell = |k: Z, m: Z| rect((n - k) / 2 + 1, (n - k + 1) / 2, m - k);
            let p = cell(0, b) + cell(w, 3) - cell(w, b);
            // In the 9+ class, a is just a lower bound and b an upper bound.
            for a in first..=min(b, if n < 80 { 9 } else { 8 }) {
                let vx = v(b);
                let vy = if a == 9 { v(b) } else { v(a) };
                let (d, e) = fee[a as usize];
                let o = rect(w, n - w, b);
                let gap = |g: Z, p: Z, o: Z| {
                    let z = (p - o).max(0);
                    let cut = 2 * z - (7 - 2 * w).max(0) * n / 2;
                    let direct = p + min(vx, (bgt + e - cut).div_euclid(d));
                    let enclosed = (bgt + 3 * r / 4 + o + n + 7 * n / 2) / 2;
                    r + g + direct.min(enclosed) + vy - tar
                };
                count[0] += 1;
                if gap(price, p, o) <= 0 {
                    continue;
                }
                count[1] += 1;
                for x in 0..n - w {
                    let ox = rect(w, n - x - w, b);
                    let px = rect(1 + x, n - x - w, 3 - w) + ox;
                    if gap(price, px, ox) <= 0 {
                        continue;
                    }
                    count[2] += 1;
                    for g in max(1, w)..n - x {
                        let y = r - x - g;
                        let hx = single(n, g, y, g - w, 1, b);
                        let fx = single(n, g, x, w, 1, a);
                        let tx = rect(1 + x, 1 + y, 3 - g);
                        if gap(price, hx + fx + tx, hx) <= 0 {
                            continue;
                        }
                        count[3] += 1;
                        let mut non = 0;
                        for j in 2..=r / 2 {
                            let p1 = single(n, g, x, w, j, a);
                            let p2 = single(n, g, y, g - w, j, b);
                            non += if g % j == 0 {
                                p1 + p2 + rect(1 + x / j, 1 + y / j, 3 - g / j)
                            } else {
                                max(p1, p2)
                            };
                        }
                        if gap(non, hx + fx + tx, hx) <= 0 {
                            continue;
                        }

                        count[4] += 1;
                        let (db, eb) = fee[b.min(9) as usize];
                        // Both slopes at once. Maximize the remaining linear term in t.
                        let ax = bgt + e + (7 - 2 * w).max(0) * n / 2 - 2 * fx;
                        let ay = bgt + eb + (7 - 2 * (g - w)).max(0) * n / 2 - 2 * hx;
                        let both = (ax * db + ay * d + max(0, d * db - 2 * d - 2 * db) * tx)
                            .div_euclid(d * db);
                        if r + non + fx + hx + both <= tar {
                            continue;
                        }
                        let cg = (g - 1 - corr[g as usize]).max(0);
                        // The interior slots charged by enclosure. bx, by are local beta.
                        let qx = rect((w - 1).max(0), y, b - (g - w));
                        let qy = rect((g - w - 1).max(0), x, a - w);
                        let bx = x / 4 + (r - x) / 4 + 2 * (min(x, r - x) / 2);
                        let by = y / 4 + (r - y) / 4 + 2 * (min(y, r - y) / 2);
                        let ca = min(vx, (bgt + e) / d);
                        let cb = min(vy, (bgt + eb) / db);
                        let crossa = min(ca + hx, (bgt + bx + 2 * hx - qx) / 2);
                        let crossb = min(cb + fx, (bgt + by + 2 * fx - qy) / 2);
                        if r + non + max(0, tx - cg - save(tx, 1)) + crossa + crossb <= tar {
                            continue;
                        }
                        count[5] += 1;
                        let mut reserve = 0;
                        if g <= 78 {
                            for j in [2, 3] {
                                if g % j == 0 && g >= 2 * j {
                                    reserve = reserve.max(x / j + y / j);
                                }
                            }
                        }
                        for t in 0..=tx {
                            let mut cost = reserve;
                            if t > 0 {
                                let ext = (0..=x)
                                    .map(|i| (i, (t - 1) / (i + 1)))
                                    .filter(|&(_, j)| j <= y)
                                    .map(|(i, j)| i + j)
                                    .min()
                                    .unwrap();

                                cost = max(cost, cg + ext);
                            }
                            // Lower bound required of f+h+Cx+Cy in a strict counterexample.
                            let need = tar + 1 - r - non - t + cost;
                            if crossa + crossb < need {
                                continue;
                            }
                            count[6] += 1;
                            let neary = if a == 9 { b } else { a };
                            let mut axx = fx + min(ca, vx - save(fx, b - 1));
                            let mut ayy = hx + min(cb, vy - save(hx, neary - 1));

                            let mu = |k: Z| if t > 0 { k.min(g.max(2) + 1) } else { k };
                            let c = Z::from(t > 0);
                            let px =
                                |lo, hi| profile(n, w, mu(a), c, lo + t, hi + t, bgt + e, d) - t;
                            let py = |lo, hi| {
                                profile(n, g - w, mu(b), c, lo + t, hi + t, bgt + eb, db) - t
                            };
                            // The two initial ceilings give lower bounds on f and h.
                            if axx + ayy < need {
                                continue;
                            }
                            let l1 = 0.max(need - ayy - ca);
                            let l2 = 0.max(need - axx - cb);
                            let wa = min(crossa, vx - save(l1, b - 1) + hx);
                            let wb = min(crossb, vy - save(l2, neary - 1) + fx);
                            if wa + wb < need {
                                continue;
                            }
                            axx = axx.min(px(l1, fx));
                            ayy = ayy.min(py(l2, hx));
                            if axx + ayy < need {
                                continue;
                            }
                            count[7] += 1;
                            for f in l1..=fx {
                                let aa = min(ca, vx - save(f, b - 1)).min(px(f, f) - f);
                                if aa + f + ayy < need {
                                    continue;
                                }
                                for h in l2..=hx {
                                    let cx = aa.min(crossa - h);
                                    let cy = (crossb - f).min(cb).min(vy - save(h, neary - 1));
                                    let want = need - f - h;
                                    if cx + cy < want {
                                        continue;
                                    }
                                    let cy = cy.min(py(h, h) - h);
                                    if cx + cy < want {
                                        continue;
                                    }
                                    let cx = if f + t > 0 {
                                        cx.min(arms(n, x, g, w, a, f, t))
                                    } else {
                                        cx
                                    };
                                    if cx < 0 || cx + cy < want {
                                        continue;
                                    }
                                    let cy = if h + t > 0 {
                                        cy.min(arms(n, y, g, g - w, b, h, t))
                                    } else {
                                        cy
                                    };
                                    if cy >= 0 && cx + cy >= want {
                                        assert!(n <= 27, "n={n} a={a} b={b} x={x} g={g} w={w} f={f} h={h} t={t} limits {cx}+{cy} need {want}");
                                        // Genuine ordinary count p, and a lower bound
                                        // on the total using just C0 <= n-2.
                                        let p = f + h + t;
                                        let low = (tar + 1 - r - cx - cy).max(p);
                                        println!("rank {n} {x} {g} {w} {p} {low}");
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}

fn main() {
    let mut count = [0; 8];
    if std::env::args().nth(1).as_deref() == Some("short") {
        for n in 13..=27 {
            run(n, &mut count);
            println!("end {n}");
        }
        return;
    }
    for n in 28..=999 {
        run(n, &mut count);
        if [28, 29, 40, 60, 79, 99, 149, 199, 299, 499, 749, 999].contains(&n) {
            println!("Through order {n} {count:?}");
        }
    }
    println!("PASS two endpoints");
}
