//! Terminal ordinary-free and ordinary-positive layouts are handled together.
//! All graph vertices encode actual literals or private intrinsic triples.
use super::*;
use std::cmp::Reverse;
fn witnesses(kind: usize, x: [u32; 6]) -> [u32; 3] {
    let [a, b, c, d, e, f] = x.map(mark);
    if kind == 0 {
        [a | b | d, a | c | e, b | c | f]
    } else {
        [a | b | c, a | b | d, c | d | e]
    }
}
struct Tables {
    ap: Vec<bool>,
    closed: HashMap<u32, Vec<u32>>,
}
impl Tables {
    fn new() -> Self {
        let mut ap = vec![false; 1 << N];
        for a in 0..N {
            for d in 1..N {
                let mut q = 0;
                for t in (a..N).step_by(d as usize) {
                    q |= mark(t);
                    ap[q as usize] = true;
                }
            }
        }
        let mut closed = HashMap::new();
        for a in 0..N {
            for b in a + 1..N {
                let p = mark(a) | mark(b);
                let mut unions = vec![p];
                for j in 0..N {
                    if p & mark(j) != 0 {
                        continue;
                    }
                    let h = hull(p | mark(j));
                    let old = unions.len();
                    for i in 0..old {
                        unions.push(unions[i] | h);
                    }
                    unions.sort_unstable();
                    unions.dedup();
                }
                closed.insert(p, unions);
            }
        }
        Tables { ap, closed }
    }

    fn graph(&self, kind: usize, x: [u32; 6], pivot: u32, choice: usize) -> (Vec<u32>, Vec<u32>) {
        let ws = witnesses(kind, x);
        let supp = ws[0] | ws[1] | ws[2];
        let mut anchors = self
            .closed
            .keys()
            .copied()
            .filter(|&p| p & !supp == 0 && ws.iter().all(|&w| p & w != 0))
            .collect::<Vec<_>>();
        if kind == 0 {
            let singles = ws[0] ^ ws[1] ^ ws[2];
            let p = singles ^ mark(x[3 + choice]);
            anchors.push(p);
        }
        assert_eq!(anchors.len(), 7);
        let mut tokens = Vec::new();
        let mut q = Vec::new();
        for p in anchors {
            for j in 0..N {
                let t = p | mark(j);
                if !self.ap[t as usize] && !ws.contains(&t) {
                    tokens.push(t);
                }
            }
            for &r in &self.closed[&p] {
                if r.count_ones() < 3 || left(r) > pivot || right(r) < pivot || ws.contains(&r) {
                    continue;
                }
                if ws.iter().all(|&w| self.ap[(r & w) as usize]) {
                    q.push(r);
                }
            }
        }
        tokens.sort_unstable();
        tokens.dedup();
        q.sort_unstable();
        q.dedup();
        let generators = tokens.iter().map(|&t| (t, hull(t))).collect::<Vec<_>>();
        q.retain(|&r| generators.iter().all(|&(t, h)| t & !r != 0 || h & !r == 0));
        (tokens, q)
    }

    fn color(&self, order: &[u32], q: &[u32]) -> usize {
        let n = order.len();
        let mut ranks = q
            .iter()
            .map(|&r| {
                let d = q.iter().filter(|&&s| self.ap[(r & s) as usize]).count();
                let k = order.iter().filter(|&&t| t & !r == 0).count();
                (d + n - k, r)
            })
            .collect::<Vec<_>>();
        ranks.sort_unstable_by_key(|&x| Reverse(x));
        let mut colors = vec![Vec::<u32>::new(); n];
        for (_, r) in ranks {
            let i = colors.iter().enumerate().position(|(i, ls)| {
                (i >= n || order[i] & !r == 0) && ls.iter().all(|&s| !self.ap[(r & s) as usize])
            });
            if let Some(j) = i {
                colors[j].push(r);
            } else {
                colors.push(vec![r]);
            }
        }
        assert_eq!(colors.iter().map(|x| x.len()).sum::<usize>(), q.len());
        for (i, ls) in colors.iter().enumerate() {
            for (j, &r) in ls.iter().enumerate() {
                assert!(i >= n || order[i] & !r == 0);
                assert!(ls[..j].iter().all(|&s| !self.ap[(s & r) as usize]));
            }
        }
        3 + colors.len()
    }
}

fn physical(tables: &Tables, held: &[u32], p: u32) -> usize {
    let mut masks = (1..=ALL)
        .filter(|&v| {
            v.count_ones() >= 3
                && left(v) <= p
                && right(v) >= p
                && !held.contains(&v)
                && held.iter().all(|&w| tables.ap[(v & w) as usize])
        })
        .collect::<Vec<_>>();
    let goal = (STRICT as usize) - 1 - held.len();
    for k in 0..5 {
        match k {
            0 | 1 => masks.reverse(),
            2 => masks.sort_unstable_by_key(|&x| (x.count_ones(), Reverse(x))),
            3 => masks.sort_unstable_by_key(|&x| Reverse((x.count_ones(), x))),
            _ => masks.sort_unstable_by_key(|&x| (right(x) - left(x), Reverse(x))),
        }
        let mut groups = Vec::<Vec<u32>>::new();
        for &x in &masks {
            if let Some(g) = groups
                .iter_mut()
                .find(|g| g.iter().all(|&y| !tables.ap[(x & y) as usize]))
            {
                g.push(x);
            } else {
                groups.push(vec![x]);
                if groups.len() > goal {
                    break;
                }
            }
        }
        if groups.len() <= goal {
            assert_eq!(groups.iter().map(Vec::len).sum::<usize>(), masks.len());
            for group in &groups {
                for (j, &r) in group.iter().enumerate() {
                    assert!(group[..j].iter().all(|&s| !tables.ap[(s & r) as usize]));
                }
            }
            return groups.len() + held.len();
        }
    }
    STRICT as usize
}
pub fn finish(tail: &[(usize, [u32; 6], u32)]) {
    let tables = Tables::new();
    let mut count = [0; 4];
    let mut peak = 0;
    for &(k, x, mut pivots) in tail {
        while pivots != 0 {
            let y = left(pivots);
            pivots &= pivots - 1;
            let mut best = usize::MAX;
            let mut method = 3;
            for i in 0..if k == 0 { 3 } else { 1 } {
                let (ts, qs) = tables.graph(k, x, y, i);
                best = min(best, tables.color(&ts, &qs));
                if best <= ((STRICT - 1) as usize) {
                    method = i;
                    break;
                }
            }
            if method == 3 {
                best = physical(&tables, &witnesses(k, x), y);
            }
            count[method] += 1;
            peak = max(peak, best);
            if best > ((STRICT - 1) as usize) {
                eprintln!("gap {} {:?} {} => {}", k, x, y, best);
            }
        }
    }
    eprintln!("graph {:?}, largest {}", count, peak);
    assert!(peak <= ((STRICT - 1) as usize));
}

pub fn tetra() {
    let t = Tables::new();
    let mut count = 0;
    let mut direct = 0;
    let mut mx = 0;
    for q in 1..=ALL {
        if q.count_ones() != 4 || q > q.reverse_bits() >> (32 - N) {
            continue;
        }
        count += 1;
        let held = (0..N)
            .filter(|i| q & mark(*i) != 0)
            .map(|i| q ^ mark(i))
            .collect::<Vec<_>>();
        let mut ts = Vec::new();
        let mut literals = Vec::new();
        for (&p, unions) in &t.closed {
            if p & !q != 0 {
                continue;
            }
            for i in 0..N {
                let v = p | mark(i);
                if !t.ap[v as usize] && !held.contains(&v) {
                    ts.push(v)
                }
            }
            literals.extend(unions.iter().copied().filter(|&r| {
                r.count_ones() >= 3
                    && !held.contains(&r)
                    && held.iter().all(|&w| t.ap[(r & w) as usize])
            }));
        }
        ts.sort_unstable();
        ts.dedup();
        literals.sort_unstable();
        literals.dedup();
        let generators = ts.iter().copied().map(|s| (s, hull(s))).collect::<Vec<_>>();
        literals.retain(|&r| generators.iter().all(|&(s, h)| s & !r != 0 || h & !r == 0));
        let mut best = t.color(&ts, &literals) + 1;
        if best >= STRICT as usize {
            best = 0;
            for z in held.iter().map(|&w| left(w)).max().unwrap()
                ..=held.iter().map(|&w| right(w)).min().unwrap()
            {
                let rows = literals
                    .iter()
                    .copied()
                    .filter(|&w| left(w) <= z && right(w) >= z)
                    .collect::<Vec<_>>();
                let mut v = t.color(&ts, &rows) + 1;
                if v >= STRICT as usize {
                    direct += 1;
                    v = physical(&t, &held, z);
                    if v >= STRICT as usize {
                        eprintln!("tetra gap {q} {z}");
                    }
                }
                best = best.max(v);
            }
        }
        mx = mx.max(best);
    }
    eprintln!("n={N} tetra reps={count} literal checks={direct} upper={mx}");
    assert!(mx < STRICT as usize);
}
