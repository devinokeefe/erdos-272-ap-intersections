// Two subset sums. The alternate 'edges' mode checks streamed cliques.
use std::io::{self, Read, Write};

fn gcd(a: usize, b: usize) -> usize {
    if b == 0 {
        a
    } else {
        gcd(b, a % b)
    }
}
fn tally<W: Write>(n: usize, h: usize, lim: i16, w: &mut W) -> io::Result<()> {
    let single = h < n;
    let m = n - (single as usize);
    let z = 1usize << h;
    let low = z - 1;
    let remove = |r: usize| {
        if single {
            (r & low) | ((r >> 1) & !low)
        } else {
            r
        }
    };
    let mut cost = vec![0i16; 1 << m];
    for a in 0..n {
        for b in a + 1..n {
            for c in b + 1..n {
                let triple = (1 << a) | (1 << b) | (1 << c);
                if single && triple & z == 0 {
                    continue;
                }
                let d = gcd(b - a, c - b);
                let hull = (a..=c).step_by(d).map(|i| 1usize << i).sum();
                cost[remove(triple)] += 1;
                cost[remove(hull)] -= 1;
            }
        }
    }
    for j in 0..m {
        for pair in cost.chunks_exact_mut(2 << j) {
            let (left, right) = pair.split_at_mut(1 << j);
            for (a, b) in left.iter().zip(right) {
                *b += a;
            }
        }
    }

    for (r, q) in cost.into_iter().enumerate() {
        assert!(q >= 0);
        if q >= lim || r.count_ones() < 3 {
            continue;
        }
        let s = if single {
            (r & low) | z | ((r & !low) << 1)
        } else {
            r
        };
        let encoded = (s as u32) | ((q as u32) << n);
        w.write_all(&encoded.to_le_bytes())?;
    }
    w.write_all(&0u32.to_le_bytes())
}
fn word(input: &mut impl Read) -> io::Result<usize> {
    let mut b = [0u8; 4];
    input.read_exact(&mut b)?;
    Ok(u32::from_le_bytes(b) as usize)
}

// A compressed clique starts with a list of row indices and possibly a
// hull. Complete it greedily in the specified row order. This is only
// decompression. All pairs in the result are subsequently checked.
fn complete(input: &mut impl Read, legal: &[bool]) -> io::Result<()> {
    let n = word(input)?;
    let count = word(input)?;
    let rows = (0..n)
        .map(|_| word(input))
        .collect::<io::Result<Vec<_>>>()?;
    let blocks = (n + 63) / 64;
    let mut exclude = vec![vec![0u64; blocks]; n];
    for (i, &r) in rows.iter().enumerate() {
        for (j, &s) in rows[..=i].iter().enumerate() {
            if i == j || legal[r & s] {
                exclude[i][j / 64] |= 1 << (j % 64);
                exclude[j][i / 64] |= 1 << (i % 64);
            }
        }
    }
    let mut out = Vec::new();
    for _ in 0..count {
        let h = word(input)?;
        let mut eligible = vec![!0u64; blocks];
        for _ in 0..word(input)? {
            let j = word(input)?;
            for (a, b) in eligible.iter_mut().zip(&exclude[j]) {
                *a &= !b;
            }
        }
        let mut extra = Vec::new();
        for k in 0..blocks {
            while eligible[k] != 0 {
                let i = k * 64 + eligible[k].trailing_zeros() as usize;
                if i >= n {
                    break;
                }
                eligible[k] &= eligible[k] - 1;
                let r = rows[i];
                if h != 0 && (h & r == 0 || legal[h & r]) {
                    continue;
                }
                extra.push(r);
                for (a, b) in eligible[k..].iter_mut().zip(&exclude[i][k..]) {
                    *a &= !b;
                }
            }
        }
        out.push(extra.len());
        out.extend(extra);
    }
    let mut output = io::BufWriter::new(io::stdout().lock());
    assert!(out.len() <= u32::MAX as usize);
    output.write_all(&(out.len() as u32).to_le_bytes())?;
    for mask in out {
        output.write_all(&(mask as u32).to_le_bytes())?;
    }
    output.flush()
}

// Empty intersections are forbidden, as are non-AP intersections.
// Packets [length, masks ...] request a clique check. A length of
// u32::MAX instead requests decompression. Zero and EOF end the stream.
fn edges(n: usize) -> io::Result<()> {
    let mut legal = vec![false; 1 << n];
    for a in 0..n {
        for d in 1..n {
            let mut ap = 0;
            for i in (a..n).step_by(d) {
                ap |= 1 << i;
                legal[ap] = true;
            }
        }
    }
    let mut input = io::BufReader::new(io::stdin().lock());
    let mut group = Vec::new();
    let mut word = [0u8; 4];
    loop {
        input.read_exact(&mut word)?;
        let count = u32::from_le_bytes(word);
        if count == 0 {
            break;
        }
        if count == u32::MAX {
            complete(&mut input, &legal)?;
            continue;
        }
        group.clear();
        for _ in 0..count {
            input.read_exact(&mut word)?;
            let r = u32::from_le_bytes(word) as usize;
            assert!(r > 0 && r < (1 << n));
            for &s in &group {
                assert!(r != s && !legal[r & s]);
            }
            group.push(r);
        }
    }
    assert_eq!(input.read(&mut word)?, 0);
    Ok(())
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let n: usize = args.next().unwrap().parse().unwrap();
    assert!((20..=27).contains(&n));
    let kind = args.next().unwrap();
    if kind == "edges" {
        return edges(n);
    }
    let lim: i16 = args.next().unwrap().parse().unwrap();
    assert!(lim > 0 && lim <= 32);
    let mut out = io::BufWriter::new(io::stdout().lock());
    match kind.as_str() {
        "all" => tally(n, n, lim, &mut out)?,
        "anchor" => {
            for h in 0..=(n - 1) / 2 {
                tally(n, h, lim, &mut out)?;
            }
        }
        _ => panic!("Unknown census"),
    }
    out.flush()
}
