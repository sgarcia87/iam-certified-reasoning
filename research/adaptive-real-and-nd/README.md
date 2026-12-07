# Adaptive observation with bounded real noise and dimension d

Research direction: Sergi Garcia Mecinas. 6 December 2026. AI-assisted follow-up to the original discrete reassignment and continuous noise notes and the earlier projective criterion. Research branch, not an integration release. No real sensor data, human peer review or priority claim.

## 1. Six real probes

State (u,v) in R²; row i measures u+s_i v, six distinct finite slopes, healthy errors bounded by e_i>=0. Three sources 01,23,45; at most one wholly faulty source with arbitrary values. Unit cost, no repeated queries. Return the midpoint of the enclosing interval of compatible v values. This note uses exact rational coefficients for computation.

For any fixed subset S of arbitrary linear probes in dimension d, target row ell, and declared family of fault masks F, the exact minimax radius is

    max_{F1,F2 in F} min_{lambda: sum_{i in H} lambda_i a_i = ell}
                              sum_{i in H} e_i |lambda_i|,
    H = S minus (F1 union F2).

The inner optimum is infinity when the row representation is absent. Two worlds can share a report iff their differences obey the overlapping healthy bands |a_i delta|<=2e_i for i in H. The formula is LP duality applied to the half-diameter, not a novelty claim for convex duality. In the slope model the six-row radius tau is max of (e_i+e_j)/|s_i-s_j| over the three source pairs; five fixed queries have unbounded error. Four adaptive queries have unbounded error by the noncollinear first-three-report adversary in the earlier note (scale the nonzero third reply, complete a secant so two different slopes explain each possible four-row prefix). Both supplied original manifests and JS replays passed byte for byte.

### Exact five-query decision

For a radius r>=tau and five queried indices J, a collision with target gap >2r must have two distinct faulty sources. They are necessarily the two sources other than the source of the omitted row m: otherwise a common complete healthy source bounds the gap by 2tau. Let g=m xor 1. After four queried rows I, for each candidate fifth row l, impose healthy bands on two compatible worlds on I, with one of the two signs of V-v strictly greater than 2r. If l=g is healthy in both worlds, require |u+s_g v-U-s_g V|<=2e_g so the fifth report intervals overlap; if l is healthy in only one world there is no additional condition. Project out the state variables. The union B(I,l) of the two projected polyhedra describes exactly the bad histories for that last query. A four-row trap lies in the intersection of the bad sets for both remaining choices.

Translate the first two reports to zero by subtracting an affine state. For a triple T, the third residual is t, and adding fourth index k gives residual w. Project the four-row trap to t, producing a union D(T,k) of at most four intervals with strict endpoints retained. T wins exactly when the intersection over the three k of D(T,k) is empty. Existence of a winning triple is necessary and sufficient for five queries: before the third query all histories are equivalent by translation; after the third choose a fourth row whose bad set excludes t, then choose a fifth whose bad set excludes (t,w). Padding earlier stops cannot harm the guarantee. The order of the first two within T changes only the residual coordinate.

Keep r symbolic in this exact rational Fourier-Motzkin elimination to obtain the minimum radius. The losing set is downward closed for r>=tau. Its finite supremum cannot itself be losing, because a finite adversarial tree with strictly larger gaps has a positive minimum margin. No real report discretization. The same semilinear recursion (project two-world collisions at the leaves, intersect projected losing sets over query choices) establishes decidability for general finite linear catalogues and fault families, not a demonstrated scalable implementation for them.

For symmetric source pairs ±a,±b,±c with tolerances e_A,e_B,e_C constant within each source, a policy with fixed first two complete sources A,B followed by one C observation has exact radius max(tau,(e_A+e_B+2e_C)/(2c)). The earlier note supplies the upper bound. For the matching lower bound when rho=(e_A+e_B+2e_C)/(2c)>tau, choose centers with equal intercept and target gap 2rho; at those target values the source diamonds allow intercept differences ±(e_A+e_B). Either sign of the C query admits a common healthy reply by opposing its slope with the appropriate intercept difference, since its ideal difference is 2e_C. Minimize over last source for the best *fixed* initial two-source block order.

| Symmetric source magnitudes, unit errors | Six fixed | Five adaptive | Best fixed first-two-source blocks |
|---|---:|---:|---:|
| 1,2,3 | 1 | 1 | 1 |
| 3,4,5 | 1/3 | 1/3 | 2/5 |
| 4,5,6 | 1/4 | 3/11 | 1/3 |
| 5,6,7 | 1/5 | 3/13 | 2/7 |
| 9,10,11 | 1/9 | 1/7 | 2/11 |

An additional heterogeneous case slopes (-5,2,-3,4,-1,6), errors (1/2,1,2/3,5/4,1/3,3/2), has fixed and adaptive radius 23/84. Symbolic and decision implementations agree at the six optima and below them where applicable, including scale and affine-slope transformation regressions. These share the projection routine. Local tests of extracted policies and independent interval decoding cover 6,000 rational synthetic reports. For ±4,±5,±6 an independent checker (no optimizer import) verifies 20 triples, 60 fourth-query branches and 120 explicit two-world leaf collisions with gap >=6/11; first two zero reports may be assigned to any two rows via translation. For the upper bound read rows 0,1,2,5 and choose between 3,4; four rational nonnegative linear combinations of raw inequalities rule out traps, one for each pair of gap signs. Nine deliberately invalid certificate mutations rejected. This proves radius 3/11, not just a numerical estimate. Full certificate records and the frozen test archive are in the separately supplied reproducibility ZIP.

## 2. Finite fields: projective criterion with n=d+4

Let the state dimension be d, n=d+4 linear rows over F_p, every d probe rows independent, target row independent of each d-1 probe rows. At most one declared fault support (a pair or singleton) may change readings arbitrarily. Distinct states differ in at least five probes, hence all n readings identify the state.

After n-1=d+3 readings J, two distinct compatible targets must agree on exactly d-1 rows G and partition the four other differences into two allowed pairs E,F. Conversely, choose nonzero z in the 1-dimensional kernel of G, set one state zero and the other z, report a_i z on E and zero elsewhere. Translation and nonzero scaling generate every such collision. On I of size n-2=d+2, quotient reports by the d-dimensional image of states. The quotient is 2-dimensional. Each collision restricts to a nonzero direction (both explaining states each fit at least d remaining rows, so no single state fits both). For the two possible last queries, intersect their collision-direction sets to get traps D_I. On T of size d+1, residual dimension is one. Projection from I to T has projective kernel K(I,T); zero residual extends only to zero or K, nonzero residual extends to all directions except K. Thus T wins iff some fourth-from-end row k has K not in D_I for zero residual and some possibly different k has D_I contained in {K} for nonzero residual. Before T, all first d histories equivalent by translation. This decides exactly if n-1 queries suffice, without enumerating p^d states or reports. It covers general rows under the independence conditions; the executable test uses Vandermonde evaluation probes, target highest coefficient. At most 2*choose(n,2)*choose(n-1,d-1)*3 candidate directions; arithmetic bit complexity and family-bitset size are separate, and no efficiency in arbitrary d or n-d is claimed.

For mandatory disjoint pairs covering all rows except possibly one singleton, in the tested d=3,4 catalogues every n-1 subset contains two complete mandatory pairs, giving fixed optimum n. To rule out d+2 adaptive queries, answer first d readings zero. If T contains a full source pair, answer zero to the next reading; take a nonzero state vanishing on the other d-1 rows of T and answer the next query with its value (zero state needs one singleton fault). If T has no full source, it contains one from every source (d=3, 3 pairs and singleton). Give a nonzero next reply; each interpolant omitting one row fits the other d rows and differs in target from every other such interpolant. Every remaining query belongs to an already represented pair. The interpolant omitting its partner can absorb that query under a source fault, while another interpolant gives the chosen reply and needs just a singleton fault. This establishes the n-1 or n optimum for these catalogues.

| d | p | Evaluation points | Families | n-1 wins |
|---|---:|---|---:|---:|
| 3 | 7 | 0..6 | 4096 | 3210 |
| 3 | 7 | 0,1,2,4,3,5,6 | 4096 | 3198 |
| 3 | 11 | 0..6 | 4096 | 3351 |
| 4 | 11 | 0..7 | 4096 | 2170 |
| 4 | 11 | 0,1,2,4,3,5,6,7 | 4096 | 1814 |
| 3 | 7 | 0..6, all 18 optional pairs | 262144 | 55881 |
| 3 | 7 | swapped as above, all 18 optional pairs | 262144 | 55592 |

The first five rows vary the twelve optional pairs among the first six rows, with all mandatory pairs and all singleton supports retained. The final two rows allow all optional cross pairs, including the seventh row. All 544,768 model/catalogue decisions agree with independent terminal-state enumeration and finite minimax (overlapping model families are not independent samples). Reassignment changes 278/4096 d=3 decisions, 642/4096 d=4, and 18,899/262144 in the full d=3 census. The controls share translation/scaling reduction and family-bitset encoding, but calculate terminal ambiguity by enumerating the actual states rather than the projective collision theorem. The d=4 control uses bitsets of 14,641 states. No simultaneous distinct causes, weighted costs, arbitrary redundancy n-d>4, arbitrary non-Vandermonde implementation, or real sensor validation.

## Reproduction and scope

Python 3.10+ standard library, assertions enabled. Use the source files in this directory and the complete local reproduction archive for frozen outputs, certificate records and SHA-256 manifest. The early development sign-normalization bug in one-dimensional inequalities was corrected before the retained runs; long continuous regressions were split to accommodate short execution timeouts. No benchmark speed claim.

Classical background: [Scott et al., constrained zonotopes and set estimation](https://doi.org/10.1016/j.automatica.2016.02.036); [Fourier-Motzkin elimination](https://mathworld.wolfram.com/Fourier-MotzkinElimination.html); [Ravagnani and Kschischang, adversarial network coding](https://arxiv.org/abs/1706.05468). Bibliographic priority and independent agent/human review remain open. No version bump, production change or license change.
