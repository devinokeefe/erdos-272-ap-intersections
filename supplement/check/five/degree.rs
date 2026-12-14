//! Degree-list inequality for 105 quintuples on 36 sites.
//! All products, including the scale 10^6, are signed 64-bit integers.
const H: i64 = 105;
const LIMIT: [i64; 7] = [12, 16, 23, 27, 19, 19, 23];

fn sq(x: i64) -> i64 {
    x.max(0) * x.max(0)
}

fn test(q: [i64; 5]) -> [i64; 7] {
    let [a, b, c, y, z] = q;
    let s = q.iter().sum::<i64>();
    let products = [a*b, a*c, a*y, a*z, b*c, b*y, b*z, c*y, c*z, y*z];
    let sum = products.iter().sum::<i64>();
    let constant = 1_000_000 * (q.iter().map(|d| d*d*d).sum::<i64>() - H*s*s);
    let mut best = [i64::MIN; 7];
    // lo / 1000 <= sqrt(k / 8) <= hi / 1000
    for (k, lo, hi) in [(4,707,708), (5,790,791), (6,866,867), (7,935,936),
                        (8,1000,1000), (10,1118,1119), (12,1224,1225)] {
        assert!(8*lo*lo <= k*1_000_000 && 8*hi*hi >= k*1_000_000);
        let slope = 250_000 * k * s * s;
        let mut value = constant + 4000 * lo * s * sum;
        value += 2 * products.iter().map(|w| sq(1000*w - 17*hi*s)).sum::<i64>() / 17;
        value += 2 * products.iter().map(|w| sq(lo*s - 1000*w)).sum::<i64>();

        // Improvement at an assigned pair. Use the cheaper product list.
        let extra = |w: i64| 2*sq(5*lo*s - 1000*w) / 5 - 2*sq(lo*s - 1000*w);
        let three = extra(c*b) + (extra(c*y) + extra(b*z)).min(extra(c*z) + extra(b*y));
        let four = extra(b*y) + extra(b*z)
                 + (extra(c*z) + extra(c*y)).min(extra(y*z) + extra(b*c));
        for i in 0..7 {
            let fee = match i {
                4 => extra(b*c) + extra(b*y),
                1 | 3 | 6 => four,
                _ => three,
            };
            let bound = value + fee - slope * (s - H + 6 + LIMIT[i]);
            best[i] = best[i].max(bound.div_euclid(1_000_000));
        }
    }
    best
}

fn main() {
    let mut minima = [i64::MAX; 7];
    let mut count = 0;
    for a in 1..=67 {
        for b in 1..=a {
            for c in 1..=b {
                for y in 1..=c {
                    for z in 1..=y {
                        let s = a + b + c + y + z;
                        if s < H + 4 - LIMIT[3] || s > H - 6 + 170 {
                            continue;
                        }
                        count += 1;
                        let costs = test([a,b,c,y,z]);
                        for i in 0..7 {
                            minima[i] = minima[i].min(costs[i]);
                        }
                    }
                }
            }
        }
    }
    let [a, b, c, g, two, small, both] = minima;
    let base = H*a - 17*(a-b);
    let loss = (a-c).max(b-g);
    let reduction = (a-small).max(b-both);
    assert!(a >= b && loss >= a-two && two <= a);
    assert!(loss >= reduction && reduction >= 0);
    // One high triple, or at least two. At most three rows can
    // contain a pair of high triples in the second case.
    let pooled = base - (8*loss + 8*(a-two)).max(3*loss + 14*reduction);
    assert!(count > 0 && pooled > 0);
    println!("Degree lists {count}, bounds {minima:?}, pooled {pooled}");
}
