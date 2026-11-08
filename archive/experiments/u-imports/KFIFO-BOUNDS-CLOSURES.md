# Original FIFO closure with tighter constructor bounds — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Same 32-byte caller: 4 compiled/0 admitted/0 running → 4/4/4.**
Original `__kfifo_init`, `__kfifo_in`, `__kfifo_out`, `__kfifo_out_peek` remain
one complete closure. Separate four-vCPU native/BPF KVM guests match 1,024
pairs; fresh stock load of the exact object in the canonical image passes.
Distinct U bodies remain **65/65/65 (+0)** because the four bodies already
passed with 64-byte backing. Logical source capacity remains 8 or 16 bytes.

The C++ private scalar analysis now exhaustively transfers a small domain of
source-bounded integer leaves through arithmetic, comparisons, casts and
selects. Repeated SSA values retain their correlation. LLVM constant folding
evaluates every assignment; source LLVM ranges/known bits overapproximate the
leaves, and every private caller contributes. Unsupported/oversized domains
are declined rather than sampled. Only a proven constant identity is emitted.
[Design and limits](../../history/2026-10-10-kernel-writes-before-typed-control.md#retaining-a-constructors-finite-scalar-correlation).

The source constructor's mask becomes bounded by 15, rather than the previous
broad mask fact. Five observations, each with two selector assignments, cover
the consumers' two/one/two caller contexts. The source copies, fields, pointer
cells, barriers, signatures and complete bodies stay. Field declarations are
unchanged: six scalar fields, one pointer-argument store, two borrowed byte
paths and four byte-output stores. No kernel or verifier change is needed.

Controls exposed an earlier undef operand being simplified during ordinary
inlining, before the load observer saw it. C++ now conservatively excludes
the connected defined call context with any executable undef/poison origin,
before inlining; debug-only locations are ignored. This also covers an origin
in a called producer. Uninitialized observations retain the existing later
check. Nine controls cover correlated/independent selectors, signed/wide
domains, undef/poison operands, producer-return/store origins and multiple
callers. All 1,028 defined host cases match, and rerunning the pass adds no
identity. Existing 8,192 scalar cases and 10,144 minimum-distance pairs pass.
The current 318 M2 host tests pass.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-kfifo-tight-20261007/repeat`, `results/u-kfifo-tight-20261007/repeat/native-kvm.log`, `results/u-kfifo-tight-20261007/repeat/bpf-kvm.log`, [results/u-kfifo-tight-20261007.tar.gz](../../results/u-kfifo-tight-20261007.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#kfifo-bounds-closures).
