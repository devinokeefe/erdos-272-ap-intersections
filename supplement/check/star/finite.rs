// Rooted-row calculation, all prices in hundredths.
include!("../common/rect.rs");
use std::io::{self, Read};

const P: [Z; 14] = [0,8,10,12,14,15,16,17,18,20,25,30,40,50];
type Cost = [Z; P.len()];
const ZERO: Cost = [0; P.len()];
const NONE: Cost = [-1_000_000_000; P.len()];

fn pair(t: Z) -> Z { t*(t-1)/2 }
fn stock(h: Z, t: Z) -> Z { rect((h+1)/2,1+h/2,t) }
fn gcd(mut a: usize, mut b: usize) -> usize {
    while b != 0 { (a,b) = (b,a%b); }
    a
}
fn add(a: &mut Cost, b: &Cost) {
    for i in 0..P.len() { a[i] += b[i]; }
}
fn update(a: &mut Cost, b: &Cost) {
    for i in 0..P.len() { a[i] = max(a[i],b[i]); }
}

struct Table {
    // values[w][a][b-w] is the maximum on arms bounded by a,b.
    values: Vec<Vec<Vec<Cost>>>,
}
impl Table {
    fn new(n: usize) -> Self {
        let mut c = vec![vec![0; n]; n];
        for i in 1..n {
            for j in 1..n {
                c[i][j] = c[i-1][j]+c[i][j-1]-c[i-1][j-1]+Z::from(gcd(i,j)==1);
            }
        }
        let mut values = Vec::new();
        for w in 0..n {
            let mut slab: Vec<Vec<Cost>> = Vec::new();
            for a in 0..n-w {
                let mut row = Vec::new();
                for b in w..n-a {
                    let f = rect(a as Z+1,(b-w) as Z+1,4-w as Z);
                    let mut labels = c[a][a]/2+c[b][b]/2+c[a][b]
                        -Z::from(a>=2)-Z::from(b>=2)-Z::from(a*b>0);
                    if w>=2 { labels -= c[w-1][b]-c[w-1][w-1]-1; }
                    assert!(labels>=0);
                    let mut best = P.map(|p|max(0,100*f-(100-p)*labels));
                    if a>0 {update(&mut best,&slab[a-1][b-w]);}
                    if b>w {update(&mut best,&row[b-w-1]);}
                    row.push(best);
                }
                slab.push(row);
            }
            values.push(slab);
        }
        Self { values }
    }

    fn sum(&self,l: Z,r: Z,cut: Z) -> (Cost,Cost) {
        let (mut all,mut odd) = (ZERO,ZERO);
        for d in 1..=(l+r)/3 {
            let a = (l/d) as usize;
            let b = (r/d) as usize;
            let w = ((cut+d-1)/d) as usize;
            if b<w {continue;}
            let cost = &self.values[w][a][b-w];
            add(&mut all,cost);
            if d%2==1 {add(&mut odd,cost);}
        }
        (all,odd)
    }

    fn profiles(&self,l: Z,r: Z) -> Profile {
        let (plain,opposite) = self.sum(l,r,0);
        let mut forward = self.sum(l,r,1).0;
        for i in 0..P.len() { forward[i] -= (100-P[i])*(l/2); }
        let (mut ordinary,mut odd) = (NONE,NONE);
        for c in 1..=r {
            let (mut a,mut b) = self.sum(l,r,c);
            for g in [l/2,(c-1)/2,min(l,c-1)] {
                for i in 0..P.len() {
                    a[i] -= (100-P[i])*g;
                    b[i] -= (100-P[i])*((g+1)/2);
                }
            }
            update(&mut ordinary,&a);
            update(&mut odd,&b);
        }
        Profile { plain, opposite, forward, ordinary, odd }
    }
}
struct Profile {
    plain: Cost,
    opposite: Cost,
    forward: Cost,
    ordinary: Cost,
    odd: Cost,
}

// p is an integer between 0 and 50. Maximize 100*b-p*E(b).
fn gain(l: Z,r: Z,missing: Z,p: Z) -> Z {
    assert!(r>=1);
    let value = |b: Z| 100*b-p*(max(missing,pair(l+b))-b*b/4);
    let first = if missing==0 {0} else {(3+(8*missing).isqrt())/2};
    // first = least t with binom(t,2) >= missing
    assert!(pair(first)>=missing && (first==0 || pair(first-1)<missing));
    let cut = (first-l).clamp(0,r-1);
    let top = if p==0 {r-1} else {(2*(100/p-l+1)).clamp(cut,r-1)};
    max(value((cut-1).max(0)),value(top))
}

fn evaluate(n: Z, profiles: &[Profile], low: Z, y: Z, t: Z) -> Z {
    let span = n-1;
    let q = span/4;
    let other: Z = (3..=span/(t-1)).map(|d|stock(span/d+1,t)).sum();
    let mut worst = NONE[0];
    for l in 0..n {
        let r = span-l;
        let f = &profiles[l as usize];
        let beta = l/4+r/4+2*(min(l,r)/2);
        for mode in 0..4 {
            let h = [span,(n+2)/3,(n+1)/2,r/2][mode];
            if t>h {continue;}
            let z = match mode {
                0=>0, 1=>other, _=>other+stock(h,t),
            };
            let combined = if mode==0 {y+1} else {max(span,y+1)};
            let miss = max(low,pair(span-h));
            let even = if mode==2 {pair(l/2+r/2)} else {0};
            let base = 100*(combined+z-span-1-q);

            // No ordinary omitter. In mode 0 the case y <= span
            // was settled directly in the proof.
            if mode!=0 || y>span {
                let deficit = if mode==0 {
                    max(miss,((span-1)*(span-1-max(max(l,r),(n+1)/2))).div_euclid(2))
                } else {miss};
                let prices = match mode {2=>f.opposite, 3=>f.forward, _=>f.plain};
                let upper = (0..P.len()).map(|i| {
                    base+prices[i]+P[i]*(beta-deficit)-(100-2*P[i])*even
                }).min().unwrap();
                worst=max(worst,upper);
            }

            if r>=t {
                let outside=max(0,even-(r+1)*(r+1)/16);
                let prices=if mode==2 {f.odd} else {f.ordinary};
                let upper=(0..P.len()).map(|i| {
                    base+100+prices[i]+gain(l,r,miss,P[i])+P[i]*beta-(100-2*P[i])*outside
                }).min().unwrap();
                worst=max(worst,upper);
            }
        }
    }
    worst
}

fn main() {
    let table=Table::new(239);
    let mut input=String::new();
    io::stdin().read_to_string(&mut input).unwrap();
    let mut words=input.split_whitespace().map(|s|s.parse::<Z>().unwrap());
    let mut get=|| words.next().unwrap();
    let mut worst=(NONE[0],0);
    for n in 32..=239 {
        assert_eq!(get(),n);
        let count=get();
        assert!(count>=1);
        let profiles=(0..n).map(|l|table.profiles(l,n-1-l)).collect::<Vec<_>>();
        for _ in 0..count {
            let (lo,y,t)=(get(),get(),get());
            assert!(lo>=0 && y>=0 && t>=10 && t<n);
            let excess=evaluate(n,&profiles,lo,y,t);
            assert!(excess<100,"n={n} lo={lo} y={y} t={t} excess={excess}");
            worst=max(worst,(excess,n));
        }
    }
    assert!(words.next().is_none());
    println!("PASS orders 32 to 239, maximum in hundredths and order {worst:?}");
}
