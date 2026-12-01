# A discarded frame conflict could return on a later loop edge

A compiler analysis that forgets a conflicting frame origin must not interpret that absence as permission to recover either origin from the next incoming edge. Otherwise worklist iteration can alternate between an exact frame and no frame rather than converge. [Join repair](https://github.com/eunomia-bpf/ebpfos/commit/4a357656b9a6c761f9e013d46a75fa2070af289d).

## What happened

On 2026-09-24 at 20:28 UTC, [4a357656](https://github.com/eunomia-bpf/ebpfos/commit/4a357656b9a6c761f9e013d46a75fa2070af289d), “Keep arena frame conflicts monotone at joins,” added a per-instruction set of conflicting registers to the retired arena-pointer analysis. Its merge omitted a register when two incoming frame origins differed, but copied a later origin when that register was absent. The patch remembers conflicts and removes those registers from every subsequent merged frame map in that worklist. It changes one source file and supplies no fixture, raw results path, timing or KVM verdict.

The whole [historical analysis function](https://github.com/eunomia-bpf/ebpfos/blob/4a357656b9a6c761f9e013d46a75fa2070af289d/tools/component-gen/target_upstream_jit_request.py) includes another worklist keyed by instruction and call context, plus saved-caller merges. Both still call the original merge without the new conflict set. Inference: the committed repair covers the first worklist's explicit frame conflicts, not every join in this function. No repeating input or nontermination is executed by this review, and the patch's short body identifies no actual hung run.

## Root cause

The era-end [merge and both worklists](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/tools/component-gen/target_upstream_jit_request.py) retain the same distinction: persistent conflict sets in the first worklist, the original merge in the contextual and saved-caller paths. This confirms the source-coverage gap at September 30; it does not establish a reachable repeating input or an actual hung run.

Inference from the [complete function](https://github.com/eunomia-bpf/ebpfos/blob/4a357656b9a6c761f9e013d46a75fa2070af289d/tools/component-gen/target_upstream_jit_request.py): a missing dictionary entry represented both “no fact seen” and “origins disagree.” Merging origins A then B removed the entry; merging A again restored it. A loop repeatedly delivering those states could therefore undo the earlier loss of precision. This is a host-analysis state-domain error, not stock verifier nontermination or permission to alter its analyses.

## Options and trade-offs

A persistent conflict marker is a small repair that prevents lost disagreement from becoming an exact frame fact again; it can conservatively lose precision. A proper compiler fact domain with distinct unseen, known and conflicting states requires more analysis work, and its joins must be consistent across call contexts. An iteration cap merely bounds host work and must leave the result unresolved rather than crediting the last arbitrary frame. These are inferred alternatives from the [merge and repair](https://github.com/eunomia-bpf/ebpfos/commit/4a357656b9a6c761f9e013d46a75fa2070af289d); no preparation-time comparison was measured.

Preserving actual source object/frame origin supports faithful Linux compilation, but a converged host analysis grants neither stock pointer authority nor lifetime/bounds proof. Repair the corresponding C++ LLVM analysis where needed and retain unresolved source dependencies; restoring the old bytecode cast insertion would change the wrong layer. Analysis convergence affects build effort, not demonstrated runtime speed. [Design Compilation and Verification](../../docs/design.md), [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Decision and rule location

The first historical worklist retains frame conflicts monotonically. Coverage of the contextual joins remains an inferred, historically **open** gap; that analysis/cast route is retired. Current faithful source analysis belongs to [design P2–P4](../../docs/design.md), with no separate verifier analysis authorized by [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Use repeated joins in different predecessor orders: A, B, A must not recover A after disagreement. Exercise loops, separate call contexts and saved-caller state independently; record an unfinished analysis as such. These are proposed host controls, not runs by this workstream. The [whole function and limited repair](https://github.com/eunomia-bpf/ebpfos/blob/4a357656b9a6c761f9e013d46a75fa2070af289d/tools/component-gen/target_upstream_jit_request.py) show exactly where the same merge still survives.
