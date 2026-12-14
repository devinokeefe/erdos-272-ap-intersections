//! Weighted deficiencies at one root. Input: n k bonus, then triples a b weight.
use std::io::{self, Read};

type Bits = [u128; 4];

// Positions away from zero, ordered 1, -1, 2, -2, ...
fn site(i: usize) -> i32 {
    let a = 1 + (i as i32) / 2;
    if i % 2 == 0 { a } else { -a }
}
fn index(x: i32) -> usize {
    (2 * x.abs() - 2 + i32::from(x < 0)) as usize
}
fn put(b: &mut Bits, j: usize) {
    b[j / 128] |= 1 << (j % 128);
}

#[derive(Clone)]
struct Pair {
    hull: Bits,
    cost: i32,
}
impl Pair {
    fn price(&self, skipped: Bits) -> i32 {
        if (self.hull[0] & skipped[0]) | (self.hull[1] & skipped[1]) |
            (self.hull[2] & skipped[2]) | (self.hull[3] & skipped[3]) != 0 { self.cost } else { 0 }
    }
}

struct Test {
    n: i32,
    k: usize,
    bonus: i32,
    pairs: Vec<Vec<Pair>>,
    chosen: Vec<usize>,
    checks: u64,
}
impl Test {
    fn check(&mut self, charge: i32) {
        let mut row = vec![0];
        row.extend(self.chosen.iter().copied().map(site));
        row.sort_unstable();
        let ap = |v: &[i32]| v.windows(3).all(|t| 2 * t[1] == t[0] + t[2]);
        self.checks += 1;
        if ap(&row) { return }
        let one = (0..row.len()).any(|i| {
            let mut v = row.clone();
            v.remove(i);
            ap(&v)
        });
        let rate = self.k as i32 - 3;
        assert!(charge >= if one { rate + self.bonus } else { 2 * rate },
                "rooted row {:?} has charge {}", row, charge);
    }

    // The indices below start have all been selected or permanently skipped.
    fn visit(&mut self, start: usize, mut skipped: Bits, lo: i32, hi: i32, paid: i32) {
        let len = self.chosen.len() + 1;
        if len >= self.k { self.check(paid) }
        let need = self.k.saturating_sub(len).max(1);
        let left = 2 * (self.k as i32 - 3) - paid - 1;

        // The new-old pairs with a previously skipped hull site are
        // unavoidable even if we take the other candidates before this one.
        let mut possible = Vec::new();
        let mut frequency = [0usize; 12];
        for i in start..self.pairs.len() {
            let z = site(i);
            if hi.max(z) - lo.min(z) >= self.n { continue }
            let mut forced = 0;
            for &j in &self.chosen {
                forced += self.pairs[i][j].price(skipped);
                if forced > left { break }
            }
            if forced <= left {
                possible.push(i);
                frequency[forced as usize] += 1;
            }
        }
        if possible.len() < need { return }
        let (mut count, mut forced) = (need, 0);
        for (w, f) in frequency.iter().enumerate() {
            forced += count.min(*f) * w;
            count = count.saturating_sub(*f);
        }
        if forced > left as usize { return }

        let mut next = start;
        for &i in possible.iter().take(possible.len() + 1 - need) {
            if len == 1 && site(i) < 0 { continue } // reflect
            while next < i {
                put(&mut skipped, next);
                next += 1;
            }
            let cost: i32 = self.chosen.iter().map(|&j| self.pairs[i][j].price(skipped)).sum();
            if cost > left { continue }
            self.chosen.push(i);
            self.visit(i + 1, skipped, lo.min(site(i)), hi.max(site(i)), paid + cost);
            self.chosen.pop();
        }
    }
}

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let values: Vec<i32> = input.split_whitespace().map(|v| v.parse().unwrap()).collect();
    let (n, k) = (values[0], values[1] as usize);
    assert!((6..=9).contains(&k) && (k as i32..=240).contains(&n));
    let bonus = values[2];
    assert!((0..=1).contains(&bonus));
    assert_eq!((values.len() - 3) % 3, 0);
    let mut table = Vec::new();
    for i in 0..(2 * n - 2) as usize {
        let x = site(i);
        let mut row = Vec::new();
        for j in 0..i {
            let y = site(j);
            let (mut a, mut b) = (x.abs(), y.abs());
            while b != 0 { (a, b) = (b, a % b) }
            let scale = a * x.signum();
            let mut cost = 1;
            for t in values[3..].chunks_exact(3) {
                assert!(0 < t[0].abs() && t[0].abs() < t[1] && t[2] > 0);
                if t[1] * scale == x && t[0] * scale == y { cost += t[2] }
            }
            let mut hull = [0; 4];
            let interval = 0.min(x).min(y)..=0.max(x).max(y);
            for z in interval.step_by(a as usize) {
                if z != 0 && z != x && z != y {
                    assert!(index(z) < i);
                    put(&mut hull, index(z));
                }
            }
            row.push(Pair { hull, cost });
        }
        table.push(row);
    }
    let mut test = Test { n, k, bonus, pairs: table, chosen: vec![], checks: 0 };
    test.visit(0, [0; 4], 0, 0, 0);
    println!("n={n} k={k} charges below {}: {}", 2 * (k - 3), test.checks);
}
