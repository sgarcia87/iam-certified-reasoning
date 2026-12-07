# Matched-output SymPy comparison and shared-premise certificates — v0.2.2

6 December 2026. Research direction: Sergi Garcia Mecinas; original benchmark developed with AI assistance, reproduction and extensions by ChatGPT. This is a local synthetic benchmark of specific mathematical tasks, not a general comparison of symbolic systems or language models.

## Reproduction of the original studies

The five-entry expanded and eight-entry initial manifests passed. The pinned v0.2.0 integration manifest also passed (SHA-256 `26dd216dd65f6170f1baf0f4056e4affbbdbb8a428123da64813742ed33ae0db`). The complete expanded experiment was rerun on Python 3.13.5/SymPy 1.14.0: all 1,652 per-case records, grouped counts and 24 gateway smoke results agreed exactly with the supplied JSON (timings excluded). Of 1,620 agreements, 1,596 are verified results and 24 shared search-limit abstentions. There are 32 additional IA_m abstentions, no contrary verdicts. The initial benchmark's 240 direct backend checks and its composition example passed; its complete per-request subprocess replay timed out at 150 seconds. The stored Qwen predictions were not regenerated. Do not add these overlapping studies together or interpret BPSW acceptance above 64 bits as a primality proof.

The original optimized control, a single augmented SymPy DomainMatrix RREF with the same type of witnesses, reproduced a 3.62–6.36x ratio of median certificate-generation times (original 4.03–6.89x). The control performs an RREF on the entire augmented matrix, including the identity columns, whereas IA_m stops elimination at the premise columns. Both outputs passed the same verifier; this is not an assertion of algorithmic novelty. See `dot_replay.json` and the two verbatim expanded scripts under `dot_original/`. The original v0.2.0 source is available at [commit c3bc05f](https://github.com/sgarcia87/iam-certified-reasoning/tree/c3bc05f29c0c85b6b23ac62948a1f5216490d455/integration). From a separate writable directory run the original `contraste.py --base /path/to/v020/integration`, followed by `control_optimizado.py --base ...`. Their outputs include local timing variation. The full original archives remain in the private audit bundle, not duplicated in this repository.

## Stronger controls

`benchmark.py` reconstructs the original 240 linear cases from seed 6061735 and generates another 240 dense mixed-row cases from a fixed different seed. Four in-process methods use the identical mathematical certificate checker: original IA_m, SymPy RREF auto, SymPy GJ_dense, and an exact NumPy int64 Gauss–Jordan control. Each case is timed three times in a shuffled order. There is no FLINT backend installed in the tested environment (`GROUND_TYPES=python`). All 5,760 timed generation/check executions agreed with the respective known status. Comparisons are of warm functions, not cold imports, CLI start, JSON or network. The NumPy implementation performs only integer arithmetic: every entry is reduced modulo p<=100000, products/subtractions fit int64, inverse pivots use Python pow. It is included as an optional batch backend, not assumed faster at every size.

For the original 64-variable cases, median generation+verification time is 1.892 ms (IA_m), 6.305 ms (SymPy auto), and 1.163 ms (exact NumPy). For the fresh dense cases of the same size, 2.434, 9.676 and 1.377 ms respectively. Thus the original advantage against SymPy persists but does not extend to every conventional implementation. No comparison against a FLINT-accelerated SymPy or other native finite-field library was performed.

## Shared premises, many claims

`m01/linear_batch` reduces [A | b | I] once, retaining the row transformation and pivot columns of A. If a zero left row has a nonzero right side, its transformation row supplies a contradiction for every claim. Otherwise it constructs a common model x. For each c, subtract its pivot-coordinate combination of the reduced rows. A zero residual gives a multiplier lambda such that lambda A=c, hence c*x=lambda*b. A nonzero residual at a free column gives a null direction z with c*z=1, and two models, one satisfying and one refuting the requested value. This is classical reuse of elimination, not a new inference principle. The checker verifies each target independently using the original modular-product verifier, not the solver or reducer. No guarantee is claimed for arbitrary nonlinear relations.

The request contains `A,b,p,n,claims` (1–128 claims, each `c,value`; optional `backend` = `python` or `numpy`). Input bounds are explicit. Both reducers produce independently checked outputs. 1,200 additional claims in small spaces agree with exhaustive state enumeration; both backends produce identical certificates in these cases. On 36 premise systems with 32 claims apiece (1,152 claims), four routes (repeated IA_m, shared IA_m, shared SymPy, shared NumPy) agree. 72 batch mutations are rejected. At 64 variables the median batch combined time is 189.412 ms when independently reducing for each claim, 15.421 ms when reusing IA_m's reduction, 27.364 ms for matched shared SymPy and 9.444 ms for the optional shared NumPy backend. The comparison with repeated IA_m is a measure of reuse, not an advantage over a competitor forced to repeat its work. `benchmark_summary.json` records all sizes, not just favorable ones. Raw samples are included in the private bundle and can be regenerated; times vary.

## Candidate proposals for primality

`m08/prime_with_hints` accepts a candidate integer and a proposed partial factorization of n−1. `m08/next_with_hints` additionally accepts a start, candidate and cap. The hints are not trusted as primes: Pocklington recursively verifies factors, divisibility, witness equations and sufficient factored part. For a next-prime certificate, every integer between start and candidate must have its own exact compositeness witness. Missing evidence yields abstention. SymPy can propose candidates and factor hints; no affirmative BPSW result is used as proof. This new interface resolves the archived failure at 6942279637065511043 using factor hints 2, 37001339, 93811194739, and verifies all 18 intervening integers after 6942279637065511024. It does not claim that all 31 larger-number abstentions are resolved or that the original score changes.

## Run

Python 3.10+ and the pinned integration dependencies; assertions enabled. From integration/:

    OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python tests/sympy_comparison/benchmark.py --output /tmp/benchmark_results.json
    python tests/sympy_comparison/test_gateway.py
    python iam.py examples/m01-linear-batch.json
    python iam.py examples/m08-next-hints.json

The gateway tests verify four new requests, reject 12 record mutations and three invalid requests, and check 19 frozen v0.2.0 records and a v0.2.1 compatibility case. No new license, general superiority, or publication-priority claim is made. Original source manifests and scope boundaries are preserved.
