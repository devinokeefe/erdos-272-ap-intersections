// Fine verification for the shortest boards. All tables start at zero.
type Modes = [Z; 2];
fn grid_mode(d: Z, through: Z, free: Z) -> Modes {
    let both = through.max(free);
    [
        if d == 2 { through } else { both },
        if d % 2 == 0 { free } else { both },
    ]
}
fn omitting(r: Z, w: Z, d: Z, ell: Z) -> Z {
    rect(
        w / d,
        (1 + r / d - ceil(w, d)).max(0),
        ell - Z::from(w % d != 0),
    )
}
fn on_board(n: Z, w: Z, ell: Z) -> Vec<Vec<Modes>> {
    let m = n - 1;
    // First compute both parity modes for each exact location i of the root.
    let mut count = vec![[0; 2]; n as usize];
    for i in 0..=m - w {
        for d in 2..=m / 3 {
            let rho = ceil(w, d);
            let ord = rect(1 + i / d, (1 + (m - i) / d - rho).max(0), 4 - rho);
            let pair = grid_mode(d, ord + omitting(m - i, w, d, ell), slots(m / d, ell));
            for k in 0..2 {
                count[i as usize][k] += pair[k];
            }
        }
    }
    // Return the maximum over a<=i<=m-w-j for each a,j.
    let mut table = Vec::new();
    for a in 0..=m - w {
        let mut current = [0; 2];
        let mut row = Vec::new();
        for i in a..=m - w {
            for k in 0..2 {
                current[k] = current[k].max(count[i as usize][k]);
            }
            row.push(current);
        }
        row.reverse();
        table.push(row);
    }
    table
}

// Least loss over the nearest first contact on each side,
// including absence. low keeps the best earlier contact cost.
fn contact(data: &Geometry, n: Z, w: Z, t: Z, h: Z) -> (Z, Vec<Z>, Vec<Z>) {
    let coeff = t - 3 - 2 * h;
    let mut left = vec![0];
    let mut right = vec![];
    let mut low = 1_000_000_000;
    let mut absent = 0;
    for i in 1..n - w {
        low = min(low, absent - coeff * data.gamma[i as usize]);
        if i + w >= 3 {
            absent += t;
        }
        left.push(absent.min(low + coeff * (i + w - 2)).max(0));
    }
    low = 1_000_000_000;
    absent = 0;
    for b in w..n {
        if b > w {
            low = min(low, absent - coeff * data.gamma[b as usize]);
        }
        let fee = if w > 0 && b > w { b - 2 + b % 2 } else { 0 };
        if b >= 3 {
            absent += (t - fee).max(0);
        }
        right.push(absent.min(low + coeff * (b - 2)).max(0));
    }
    let center = *data.gamma[..=w as usize].iter().max().unwrap();
    (center, left, right)
}
// Rows of the ordinary-state table are indexed by left arm, columns
// by right extension from the pivot. First table without rooted intervals.
fn ordinary(data: &Geometry, n: Z, w: Z, ell: Z, t: Z, h: Z) -> [Vec<Vec<Z>>; 2] {
    let (center, left, right) = contact(data, n, w, t, h);
    let mut alone = Vec::new();
    let mut sum = vec![0; (n - w) as usize];
    for i in 0..w.max(1) {
        let mut row = 0;
        let mut values = Vec::new();
        for j in 0..n - w {
            let g = i + j;
            let fee = if i * j > 0 { g - 2 + g % 2 } else { 0 };
            if w > 0 && g >= ell - 1 {
                row += (t - fee).max(0);
            }
            sum[j as usize] += row;
            values.push(sum[j as usize] - crooked(i + 1) - crooked(j + 1));
        }
        alone.push(values);
    }
    // cap is a prefix sum in the two rooted extents. peak permits a shorter rooted right arm.
    let mut root = Vec::new();
    let mut cap = vec![0; (n - w) as usize];
    for a in 0..n - w {
        let mut row = 0;
        let mut values = Vec::new();
        let mut peak = Z::MIN;
        for j in 0..n - w - a {
            let b = w + j;
            let g = a + b;
            let mut fee = if j > 0 && a + w > 0 { g - 2 + g % 2 } else { 0 };
            if a > 0 && j > 0 {
                fee += h;
            }
            if g >= 3 {
                row += (t - fee).max(0);
            }
            cap[j as usize] += row;
            let mut deduction = left[a as usize] + right[j as usize];
            if w > 0 {
                deduction = deduction.min((g - 1 - center).max(0) * (t - 3 - 2 * h));
            }
            let val = cap[j as usize] - h * (choose2(a) + choose2(b) + a * w) - deduction;
            peak = if w == 0 { val } else { peak.max(val) };
            values.push(peak + sum[j as usize] - crooked(a + w + 1) - crooked(j + 1));
        }
        root.push(values);
    }
    [alone, root]
}

// Maximum net score of rows on a single line through zero, for both
// states of ordinary presence. Mix in the free residue in the caller.
fn line(data: &Geometry, width: Z, rho: Z, t: Z, h: Z) -> Vec<Modes> {
    let mut weight = vec![0; width as usize + 1];
    let mut part = 0;
    for v in 3..=width as usize {
        part += (t - h).min(data.phi[v]);
        weight[v] = weight[v - 1] + part;
    }
    let mut best = vec![[0, 0]; width as usize + 1];
    for k in rho.max(3)..=width {
        let gain = t * slots(k - rho, 4 - rho);
        let i = k as usize;
        for q in 0..=width as usize {
            let net = gain - (weight[i] - weight[q]).max(0);
            let low = data.lower[i];
            best[q][0] = best[q][0].max(net - h * low);
            best[q][1] = best[q][1].max(net - h * (low - data.upper[q]).max(0));
        }
    }
    best
}

struct Moving {
    d: Z,
    rooted: Vec<Modes>,
    omit: Vec<Z>,
    free: Z,
    cap: Z,
}
struct Native {
    fixed: Vec<[Modes; 2]>,
    active: Vec<Moving>,
}
impl Native {
    fn new(data: &Geometry, n: Z, w: Z, ell: Z, t: Z, h: Z) -> Self {
        let m = n - 1;
        let mut fixed = vec![[[0; 2]; 2]; n as usize];
        let mut active = Vec::new();
        for d in 2..=m / 3 {
            let width = m / d;
            let rooted = line(data, width, ceil(w, d), t, h);
            let free = t * slots(width, ell);
            if free == 0 {
                // No omitting cells at this pitch, hence no location dependence.
                for u in 0..n {
                    for p in 0..2 {
                        let val = rooted[(u / d) as usize][p];
                        fixed[u as usize][p][0] += val;
                        if d % 2 == 1 {
                            fixed[u as usize][p][1] += val;
                        }
                    }
                }
            } else {
                let omit = (0..n - w).map(|a| t * omitting(m - a, w, d, ell)).collect();
                active.push(Moving {
                    d,
                    rooted,
                    omit,
                    free,
                    cap: t * slots(width, 4),
                });
            }
        }
        Self { fixed, active }
    }
    // u is the ordinary span and p indicates rooted ordinary presence.
    fn score(&self, p: usize, a: usize, u: usize) -> Modes {
        let mut ans = self.fixed[u][p];
        for line in &self.active {
            let on = line.rooted[u / (line.d as usize)][p] + line.omit[a];
            let z = grid_mode(line.d, line.cap.min(on), line.free);
            for k in 0..2 {
                ans[k] += z[k];
            }
        }
        ans
    }
}
// Return a contact allowance. Any r with V(r) at most this amount is enough.
fn fine(data: &Geometry, n: Z, w: Z, ell: Z, t: Z, debt: Z, goal: Z) -> Z {
    let m = n - 1;
    let cut = on_board(n, w, ell);
    let mut allowed = Vec::<Modes>::new();
    let mut prices = vec![(t - 3) / 2];
    for p in [0, 10, 12, 15, 20, 25, 35, 48] {
        let price = t * p / 100;
        if price <= (t - 3) / 2 {
            prices.push(price);
        }
    }
    prices.sort();
    prices.dedup();
    for (index, h) in prices.into_iter().enumerate() {
        let coeff = t - 3 - 2 * h;
        let budget =
            (goal + 1) * t - 1 - (crooked(n) + debt + 2 * m + h * (choose2(m) + 3 * m / 4));
        let unit = ordinary(data, n, w, ell, t, h);
        let non = Native::new(data, n, w, ell, t, h);
        let mut state = 0;
        for (p, rows) in unit.iter().enumerate() {
            for (i, row) in rows.iter().enumerate() {
                let a = if p == 1 { i } else { 0 };
                for (j, &value) in row.iter().enumerate() {
                    let u = i + j + p * (w as usize);
                    let fees = non.score(p, a, u);
                    if index == 0 {
                        allowed.push([Z::MIN; 2]);
                    }
                    for k in 0..2 {
                        let left = budget - value - fees[k].min(t * cut[a][j][k]);
                        let offer = if coeff == 0 {
                            if left >= 0 {
                                Z::MAX
                            } else {
                                Z::MIN
                            }
                        } else {
                            left.div_euclid(coeff)
                        };
                        allowed[state][k] = allowed[state][k].max(offer);
                    }
                    state += 1;
                }
            }
        }
        assert_eq!(state, allowed.len());
    }
    // The pair price may depend on the state, so we maximize first
    // over prices and only then minimize over the ordinary states.
    *allowed.iter().flatten().min().unwrap()
}

fn solve(data: &Geometry, n: Z, mut ell: Z, reserve: Z) -> (Z, Z) {
    let goal = target(n) - reserve;
    let delta = data.deltas(n);
    let v = |r: Z| r * (n - 2) - choose2(r);
    let mut bins = 0;
    let mut steps = 0;
    while ell < n {
        bins += 1;
        let (t, debt) = data.price(n, ell);
        let ds = distant(n, ell, t, debt, &delta);
        let mut threshold = Z::MAX;
        for w in 0..n {
            if ds[w as usize] > goal {
                steps += 1;
                let cap = fine(data, n, w, ell, t, debt, goal);
                threshold = threshold.min(cap);
                assert!(
                    cap >= v(ell),
                    "n={n} reserve={reserve} ell={ell} w={w} limit={cap}"
                );
            }
        }
        let mut end = ell;
        while end < n - 1 && v(end + 1) <= threshold {
            end += 1;
        }
        ell = end + 1;
    }
    (bins, steps)
}

fn short(data: &Geometry) {
    let mut stats = [0; 3];
    for n in 15..=151 {
        let basic = match n {
            15..=20 => 8,
            21..=24 => 9,
            25..=30 => 10,
            31..=60 => 14,
            61..=70 => 15,
            71..=129 => 16,
            130..=140 => 17,
            _ => 18,
        };
        let strong = match n {
            15..=30 => basic,
            31..=54 => 14,
            55..=64 => 15,
            65..=74 => 16,
            75..=79 => 17,
            _ => 18,
        };
        assert!(basic <= strong);
        let (a, b) = solve(data, n, strong, n - 1);
        stats[0] += 1;
        stats[1] += a;
        stats[2] += b;
        if basic < strong {
            let (c, d) = solve(data, n, basic, 0);
            stats[0] += 1;
            stats[1] += c;
            stats[2] += d;
        }
        if (24..=27).contains(&n) {
            let ell = if n == 24 { 8 } else { 9 };
            let (c, d) = solve(data, n, ell, 4);
            stats[0] += 1;
            stats[1] += c;
            stats[2] += d;
        }
        if [30, 54, 79, 100, 129, 151].contains(&n) {
            println!("Through {n}, checks, bins, detailed pivots {stats:?}");
        }
    }
}
