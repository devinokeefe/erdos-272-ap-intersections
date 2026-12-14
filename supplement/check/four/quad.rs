//! Upper on the number of crooked quartets with a rooted AP triple.
//! Query n h c s p g t for count floors p, g and t (ordinary, other,
//! total). Output a single upper. No actual quartets supplied.
type N = usize;
fn tri(k: N) -> N {
    k * (k + 1) / 2
}
fn num(n: N, c: N, d: N, x: N, y: N, k: N) -> N {
    // runs through x,y,pivot needing at least k terms, given x==y (mod d)
    let left = x / d;
    let right = (n - 1 - y) / d;
    let drop_left = x.saturating_sub(c).div_ceil(d);
    let drop_right = c.saturating_sub(y).div_ceil(d);
    if drop_left > left || drop_right > right {
        return 0;
    }
    let a = 1 + left - drop_left;
    let b = 1 + right - drop_right;
    let w = (k - 1).saturating_sub((y - x) / d + drop_left + drop_right);
    a * b + tri(w.saturating_sub(a)) + tri(w.saturating_sub(b))
        - tri(w)
        - tri(w.saturating_sub(a + b))
}
const NMAX: N = 80;
struct Matrix {
    cap: [[i32; NMAX]; NMAX],
}
// Counts of potential genuine members of each pitch containing x,y.
fn tables(n: N, h: N, c: N, s: N) -> Vec<Matrix> {
    let mut tabs = vec![];
    for d in 1..=(n - 1) / 3 {
        let mut cell = Matrix {
            cap: [[0; NMAX]; NMAX],
        };
        for x in 0..n {
            for y in (x..n).step_by(d) {
                let k = if x % d == h % d {
                    num(n, c, d, x.min(h), y.max(h), 4) - num(n, c, d, x.min(h), y.max(h), s)
                } else {
                    0
                };
                cell.cap[x][y] = (k + num(n, c, d, x, y, s)) as i32;
            }
        }
        tabs.push(cell);
    }
    tabs
}

fn ap(a: N, b: N, c: N) -> bool {
    2 * a == b + c || 2 * b == a + c || 2 * c == a + b
}
#[derive(Clone)]
struct Vertex {
    p: N,
    g: N,
    player: [N; 2],
}
// For each quartet, inclusion-exclusion by the four sites gives its
// available ordinary and nonunit counts. Track its private pairs.
fn edges(n: N, h: N, c: N, s: N, pmin: N, gmin: N, tmin: N) -> Vec<Vertex> {
    assert!(n <= NMAX);
    let v = tables(n, h, c, s);
    let mut ans = vec![];
    let site = |u: N| ((u > h) as u32 ^ u.abs_diff(h).trailing_zeros()) % 2;
    for a in 0..n {
        if a == h {
            continue;
        }
        for b in a + 1..n {
            if b == h || !ap(h, a, b) {
                continue;
            }
            assert_ne!(site(a), site(b));
            let line = 1u128 << h | 1 << a | 1 << b;
            for x in 0..n {
                if line >> x & 1 != 0 {
                    continue;
                }
                let mut z = [h, a, b, x];
                z.sort_unstable();
                let [u, vv, w, t] = z;
                if t < c || u > c || (w - vv == vv - u && t - w == vv - u) {
                    continue;
                }
                let mut val = [0, 0];
                let mut count = 0;
                for j in [a, b] {
                    if !ap(h, j, x) {
                        let p = j.min(x) * n + j.max(x) + 1;
                        val[(site(j) ^ site(x)) as usize] = p;
                        count += 1;
                    }
                }
                assert!(count >= 1 && val[0] > 0);
                let mut p = 0i32;
                let mut g = 0i32;
                let abc = ap(u, vv, w);
                let abd = ap(u, vv, t);
                let acd = ap(u, w, t);
                let bcd = ap(vv, w, t);
                for (i, f) in v.iter().enumerate() {
                    let d = i + 1;
                    let mut wgt = [0i32; 4];
                    let mut id = [0; 4];
                    for b0 in 0..4 {
                        let b = z[b0];
                        let mut f0 = b0;
                        for a0 in 0..b0 {
                            let a = z[a0];
                            if (b - a) % d == 0 {
                                f0 = f0.min(a0);
                                wgt[f0] -= f.cap[a][b];
                            }
                        }
                        id[b0] = f0;
                        wgt[f0] += f.cap[b][b];
                    }
                    if id[3] == 0 && id[2] == 0 && id[1] == 0 {
                        let unit = f.cap[u][t];
                        wgt[0] += 2 * unit;
                        if abc {
                            wgt[0] += f.cap[u][w] - unit;
                        }
                        if bcd {
                            wgt[0] += f.cap[vv][t] - unit;
                        }
                    } else {
                        if abc && id[1] == 0 && id[2] == 0 {
                            wgt[0] += f.cap[u][w];
                        }
                        if abd && id[1] == 0 && id[3] == 0 {
                            wgt[0] += f.cap[u][t];
                        }
                        if acd && id[2] == 0 && id[3] == 0 {
                            wgt[0] += f.cap[u][t];
                        }
                        if bcd && id[2] == 1 && id[3] == 1 {
                            wgt[1] += f.cap[vv][t];
                        }
                    }
                    if d == 1 {
                        p = wgt[0];
                        if p < pmin as i32 {
                            break;
                        }
                    } else {
                        g += *wgt.iter().max().unwrap();
                    }
                }
                if p >= pmin as i32 && g >= gmin as i32 && p + g >= tmin as i32 {
                    ans.push(Vertex {
                        p: p as N,
                        g: g as N,
                        player: val,
                    });
                }
            }
        }
    }
    ans
}
// Count distinct pairs between equal and different colors.
fn cap(vec: &[Vertex], p: N, g: N, t: N) -> N {
    let mut used = [0u8; NMAX * NMAX + 2];
    let mut left = 0;
    let mut right = 0;
    let mut dual = 0;

    for a in vec {
        if a.p < p || a.g < g || a.p + a.g < t {
            continue;
        }
        let [i, j] = a.player;
        if used[i] == 0 {
            left += 1;
            used[i] = 1;
        }
        if j > 0 {
            if used[j] == 0 {
                right += 1;
                used[j] = 1;
            }
        } else if used[i] != 2 {
            dual += 1;
            used[i] = 2;
        }
    }
    left.min(right + dual)
}
fn main() {
    let mut cache = None;
    for line in std::io::stdin().lines() {
        let v: Vec<usize> = line
            .unwrap()
            .split_whitespace()
            .map(|x| x.parse().unwrap())
            .collect();
        let [n, h, c, s, p, g, t] = v[..] else {
            panic!()
        };
        assert!(5 <= s && s < n && n <= NMAX && h < n && c < n);
        let key = (n, h, c, s);
        if !matches!(&cache,Some((k,a,b,d,_))if *k==key&&p>=*a&&g>=*b&&t>=*d) {
            cache = Some((key, p, g, t, edges(n, h, c, s, p, g, t)));
        }
        let z = &cache.as_ref().unwrap().4;
        println!("{}", cap(z, p, g, t));
    }
}
