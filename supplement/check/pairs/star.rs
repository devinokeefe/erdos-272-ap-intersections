//! Direct bound for stars of actual pairs, center h, on orders 13..27.
//! Uses the matching and interval counts in the pair section.
use std::cmp::min;
use std::collections::HashSet;
const NONE: usize = usize::MAX;

fn bit(i: u32) -> u32 {
    1 << i
}
fn take(t: u32) -> u32 {
    t & t.wrapping_neg()
}
fn bits(mut t: u32) -> impl Iterator<Item = u32> {
    std::iter::from_fn(move || {
        if t == 0 {
            None
        } else {
            let b = take(t);
            t ^= b;
            Some(b)
        }
    })
}
fn gcd(mut a: u32, mut b: u32) -> u32 {
    while b != 0 {
        let t = a % b;
        a = b;
        b = t;
    }
    a
}
fn hull(t: u32) -> u32 {
    let a = t.trailing_zeros();
    let b = (t & (t - 1)).trailing_zeros();
    let c = 31 - t.leading_zeros();
    (a..=c)
        .step_by(gcd(b - a, c - b) as usize)
        .fold(0, |r, i| r | bit(i))
}
fn ordinary(t: u32) -> bool {
    t.count_ones() + t.trailing_zeros() + t.leading_zeros() == 32
}
struct Candidate {
    row: u32,
    outside: u32,
    missing: usize,
    held: Vec<usize>,
}
struct Board {
    progressions: HashSet<u32>,
    labels: Vec<u32>,
    candidates: Vec<Candidate>,
}
impl Board {
    fn new(n: u32, h: u32) -> Self {
        let all = bit(n) - 1;
        let mut ap = HashSet::new();
        for a in 0..n {
            for d in 1..n {
                let mut r = 0;
                for i in (a..n).step_by(d as usize) {
                    r |= bit(i);
                    ap.insert(r);
                }
            }
        }
        let mut rooted = HashSet::new();
        for x in bits(all ^ h) {
            let pair = h | x;
            let mut s = vec![pair];
            let mut known = HashSet::from([pair]);
            for y in bits(all ^ pair) {
                let a = hull(pair | y);
                assert!(ap.contains(&a) && pair & a == pair);
                for k in 0..s.len() {
                    let w = s[k] | a;
                    if known.insert(w) {
                        s.push(w);
                    }
                }
            }
            rooted.extend(s.into_iter().skip(1));
        }
        let mut labels = Vec::new();
        let mut closure = Vec::new();
        for x in bits(all ^ h) {
            for y in bits(all ^ h) {
                if x >= y || ap.contains(&(x | y | h)) {
                    continue;
                }
                labels.push(x | y);
                closure.push(hull(x | y | h));
            }
        }
        let mut candidates: Vec<Candidate> = Vec::new();
        for row in rooted {
            let mut outside = 0;
            let mut missing = 0;
            let mut held = vec![];
            for (i, &p) in labels.iter().enumerate() {
                if row & p != p {
                    continue;
                }
                if row & closure[i] == closure[i] {
                    held.push(i);
                } else {
                    missing += 1;
                    outside |= p;
                }
            }
            candidates.push(Candidate {
                row,
                outside,
                missing,
                held,
            });
        }
        candidates.sort_by_key(|x| x.row);
        Self {
            progressions: ap,
            labels,
            candidates,
        }
    }
    fn price(&self, witness: u32, d: usize) -> usize {
        assert!(d == 1 || d == 2);
        let active = if witness == 0 { u32::MAX } else { witness };
        let mut end = 0;
        let mut slots = vec![];
        for &label in &self.labels {
            let size = if label & active != 0 { d } else { d - 1 };
            slots.push(end..end + size);
            end += size;
        }
        let mut rows = vec![];
        let mut copies = vec![];
        let mut reward = 0;
        for q in &self.candidates {
            if q.outside & active != 0 || (d == 2 && q.missing > 1) {
                continue;
            }
            if witness != 0 && !self.progressions.contains(&(q.row & witness)) {
                continue;
            }
            let score = d - (d - 1) * q.missing;
            let neighbors = q
                .held
                .iter()
                .flat_map(|&i| slots[i].clone())
                .collect::<Vec<_>>();
            reward += score;
            if neighbors.is_empty() {
                continue;
            }
            let id = rows.len();
            rows.push(neighbors);
            copies.extend(std::iter::repeat(id).take(score));
        }
        let saved = matching(end, &rows, &copies);
        (end + reward - saved) / d
    }
}

// Left vertices are units of reward, right vertices are paid label slots.
fn augment(
    i: usize,
    visit: usize,
    mate: &mut [usize],
    seen: &mut [usize],
    rows: &[Vec<usize>],
    copies: &[usize],
) -> bool {
    for &j in &rows[copies[i]] {
        if seen[j] == visit {
            continue;
        }
        seen[j] = visit;
        if mate[j] == NONE || augment(mate[j], visit, mate, seen, rows, copies) {
            mate[j] = i;
            return true;
        }
    }
    false
}
fn matching(end: usize, rows: &[Vec<usize>], copies: &[usize]) -> usize {
    let mut mate = vec![NONE; end];
    let mut seen = vec![NONE; end];
    for i in 0..copies.len() {
        let _ = augment(i, i, &mut mate, &mut seen, rows, copies);
    }
    // Any matching suffices. Independently verify its incidence and capacities.
    let mut paid = vec![false; copies.len()];
    let mut total = 0;
    for (j, &i) in mate.iter().enumerate() {
        if i == NONE {
            continue;
        }
        assert!(!paid[i] && rows[copies[i]].contains(&j));
        total += 1;
        paid[i] = true;
    }
    total
}

fn correction(intervals: usize) -> usize {
    let mut w = 0;
    while (w + 2) * (w + 2) < 4 * intervals {
        w += 1;
    }
    w
}

fn run(n: u32, least: u32) {
    assert!((13..=27).contains(&n) && (least == 3 || least == 4));
    let all = bit(n) - 1;
    let target = (1 + n * (n - 1) / 2 + (n - 1) / 4) as usize;
    let ext = (n - 1) as usize;
    let mut tested = 0;
    let mut failures = 0;
    let mut worst = 0;
    let mut fallback = 0;
    for center in 0..(n + 1) / 2 {
        let h = bit(center);
        let board = Board::new(n, h);
        let base = board.price(0, 1);
        fallback = fallback.max(base + ext + 1);
        assert!(base + ext + 1 <= target);
        let mut values = vec![];
        for &w in &board.progressions {
            if h & w != 0 || w.count_ones() < least {
                continue;
            }
            let score = min(base, min(board.price(w, 1), board.price(w, 2)));
            values.push((score, w));
        }
        values.sort_unstable_by(|a, b| b.cmp(a));
        for a in bits(all ^ h) {
            for b in bits(all ^ h) {
                if a >= b {
                    continue;
                }
                tested += 1;
                let mut count = 0;
                let mut intervals = 0;
                let mut best = 0;
                let mut arg = (0, 0, 0, 0);
                for &(price, w) in &values {
                    if w & a == 0 || w & b == 0 {
                        continue;
                    }
                    count += 1;
                    if ordinary(w) {
                        intervals += 1;
                    }
                    let charge = ext + price + count - correction(intervals);
                    if charge > best {
                        best = charge;
                        arg = (price, count, intervals, w);
                    }
                }
                worst = worst.max(best);
                if best > target {
                    failures += 1;
                    if failures < 5 {
                        eprintln!(
                            "failure n={n} h={center} pair=({},{}), total={best} at {arg:?}",
                            a.trailing_zeros(),
                            b.trailing_zeros()
                        );
                    }
                }
            }
        }
    }
    assert_eq!(tested, ((n + 1) / 2 * (n - 1) * (n - 2) / 2) as usize);
    eprintln!("n={n} min={least} placements={tested} baseline={fallback} with_avoider={worst} target={target} failures={failures}");
    assert_eq!(failures, 0);
}
fn main() {
    let n: u32 = std::env::args().nth(1).unwrap().parse().unwrap();
    let least: u32 = std::env::args()
        .nth(2)
        .map(|s| s.parse().unwrap())
        .unwrap_or(3);
    run(n, least);
}
