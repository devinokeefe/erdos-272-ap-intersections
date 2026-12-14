//! Finite part of the lower bound on intrinsic triples.
//! Input consists of triples (size, deletion distance, requested lower bound).
use std::collections::HashMap;

type Int = i64;
type Set = Vec<Int>;

fn gcd(x: Int, y: Int) -> Int {
    if y == 0 {
        x
    } else {
        gcd(y, x % y)
    }
}
fn choose3(n: usize) -> usize {
    if n < 3 {
        0
    } else {
        n * (n - 1) * (n - 2) / 6
    }
}
fn includes(a: &[Int], b: &[Int]) -> bool {
    b.iter().all(|x| a.contains(x))
}

struct Search {
    k: usize,
    s: usize,
    limit: usize, // maximum number of non-intrinsic triples
    f: [usize; 31],
    gap: Vec<Vec<usize>>, // prefix sums of rank gaps
    bonus: HashMap<[usize; 6], usize>,
    nodes: usize,
}

impl Search {
    fn new(s: usize, k: usize, price: usize) -> Self {
        assert!(3 <= k && k < s && s <= 30);
        let mut f = [0; 31];
        for t in 0..=s {
            f[t] = (2..t)
                .map(|r| (t - r) * (1..r).filter(|&i| gcd(i as Int, r as Int) == 1).count())
                .sum();
        }
        let mut gap = vec![];
        for m in 0..=s {
            let mut sums = vec![0];
            for i in 1..m {
                for _ in 0..m - i {
                    sums.push(sums.last().unwrap() + i);
                }
            }
            gap.push(sums);
        }
        Self {
            k,
            s,
            limit: choose3(s) - price,
            f,
            gap,
            bonus: HashMap::new(),
            nodes: 0,
        }
    }

    // Upper allowance for long runs. l=2 is the global version.
    fn opt(&mut self, m: usize, l: usize, t: usize, e: usize, r: usize, a: usize) -> usize {
        if t <= l {
            return 0;
        }
        let key = [m, l, t, e, r, a];
        if let Some(&b) = self.bonus.get(&key) {
            return b;
        }
        let (edges, span, value) = if l == 2 {
            (t - 1, m - 1, self.f[t])
        } else {
            (t - 3, m - 2, self.f[t] * (l - 2) - self.f[l] * (t - 2))
        };
        let mut best = 0;
        for i in 0..=a / (t - 2) {
            let ne = e + i * edges;
            if ne >= self.gap[m].len() || self.gap[m][ne] > (r + i) * span {
                continue;
            }
            let child = self.opt(m, l, t - 1, ne, r + i, a - i * (t - 2));
            best = best.max(i * value + child);
        }
        self.bonus.insert(key, best);
        best
    }

    fn cutoff(&mut self, m: usize, runs: &[usize]) -> usize {
        for l in (3..=self.k).rev() {
            let mut left = (self.s - 1).pow(2) / 4;
            let mut fixed = 0;
            for &t in runs {
                if t > l {
                    left -= t - 2;
                    fixed += self.f[t];
                }
            }
            let b = self.opt(m, l, self.k.min(m + 1), 0, 0, left);
            if fixed + (left * self.f[l] + b) / (l - 2) <= self.limit {
                return l;
            }
        }
        let old: usize = runs.iter().map(|&t| self.f[t]).sum();
        assert!(old + m * m * (m - 1) / 2 + choose3(m) <= self.limit);
        2
    }

    // Charge each new run once, at its midpoint pair if possible.
    fn last(&self, a: &[Int], old: usize) {
        assert!(old <= self.limit);
        let mut gains = HashMap::new();
        for (j, &v) in a.iter().enumerate() {
            for &u in &a[..j] {
                let d = v - u;
                assert!(d % 2 == 0);
                for (y, h, side) in [(u + d / 2, d / 2, 0), (u - d, d, -1), (v + d, d, 1)] {
                    if a.contains(&y) || side != 0 && a.contains(&(y + side * h)) {
                        continue;
                    }
                    let len = |step: Int| (1..).take_while(|i| a.contains(&(y + i * step))).count();
                    let x = len(-h);
                    let z = len(h);
                    let gain = gains.entry(y).or_insert(Some(0));
                    if x + z + 1 > self.k {
                        *gain = None;
                    } else if let Some(val) = gain {
                        *val += self.f[x + z + 1] - self.f[x] - self.f[z];
                    }
                }
            }
        }
        assert!(gains
            .values()
            .flatten()
            .all(|&extra| old + extra <= self.limit));
    }

    fn moves(&self, a: &[Int], m: usize, l: usize) -> Vec<Set> {
        let mut bag = vec![];
        for (j, &y) in a.iter().enumerate() {
            for &x in &a[..j] {
                for v in 1..=(m + 1).min(self.k - 1) {
                    assert!((y - x) % v as Int == 0);
                    let d = (y - x) / v as Int;
                    if (1..v).any(|i| a.contains(&(x + i as Int * d))) {
                        continue;
                    }
                    if v >= l {
                        bag.push((1..v).map(|i| x + i as Int * d).collect());
                    } else {
                        for left in 0..=(l - v).min(m + 1 - v) {
                            let u = x - left as Int * d;
                            if left > 0 && a.contains(&u) {
                                break;
                            }
                            let w: Set = (0..=l)
                                .map(|i| u + i as Int * d)
                                .filter(|z| !a.contains(z))
                                .collect();
                            if !w.is_empty() && w.len() <= m {
                                bag.push(w)
                            }
                        }
                    }
                }
            }
        }
        bag.sort_unstable_by(|x, y| x.len().cmp(&y.len()).then(x.cmp(y)));
        bag.dedup();
        bag
    }

    fn visit(&mut self, a: &[Int], mut forbidden: Vec<Set>) {
        self.nodes += 1;
        let mut runs = vec![];
        for (j, &v) in a.iter().enumerate() {
            for &u in &a[..j] {
                let d = v - u;
                if a.contains(&(u - d)) || !a.contains(&(v + d)) {
                    continue;
                }
                let mut t = 3;
                while a.contains(&(u + t * d)) {
                    t += 1
                }
                if t > self.k as Int {
                    return;
                }
                runs.push(t as usize);
            }
        }
        let m = self.s - a.len();
        if m <= 1 {
            let old = runs.iter().map(|&t| self.f[t]).sum();
            if m == 0 {
                assert!(old <= self.limit)
            } else {
                self.last(a, old)
            }
            return;
        }
        let l = self.cutoff(m, &runs);
        if l == self.k {
            return;
        }
        for add in self.moves(a, m, l) {
            if forbidden.iter().any(|z| includes(&add, z)) {
                continue;
            }
            let mut b = a.to_vec();
            b.extend_from_slice(&add);
            b.sort_unstable();
            let left = m - add.len();
            let mut next = vec![];
            if left >= 2 {
                for bad in &forbidden {
                    let rest: Set = bad.iter().copied().filter(|x| !add.contains(x)).collect();
                    if rest.len() <= left {
                        next.push(rest)
                    }
                }
            }
            self.visit(&b, next);
            forbidden.push(add);
        }
    }
}

fn main() {
    let (mut count, mut tables, mut nodes) = (0, 0, 0);
    for line in std::io::stdin().lines() {
        let row: Vec<usize> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let [s, j, target] = row[..] else { panic!() };
        let k = s - j;
        let mut check = Search::new(s, k, target);
        count += 1;
        if j >= 5 && k <= s / 2 + 3 && check.opt(s, 2, k, 0, 0, (s - 1).pow(2) / 4) <= check.limit {
            tables += 1;
            continue;
        }
        assert!(j <= 11);
        let mut scale = 1;
        for p in [2i64, 3, 5, 7, 11] {
            scale *= p.pow((j / (p as usize - 1)) as u32);
        }
        let core: Set = (0..k as Int).map(|i| i * scale).collect();
        check.visit(&core, vec![vec![-scale], vec![k as Int * scale]]);
        nodes += check.nodes;
    }
    println!("{count} {tables} {nodes}");
}
