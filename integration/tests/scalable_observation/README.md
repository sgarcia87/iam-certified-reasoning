# Scalable exact observation planning (IAM v0.2.1)

Working research extension, 6 December 2026. Research direction: Sergi Garcia Mecinas; original one/two-reading optimizer developed with AI assistance; extension, proof and cross-checks by ChatGPT. This is finite-field linear algebra and sparse representation, not a priority claim or a general new learning algorithm. The source `modules/m01/dot_pair.py` is byte-identical to `observacion_escalable.py` in the supplied archive; the original description is retained in `DOT_ORIGINAL.md`. The original five-entry manifest and the 2,000-case test output were reproduced byte for byte before the extension. That original catalogue of 20,000 readings contained repetitions.

## Model and optimality objective

Given a prime p, an unknown x in F_p^D, consistent affine equations A x=b, target c x, candidate readings R_i x and nonnegative integer costs w_i, the planner minimizes lexicographically

    (number of new readings, sum of their costs, sorted original indices).

It does not minimize cost over all cardinalities irrespective of reading count. It assumes every reading is exact, with no nonlinear constraints, unknown error model or distribution over x. Readings are selected from a fixed finite catalogue. A report supplied by a caller is not authenticated by the mathematical checker.

## Quotient and exact compression

Let U=rowspan(A), t=c+U, and r_i=R_i+U in the quotient. For any consistent transcript with observed indices S, the target is identifiable if and only if t belongs to span(r_i:i in S). The sufficiency follows from a linear representation. For necessity, a direction h in ker(A) intersected with ker(R_S), on which c is nonzero, produces two compatible states with distinct targets. By scaling we may make c h=1.

Zero quotient rows are useless. Two nonzero quotient rows of the same projective direction are interchangeable: r_j=a r_i for a nonzero scalar a, so R_j x=a R_i x+known affine constant. A minimum-cardinality support cannot use both. Keep the representative with smallest (cost,index). Replacing a discarded row never increases cardinality or cost, or worsens the index tie-break at equal cost. Thus exact compression preserves all three minima. The returned linear identity uses ORIGINAL rows, not their normalized representatives.

## Exact search beyond two readings

For one or two new readings, use the online slope grouping on the quotient. An alternative implementation groups by projective direction and batch sorts each group's slopes by cost and index, rather than maintaining the online pair of entries. In one group, any pair with distinct slopes identifies t. A minimum cost/lexicographic pair is obtained from the cheapest entry and the cheapest entry of a distinct slope: if a candidate pair excludes the first, at least one of its members has a slope different from that first entry, so replacement cannot worsen the key.

After ruling out all supports of sizes smaller than k (k>=3), enumerate only the first k-2 indices of a prospective support in sorted order. Skip dependent prefixes: a cardinality-minimal support is independent. Contract their span, and apply the one/two-reading algorithm to the remaining suffix. The target is not in the span of the prefix or of the prefix plus one suffix row, since smaller supports have already been excluded. Each size-k support has exactly one such prefix. For each prefix the pair optimizer returns the least cost and index pair in that suffix. Comparing the resulting candidates proves the exact lexicographic optimum at size k when the entire stage has been scanned.

With U surviving projective directions, a stage has at most binom(U-2,k-2) prefixes, each scanning at most U rows. In field-operation terms the solver uses O(U^(k-1) D^2) at fixed k, after preprocessing, plus sorting and hash-table costs; at k=3 this is quadratic in U, not cubic. This is not a generally polynomial-time algorithm when k grows. For small k the independent verification route has the additional group sorting cost. A general sparse representation search is still combinatorial. No performance guarantee against arbitrary independent large catalogues is implied.

A feasible upper bound comes from adding independent rows in (cost,index) order until their span contains t, then dropping rows with zero representation coefficient. The rank bounds the size; this is not in general a cost-optimal plan. `max_size` (default 4, minimum 2) limits the completed search stages, NOT the size of this returned feasible upper plan. `work_limit` (default 500000) bounds the count of prefix and suffix rows scanned in stages k>=3, not elapsed time or the initial linear preprocessing. An interrupted stage returns a certified lower cardinality bound and an explicit feasible upper plan. If lower=upper, cardinality is proved optimal, but minimum cost at that cardinality is asserted only when the status is `optimal`. `bounded` never claims cost optimality. A timeout or invalid certificate in the gateway abstains rather than publishing an unchecked bound.

## Adaptive lower bound (exact affine model)

Suppose a deterministic policy chooses indices based on previous readings and must identify c x for every x satisfying the initial equations. Fix any consistent terminal transcript. Every state satisfying those equations and the reported values follows precisely that same path. The row-span criterion therefore applies at that leaf, independently of the values of the reports. Each identifying leaf must contain at least the minimum cardinality of a fixed support; among leaves with that minimum cardinality, its cost cannot beat the least fixed cost at that cardinality. A fixed optimum achieves these bounds. In fact, if total nonnegative cost alone is the objective, each identifying leaf costs at least the fixed minimum for that objective too (repeated queries can be removed). The same statement holds for zero-error policies guaranteed on every realization of their random choices. It does not cover bounded error, source failures, nonlinear domains, probabilistic success, unknown costs or restrictions that depend on the readings. It is not a claim that adaptation is useless in M4–M11.

## Certificates and observation loop

`m01/scalable_plan` accepts a structured problem with `p,A,b,c,R` and optional `cost,max_size,work_limit`. A feasible plan carries multipliers lambda, mu satisfying

    c = lambda A + sum(mu_i R_i) mod p,
    target = lambda b + sum(mu_i reading_i) mod p.

An inconsistency carries lambda A=0 and lambda b=1. A global impossibility carries Ah=Rh=0 and c h=1. Both are directly checkable. Plan feasibility is checked by its original-row identity; the cardinality/cost claims are checked by an exact deterministic replay using the batch-sorted low-order optimizer. Replay shares the reduction and prefix decomposition, so it is not a completely separate implementation or a succinct proof of optimality. Independent finite state enumeration below checks the entire planner. The common record hash binds the request; it is not a signature.

`m01/observe_exact` takes `{problem: previous_problem, previous: previous_certificate, observations: [[index,value],...]}`. It first verifies the previous certificate, appends the specified rows and values, and solves and verifies the new affine problem. Each index can appear once per batch; a previously observed index may be reported again and conflicts are detected. The next plan no longer needs already known quotient rows. Each subsequent request must supply the updated equations. Exact reports are caller-supplied premises, not evidence that the physical sensor is correct.

For the previously studied two-parameter lemniscatic model p=19, with x=(u,v), the degree-9 and degree-13 forms are -u and 10u-v. The initial minimum uses both. If the degree-13 value is 9, the next minimum needs only degree 9. On receiving value 17 there, v=11 modulo 19. Re-reporting 8 for the already known degree-13 value 9 produces an inconsistency certificate. The model describes a specified perturbation, not all solutions of the original differential equation.

## Reproduction

Run in the integration directory with Python assertions enabled:

    python tests/scalable_observation/test_scalable.py | cmp - tests/scalable_observation/results.json
    python tests/scalable_observation/test_gateway.py | cmp - tests/scalable_observation/gateway_results.json
    python iam.py examples/m01-scalable-plan.json

The standalone new planner uses the standard library only. Gateway legacy-record checks use the dependencies of the full integration. The 1,600 small cases use an independent enumeration of actual states and ALL support sizes; 180 constructed cases require 3 through 8 directions (30 each). 1,293 feasible problems are rerun with small budgets; 18 return bounded results. There are 1,601 rejected direct mutations. The distinct-direction pair case has 20,000 candidates and 199,990,000 possible pairs; the separate three-reading case has 20,000 candidates but only 201 projective directions, with 1,333,133,340,000 uncompressed triples and a measured prefix/suffix work count of 20,298. These are controlled synthetic examples, not runtime benchmarks against optimized libraries or general speedup claims. The observation loop has four direct checks. Five gateway cases, three gateway mutations and the 19 frozen v0.2.0 records passed. Existing module operations were not modified; this does not replay every historical subsidiary experiment.

The original private ZIP is retained by the researcher. New research code grants no new general software license. Prior permissions and rights remain intact.
