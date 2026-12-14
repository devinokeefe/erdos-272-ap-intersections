//! First-fit upper bound on the total debits of compatible physical rows.
use std::io::{self, BufRead};
fn compatible(bits: u128) -> bool {
    if bits == 0 { return false }
    let later = bits & (bits-1);
    if later == 0 { return true }
    let pitch = later.trailing_zeros() - bits.trailing_zeros();
    (bits & (bits >> pitch)).count_ones() + 1 == bits.count_ones()
}
fn main() {
    let mut stream = io::stdin().lock().lines();
    while let Some(header) = stream.next() {
        let [n,len]: [usize; 2] = header.unwrap().split_whitespace()
            .map(|x|x.parse().unwrap()).collect::<Vec<_>>().try_into().unwrap();
        assert!((1..=120).contains(&n));
        let mut rows = vec![];
        for _ in 0..len {
            let [weight, shape]: [u128; 2] = stream.next().unwrap().unwrap()
                .split_whitespace().map(|x|x.parse().unwrap()).collect::<Vec<_>>().try_into().unwrap();
            let span = 128 - shape.leading_zeros() as usize;
            assert!(shape & 1 == 1 && weight > 0);
            if span > n { continue }
            for j in 0..=n-span { rows.push((weight, shape << j)) }
        }
        rows.sort_unstable_by_key(|&(v, mask)| (std::cmp::Reverse(v), mask));
        let mut total = 0;
        let mut classes: Vec<Vec<u128>> = vec![];
        'next: for &(weight, bits) in &rows {
            for class in &mut classes {
                if class.iter().rev().all(|&x| !compatible(bits & x)) {
                    class.push(bits);
                    continue 'next;
                }
            }
            total += weight;
            classes.push(vec![bits]);
        }
        println!("{} {} {}", total, classes.len(), rows.len());
    }
}
