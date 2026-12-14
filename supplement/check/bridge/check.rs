// Exact verification of the finite large-omitter bounds.
include!("base.rs");
include!("fine.rs");
include!("middle.rs");

fn main() {
    let data = Geometry::new(676);
    middle(&data);
    short(&data);
    println!("PASS finite bridge");
}
