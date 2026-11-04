# Mutable table reads needed real loads at constant addresses

An initialized global array can still change after initialization. A finite
index domain may let the compiler expose exact source addresses to the stock
verifier, but it does not justify replacing mutable reads with initializer
values or changing the shared object.

## What happened

On 2026-10-10 [ba7fd7ef](https://github.com/eunomia-bpf/ebpfos/commit/ba7fd7ef)
introduced a separate finite mutable-array lowering for three WK offset
failures: `cachemode2protval`, Intel and Zhaoxin event maps. The original
cache-mode baseline rejected an unbounded offset; the fixed original global
body admitted, growing from nine to 46 slots and processing 50 instructions.
All 4,096 separate native/BPF KVM pairs matched six observed words, covering
all eight valid inputs. The other two bodies emitted 61 rather than nine
slots, but their admission and execution remained unmeasured.

`results/v-finite-loads-20261010.tar.gz` retains `summary.json`, the baseline
verifier failure, fixed differential and host controls. Its host summary
records 352 matching pairs, four mutable updates, all four supported widths
and eleven exclusion controls. The [preserved type report](../history/2026-10-10-v-verifier-rounds.md)
retains the recipe; WK full-image gain remains pending. This lane read the
archive in place and reran none of those controls.

On 2026-10-10 commit `dbee6e038814edbfa3919b75ba40fe59de9e394f` extended this same rule to fixed scalar record fields. `ktime_get_ntp_seconds` and `ntp_tick_length` both changed from seven to four slots; NTP independently admitted in the focused check. The varied-update control matched 4,096 separate native/BPF pairs, with two exports independently verified and 266 processed instructions; host controls matched 5,200 pairs over 100 updates. The original NTP comparison exercised its zero-initialized field only, so the varied-update control supplied the missing mutation coverage. Raw: `results/v-core-offsets-20261010.tar.gz`; [type report](../history/2026-10-10-v-verifier-rounds.md). The [record-stride counterexample](record-stride-wrap.md) remains unlowered.

## Root cause

The dynamic address exceeded what the stock verifier could establish for
this body. The existing immutable-table rule deliberately excludes mutable
storage. Its initializer describes initial bytes, not all later reads;
inference: applying initializer substitution would erase source updates.

## Options and trade-offs

Leaving the dynamic load preserves Linux but retains this rejection. The
chosen lowering branches to constant-address loads of actual complete
integer cells and joins their values: each defined source execution still
loads its original cell once, preserving metadata, storage and writers.
Normalized modular GEP arithmetic preserves wrapped defined addresses;
the default existing-cell read covers only undefined out-of-allocation
source loads. This costs branches/code size and compiler work; no runtime
performance was measured. Freezing initializer values would be cheaper
code but change mutable semantics. Copying the object per call would change
sharing. [Design P2/P3/P4](../../docs/design.md) favors source-derived lowering with
stock proofs, without inventing pointer/write authority.

## Decision and rule location

[Scalar table reads](../history/idioms/constant-tables.md) owns the soundness argument;
[finite_global_loads.h](../../tools/componentizer/idioms/finite_global_loads.h)
implements the separate rule. It handles actual arrays of at most 32 rows,
selecting complete i8/i16/i32/i64 cells or supported constant record fields
with exact byte extents and the idiom's stride proof. Pointer cells, partial layouts,
weak/external initialization, TLS, volatile/atomic reads and larger arrays
remain loads; already bounded indices stay unchanged. The design and stock
limits are unchanged, and the focused success is not a whole-image delta.

## Notice it early

Inspect mutability, actual allocation type and source updates before choosing
a table lowering. Check that the transformed execution reads exactly the
selected live cell, including modular addresses. Include update-bearing host
controls and original-function KVM evidence; keep code-size and admission
results separate from runtime performance.

## Related lessons

[Immutable table bounds](immutable-table-bounds.md),
[nested modular addresses](nested-table-modular-addresses.md),
[shared-state extraction](shared-state-extraction.md),
[constant storage address chains](constant-storage-address-chains.md),
[native entry string attributes](native-string-attribute-removal.md).
