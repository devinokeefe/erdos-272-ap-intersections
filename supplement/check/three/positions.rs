// One query covers all root and pivot positions at once. An empty
// line ends one board and requests all surviving exact positions.
include!("geometry.rs");
include!("marked.rs");

fn flush(n: I, cases: &mut Vec<Case>) {
    let first = cases.len();
    if first > 0 {
        assert!(n <= 57);
        let board = Board::new(n as usize);
        screen(&board, cases);
    }
    use std::io::Write;
    let mut out = std::io::BufWriter::new(std::io::stdout().lock());
    writeln!(out, "{first} {}", cases.len()).unwrap();
    for &Case {
        h,
        c,
        s,
        r,
        kind,
        p,
        g,
        cap,
        ..
    } in cases.iter()
    {
        writeln!(out, "{r} {s} {kind} {h} {c} {p} {g} {cap}").unwrap();
    }
    out.flush().unwrap();
    cases.clear();
}

fn main() {
    let mut cases = vec![];
    let (mut n, mut s) = (0, 0);
    let mut shapes = Vec::new();
    for line in io::stdin().lock().lines() {
        let pars: Vec<_> = line
            .unwrap()
            .split_whitespace()
            .map(|t| t.parse().unwrap())
            .collect();
        let Some((&flag, params)) = pars.split_first() else {
            flush(n, &mut cases);
            continue;
        };
        let b = Input::parse(params);
        if n != b.n || s != b.s {
            assert!(cases.is_empty() || n == b.n);
            n = b.n;
            s = b.s;
            shapes.clear();
            for h in 0..n {
                for c in h..n {
                    if c > h || h <= n - 1 - h {
                        shapes.push(Shape::new(n, s, h, c));
                    }
                }
            }
        }
        let mut low = n * n + 1;
        let mut high = 0;
        let mut count = 0;
        for row in &shapes {
            if let Some([h, c, g, u, x, z]) = b.bound(row) {
                count += 1;
                if flag > 0 {
                    assert_eq!(b.p, b.q);
                    cases.push(Case {
                        h,
                        c,
                        s,
                        r: b.r,
                        kind: b.kind,
                        p: b.p,
                        g,
                        cap: u,
                        x,
                        z,
                        goal: b.goal - b.p,
                    });
                }
                low = min(low, g);
                high = max(high, u);
            }
        }
        println!("{count} {low} {high}");
    }
    assert!(cases.is_empty());
}
