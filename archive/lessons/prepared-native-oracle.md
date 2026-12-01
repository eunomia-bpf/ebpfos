# A prepared retry reused an obsolete native oracle

A prepared test can rebuild the candidate while retaining an obsolete native oracle, producing an apparent differential mismatch before the operation under test. Cache reuse needs to follow the source actually consumed by each arm. [Observed retry](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## What happened

On 2026-10-10, [ad4b9007](https://github.com/eunomia-bpf/ebpfos/commit/ad4b9007) published the initial and corrected insertion comparisons.

The typed-store topology control changed its private LRU initializer to keep
`next_inactive_rotation` valid for the source node type. Candidate fixture code
rebuilt, but `--prepared` reused the native executable compiled with the previous
initializer. The first insertion comparison matched **48/64** snapshots: on an
active-node input with bit 3 set, native rotation index was 6 and BPF was 4.
That difference preceded insertion and was not a compiler/verifier semantic
failure. Both runs are retained in `results/u-modeled-store-20261010/`.
[Analysis and two-stage CSV](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md),
[detailed snapshots](../archive/experiments/u-imports/typed-store-effects-20261010.csv).

The [two-stage CSV](../archive/experiments/u-imports/typed-store-oracle-rebuild-20261010.csv) retains 48/64 then 64/64 matches. Separate four-vCPU native/candidate guests used the canonical native image and diagnostic Linux #2 based on `39766d799`, LLVM 18.1.3 and unchanged verifier budgets. Rebuilding this driver supplied a new execution comparison, not a reinterpretation of the old 48 matches. [Complete identities and scope](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## Root cause

The prepared path reused the native executable although the shared initializer had changed. Candidate rebuilding alone did not keep the test arms' initial state equal. The differing rotation index existed before insertion, and the rebuilt oracle removed that difference with the same candidate image. [Original and corrected evidence](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md).

## Options and trade-offs

Blindly reusing a prepared executable is fast but reproduced the wrong initializer here. Rebuilding the small native driver costs host work and restores the intended same-input comparison. Content-based reuse of its actual reached sources/tools could also work, but needs more orchestration and is an unmeasured alternative. Changing BPF output to fit the stale oracle would alter the source operation rather than repair evidence. A return-only check is cheaper but misses the observed rotation mismatch. No preparation or runtime speedup was measured; these choices affect test validity, not stock acceptance. [Measured mismatch and repair](../archive/experiments/u-imports/typed-store-modeled-lifetime-20261010.md), [design differential oracle](../../docs/design.md).

## Decision and rule location

Rebuilding the native driver from the current initializer gives **64/64**
identical insertion snapshots with the same candidate image. `run.py` now
rebuilds that small driver on a prepared retry. Rebuilding is inexpensive and
catches this observed mismatch without inventing a broader identity gate.
Preparation caching is useful for unchanged canonical extraction and BPF
compilation, but it cannot make a changed oracle's old executable current.

The repair lives in [the published test runner](https://github.com/eunomia-bpf/ebpfos/blob/ad4b9007/tests/typed-pointer-stores/run.py). [Design P4 and Measurement](../../docs/design.md) owns separate native comparisons; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest retained evidence. No product admission gate or verifier change was added.

## Notice it early

Compare initial state and every affected field, not only return values: a
return-only insertion check would have missed this trap. Here all fourteen
list edges, counts, rotation, node CPU/type/ref/pending-free and result are
compared. Padding and general lifetime are not proven. The real LRU BPF writer
still rejects, so its native outputs are explicitly unmatched.

Check prepared retries after changing a fixture initializer and compare the pre-operation state as well as final effects. The cited mismatch was resolved by a rebuild, not by rerunning unchanged candidate compilation or discarding failing rows.

The [October 20 string-helper batch](../experiments/rt-live/string-batches-20261020/analysis.md) caught another oracle-fixture error before publication: its independent expected result used byte subtraction (−76), while original Linux `strncmp` returns −1/0/+1. Correcting that expectation gave 24,576 exact native/compiled results and the same number of observed published-entry calls. The first native failure remains in the raw output and CSV; no compiler change or sign-only output comparison was needed.

## Related lessons

[Evidence-cache validity](offline-cache-validity.md), [current baseline before candidate](current-baseline-before-candidate.md), [union trust modifier](union-pointers-and-expired-rcu-share-trust.md), [oracle phase state](protocol-oracle-phase-state.md).
