// One common short site with an actual pair. See the last part of pairs.tex.
// All cardinalities, scaled coordinates and intermediate bounds use i64.
include!("stock.rs");

fn gcd(mut x: Z, mut y: Z) -> Z {
    while y > 0 {
        (x, y) = (y, x % y)
    }
    x
}

// Counts in the rectangle [-i,j], excluding zero.
fn ap(i: Z, j: Z) -> Z {
    i / 2 + j / 2 + min(i, j)
}
struct Primitive([[Z; 52]; 52]);
impl Primitive {
    fn new() -> Self {
        let mut a = [[0; 52]; 52];
        for i in 1..52 {
            for j in 1..52 {
                a[i][j] =
                    a[i - 1][j] + a[i][j - 1] - a[i - 1][j - 1] + Z::from(gcd(i as Z, j as Z) == 1);
            }
        }
        Self(a)
    }
    fn bad(&self, i: Z, j: Z) -> Z {
        let c = &self.0;
        let (a, b) = (i as usize, j as usize);
        c[a][a] / 2 + c[b][b] / 2 + c[a][b] - Z::from(i >= 2) - Z::from(j >= 2) - Z::from(i * j > 0)
    }
}

// An attainable ordinary union or a relaxation thereof.
struct Union {
    left: Z,
    right: Z,
    stock: Z,
    single: Z,
    double: Z,
    // Maximum net contributions, one pair per pitch starting at 2.
    net: Vec<(Z, Z)>,
}

fn unions(table: &Primitive, l: Z, r: Z, w: Z) -> Vec<Union> {
    let n = l + r; // N in the text
    let mut lines = vec![];
    for d in 2..=n / 2 {
        let h = (w + d - 1) / d;
        let mut cells = vec![];
        for i in 0..=l / d {
            for j in h..=r / d {
                let f = rect(i + 1, j + 1 - h, 3 - h);
                let t = rect(i + 1, j + 1 - h, 4 - h);
                if f > 0 {
                    cells.push((i, j, f, f + t, table.bad(i, j)));
                }
            }
        }
        lines.push(cells);
    }
    let mut out = vec![];
    for a in 0..=l {
        for b in 0..=r {
            let (f, t) = if a + b == 0 {
                (0, 0)
            } else {
                if b < w || a + b < 2 {
                    continue;
                }
                (rect(a + 1, b + 1 - w, 3 - w), rect(a + 1, b + 1 - w, 4 - w))
            };
            let base = tr(n - 1) - ap(l, r) - tr(a + b - 1) + ap(a, b);
            let bonus = l / 4 + r / 4 + 2 * (l.min(r) / 2);
            let mut net = vec![];
            for d in 2..=n / 2 {
                let (mut x, mut y) = (0, 0); // no genuine member on the rooted line
                for &(i, j, u, v, p) in &lines[(d - 2) as usize] {
                    let debit = p - table.bad(min(i, a / d), min(j, b / d));
                    x = x.max(u - debit);
                    y = y.max(v - debit);
                }
                net.push((x, y));
            }
            out.push(Union {
                left: a,
                right: b,
                stock: f,
                single: base + f,
                double: base + f + t + bonus,
                net,
            });
        }
    }
    out
}

struct Board<'a> {
    n: Z,
    l: Z,
    r: Z,
    w: Z,
    g: Z,
    s: Z,
    support: &'a [Z], // R_1 at each gap
    reserve: Z,       // b in the two omitter slots
}
struct Price<'a> {
    arms: &'a Union,
    contact: Z, // F plus gross nonunit stock
    single: Z,
    double: Z,
    odd: Z,
}

impl Board<'_> {
    fn incident(&self, t: Z) -> Z {
        t * (self.n - 2) - tr(t - 1)
    }

    // Can a union of length u, with intersection of length k, accommodate
    // at least 'need' ordinary omitters? y=None denotes several actual pairs.
    fn possible(&self, k: Z, need: Z, y: Option<Z>, tax: Z) -> bool {
        let n = self.n - 1;
        let d = n - 2 - self.reserve;
        let low = if y.is_some() { k.max(self.s) } else { self.r };
        for u in low..=self.r {
            let width = u - k;
            let left = (width / 2).clamp((width - self.r + self.g).max(0), min(width, self.w - 1));
            let right = width - left;
            if rect(left + 1, right + 1, self.s - k + 1) < need {
                continue;
            }
            if let Some(y) = y {
                let free = tr(n - 2) - tr(u - 2) + rect(left + 1, right + 1, 4 - k) - need;
                let pairs = (n - u) * d + (u - 1) * (n - u) + width * width / 2 + tax;
                if y > free || y * (self.s - 1) > pairs {
                    continue;
                }
            }
            return true;
        }
        false
    }

    // Max start c, min end e. An exterior pair x,z missing [c,e]
    // can be repeated only at gaps dividing x.
    fn crossing(&self, k: Z, need: Z, arm: Z) -> Z {
        let mut best = 0;
        for c in (self.g - k + 1).max(1)..=self.w.min(self.r - k + 1) {
            let e = c + k - 1;
            if rect(c, self.r - e + 1, self.s - k + 1) < need {
                continue;
            }
            let count = c * (self.r - e + 1);
            let saving = (c..=min(e, arm))
                .map(|x| (arm - 1 - self.support[x as usize] - (x - c)).max(0))
                .sum::<Z>();
            // Slots of length >= s with start <= a and end >= b.
            let slots = |a: Z, b: Z| rect(a, self.r - b + 1, self.s + a - b);
            let missing = slots(c, e) - need;
            let mut extra = 0;
            for x in 1..c {
                for z in e + 1..=self.r {
                    let gap = z - x;
                    if x % gap != 0 {
                        continue;
                    }
                    let budget = missing - rect(c - x, z - e, self.s - k + 1);
                    if budget < 0 {
                        continue;
                    }
                    let mut peak = 0;
                    // For increasing left reach the greatest possible
                    // right reach is nonincreasing (union of two strips).
                    let mut j = self.r - z;
                    for h in 0..x {
                        let left = slots(h, z);
                        if left > budget {
                            break;
                        }
                        while j > 0 && {
                            let start = self.r - j + 1;
                            left + slots(x, start) - slots(h, start) > budget
                        } {
                            j -= 1;
                        }
                        peak = peak.max(self.l + h - h / gap + j - 1);
                    }
                    extra += peak;
                }
            }
            best = best.max(self.incident(k) - saving + count + extra);
        }
        best
    }

    fn check(&self, arms: &[Union], counts: &mut [Z; 4]) {
        let Board {
            n,
            l,
            r,
            w,
            g,
            s,
            reserve: b,
            ..
        } = *self;
        let size = n - 1;
        let d = size - 2 - b;
        assert!(d >= 2 && b >= 0);
        let goal = 1 + tr(size) + size / 4;
        counts[0] += 1;
        let ordinary = single(n, g, r - g, g - w, 1, s);
        let mut gross = 0;
        let mut mix = vec![];
        let mut nonunit = 0;
        for j in 2..=size / 2 {
            let h = (w + j - 1) / j;
            let a = rect(1 + l / j, (1 + r / j - h).max(0), 3 - h);
            let u = single(n, g, r - g, g - w, j, s);
            nonunit += u;
            gross += if g % j == 0 { a + u } else { a.max(u) };
            mix.push((u, g % j == 0));
        }

        let pay_max = max(size, 2 * d);
        let full = rect(l + 1, r + 1 - w, 3 - w);
        if pay_max + ordinary + gross + full + self.incident(s) <= goal {
            return;
        }
        let mut prices = vec![];
        for a in arms {
            let contact = gross + a.stock;
            let row = contact + self.incident(s);
            if row + ordinary + pay_max <= goal {
                continue;
            }
            let (mut h, mut j, mut odd) = (a.single, a.double, a.single);
            for (i, &(u, add)) in mix.iter().enumerate() {
                let (v, t) = a.net[i];
                h += if add { u + v } else { u.max(v) };
                j += if add { 2 * u + t } else { (2 * u).max(t) };
                odd += if i % 2 == 0 { u } else { v }; // even pitch takes only omitters
            }
            if h + ordinary + pay_max <= goal {
                continue;
            }
            prices.push(Price {
                arms: a,
                contact,
                single: h.min(row),
                double: j,
                odd,
            });
        }
        if prices.is_empty() {
            return;
        }
        counts[1] += 1;
        let tax = (-l..=r)
            .filter(|&x| x != 0 && x != g)
            .map(|x| self.support[(x - g).unsigned_abs() as usize])
            .sum::<Z>();
        let mut links = self.incident(s);
        if w > 0 {
            links = links.min(tr(size - 1) - tr(l + w - 2));
        }
        let multi = std::iter::once(None).filter(|_| w < g && nonunit > 0);
        for branch in multi.chain((0..=2 * d - 1).map(Some)) {
            let mut t = links;
            let mut cap = ordinary;
            let many = branch.is_none();
            let pay = if let Some(y) = branch {
                let slack = 2 * d - 1 - y;
                cap = cap.min((b + 2).pow(2) / 4 + (b + 2 + slack).pow(2) / 4);
                if y >= d + 2 {
                    let deg = (r.max((n + 1) / 2) - 1).min((size - 2 + d - y).max(0));
                    t = t.min(size - 1 + min((s - 1) * deg, (size - 1) * deg / 2));
                }
                y + 1
            } else {
                size
            };
            for price in &prices {
                let m = price.single.min((price.double + t) / 2);
                // No ordinary omitter. For pay <= N we need some nonunit
                // omitter. If the only possible one is odd of pitch 2,
                // the rooted genuine members have odd pitch.
                if pay + m > goal {
                    let enough = pay <= size
                        && (nonunit == 0
                            || (g % 2 == 1 && 3 * (s - 1) > size && pay + price.odd <= goal));
                    assert!(
                        enough,
                        "no ordinary: n={n} l={l} w={w} g={g} s={s} y={branch:?}"
                    );
                }
                if cap == 0 || pay + cap + m <= goal {
                    continue;
                }
                let mut need = (goal + 1 - pay - m).max(1);
                if many {
                    while need <= cap && pay + need - save(need, 1) + m <= goal {
                        need += 1;
                    }
                }
                if need > cap {
                    continue;
                }
                counts[2] += 1;
                let total = pay - if many { save(need, 1) } else { 0 };
                for k in g - w + 1..=r {
                    if !self.possible(k, need, branch, tax) {
                        continue;
                    }
                    counts[3] += 1;
                    let a = price.arms;
                    let extra = self.crossing(k, need, a.right);
                    assert!(total+price.contact+extra<=goal,
                        "intervals: n={n} l={l} w={w} g={g} s={s} y={branch:?} arms={:?} k={k} need={need}",
                        (a.left,a.right));
                }
            }
        }
    }
}

fn main() {
    let input = std::io::read_to_string(std::io::stdin()).unwrap();
    let mut values = input.split_whitespace().map(|z| z.parse::<Z>().unwrap());
    let table = Primitive::new();
    let mut counts = [0; 4];
    for n in 28..=51 {
        assert_eq!(values.next(), Some(n));
        let limit = values.next().unwrap();
        assert!(5 <= limit && limit < n);
        let support: Vec<_> = (0..n).map(|_| values.next().unwrap()).collect();
        let savings: Vec<_> = (0..limit).map(|_| values.next().unwrap()).collect();
        for l in 0..n - 1 {
            let r = n - 1 - l;
            for w in 0..=r {
                let arms = unions(&table, l, r, w);
                for g in w.max(1)..=r {
                    for s in 4..limit {
                        Board {
                            n,
                            l,
                            r,
                            w,
                            g,
                            s,
                            support: &support,
                            reserve: savings[s as usize],
                        }
                        .check(&arms, &mut counts);
                    }
                }
            }
        }
        println!("One common site through {n}: {counts:?}");
    }
    assert_eq!(values.next(), None);
    println!("PASS one common site with a pair");
}
