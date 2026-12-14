use std::cmp::{max, min};
type Z = i64;
fn tr(a: Z) -> Z {
    a.max(0) * (a + 1) / 2
}
// Number of 0<=i<a, 0<=j<b with i+j+1>=k.
fn rect(a: Z, b: Z, k: Z) -> Z {
    assert!(a >= 0 && b >= 0);
    let t = k - 1;
    a * b - tr(t) + tr(t - a) + tr(t - b) - tr(t - a - b)
}
