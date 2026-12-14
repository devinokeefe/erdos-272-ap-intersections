include!("../common/rect.rs");
// Exclusive slots of pitch d through x, with the other endpoint at x+g,
// displacement w to a common pivot and minimum length k.
fn single(n: Z, g: Z, x: Z, w: Z, d: Z, k: Z) -> Z {
    let l = (w + d - 1) / d;
    let h = if g % d == 0 {
        g / d - 1
    } else {
        (n - 1 - x) / d
    };
    rect(1 + x / d, (1 + h - l).max(0), k - l)
}
// Deduction c_r(n) for n ordinary intervals using at most r contact pairs.
fn save(n: Z, r: Z) -> Z {
    if n <= r {
        0
    } else {
        (4 * (n - r) + 3).isqrt() - 1
    }
}
