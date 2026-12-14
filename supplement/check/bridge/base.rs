// Native combinatorics and omitter charges. Board order n, N=n-1.
include!("../common/rect.rs");
fn choose2(t: Z) -> Z {
    tr(t - 1)
}
fn crooked(t: Z) -> Z {
    t * (t - 1) * (t - 2) / 6 - (t - 1) * (t - 1) / 4
}
fn slots(g: Z, m: Z) -> Z {
    if g < 0 {
        0
    } else {
        rect(1 + g / 2, 1 + (g + 1) / 2, m)
    }
}
fn gcd(a: Z, b: Z) -> Z {
    if b == 0 {
        a
    } else {
        gcd(b, a % b)
    }
}
fn ceil(a: Z, b: Z) -> Z {
    (a + b - 1) / b
}
fn target(n: Z) -> Z {
    1 + choose2(n) + (n - 1) / 4
}

struct Geometry {
    gamma: Vec<Z>,
    lower: Vec<Z>,
    upper: Vec<Z>,
    phi: Vec<Z>,
    slope: Vec<Vec<Z>>,
    sieve: Vec<Z>,
}
impl Geometry {
    fn new(n: usize) -> Self {
        let mut gamma = vec![0; n];
        let mut phi = vec![0; n];
        let mut sieve = vec![0; n];
        let mut primes = Vec::new();
        let mut cop = vec![vec![0; n]; n];
        for k in 1..n {
            let g = k as Z;
            let divs = (1..=g).filter(|j| g % j == 0).collect::<Vec<_>>();
            if divs.len() == 2 {
                primes.push(g);
            }
            gamma[k] = min(
                g - 1,
                divs.iter()
                    .map(|i| divs.iter().filter(|&&j| i % j != 0 && j % i != 0).count() as Z)
                    .sum(),
            );
            sieve[k] = choose2(g) - primes.iter().map(|&p| choose2(ceil(g, p))).sum::<Z>();
            assert!(sieve[k] >= 0);
            for j in 1..n {
                let hit = Z::from(gcd(g, j as Z) == 1);
                cop[k][j] = cop[k - 1][j] + cop[k][j - 1] - cop[k - 1][j - 1] + hit;
                if j < k && k >= 3 {
                    phi[k] += hit;
                }
            }
        }
        // Primitive pairs on a signed line. slope[k][q] maximizes
        // over all spans at most k with required right arm at least q.
        let mut lower = vec![0; n];
        let mut upper = vec![0; n];
        let mut slope = vec![vec![0; n + 1]; n];
        for k in 1..n {
            lower[k] = Z::MAX;
            upper[k] = upper[k - 1];
            for q in 0..k {
                slope[k][q] = slope[k - 1][q];
            }
            for i in 0..=k {
                let j = k - i;
                let count = cop[i][i] / 2 + cop[j][j] / 2 + cop[i][j];
                lower[k] = min(lower[k], count);
                upper[k] = max(upper[k], count);
                for q in 0..=j {
                    let omit = if q < 2 {
                        0
                    } else {
                        cop[q - 1][j] - cop[q - 1][q - 1] - 1
                    };
                    let stock = rect(i as Z + 1, (j - q) as Z + 1, 4 - q as Z);
                    slope[k][q] = slope[k][q].max(2 * stock - count + omit);
                }
            }
        }
        Self {
            gamma,
            lower,
            upper,
            phi,
            slope,
            sieve,
        }
    }
    // Sum over pitches the maxima of twice rooted reward minus
    // occupied primitive pairs usable in the enclosure bound.
    fn deltas(&self, n: Z) -> Vec<Z> {
        (0..n)
            .map(|w| {
                (1..=(n - 1) / 3)
                    .map(|d| self.slope[((n - 1) / d) as usize][ceil(w, d) as usize])
                    .sum()
            })
            .collect()
    }
    // Minimum charge t at size ell. The total shortfall is debt.
    fn price(&self, n: Z, ell: Z) -> (Z, Z) {
        let maxg = n - 1;
        let m = ell - 1;
        let mut t = choose2(m);
        for k in 2..=maxg - 2 {
            let a = ell.max(k + 2);
            t = t.min(max(
                self.sieve[k as usize] * (a - k),
                (a - 1) * (a - k) - (a - 2),
            ));
        }
        // Shortfall for one extra site aligned with a longest core.
        let mut loss = vec![0; m as usize + 1];
        for g in 2..m {
            let mut charge = 0;
            for u in g..g + m {
                for v in g..u {
                    if gcd(u, v) < g {
                        charge += 1;
                    }
                }
            }
            loss[g as usize] = (t - charge).max(0);
        }
        assert!(loss[m as usize - 1] <= 1);
        let mut debt = 0;
        for d in 1..=maxg / (m - 1) {
            let width = maxg / d;
            let cap = (m - 1).min(width + 1 - m);
            if cap >= 2 {
                let bundles = width / (m - 1);
                let flat = if cap == m - 1 { loss[cap as usize] } else { 0 };
                let mut high = flat;
                debt += 2 * cap * flat * min(bundles, 3);
                for j in (1..=cap).rev() {
                    high = max(high, loss[j as usize]);
                    debt += 2 * (high - flat) * min(bundles, 2);
                }
            }
            if d % 2 == 0 {
                debt += (m / 2) * (2 * maxg / d - 1);
            }
        }
        (t, debt)
    }
}

// A high-displacement bound. At every arm pair take the best unit
// interval price before taking the worst admissible pair of arms.
fn distant(n: Z, ell: Z, t: Z, debt: Z, delta: &[Z]) -> Vec<Z> {
    let m = n - 1;
    let fees = [0, t, t.min(m / 2), t.min(2 * m / 3), t.min(3 * m / 4)];
    let mut sum = vec![[0; 5]; n as usize];
    let mut worst = vec![vec![0; n as usize]; n as usize];
    for a in 0..n {
        let mut row = [0; 5];
        for b in 0..n - a {
            let span = a + b;
            let cost = if min(a, b) > 0 {
                span - 2 + span % 2
            } else {
                0
            };
            let constant = crooked(a + 1) + crooked(b + 1);
            let lambda = rect(a, b, ell) + 2 * (span + 1);
            let mut best = Z::MAX;
            for (i, &v) in fees.iter().enumerate() {
                if span + 1 >= ell {
                    row[i] += (v - cost).max(0);
                }
                sum[b as usize][i] += row[i];
                best = best.min((t - v) * lambda + 2 * (sum[b as usize][i] - constant));
            }
            let i = a as usize;
            let j = b as usize;
            if i > 0 {
                best = best.max(worst[i - 1][j]);
            }
            if j > 0 {
                best = best.max(worst[i][j - 1]);
            }
            worst[i][j] = best.max(0);
        }
    }
    let other = (2..=m / (ell - 1)).map(|d| slots(m / d, ell)).sum::<Z>();
    (0..n)
        .map(|w| {
            let extra = if w == 0 {
                0
            } else {
                worst[w as usize - 1][(m - w) as usize]
            };
            other
                + (2 * (crooked(n) + debt)
                    + t * (choose2(m) + 3 * m / 4 + delta[w as usize])
                    + extra)
                    / (2 * t)
        })
        .collect()
}
