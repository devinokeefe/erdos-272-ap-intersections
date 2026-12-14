// Simultaneous bound on the two populations at a fixed root.
fn reach(n: Z, v: Z) -> Z {
    // Maximum u P - Y over ordinary intervals through a pivot, including lengths below four.
    let mut ans = 0;
    let mut past = vec![0; n as usize];
    for i in 0..n {
        let mut line = 0;
        for j in 0..n - i {
            let g = i + j;
            let fee = if i > 0 && j > 0 { g - 2 + g % 2 } else { 0 };
            line += (v - fee).max(0);
            past[j as usize] += line;
            ans = max(ans, past[j as usize] - crooked(i + 1) - crooked(j + 1));
        }
    }
    ans
}
// For fixed arms maximize the root rectangle, then add the smaller
// of the contact and occupied-pair ceilings. t0 is their switching span.
fn joint(a: Z, b: Z, w: Z, t0: Z, v: Z, budget: Z) -> Z {
    let both = |k: Z| {
        let l = (k - w + 2) / 2;
        let j = l.min(min(a, b - w) + 1);
        j * (k - w + 2 - j) + v.min((budget - choose2(k)).div_euclid(2))
    };
    let m = a + b;
    let k = t0.clamp(w, m);
    let hi = if w <= 2 { m } else { k };
    let bend = if w <= 2 {
        (2 * min(a, b - w) + 2).clamp(k, m)
    } else {
        k
    };
    let bound = v
        .max(both(k))
        .max(both((k + 1).min(m)))
        .max(both(hi))
        .max(both(bend));
    bound.min(v + rect(1 + a, 1 + b - w, 4 - w))
}
fn quick(n: Z, ell: Z, t: Z, debt: Z, ds: &[Z], goal: Z) -> Z {
    let m = n - 1;
    let mut best = 0;
    let vv = ell * (n - 2) - choose2(ell);
    let budget = choose2(m) + 3 * m / 4;
    let v = vv.min(budget / 2);
    let t0 = (1 + (8 * (budget - 2 * v) + 1).isqrt()) / 2;
    let tiers = [t, t.min(n)];
    let scores = tiers.map(|u| reach(n, u) + crooked(n) + debt + 2 * m + (u - 3) * v);
    for a in 0..=m / 2 {
        let b = m - a;
        let mut rest = 0;
        for d in 2..=m / 3 {
            let mut best = slots(m / d, ell);
            let a = a / d;
            let b = b / d;
            for (i, j) in [(a, b), (b, a)] {
                for w in 0..=j {
                    best = best.max(rect(i + 1, j + 1 - w, 4 - w) + rect(w, j + 1 - w, ell));
                }
            }
            rest += best;
        }
        // Only the displacements not already settled by distant are needed.
        let mut branch = 0;
        for (i, j) in [(a, b), (b, a)] {
            for w in 0..=j {
                let mix = joint(i, j, w, t0, v, budget) + rect(w, j + 1 - w, ell);
                let upper = (0..tiers.len())
                    .map(|q| rest + (scores[q] + (t - tiers[q]) * mix) / t)
                    .min()
                    .unwrap();
                if ds[w as usize] > goal {
                    branch = branch.max(upper);
                }
            }
        }
        best = best.max(branch);
    }
    best
}
// Check the group lo..n, embedding all its boards in the largest.
// A failed group is shortened. Every single order must succeed.
fn outer(geo: &Geometry, lo: Z, n: Z, mut ell: Z) -> Option<Z> {
    let goal = target(lo) - lo + 1;
    let delta = geo.deltas(n);
    let mut bins = 0;
    while ell < n {
        let (t, debt) = geo.price(n, ell);
        let ds = distant(n, ell, t, debt, &delta);
        bins += 1;
        if ds.iter().all(|&z| z <= goal) {
            break;
        }
        let v = |r: Z| r * (n - 2) - choose2(r);
        let upper = quick(n, ell, t, debt, &ds, goal);
        if upper > goal {
            return None;
        }
        // The only change needed on enlarging the bin is the contact price.
        let mut k = ell;
        while k + 1 < n && v(k + 1) - v(ell) <= goal - upper {
            k += 1;
        }
        ell = k + 1;
    }
    Some(bins)
}

fn middle(data: &Geometry) {
    let mut start = 152;
    for (hi, threshold, step) in [
        (249, 28, 3),
        (379, 30, 5),
        (450, 32, 8),
        (575, 34, 11),
        (675, 48, 13),
    ] {
        let mut groups = 0;
        let mut bins = 0;
        while start <= hi {
            let mut n = (start + step - 1).min(hi);
            loop {
                if let Some(count) = outer(data, start, n, threshold) {
                    bins += count;
                    groups += 1;
                    start = n + 1;
                    break;
                }
                assert!(n > start, "Failure at order {start}");
                n = (start + n) / 2;
            }
        }
        println!("Through {hi}, threshold {threshold}, {groups} groups, {bins} bins");
    }
    assert_eq!(start, 676);
}
