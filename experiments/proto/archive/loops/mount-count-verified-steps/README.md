# Counting a mount subtree across separately verified steps

## Question

Can the unchanged loop cut admit Linux `count_mounts`, preserving its nested
parent climb, full subtree count and delayed namespace write?
WK's completed `163930Z` ranking records a jump-limit rejection on **846 of
1,012 BusyBox paths**; [priority.csv](priority.csv) retains that selection.
This moves ahead of the allocator write candidate under the updated BusyBox
priority. Existing prototype READMEs do not measure this counting function.

## Setup

Extract the original function from canonical LLVM 18.1.3 IR in place. Linux's
`next_mnt` is already inlined into it: an outer subtree walk and a nested
parent climb. The original reads `sysctl_mount_max` once, subtracts existing
and pending mounts, walks the complete selected subtree, and writes
`ns->pending_mounts` only when the final count fits. Failure returns `-ENOSPC`.
An exhausted budget does not terminate the source walk early.

C++ emits the unsplit control, one step and a group of sixteen calls, using
the [unchanged cut](../integer-parser-verified-steps/shape.cpp).
Separate four-vCPU, 1-GiB KVM guests run the original native function and the
eBPF JIT. The source global has private backing in both guests; its volatile
read remains one recorded event. Checked adapters record actual source loads
and permit only the four-byte namespace output store. An independent recursive
tree model checks the visit order, count and final namespace value.

The 280 requests combine 0, 1, 2, 7, 32, 128 and 512 mounts; chains, sibling
lists, binary trees, combs and reversed siblings; and eight counter/limit
settings. A selected root has an outside parent and sibling, which the walk
must not visit. Cases cover early refusal, exact-limit success, late refusal,
empty trees and counters near `UINT_MAX`. Every suspension compares the
native access prefix and complete source bytes. Completed/invalid entries
must preserve the entire diagnostic record.

Actual image: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42; SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
LLVM/BPF target: 18.1.3, `v3`. This existing dirty image is distinct from
WK's current L1 image and pristine upstream Linux. Its verifier/JIT and
budgets are unchanged. No assembly lowering or new KOperation is needed.

## Result

| Form | Complete load | BPF slots | JIT bytes | Verifier work / states | Record bytes |
|---|---|---:|---:|---:|---:|
| Original loops | E2BIG: 8,193 jumps | unmeasured | unrun | 95,608 / 981 | 48 |
| One step | accepted | 248 | 1,284 | 367 / 26 | 208 |
| Sixteen calls | accepted | 311 | 1,569 | 430 / 34 | 208 |

The 1,000,000-instruction limit is unchanged. Complete named logs independently
verify the step and group. All **560** compiled comparisons pass:
**103,510 ordered reads/writes**, including 210 namespace writes, zero errors.
Native coverage has 105 successes (35 exactly at the limit), 55 fully walked
late refusals and 120 early refusals. Fifteen successful empty trees still
perform the source's unchanged-value store.

Both cuts execute: 16,900 outer advances and 8,505 parent climbs. Outer counts
match visits minus one; parent counts match the original trace's actual
last-child comparisons, case by case. All 26,920 pending prefixes pass;
single-step/group maxima are 1,022/63 pending entries. The original namespace
value remains intact until the source's final store.

## Compiler shape for U

The [shared exact shape](../integer-parser-verified-steps/README.md#exact-compiler-shape-for-u)
applies unchanged. Phase 1 resumes `count_mounts.bb.3`, the outer header with
the next mount and accumulated count already saved. Phase 2 resumes
`count_mounts.bb.4`, the parent-climb header with its updated parent already
saved. It must retain the outer count while climbing; it must not restart
the descendant or increment the count on each parent step.

The record has 26 eight-byte cells, including 20 conservative spills. These
retain the remaining limit, initial pending count, selected root, current walk
and climb pointers, intermediate addresses and selected exit values. Phase 0
captures arguments and reads the source global. Phase 3 is complete. Cell 4
holds the phase; cell 5 receives the signed source result only at completion.
The wrapper sign-extends `0`/`-28` before the common cut. Namespace writes stay
on their original successful exit, after the full walk. Sixteen-call grouping
limits work in one entry and supplies no source completion bound. No state
encoding is refined.

## What it teaches

A nested parent climb needs its own resumption position while the caller's
count and remaining budget stay saved. The cut preserves subtree boundaries,
late failure and the source's single final namespace update without shortening
the walk or increasing verifier limits.

The test uses private objects. Typed live mounts, namespace write authority,
locking, lifetime and compiled re-entry remain open. There is no product
change, native registration, new KOperation, full batch or WK admission gain.
The latest matching-image native-set ranking remains pending. Next distinct
BusyBox candidate: `name_to_int`'s decimal accumulation and overflow exits,
subject to WK re-ranking and the existing prototype measurements.

[Analysis](analysis.md), [measurements](measurements.csv),
[boundaries](boundaries.csv), [coverage](coverage.csv), [native](native.csv),
[comparisons](cases.csv), [attempts](attempts.csv).
Compressed raw: `results/proto-mount-count-20261012-01/` (execution) and
`-02/` (exact-object named loads only).

```sh
python3 experiments/proto/archive/loops/mount-count-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/mount-count-verified-steps/retry.py --raw results/<fresh-run> --out results/<fresh-named-run>
python3 experiments/proto/archive/loops/mount-count-verified-steps/extract.py --raw results/<fresh-run> --retry results/<fresh-named-run>
```
