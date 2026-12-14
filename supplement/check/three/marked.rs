// Candidate lists for a single deletion leaving an AP through a slot.
// AP and site membership masks use the low n bits. Separate masks over
// all genuine candidates use as many words as necessary.
type Set = u64;
fn gcd_phase(mut a: usize, mut b: usize) -> usize {
    while b > 0 {
        (a, b) = (b, a % b);
    }
    a
}
fn pts(mut w: Set) -> impl Iterator<Item = usize> {
    std::iter::from_fn(move || {
        if w == 0 {
            None
        } else {
            let x = w.trailing_zeros() as usize;
            w &= w - 1;
            Some(x)
        }
    })
}
fn ap(w: Set) -> bool {
    if w == 0 {
        return false;
    }
    let b = w & (w - 1);
    if b == 0 {
        return true;
    }
    let d = b.trailing_zeros() - w.trailing_zeros();
    b & (w << d) == b
}
fn hit(w: Set, c: usize) -> bool {
    w.trailing_zeros() as usize <= c && w >> c != 0
}
type Mask = Vec<u64>;
fn put(w: &mut Mask, i: usize) {
    w[i / 64] |= 1 << (i % 64);
}
fn clear(w: &mut Mask, i: usize) {
    w[i / 64] &= !(1 << (i % 64));
}
#[derive(Copy, Clone)]
struct Line {
    res: usize,
    lo: usize,
    hi: usize,
}
impl Line {
    #[inline(always)]
    fn count(&self, a: &[u64], b: &[u64]) -> usize {
        let mut left = self.lo;
        let mut total = 0;
        while left < self.hi {
            let i = left / 64;
            let val = a[i] & b[i] & (!0u64 << (left % 64));
            if self.hi / 64 == i {
                return total + (val & ((1 << (self.hi % 64)) - 1)).count_ones() as usize;
            }
            total += val.count_ones() as usize;
            left = (i + 1) * 64;
        }
        total
    }
}
#[derive(Clone, Debug)]
struct Mark {
    core: Set,
    z: usize,
    at: usize,
}
struct Board {
    n: usize,
    total: usize,
    rows: Vec<Set>,
    lines: Vec<Line>,
    ends: Vec<usize>,
    marks: Vec<Mark>,
    rights: Vec<u64>,
    fits: Vec<Mask>,
}
fn aps(n: usize) -> impl Iterator<Item = (usize, usize, Set)> {
    (1..=(n - 1) / 2).flat_map(move |d| {
        (0..d).flat_map(move |b| {
            (b..n).step_by(d).flat_map(move |x| {
                let mut w = 0;
                (x..n).step_by(d).enumerate().filter_map(move |(i, y)| {
                    w |= 1 << y;
                    (i >= 2).then_some((d, b, w))
                })
            })
        })
    })
}
impl Board {
    fn new(n: usize) -> Self {
        assert!(n <= 63);
        let mut lines = vec![];
        let mut rows = vec![];
        let mut ends = vec![0];
        let mut last = (0, 0);
        for (d, b, w) in aps(n).filter(|(_, _, w)| w.count_ones() >= 4) {
            if (d, b) != last {
                if last.0 != d {
                    ends.push(lines.len());
                }
                last = (d, b);
                lines.push(Line {
                    res: b,
                    lo: rows.len(),
                    hi: rows.len(),
                });
            }
            rows.push(w);
            lines.last_mut().unwrap().hi += 1;
        }
        ends.push(lines.len());
        let total = rows.len().div_ceil(64);
        let mut through = vec![vec![0; total]; n];
        for (i, &row) in rows.iter().enumerate() {
            for u in pts(row) {
                put(&mut through[u], i);
            }
        }
        let mut marks = vec![];
        let mut rights = vec![];
        let board = (1u64 << n) - 1;
        for (_, _, core) in aps(n) {
            // For every candidate progression w, find the possible
            // extra sites z in a crooked owner core U {z}. A trace
            // of size 0 needs z, a singleton permits any z, and a
            // longer trace requires z outside w or a valid extension.
            let mut any = vec![0; total];
            let mut off = vec![0; total];
            let mut on = vec![0; total];
            let mut special = vec![vec![0; total]; n];
            for (i, &w) in rows.iter().enumerate() {
                let q = w & core;
                match q.count_ones() {
                    0 => put(&mut on, i),
                    1 => put(&mut any, i),
                    k => {
                        put(&mut off, i);
                        let a = q.trailing_zeros() as usize;
                        let b = (q & (q - 1)).trailing_zeros() as usize;
                        let d = b - a;
                        let t = a + k as usize * d;
                        if a >= d {
                            put(&mut special[a - d], i);
                        }
                        if t < n {
                            put(&mut special[t], i);
                        }
                        if k == 2 && d % 2 == 0 {
                            put(&mut special[a + d / 2], i);
                        }
                    }
                }
            }
            for z in pts(board ^ core) {
                if ap(core | (1 << z)) {
                    continue;
                }
                marks.push(Mark {
                    core,
                    z,
                    at: rights.len(),
                });
                for i in 0..total {
                    rights.push(
                        any[i]
                            | (off[i] & !through[z][i])
                            | (on[i] & through[z][i])
                            | special[z][i],
                    );
                }
            }
        }
        let mut fits = vec![vec![0; total]; rows.len()];
        for (i, &w) in rows.iter().enumerate() {
            for z in pts(w) {
                for j in 0..total {
                    fits[i][j] |= through[z][j];
                }
            }
        }
        Self {
            n,
            total,
            rows,
            lines,
            ends,
            marks,
            rights,
            fits,
        }
    }
    fn genuine(&self, c: usize, h: usize, s: usize) -> Mask {
        let mut out = vec![0; self.total];
        for (i, &w) in self.rows.iter().enumerate() {
            if hit(w, c) && (w >> h & 1 != 0 || w.count_ones() as usize >= s) {
                put(&mut out, i);
            }
        }
        out
    }
    fn ordinary(&self, allowed: &[u64], valid: &[u64]) -> usize {
        self.lines[0].count(allowed, valid)
    }
    fn other(&self, allowed: &[u64], valid: &[u64]) -> usize {
        let mut out = [0; PHASES];
        for d in 2..self.ends.len() - 1 {
            let m = gcd_phase(d, PHASES);
            let mut hi = [0; PHASES];
            for l in &self.lines[self.ends[d]..self.ends[d + 1]] {
                let j = l.res % m;
                hi[j] = max(hi[j], l.count(allowed, valid));
            }
            for i in 0..PHASES {
                out[i] += hi[i % m];
            }
        }
        *out.iter().max().unwrap()
    }
    fn valid(&self, m: &Mark) -> &[u64] {
        &self.rights[m.at..m.at + self.total]
    }
}
impl Board {
    // Compatibility among genuine candidates requires only overlap.
    // Deletions take effect immediately and never restore a row.
    fn sieve(&self, active: &mut Mask, p: usize, g: usize) -> bool {
        let mut repeat = true;
        while repeat {
            if self.ordinary(active, active) < p || self.other(active, active) < g {
                return false;
            }
            repeat = false;
            for i in 0..active.len() {
                for k in pts(active[i]) {
                    let t = 64 * i + k;
                    let a = &self.fits[t];
                    if (p > 0 && self.ordinary(active, a) < p)
                        || (g > 0 && self.other(active, a) < g)
                    {
                        clear(active, t);
                        repeat = true;
                    }
                }
            }
        }
        true
    }
    fn marks(
        &self,
        indices: &[usize],
        active: &Mask,
        c: usize,
        h: usize,
        min_g: &[usize],
    ) -> Vec<Offer> {
        let mut offers = vec![];
        for &i in indices {
            let m = &self.marks[i];
            if m.z == h || !hit(m.core | (1 << m.z), c) {
                continue;
            }
            let valid = self.valid(m);
            let p = self.ordinary(active, valid);
            if min_g[p] == usize::MAX {
                continue;
            }
            let g = self.other(active, valid);
            if g >= min_g[p] {
                offers.push(Offer { i, p, g });
            }
        }
        offers
    }
}
#[derive(Copy, Clone, Debug)]
struct Offer {
    i: usize,
    p: usize,
    g: usize,
}
fn needed(n: usize, cases: &[Case]) -> Vec<usize> {
    let mut out = vec![usize::MAX; n * n];
    for &case in cases {
        let p = case.p as usize;
        out[p] = min(out[p], case.g as usize);
    }
    for i in 1..out.len() {
        out[i] = min(out[i - 1], out[i]);
    }
    out
}
fn premium(d: usize) -> I {
    match d {
        6 | 12 | 18 | 24 => 3,
        10 | 20 | 36 | 42 => 1,
        30 => 7,
        _ => 0,
    }
}
/// For decreasing ordinary floors p, keep every possible pair and
/// deletion label. The entry counts eligible labels at each g.
struct Table {
    n: usize,
    h: usize,
    s: usize,
    cut: usize,
    len: usize,
    gmax: usize,
    best: Vec<u16>,
    count: Vec<u8>,
    rows: Vec<Vec<I>>,
}
impl Table {
    fn new(n: usize, h: usize, s: usize, cut: usize, gmax: usize) -> Self {
        let len = 2 * n * n + (cut - 3) * n;
        assert!(gmax < 65535);
        Self {
            n,
            h,
            s,
            cut,
            len,
            gmax,
            best: vec![0; len * n],
            count: vec![0; len * (gmax + 1)],
            rows: vec![vec![0; n]; n],
        }
    }
    // best is one plus the largest eligible nonunit threshold for
    // (slot, z), or zero if z has not appeared. Count each z once.
    fn add(&mut self, slot: usize, z: usize, g: usize) {
        let top = min(g, self.gmax) + 1;
        let val = &mut self.best[slot * self.n + z];
        if (*val as usize) < top {
            for i in *val as usize..top {
                self.count[i * self.len + slot] += 1;
            }
            *val = top as u16;
        }
    }
    fn update(&mut self, b: &Board, offer: &Offer) {
        let m = &b.marks[offer.i];
        let n = self.n;
        let k = m.core.count_ones() as usize + 1;
        let g = offer.g;
        if m.core >> self.h & 1 != 0 {
            for x in pts(m.core ^ (1 << self.h)) {
                for t in 4..=min(k, self.cut) {
                    self.add(2 * n * n + (t - 4) * n + x, m.z, g);
                }
            }
        } else if k >= self.s {
            let mut w = m.core;
            while w != 0 {
                let x = w.trailing_zeros() as usize;
                w &= w - 1;
                for y in pts(w) {
                    let i = x * n + y;
                    self.add(i, m.z, g);
                    if k > self.s {
                        self.add(n * n + i, m.z, g);
                    }
                }
            }
        }
    }
    fn fill(&mut self, k: usize, s: usize, g: usize) {
        let n = self.n;
        let h = self.h;
        assert!(s == self.s || s == self.s + 1);
        assert!(g <= self.gmax && k <= self.cut);
        let data = &self.count[g * self.len..(g + 1) * self.len];
        let off = (s - self.s) * n * n;
        for x in 0..n {
            for y in 0..n {
                if x == y || y == h {
                    self.rows[x][y] = 0;
                    continue;
                }
                let i = if x == h {
                    2 * n * n + (k - 4) * n + y
                } else {
                    off + min(x, y) * n + max(x, y)
                };
                self.rows[x][y] = n as I - 2 + premium(x.abs_diff(y)) + data[i] as I;
            }
            self.rows[x].sort_unstable();
        }
    }
    fn slots(&self, x: usize, a: usize, i: usize) -> I {
        let n = self.n;
        self.rows[x][n - a..]
            .iter()
            .enumerate()
            .map(|(u, &price)| {
                let e = (u + i) as I;
                min(2 * (n as I - 2 - e), price - e)
            })
            .sum()
    }
    fn group(&self, h: usize, a: usize, i: usize) -> I {
        (0..self.n)
            .filter(|&x| x != h)
            .map(|x| self.slots(x, a, i))
            .max()
            .unwrap()
    }
    fn peak(&self, h: usize) -> I {
        (0..self.n)
            .filter(|&x| x != h)
            .map(|x| self.rows[x][self.n - 1])
            .max()
            .unwrap()
    }
}
impl Case {
    fn sharpen(&mut self, y: I) -> bool {
        self.z = min(self.z, y);
        self.g = max(self.g, self.goal - self.z);
        self.g <= self.cap
    }
    fn test(&mut self, b: &Board, tab: &mut Table, active: &Mask) -> bool {
        let n = b.n as I;
        let Case {
            h,
            s,
            r,
            kind,
            p,
            g,
            ..
        } = *self;
        let h = h as usize;
        let s = s as usize;
        let r = r as usize;
        let j = r - 1 + usize::from(kind == 2 && r == s);
        let a = match kind {
            1 => 0,
            2 => r - 3,
            _ => r - 1,
        };
        let other = kind == 1;
        let mut through = 0;
        let mut away = 0;
        for (i, &w) in b.rows[..b.lines[0].hi].iter().enumerate() {
            if active[i / 64] >> (i % 64) & 1 != 0 {
                if w >> h & 1 != 0 {
                    through += 1;
                } else {
                    away += 1;
                }
            }
        }
        let p0 = p - away;
        let p1 = p - through;
        let d0 = disc(s as I, p0);
        let combined = |x: I, y: I, u: usize| {
            let slots = (u + usize::from(other)) as I;
            let price = min(x - d0, 2 * self.x);
            min(
                price / 2 + (y - disc(slots, p1)) / 2,
                (x + y - disc(slots + s as I, p)) / 2,
            )
        };
        tab.fill(4, s, g as usize);
        let y = tab.group(h, j, 1) + tab.group(h, a, 2);
        let x = tab.slots(h, s, 0);
        let top = tab.slots(h, 1, 0);
        // Baseline estimates for all lists, followed by optional
        // distinguished contacts and the r=s orientation split.
        let mut z = combined(x, y, a + j);
        if kind == 0 {
            let peak = tab.peak(h);
            let five = [1, 2, 2, 3, 3]
                .iter()
                .map(|&e| min(2 * (n - 2 - e), peak - e))
                .sum();
            let fork = combined(x, five, 5);
            let extra;
            if s == 4 {
                tab.fill(5, 5, g as usize);
                extra =
                    (tab.slots(h, s, 0) + 2 * tab.group(h, j, 1) + 30 + n - 2 - disc(10, p)) / 2;
            } else {
                tab.fill(5, s, g as usize);
                let root = top + tab.slots(h, s - 1, 1) + 3 * (s as I - 1);
                extra = combined(min(x, root), y, a + j);
            }
            z = min(z, max(fork, extra));
        } else {
            let mut first = x;
            if r > 4 {
                tab.fill(r, s, g as usize);
                first = min(first, tab.slots(h, s, 0) + n - 2);
                if kind == 3 {
                    first = min(first, top + tab.slots(h, s - 1, 1));
                }
                z = min(z, combined(first, y, a + j));
            }
            if other && r == s {
                let cost = tab.peak(h);
                let debit = max(0, n - 1 - s as I - (cost - 2) / 2);
                tab.fill(4, s + 1, g as usize);
                let absent = combined(first, tab.group(h, r, 1), r);
                let raw = (min(first - d0, 2 * self.x) + tab.group(h, r, 1)) / 2 - debit;
                z = max(z, min(absent, raw));
            }
        }
        self.sharpen(z)
    }
}
fn screen(b: &Board, cases: &mut Vec<Case>) {
    let n = b.n;
    let mut out = Vec::new();

    for item in &mut *cases {
        if 2 * item.c >= n as I {
            item.h = n as I - 1 - item.h;
            item.c = n as I - 1 - item.c;
        }
    }
    cases.sort_unstable_by_key(|t| (t.c, t.h, t.s, t.p, t.g));
    // First test a necessary condition with only c fixed. All later
    // filters are on a subset of these genuine and deletion candidates.
    for local in cases.chunk_by(|a, b| a.c == b.c) {
        let c = local[0].c as usize;
        let active = b.genuine(c, 0, 4);
        let indices = (0..b.marks.len()).collect::<Vec<_>>();
        let valid = b
            .marks(&indices, &active, c, n, &needed(n, local))
            .into_iter()
            .map(|t| t.i)
            .collect::<Vec<_>>();
        for batch in local.chunk_by(|a, b| a.h == b.h && a.s == b.s) {
            let h = batch[0].h as usize;
            let s = batch[0].s as usize;
            let mut active = b.genuine(c, h, s);
            let p0 = batch[0].p as usize;
            let g0 = batch.iter().map(|t| t.g as usize).min().unwrap();
            if !b.sieve(&mut active, p0, g0) {
                continue;
            }
            let mut lo = g0;
            let mut hi = b.other(&active, &active);
            while lo < hi {
                let mid = (lo + hi + 1) / 2;
                if b.sieve(&mut active.clone(), p0, mid) {
                    lo = mid;
                } else {
                    hi = mid - 1;
                }
            }
            let mut group = batch
                .iter()
                .copied()
                .filter_map(|mut item| {
                    item.cap = min(item.cap, hi as I);
                    (item.g <= item.cap).then_some(item)
                })
                .collect::<Vec<_>>();
            if group.is_empty() {
                continue;
            }
            let mut list = b.marks(&valid, &active, c, h, &needed(n, &group));
            group.sort_unstable_by_key(|t| -t.p);
            list.sort_unstable_by_key(|a| usize::MAX - a.p);
            let r = group.iter().map(|t| t.r as usize).max().unwrap().max(5);
            let mut tab = Table::new(n, h, s, r, hi);
            let mut k = 0;
            for mut t in group {
                while k < list.len() && list[k].p >= t.p as usize {
                    tab.update(b, &list[k]);
                    k += 1;
                }
                for _ in 0..4 {
                    let before = t.g;
                    if !t.test(b, &mut tab, &active) || before == t.g {
                        break;
                    }
                }
                if t.g <= t.cap {
                    out.push(t);
                }
            }
        }
    }
    *cases = out;
}
