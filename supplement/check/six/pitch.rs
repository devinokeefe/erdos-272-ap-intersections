//! Support function of one pitch. Use native coordinates relative to a pivot.
//! Each input line gives maximum line length, minimum size, price and pitch.
//! Return the upper profit at every shorter length too.
use std::io::{self, BufRead};

fn gcd(a: usize, b: usize) -> usize {
    if b == 0 { a } else { gcd(b, a % b) }
}
fn smallest(n: usize) -> usize { (2..=n).find(|p| n % p == 0).unwrap() }
fn largest(mut n: usize) -> usize {
    let mut p = 1;
    while n > 1 {
        p = smallest(n);
        n /= p;
    }
    p
}

fn value(t: usize, m: usize, price: i64, d: usize) -> Vec<i64> {
    assert!((1..=240).contains(&t) && (4..=240).contains(&m));
    assert!((0..=1000).contains(&price) && (1..=240).contains(&d));
    // Contributions at a given difference h and left end modulo 30.
    let mut cost = vec![[0i64; 30]; t];
    let mut period = 1;
    for h in 3..t {
        for j in 1..=h/3 {
            if h % j != 0 { continue }
            let f = if j == 1 { 1 } else { smallest(j) };
            if f != 1 && (f < largest(d) || f > 5) { continue }
            if period % f != 0 { period *= f }
            let weight = (1..h/j).filter(|&i| gcd(i, h/j) == 1).count() as i64;
            for a in 0..30 {
                if f == 1 || a % f != 0 { cost[h][a] += weight }
            }
        }
    }

    let mut out = vec![0; t + 1];
    for residue in 0..=period/2 {
        let pos = 30 * (t + 1) + residue;
        let price_for = |distance| if distance + 1 >= m { price } else { 0 };
        let mut left = vec![0; t];
        let mut right = vec![0; t];
        let mut gain = vec![vec![0; t]; t];
        for i in 1..t {
            left[i] = left[i-1] + price_for(i)
                    - (1..=i).map(|j| cost[j][(pos-i)%30]).sum::<i64>();
            right[i] = right[i-1] + price_for(i)
                     - (1..=i).map(|j| cost[j][(pos+i-j)%30]).sum::<i64>();
            for j in 1..t-i {
                gain[i][j] = gain[i][j-1] + price_for(i+j) - cost[i+j][(pos-i)%30];
            }
        }
        // Fix the right extent b. Choose a weakly decreasing sequence of
        // row widths in the cross rectangle. prev[r] is the best score
        // through the preceding row with last width at least r.
        for b in 0..t {
            let mut prev = vec![0; b + 1];
            for a in 0..t-b {
                if a != 0 {
                    let mut best = i64::MIN;
                    for r in (0..=b).rev() {
                        best = best.max(prev[r] + gain[a][r]);
                        prev[r] = best;
                    }
                }
                out[a+b+1] = out[a+b+1].max(left[a] + right[b] + prev[0]);
            }
        }
    }
    for j in 1..t { out[j+1] = out[j+1].max(out[j]) }
    out
}

fn main() {
    for line in io::stdin().lock().lines() {
        let [n,m,p,d]: [usize; 4] = line.unwrap().split_whitespace()
            .map(|x| x.parse().unwrap()).collect::<Vec<_>>().try_into().unwrap();
        let result = value(n, m, p as i64, d);
        println!("{}", result[1..].iter().map(i64::to_string).collect::<Vec<_>>().join(" "));
    }
}
