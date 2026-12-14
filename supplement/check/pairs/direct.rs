// Independent check of the order 28..57 argument at empty H3.
// Generate APs as actual sets. No rectangles, lattice positions, hits() or save().
#[derive(Clone, Copy)]
struct Ap {
    low: usize,
    high: usize,
    step: usize,
    sites: u64,
}
fn contains(a: u64, i: usize) -> bool {
    a >> i & 1 == 1
}
fn charge(t: i64, contacts: i64) -> i64 {
    let mut a = 0;
    while (a + 2) * (a + 2) < 4 * (t + 1 - contacts) {
        a += 1;
    }
    a
}
// Slots numbered 0 and 1 are exclusive to x and y. Slot 2 is common.
// A progression with at least four sites has step at most floor(56/3).
// The last index in diff accommodates the decrement at pivot 57.
fn main() {
    let mut totals = [0_i64; 4];
    for n in 28usize..=57 {
        let m = n as i64;
        let target = 1 + m * (m - 1) / 2 + (m - 1) / 4;
        let mut pool = Vec::new();
        for low in 0..n {
            for step in 1..=n {
                let mut sites = 0u64;
                for high in (low..n).step_by(step) {
                    sites |= 1 << high;
                    if sites.count_ones() >= 4 {
                        pool.push(Ap {
                            low,
                            high,
                            step,
                            sites,
                        })
                    }
                }
            }
        }
        let mut count = [0_i64; 4];
        let mut highest = i64::MIN;
        let joint = |v: i64| v - charge(v, 1);
        let excl = |v: i64| v - charge(v, 2);
        for x in 0..n {
            for y in x + 1..n {
                let gap = y - x;
                // Difference arrays on the inclusive pivot interval of each AP.
                let mut diff = [[[0i64; 20]; 3]; 58];
                let mut direct = Vec::new();
                for &ap in &pool {
                    let ty = match (contains(ap.sites, x), contains(ap.sites, y)) {
                        (true, false) => 0,
                        (false, true) => 1,
                        (true, true) => 2,
                        _ => continue,
                    };
                    let l = ap.low.max(x);
                    let r = ap.high.min(y);
                    if l > r {
                        continue;
                    }
                    direct.push((ap, ty));
                    diff[l][ty][ap.step] += 1;
                    diff[r + 1][ty][ap.step] -= 1;
                }
                let mut active = [[0i64; 20]; 3];
                for pivot in x..=y {
                    count[0] += 1;
                    for ty in 0..3 {
                        for d in 1..=19 {
                            active[ty][d] += diff[pivot][ty][d];
                        }
                    }
                    let nonunit = |p: &[i64; 20], q: &[i64; 20]| {
                        (2..=19)
                            .map(|d| {
                                active[2][d]
                                    + if gap % d == 0 {
                                        p[d] + q[d]
                                    } else {
                                        p[d].max(q[d])
                                    }
                            })
                            .sum::<i64>()
                    };
                    let ord = active[2][1];
                    let allowance = joint(ord)
                        + excl(active[0][1])
                        + excl(active[1][1])
                        + nonunit(&active[0], &active[1]);
                    let excess = 3 + (m - 2) + (m - 3) + (2 * m - 7) + 12 + allowance - target;
                    assert!(excess <= 0);
                    highest = highest.max(excess);
                    if x + y >= n {
                        continue;
                    }
                    let fixed = 1 + (m - 2) + 2 * (2 * m - 7) + 15 - target;
                    if fixed + allowance <= 0 {
                        continue;
                    }
                    count[1] += 1;
                    // For each unordered contact pair compute the AP masks directly.
                    let mut hit = vec![[[0i64; 20]; 2]; n * n];
                    let mut cover = vec![0; n];
                    let off: Vec<usize> = (0..n).filter(|&i| i != x && i != y).collect();
                    for &(ap, ty) in &direct {
                        if ap.high < pivot || ap.low > pivot {
                            continue;
                        }
                        if ty == 2 {
                            if ap.step == 1 {
                                for &u in &off {
                                    cover[u] += i64::from(contains(ap.sites, u));
                                }
                            }
                            continue;
                        }
                        for &a in &off {
                            for &b in &off {
                                if a != b && (contains(ap.sites, a) || contains(ap.sites, b)) {
                                    hit[a * n + b][ty][ap.step] += 1;
                                }
                            }
                        }
                    }
                    // Witnesses {x,z,i} and {y,z,j}. There is no pivot test on either.
                    for &i in &off {
                        for &j in &off {
                            for &z in &off {
                                if z == i || z == j {
                                    continue;
                                }
                                count[2] += 1;
                                let left = &hit[z * n + j][0];
                                let right = &hit[z * n + i][1];
                                let core = fixed + nonunit(left, right);
                                let simple = core + joint(ord) + excl(left[1]) + excl(right[1]);
                                if simple <= 0 {
                                    continue;
                                }
                                count[3] += 1;
                                // Test each possible actual ordinary common count separately.
                                for common in 0..=ord {
                                    if common + core + excl(left[1]) + excl(right[1]) <= 0 {
                                        continue;
                                    }
                                    let loss = |v: usize| charge(cover[v] - (ord - common), 1);
                                    let upper = |v: usize, stock: i64| {
                                        excl(stock).min(
                                            stock - (loss(z) - 1).max(0) - (loss(v) - 2).max(0),
                                        )
                                    };
                                    assert!(
                                        core + joint(common)
                                            + upper(i, right[1])
                                            + upper(j, left[1])
                                            <= 0
                                    );
                                }
                            }
                        }
                    }
                }
            }
        }
        println!("{} {} {:?} ({})", n, highest, &count[1..], count[0]);
        for i in 0..4 {
            totals[i] += count[i];
        }
    }
    assert_eq!(totals, [458955, 617, 14028186, 29986]);
    println!("Passed explicit AP enumeration {:?}", totals);
}
