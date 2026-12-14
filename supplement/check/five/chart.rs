//! Upper bounds on simultaneous one-deletion rows. Each query uses a
//! disjunction of necessary conditions on the genuine counts.
use std::io::{self, BufRead};
type Row = u128;
type Flags = Vec<u64>;
const LEN: usize = 20;  // at most (79-1)/4 pitches
type Counts = [u16; LEN];

fn ap(x: Row) -> bool {
    if x == 0 {return false}
    let rest = x & (x-1);
    rest == 0 || x & (x << (rest.trailing_zeros()-x.trailing_zeros())) == rest
}

fn clear(bits: &mut [u64], i: usize) { bits[i/64] &= !(1 << (i%64)) }

#[derive(Clone, Copy)]
struct Range { first: usize, last: usize, lo: u64, hi: u64 }
impl Range {
    // Counts on the half-open interval [i,j).
    fn new(i: usize, j: usize) -> Self {
        assert!(i < j);
        Self { first:i/64, last:(j-1)/64, lo:u64::MAX << (i%64),
               hi:u64::MAX >> (63-(j-1)%64) }
    }
    #[inline]
    fn count(&self, x: &[u64], y: &[u64]) -> u16 {
        let (i,j) = (self.first,self.last);
        let a = x[i] & y[i] & self.lo;
        if i == j {return (a & self.hi).count_ones() as u16}
        let mut z = a.count_ones() + (x[j] & y[j] & self.hi).count_ones();
        for t in i+1..j {z += (x[t] & y[t]).count_ones()}
        z as u16
    }
}

struct Vertex {
    mask: Row,
    key: (usize,usize),
    genuine: Flags,
    covered: Flags,
}

struct Board {
    n: usize, m: usize, c: usize,
    intervals: Vec<Row>,
    lines: Vec<Vec<(usize,Range)>>,
    ordinary: Range,
    vertices: Vec<Vertex>,
}

impl Board {
    fn build(n: usize, m: usize, c: usize) -> Self {
        assert!(5 <= m && m <= n && c < n && n <= 79 && 2*m <= n);
        let mut intervals = vec![];
        let mut lines = vec![];
        // List every eligible genuine AP. Keep consecutive bit ranges
        // for each pitch and residue. Pitch one always comes first.
        for d in 1..=(n-1)/(m-1) {
            let mut pitch = vec![];
            for r in 0..d {
                let l = intervals.len();
                for a in (r..=c).step_by(d) {
                    let mut run = 0;
                    for b in (a..n).step_by(d) {
                        run |= 1 << b;
                        if b >= c && b-a >= (m-1)*d {intervals.push(run)}
                    }
                }
                if l < intervals.len() {
                    pitch.push((r, Range::new(l,intervals.len())));
                }
            }
            lines.push(pitch);
        }
        assert!(lines.len() <= LEN);
        let ordinary = lines[0][0].1;
        let mut board = Self {n,m,c,intervals,lines,ordinary,vertices:vec![]};
        // A one-deletion row has its unique longest AP and one extra
        // site. The sort order is deterministic and immaterial to validity.
        for d in 1..=(n-1)/(m-2) {
            for a in 0..n-(m-2)*d {
                let mut run = 0;
                for b in (a..n).step_by(d) {
                    run |= 1 << b;
                    if b-a < (m-2)*d {continue}
                    for x in 0..n {
                        let row = run | (1 << x);
                        if row != run && !ap(row) && a.min(x) <= c && b.max(x) >= c {
                            board.add(row,(d,x));
                        }
                    }
                }
            }
        }
        board.vertices.sort_by_key(|v| v.key);
        board
    }

    fn add(&mut self, mask: Row, key: (usize,usize)) {
        let mut genuine = vec![u64::MAX; self.intervals.len().div_ceil(64)];
        let mut covered = vec![u64::MAX; self.ordinary.last+1];
        for (i, &b) in self.intervals.iter().enumerate() {
            let trace = b & mask;
            if !ap(trace) {
                clear(&mut genuine,i);
                if trace != 0 && i/64 < covered.len() {clear(&mut covered,i)}
            }
        }
        self.vertices.push(Vertex {mask,key,genuine,covered});
    }
}

struct State { low:u16, area:u16, nonunit:u16, ceilings:Counts }
struct Query {
    ordinary: Range,
    allowed: Vec<Vec<Range>>,
    states: Vec<State>,
    // At most one owner per AP5 among crooked size-six rows, if requested.
    simple: bool,
}

struct Active<'a> {
    v: &'a Vertex,
    filtered: Flags,
    g: u16,
}
impl Query {
    fn new(b: &Board,z: usize,states: Vec<State>,simple: bool) -> Self {
        // z=6 is an optional relaxation of the six phase choices.
        assert!(z <= 6);
        let mut allowed = vec![];
        for d in 2..=b.lines.len() {
            let q = if 6%d == 0 {d} else if d%6 == 0 {6}
                    else if d%3 == 0 {3} else if d%2 == 0 {2} else {1};
            let lines = b.lines[d-1].iter().filter_map(|&(r,line)|
                if z == 6 || z%q == r%q {Some(line)} else {None}).collect();
            allowed.push(lines);
        }
        Self {ordinary:b.ordinary,allowed,states,simple}
    }

    fn counts(&self, x:&[u64], y:&[u64]) -> Counts {
        let mut a = [0; LEN];
        for (i,lines) in self.allowed.iter().enumerate() {
            for line in lines {a[i] = a[i].max(line.count(x,y))}
        }
        a
    }

    #[inline]
    fn possible(&self, p:u16, area:u16, a:&Counts, sum:u16) -> bool {
        self.states.iter().any(|s| p >= s.low && area >= s.area &&
            sum >= s.nonunit && a.iter().zip(&s.ceilings).map(|(i,j)| i.min(j))
                .sum::<u16>() >= s.nonunit)
    }

    fn vertices<'a>(&self, b:&'a Board,k:usize,s:usize,h:Row) -> Vec<Active<'a>> {
        let mut select = vec![u64::MAX; b.intervals.len().div_ceil(64)];
        for (i,&a) in b.intervals.iter().enumerate() {
            if a & h == 0 && (a.count_ones() as usize) < s {clear(&mut select,i)}
        }
        let low = self.states.iter().map(|t| t.low).min().unwrap();
        let mut active = vec![];
        for v in &b.vertices {
            let length = v.mask.count_ones() as usize;
            if length < k || (length < s && v.mask & h == 0) {continue}
            let p = self.ordinary.count(&v.genuine,&select);
            if p < low {continue}
            let area = self.ordinary.count(&v.covered,&v.covered);
            let a = self.counts(&v.genuine,&select);
            let g = a.iter().sum();
            if self.possible(p,area,&a,g) {
                let filtered = v.genuine.iter().zip(&select).map(|(x,y)| x & y).collect();
                active.push(Active {v,filtered,g});
            }
        }
        active
    }

    #[inline]
    fn edge(&self,x:&Active,y:&Active) -> bool {
        let shared = x.v.mask & y.v.mask;
        if !ap(shared) {return false}
        if self.simple && shared.count_ones() == 5 &&
           x.v.mask.count_ones() == 6 && y.v.mask.count_ones() == 6 {return false}
        let p = self.ordinary.count(&x.filtered,&y.filtered);
        let g = x.g.min(y.g);
        let area = self.ordinary.count(&x.v.covered,&y.v.covered);
        if !self.states.iter().any(|s| p>=s.low && area>=s.area && g>=s.nonunit) {
            return false
        }
        let a = self.counts(&x.filtered,&y.filtered);
        self.possible(p,area,&a,g)
    }

    fn bound(&self,v:&[Active],tries:usize) -> usize {
        let mut groups: Vec<Vec<usize>> = vec![];
        let edge = |i:usize,j:usize| self.edge(&v[i],&v[j]);
        let fit = |i:usize,skip:usize,groups:&[Vec<usize>]| {
            groups.iter().enumerate().find(|(h,b)|
                *h != skip && !b.iter().any(|&r|edge(i,r))).map(|(j,_)| j)
        };
        let mut recent: Vec<usize> = vec![];
        for i in 0..v.len() {
            if i == 0 || v[i].v.key != v[i-1].v.key {recent.clear()}
            if let Some(&j) = recent.iter().find(|&&h|
                !groups[h].iter().any(|&r|edge(i,r))) {
                groups[j].push(i);
                continue
            }
            if let Some(j) = fit(i,usize::MAX,&groups) {
                groups[j].push(i);
                recent.push(j);
                continue
            }
            // Optionally move a few blocking vertices to distinct
            // compatible groups before opening another group.
            let mut opened = true;
            if tries > 0 {
                let mut tested = 0;
                'retry:for j in (0..groups.len()).rev() {
                    let mut blocks = vec![];
                    for (slot,&a) in groups[j].iter().enumerate() {
                        if edge(i,a) {
                            if blocks.len() >= tries {continue 'retry}
                            blocks.push((slot,a));
                        }
                    }
                    tested += 1;
                    if tested > 8*tries {break}
                    let mut moves = vec![];
                    for &(_,a) in &blocks {
                        if let Some(k) = fit(a,j,&groups) {
                            if moves.contains(&k) {continue 'retry}
                            moves.push(k)
                        } else {continue 'retry}
                    }
                    for ((slot,a),k) in blocks.into_iter().zip(moves).rev() {
                        groups[j].swap_remove(slot);
                        groups[k].push(a);
                    }
                    groups[j].push(i);
                    opened = false;
                    break
                }
            }
            if opened {groups.push(vec![i])}
        }
        groups.len()
    }
}

fn main() {
    let mut last: Option<Board> = None;
    for line in io::stdin().lock().lines() {
        let data = line.unwrap();
        let mut raw = data.split_whitespace();
        let mut arg = || raw.next().unwrap().parse::<usize>().unwrap();
        let (n,m,k,c,z,s,tries,simple) =
            (arg(),arg(),arg(),arg(),arg(),arg(),arg(),arg());
        let h = raw.next().unwrap().parse::<u128>().unwrap();
        assert!(m <= k && k <= n && s <= n && tries <= 8 && simple <= 1);
        if !last.as_ref().is_some_and(|b| (b.n,b.m,b.c)==(n,m,c)) {
            last = Some(Board::build(n,m,c));
        }
        let b = last.as_ref().unwrap();
        let mut states = vec![];
        let mut count = || raw.next().unwrap().parse::<u16>().unwrap();
        for _ in 0..count() {
            let mut u = State {low:count(), area:count(), nonunit:count(),
                               ceilings:[0;LEN]};
            for value in &mut u.ceilings[..b.lines.len()-1] {*value = count()}
            states.push(u);
        }
        assert!(!states.is_empty() && raw.next().is_none());
        let q = Query::new(b,z,states,simple==1);
        let vertices = q.vertices(b,k,s,h);
        println!("{}",q.bound(&vertices,tries));
    }
}
