# Tracer eligibility iterator result, 2026-10-13

The compiler cuts the non-NULL `t_next.7629.bb.4 → t_next.7629.bb.3` edge
after selecting the rejected tracer's successor. The cursor PHI stores
precede pending. Resumption starts at that successor's eligibility-byte
read, preserving the earlier global-bit-clear branch by its phase. It
does not repeat the flags gate or once-only position update. A flag-value
cell is unnecessary for this measured IR: the value has no later use.
[Exact compiler shape](README.md), [all 15 cells](saved-state.csv).

WK's `wk-20261013T184705Z` records a loop-bound failure on 841 overlapping
BusyBox paths. The body is the tracer iterator, distinct from the prior
trace-event `.8193` measurement. It was inspected but unexecuted in that
earlier two-function source extraction, retained at
**`results/proto-trace-format-20261013-preflight/`**. New reduction/layout
records are in **`results/proto-tracer-next-20261013-preflight/`**. No
canonical IR, BTF or guest image is copied. [Selection](priority.csv),
[attempts](attempts.csv).

The first complete pair succeeds in
**`results/proto-tracer-next-20261013-01/`**. Frozen C++/C/controller sources,
LLVM modules, objects, compiler and separate guest output are compressed
there. The Linux #63 diagnostic KVM image, LLVM 18.1.3 and QEMU 8.2.2 are
identified in `context.json.gz` and the command/serial logs. WK's L1 image
differs. The native guest runs 8,800 originals and observed clones against
identical private inputs; results and complete source-input bytes match
the independent fixture model.

The unsplit fixture rejects for an infinite loop at instruction 61 after
105 processed instructions. One step and its sixteen-call group receive
named independent checks at 317/384, with the unchanged 1,000,000 limit.
Both admitted forms execute in the separate compiled guest: **17,600
comparisons / 322,680 ordered accesses / 17,600 position writes**, zero
errors. Every pending memory/trace prefix matches native replay and keeps
the answer sentinel. Final return, all input bytes, repeat completion and
invalid phase agree. [Measurements](measurements.csv), [cases](cases.csv).

The extract independently parses the native stream, including NULL branches,
the single flags read where reached, per-candidate eligibility and next-link
reads. It recovers **56,576** back edges, equal to single-step suspensions;
the group suspends 2,496 times. Global arrays make no eligibility reads;
NULL previous/successor cases make no flag reads. High/unrelated flag bits,
forward/reverse chains and first/last eligible patterns retain source results.
[Coverage](coverage.csv), [edge counts](boundaries.csv),
[compact per-case native extract](native-edges.csv). Maximum suspensions
61/3 are tested coverage, not a new source bound.

No source bound, native entry, KOperation, product path or verifier rule is
changed. The adapters prove private map access only. Live typed tracer
storage, source locking/lifetime and continuation scheduling remain open;
concurrent flag changes are unmeasured. Original admission, closure and
BusyBox boot gains remain unmeasured. WK alone owns full runs.
