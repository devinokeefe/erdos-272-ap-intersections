//! One maximum per pivot and ordinary-count interval, with debit order
//! as in color.rs. The compatible genuine counts are evaluated once.
use std::io::{self, Read};
type Mask = u128;
const LENGTH: usize = 80;
const PITCHES: usize = 16;

fn ap(bits: Mask) -> bool {
    if bits == 0 { return false }
    let later = bits & (bits - 1);
    later == 0 || later & !(bits << (later.trailing_zeros() - bits.trailing_zeros())) == 0
}

struct Query {
    p: u16, covered: u16, g: u16,
    cap: Vec<u16>,
}

struct Profile {
    mask: Mask, value: u32,
    count: [u16; PITCHES], covered: u16,
}

fn color(rows: &[Profile], task: &Query) -> u128 {
    let mut total = 0;
    let mut parts: Vec<Vec<Mask>> = Vec::new();
    for r in rows {
        if r.count[0] < task.p || r.covered < task.covered { continue }
        let g: u16 = task.cap.iter().zip(&r.count[1..]).map(|(x,y)|x.min(y)).sum();
        if g < task.g { continue }
        if let Some(part) = parts.iter_mut().find(|v|v.iter().all(|x| !ap(*x & r.mask))) {
            part.push(r.mask);
        } else {
            parts.push(vec![r.mask]);
            total += r.value as u128;
        }
    }
    total
}

fn main() {
    let mut input = String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut data = input.split_whitespace();
    let mut read = || data.next().unwrap().parse::<usize>().unwrap();
    let n = read();
    let m = read();
    assert!((6..=n).contains(&m) && n < LENGTH);
    let pivot = (n-1)/2;
    let end = (n-1)/(m-1);
    assert!(end <= PITCHES);
    let mut tasks = Vec::new();
    for _ in 0..read() {
        tasks.push(Query {
            p: read().try_into().unwrap(), covered: read().try_into().unwrap(),
            g: read().try_into().unwrap(),
            cap: (1..end).map(|_| read().try_into().unwrap()).collect(),
        });
    }
    let pmin = tasks.iter().map(|t| t.p).min().unwrap();
    let gmin = tasks.iter().map(|t| t.g).min().unwrap();
    let count = read();
    let mut candidates = Vec::new();
    for _ in 0..count {
        let mask: Mask = data.next().unwrap().parse().unwrap();
        let weight: u32 = data.next().unwrap().parse().unwrap();
        assert!(mask & 1 != 0 && weight > 0);
        let span = 128-mask.leading_zeros() as usize;
        if span > n { continue }
        for j in 0..=(n-span).min(pivot) {
            candidates.push((weight, mask << j));
        }
    }
    candidates.sort_unstable_by_key(|&(value,mask)| (std::cmp::Reverse(value),mask));
    // Genuine members have a single residue per pitch. Retain all choices.
    let mut lines = Vec::new();
    for d in 1..=end {
        let mut family = Vec::new();
        for a in 0..d {
            let mut intervals = Vec::new();
            for i in (a..=pivot).step_by(d) {
                let mut b = 0u128;
                for j in (i..n).step_by(d) {
                    b |= 1 << j;
                    if j >= i + (m-1)*d { intervals.push((b,i,j)) }
                }
            }
            family.push(intervals);
        }
        lines.push(family);
    }
    let mut rows: Vec<Vec<Profile>> = (0..=pivot).map(|_| Vec::new()).collect();
    'candidate: for (value,mask) in candidates {
        let lo = mask.trailing_zeros() as usize;
        let hi = (127-mask.leading_zeros() as usize).min(pivot);
        let mut top = [[0u16; PITCHES]; LENGTH];
        let mut covered = [0u16; LENGTH];
        for (d,family) in lines.iter().enumerate() {
            for intervals in family {
                let mut events = [0i16; LENGTH+1];
                let mut empty = [0i16; LENGTH+1];
                for &(b,i,j) in intervals {
                    if ap(mask & b) {
                        events[i] += 1;
                        events[j+1] -= 1;
                    } else if d == 0 && b & mask == 0 {
                        empty[i] += 1;
                        empty[j+1] -= 1;
                    }
                }
                let (mut v, mut u) = (0,0);
                for c in 0..=hi {
                    v += events[c];
                    top[c][d] = top[c][d].max(v as u16);
                    if d == 0 {
                        u += empty[c];
                        covered[c] = (u + v) as u16;
                    }
                }
            }
            if d == 0 && (lo..=hi).all(|c|top[c][0] < pmin) { continue 'candidate }
        }
        for c in lo..=hi {
            if top[c][0] >= pmin && top[c][1..end].iter().sum::<u16>() >= gmin {
                rows[c].push(Profile {mask, value, count:top[c], covered:covered[c]});
            }
        }
    }
    for task in tasks {
        println!("{}", rows.iter().map(|v|color(v, &task)).max().unwrap());
    }
}
