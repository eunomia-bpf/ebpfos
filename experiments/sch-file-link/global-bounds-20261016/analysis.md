# Bound accesses to one-word kernel globals

**fair.c16/87 linked (+1), scheduler183/827;224 active together.**
`sched_balance_trigger` is the new original. Core74/331, rt5/42 and
deadline15/76 remain unchanged. [Every file](files.csv),
[all827 originals](functions.csv). No file is complete. Relative to SCH's
initial retained switch,40 more scheduler functions are linked in place.

Raw: `results/sch-global-bounds-20261016-02/`; initial raw-index variant and
its failed wrapping control: `results/sch-global-bounds-20261016-01/`.
This ports PX2's existing C++ word-bound prototype to the product compiler,
with a modular-address correction. No whole-image batch, kernel rebuild,
new native interface/KOperation, verifier change or budget increase is used.

All778 compiled originals in the827-member scheduler are inspected:
49 units/68 accesses change. Every changed unit takes normal preparation:
44 retain preparation failures,5 emit,1 links and4 refuse loading.
[Complete class](class-scan.csv), [source sites](sites.csv), [counts](counts.csv).
The223 baseline entries remain. No earlier admission is claimed lost or
recovered from a different compiler cohort; this is an in-place binding gain.

`checked_global_words.cpp` recognizes complete eight-byte `.ksyms` storage
and a stride-eight scalar access. At the actual memory operation it checks
the effective displacement, then uses a constant-zero GEP. It preserves the
existing load/store, volatility, metadata and live Linux allocation; escaping,
atomic, vector and padded-stride cases remain unchanged. It adds no pointer,
reference, lifetime or write fact. All5 candidate owner tables remain equal,
[comparison](owner-tables.csv). Integer32–64 failure returns -ERANGE bits
outside callback closure; other interfaces use the existing terminal operation.
Caller error propagation and full source error-path equivalence remain open.
[Soundness and scope](../../../docs/idioms/constant-tables.md).

The initial raw-index check rejected a defined non-inbounds i64 index2^61
whose stride-eight address wraps to byte zero: native read0, guarded read
18446744073709551582. [Actual counterexample](wrapped-control.csv).
The product checks the low N−3 index bits, where N is the pointer index width,
and retains that original address. Eleven compiler controls,60 valid host
read/store pairs (including wrapped indices),6 out-of-allocation error checks
and repeated-pass stability pass. Nine pipeline and2 optimizer-cache tests
pass. [Controls](controls.csv). Host diagnostics are not kernel execution.
The earlier generic variant is withdrawn; its separate KVM224 result adds
no extra linking credit. The final variant is rerun below.

Three owned four-vCPU/2GB KVM arms run native Linux separately, positive
activation and forced workload failure. Both compiled arms link224, reject
4 new candidates and restore224, with zero controller/cold-link errors.
[Arms](arms.csv), [entry-byte counts](entry-bytes.csv). Positive29 and
forced24 complete blocks match the native arm's2;2 positive blocks use the
final cohort. The219-byte forced partial tail gets no complete-block credit.
[Workload](workload.csv). Individual source hits, return/state differentials
and per-call timing remain unmeasured; calls retain one direct entry JMP.
The unchanged image is Linux7.1.8/Clang18.1.3 with its historical2,048-subprogram
setting, not an upstream256-budget image claim.

The product WK recipe builds `global-bounds.so` and runs the pass after final
native reconciliation on L1 images. Frozen recipes stay frozen. RT accepts
the same generic `--global-bounds-pass`; it runs before late NULL checks.
WK should capture this committed compiler for its next serialized run.
P/SC retain actual prototype/dispatch obligations; U/V retain the remaining
extent, writable-destination and trusted-pointer failures in the four refused
candidates. Exact failures are in functions.csv. No per-function compiler case
or configuration is introduced.

`current-functions.json.gz` is the224-entry RT handoff; `artifacts/` retains
the new ELF/owner-table/final-IR triple. `inputs.zip` retains all49 transformed
inputs and5 emitted products. The earlier fair/rt/deadline build roots retire
after their reports/extracts were pushed: [retirement](retirement.csv).

All remaining SCH build roots are now removed, leaving zero SCH `.build`
trees. All224 handoff artifacts and compressed replay inputs remain available.
[Final cleanup](final-retirement.csv). File-block sums follow aliases and can
count the same allocation more than once; the retirement extracts label them
as such, not as measured filesystem reclamation. This also corrects the older
core cleanup's1.69GB wording. Original raw counters remain unchanged.
