//! Positive intrinsic-deficit rows, up to translation.
//! Input lines n t p ask for crooked t-sets on n sites with f<p.
use std::collections::BTreeMap;
use std::io::{self, BufRead};

type Z = i32;

fn gcd(mut x: Z, mut y: Z) -> Z {
    while y != 0 { (x, y) = (y, x % y) }
    x.abs()
}

fn triples(t: Z) -> Z { t * (t - 1) * (t - 2) / 6 }

// Check the exact intrinsic count by partitioning good triples by their hull.
// Also find the actual maximum progression length, allowing ties.
fn inspect(points: &[Z]) -> (Z, Z, u128) {
    let mut bits = 0u128;
    let lo = points.iter().min().unwrap();
    for x in points { bits |= 1 << (x - lo) }
    assert_eq!(bits.count_ones() as usize, points.len());
    let (mut f, mut best) = (triples(points.len() as Z), 2);
    for &x in points {
        for &y in points {
            if y <= x { continue }
            let mut j = 2;
            while x - lo + j * (y - x) < 128 &&
                  bits & (1 << (x - lo + j * (y - x))) != 0 {
                f -= (1..j).filter(|&r| gcd(r, j) == 1).count() as Z;
                best = best.max(j + 1);
                j += 1;
            }
        }
    }
    (f, best, bits)
}

// A row contains 0,d,...,(l-1)d and no longer AP. Test a necessary
// condition for three of its points to have their hull in the row.
fn forced(l: Z, d: Z, extra: Z, a: Z, b: Z, c: Z) -> Z {
    let start = a.min(b).min(c);
    let end = a.max(b).max(c);
    let g = gcd(a - b, a - c);
    if end - start >= l * g { return 1 }
    let mut used = 0;
    for z in (start..=end).step_by(g as usize) {
        if z == -d || z == l * d { return 1 }
        if z < 0 || z >= l * d || z % d != 0 { used += 1 }
    }
    Z::from(used > extra)
}

struct Search {
    n: Z, t: Z, l: Z, p: Z,
    candidates: Vec<Z>,
    partial: Vec<Z>,
    one: Vec<Z>,
    two: Vec<Vec<Z>>,
}
impl Search {
    fn new(n: Z, t: Z, l: Z, p: Z, d: Z) -> Self {
        let base: Vec<Z> = (0..l).map(|j| j*d).collect();
        let mut candidates = vec![];
        let mut one = vec![];
        let mut two = vec![];
        for z in ((l-1)*d-n+1)..n {
            if base.contains(&z) || z == -d || z == l*d { continue }
            let mut val = 0;
            for (i, &x) in base.iter().enumerate() {
                for &y in &base[..i] { val += forced(l, d, t-l, x, y, z) }
            }
            if val >= p { continue }
            two.push(candidates.iter().map(|&y|
                base.iter().map(|&x| forced(l, d, t-l, x, y, z)).sum()
            ).collect());
            candidates.push(z);
            one.push(val);
        }
        Self { n, t, l, p, candidates, partial: base, one, two }
    }

    fn extend(&mut self, picked: &mut Vec<usize>, start: usize, bound: Z,
              rows: &mut BTreeMap<u128, (Z, Z)>) {
        let need = self.t as usize - self.partial.len();
        if need == 0 {
            let (f, longest, mask) = inspect(&self.partial);
            if longest == self.l && f < self.p {
                assert!(0 < f && bound <= f);
                rows.insert(mask, (f, self.t - self.l));
            }
            return
        }
        if start + need > self.candidates.len() { return }
        for i in start..=self.candidates.len()-need {
            let z = self.candidates[i];
            if !picked.is_empty() && z - self.candidates[picked[0]] >= self.n { break }
            let val = bound + self.one[i] + picked.iter().map(|&j| self.two[i][j]).sum::<Z>();
            if val >= self.p { continue }
            self.partial.push(z);
            picked.push(i);
            self.extend(picked, i+1, val, rows);
            picked.pop();
            self.partial.pop();
        }
    }
}

fn collect(n: Z, t: Z, p: Z, rows: &mut BTreeMap<u128, (Z, Z)>) {
    assert!(4 <= t && t <= n && n <= 120 && 0 < p && p <= triples(t));
    let (mut num, mut den) = (0, 1);
    for l in 3..t {
        let good: Z = (2..l).map(|h| (l-h) * (1..h).filter(|&r| gcd(h,r)==1).count() as Z).sum();
        if good * den > num * (l-2) { num = good; den = l-2 }
        if (triples(t)-p+1)*den > num*((t-1)*(t-1)/4) { continue }
        if (t-1)*(t-l) - (t-2) >= p { continue }
        for d in 1..=(n-1)/(l-1) {
            let mut s = Search::new(n, t, l, p, d);
            s.extend(&mut vec![], 0, 0, rows);
        }
    }
}

fn main() {
    let mut rows = BTreeMap::new();
    for line in io::stdin().lock().lines() {
        let [n,t,p]: [Z; 3] = line.unwrap().split_whitespace()
            .map(|x| x.parse().unwrap()).collect::<Vec<_>>().try_into().unwrap();
        collect(n, t, p, &mut rows);
    }
    for (mask, (f, delta)) in rows { println!("{mask} {f} {delta}") }
}
