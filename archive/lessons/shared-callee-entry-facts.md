# A shared callee was analyzed as a single-caller tree

The old request compiler's pointer analysis required at most one retained incoming call per function. Real shared callees need an entry fact that holds for every entry path; rejecting the second caller loses supported source structure, while assuming the first caller's facts can authorize the wrong value on another path. The September repair changed the analysis to intersect caller facts and include independent entry paths. [Repair](https://github.com/eunomia-bpf/ebpfos/commit/c3f749b1630e53cd435de9a9c56a6ba112ca0828).

## Compiled native forwarders, 2026-10-15

The [CPU-call attribute counterexample/CSVs](../archive/experiments/u-imports/cpu-call-attributes-20261015/analysis.md)
finds a current recurrence: one forwarder per native target copied the first
call site's LLVM attributes into a body also used by a caller with different
attributes. A valid two-call alignment control fails the old compiler's
exact attribute comparison. Sharing by target and complete attribute list
preserves each caller's facts, at the cost of another compiled body when
attributes differ. All22 host cases pass. A complete17-original paired KVM
scope retains1 admission, new0/lost0, with every ELF and writer table equal;
four modified sharing programs admit load-only. No corrupting execution,
new original admission, pointer lifetime or runtime speedup is claimed.
The canonical contract remains in [memory-model.md](../history/idioms/memory-model.md);
this record does not turn call-site optimization facts into BTF authority.

## What happened

On 2026-09-08 [c3f749b1](https://github.com/eunomia-bpf/ebpfos/commit/c3f749b1630e53cd435de9a9c56a6ba112ca0828) replaced the forest walk for must-pointer and must-stack-pointer arguments with a topological walk over retained acyclic calls. The prior implementation explicitly refused multiple incoming edges; this is not evidence that it silently granted the first caller's authority. The replacement waits for all incoming edges, intersects their argument masks and seeds an independently entered registration root with no established arguments. Pointer-binding records are filtered by both the call-site fact and the resulting common callee fact. That historical bytecode analysis is not a stock verifier extension or current product implementation. [Complete source patch](https://github.com/eunomia-bpf/ebpfos/commit/c3f749b1630e53cd435de9a9c56a6ba112ca0828).

The retained stack-argument fixture has callers a and b enter c with R1 derived from their stack pointers; the common mask retains R1 and both edges. Replacing b's argument with an immediate makes c's mask empty. Listing c as an additional independent entry also empties that mask, even when both ordinary callers carry stack pointers. These are host-analysis assertions, not a new execution result or a proof of complete pointer ownership. The [contemporary TODO](https://github.com/eunomia-bpf/ebpfos/blob/d755501e3/docs/implementation.md) attributes 40 focused tests passing and request regeneration with 1,436 components and eight frames to `results/call-graph-repair-20260908T0130/`; the small commit itself retains no separate KVM admission witness for the shared-callee fact. [Committed fixture](https://github.com/eunomia-bpf/ebpfos/blob/c3f749b1630e53cd435de9a9c56a6ba112ca0828/tests/target-upstream-jit-request/test_pointer_provenance.py).

The next four-vCPU request, v50, still failed at the instruction budget. Its initial string-scan diagnosis was later superseded by the [wrong section-call target](section-call-addend-selected-preceding-function.md). Passing the analysis controls therefore supplied neither full source call closure nor BusyBox execution. [Contemporary failure and correction](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md).

On September 16 the sentinel specializer inspected every incoming call's resource, but chose `max(resource_bytes / 16)` for the shared body after checking only that defaults agreed. Each table was checked for a final NULL and no interior NULL; their extents were not required to agree. **Inference from the complete specialization block:** a shorter table's terminator can therefore reach the comparison with countdown remaining, and a following prefetch can pass that source table's end. Even remaining within a larger containing map would not preserve the shorter table's source stop. No mismatched-table execution is retained in the inspected fixture, so this is an untested generalization gap, not an observed corrupting guest. [Caller/resource checks and maximum selection](https://github.com/eunomia-bpf/ebpfos/blob/7276ba072557d08ca20e73600338ad0df6efa84d/tools/component-gen/target_upstream_jit_request.py), [single-table fixture](https://github.com/eunomia-bpf/ebpfos/blob/7276ba072557d08ca20e73600338ad0df6efa84d/tests/target-upstream-jit-request/test_immutable_sentinel_loop_bound.py).

## Root cause

A single-caller tree assumption was retained after the compiler kept a call graph with shared children. Entry facts also needed to include an independent root with no established ABI argument facts. Inference: taking a union or trusting one edge would be unsound, but the inspected old code's demonstrated behavior was refusal, not an observed unsound union or guest corruption. [Old and repaired analyses](https://github.com/eunomia-bpf/ebpfos/commit/c3f749b1630e53cd435de9a9c56a6ba112ca0828).

## Options and trade-offs

Keeping one caller and replacing the rest with stubs simplifies analysis while changing Linux's real call graph; it is excluded today. Refusing every shared callee retains uncertainty but obstructs legitimate compilation. Intersecting facts requires examining all entries and can lose useful context-specific information, yet supports one faithful common body. Specializing or inlining bodies per established caller can retain stronger facts at additional analysis, text-size and verifier-work cost. None of these source transformations grants missing lifetime, field bounds or stock pointer authority. The historical repair covers a retained acyclic graph, not recursive source closure; a current C++ LLVM analysis must handle its actual source graph without weakening stock checks. No runtime timing was measured here. [Repair scope](https://github.com/eunomia-bpf/ebpfos/commit/c3f749b1630e53cd435de9a9c56a6ba112ca0828), [design P2/P3/P4/P6](../../docs/design.md).

For a shared lookup, requiring equal established table extents is cheap and conservative, while refusing valid callers with different extents. Inlining or specializing by source extent preserves their distinct stop points at extra text and verifier-work cost. Passing a source-justified count can preserve one common body where its real source contract permits it. Taking the largest caller's bound alone supplies neither the smaller allocation's bounds nor its terminator behavior. These are inferred options for the observed maximum selection; none was executed in this audit. [September specialization](https://github.com/eunomia-bpf/ebpfos/blob/7276ba072557d08ca20e73600338ad0df6efa84d/tools/component-gen/target_upstream_jit_request.py), [Design Compilation/P4/P6](../../docs/design.md).

## Decision and rule location

The shared-entry analysis was repaired in the old packer, whose stub/projection route is retired. [Design Compilation and typed component exports](../../docs/design.md) requires complete source calls and facts justified on every supported entry; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids dropping structure to hide a verifier rejection or adding a project verifier. The September sentinel extent obligation was not established for unequal callers; that route is retired. General pointer/call closure remains **open**, independently of this host-analysis correction. [Current plan](../../docs/implementation.md), [historical limits](https://github.com/eunomia-bpf/ebpfos/blob/206f9faf212e1096b3c0f330eed51a8807a3f99d/docs/implementation.md).

## Notice it early

Include a diamond call graph with a shared callee, then vary one caller's argument class and add a separate entry path. Check the common function fact separately from each caller's fact and retain uncertainty when a path lacks evidence. These suggested controls follow the committed fixture; this workstream executed none. [Retained test](https://github.com/eunomia-bpf/ebpfos/blob/c3f749b1630e53cd435de9a9c56a6ba112ca0828/tests/target-upstream-jit-request/test_pointer_provenance.py).

For immutable lookups, vary both the callee entry and the actual allocation extent. A long table and a shorter table sharing one body expose an invalid maximum-bound assumption; asserting only that the chosen constant fits the immediate does not exercise it. This is a suggested control, not a KVM result. [Historical maximum-bound implementation](https://github.com/eunomia-bpf/ebpfos/blob/7276ba072557d08ca20e73600338ad0df6efa84d/tools/component-gen/target_upstream_jit_request.py).
