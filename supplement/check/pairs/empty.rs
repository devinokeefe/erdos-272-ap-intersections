// Three-site layer with empty common intersection, actual pair present.
include!("stock.rs");

fn hits(n: Z, g: Z, x: Z, w: Z, d: Z, k: Z, t: Z, u: Z) -> Z {
    // Number of exclusive progression slots through x reaching displacement w and either t or u.
    let r = n - 1;
    let q = if g % d == 0 { g / d - 1 } else { (r - x) / d };
    let mut lo = x / d + 1;
    let mut hi = q + 1;
    for v in [t, u] {
        if (v - x) % d != 0 {
            continue;
        }
        let z = (v - x) / d;
        if z < 0 {
            lo = lo.min(-z)
        } else {
            hi = hi.min(z)
        }
    }
    let b = (w + d - 1) / d;
    if q < b {
        return 0;
    }
    single(n, g, x, w, d, k) - rect(lo, max(0, hi - b), k - b)
}
fn run(n: Z) {
    let r = n - 1;
    let target = 1 + tr(r) + r / 4;
    let mut peak = Z::MIN;
    let v = |a: Z| (a - 1) * (n - 3) - tr(a - 2);
    let mut stat = [0i64; 3];
    for x in 0..n {
        for g in 1..n - x {
            let y = r - x - g;
            for w in 0..=g {
                let shared = rect(x + 1, y + 1, 4 - g);
                let ord = shared - save(shared, 1);
                let adj = |t: Z| t - save(t, 2);
                let p = single(n, g, x, w, 1, 4);
                let q = single(n, g, y, g - w, 1, 4);
                let gross = ord + adj(p) + adj(q);
                let mut fixed = 0;
                let mut full = 0;
                for d in 2..=r / 3 {
                    let l = single(n, g, x, w, d, 4);
                    let h = single(n, g, y, g - w, d, 4);

                    if g % d == 0 {
                        fixed += rect(1 + x / d, 1 + y / d, 4 - g / d);
                        full += l + h
                    } else {
                        full += max(l, h)
                    }
                }
                // Multiple pairs, after orienting pair choose one root with an additional pair.
                let two = 3 + (n - 2) + v(2) + v(3) + gross + fixed + full + 12 - target;
                peak = max(peak, two);
                assert!(two <= 0);
                if x > y {
                    continue;
                }
                let unit = r + 2 * v(3) + gross + fixed + full + 15 - target;
                if unit <= 0 {
                    continue;
                }
                stat[0] += 1;
                // Unique pair, contact triples have at least one external site in common t.
                for t in 0..n {
                    if t == x || t == r - y {
                        continue;
                    }
                    let mut opts = [vec![], vec![]];
                    for side in [0, 1] {
                        let (root, u0, mark) = if side == 0 {
                            (x, w, t)
                        } else {
                            (y, g - w, r - t)
                        };
                        for u in 0..n {
                            // Test all marked triples, even those not spanning the pivot.
                            // In particular a pivot can be the endpoint root + g itself.
                            if u == root || u == root + g || u == mark {
                                continue;
                            }
                            let v: Vec<_> = (1..=r / 3)
                                .map(|d| hits(n, g, root, u0, d, 4, mark, u))
                                .collect();
                            opts[side].push((u, v));
                        }
                    }
                    for (i, vv) in &opts[0] {
                        for (j, ww) in &opts[1] {
                            stat[1] += 1;
                            let mut val = unit - (adj(p) + adj(q) - adj(vv[0]) - adj(ww[0])) - full;
                            for d in 2..=r / 3 {
                                let u = vv[(d - 1) as usize];
                                let v = ww[(d - 1) as usize];
                                val += if g % d == 0 { u + v } else { max(u, v) }
                            }
                            if val <= 0 {
                                continue;
                            }

                            let limit = ord - val + 1;
                            let low = (0..=shared).find(|z| *z - save(*z, 1) >= limit).unwrap();
                            let missing = shared - low;
                            let support = |u: Z| {
                                save(
                                    rect(
                                        min(x, u) + 1,
                                        min(y, r - u) + 1,
                                        4 - (max(x + g, u) - min(x, u)),
                                    ) - missing,
                                    1,
                                )
                            };
                            let aleft = vv[0];
                            let bright = ww[0];
                            let sx = (support(t) - 1).max(0) + (support(*i) - 2).max(0);
                            let sy = (support(t) - 1).max(0) + (support(r - j) - 2).max(0);
                            val -= (sx + adj(aleft) - aleft).max(0)
                                + (sy + adj(bright) - bright).max(0);
                            stat[2] += 1;
                            assert!(
                                val <= 0,
                                "{} {} {} {} {} {} {} {}",
                                n,
                                x,
                                g,
                                w,
                                t,
                                i,
                                j,
                                val
                            );
                        }
                    }
                }
            }
        }
    }
    // Each unresolved pivot uses every exterior shared site t and every
    // two remaining sites, independently and with equality allowed.
    assert_eq!(stat[1], stat[0] * (n - 2) * (n - 3).pow(2));
    println!("{} {} {:?}", n, peak, stat);
}
fn main() {
    for n in 28..=57 {
        run(n)
    }
    println!("PASS")
}
