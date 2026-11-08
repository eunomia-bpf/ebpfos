# One LLVM module did not contain every possible callback

The [October 13 sorting check/CSV](../archive/experiments/sc-static-calls/LOCAL-RECORD-FALLBACK-20261013.md)
initially exported six diagnostic roots before call discovery, suppressing
private-helper rules. Selection now preserves source function linkage;
temporary retention only prevents deletion. All 26 saved incoming sorting
callers are inspected, with no signature-wide target enumeration or external
input closure inferred from that selected module.

Enumerating address-taken functions in one module is unsound when an external caller can pass another module's callback. A signature match describes possible types, not a closed target set.

## What happened

On 2026-09-19 [f9b89bfd](https://github.com/eunomia-bpf/ebpfos/commit/f9b89bfd) measured roughly 155 signature-compatible candidates per indirect site and tried field/store coordinates. [d26d9417](https://github.com/eunomia-bpf/ebpfos/commit/d26d9417) then replaced indirect calls with signature-wide dispatch; [c3ce2b90](https://github.com/eunomia-bpf/ebpfos/commit/c3ce2b90) reported 1,506 converted sites.

[c211e248](https://github.com/eunomia-bpf/ebpfos/commit/c211e248) withdrew that result with a linked two-module counterexample: a public `run` received an ops table from the second module, and the transformed result changed from 1005 to 132491360805928. Requiring internal/private storage that was immutable or unwritten and unescaped reduced sound coverage to two sites. [8e0e251d](https://github.com/eunomia-bpf/ebpfos/commit/8e0e251d) concentrated remaining indirect calls into typed portals, explicitly retaining their unverified `callx` and extra frame cost. These are host LLVM execution/codegen observations, not stock admission or a BusyBox run.

On 2026-10-06, [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21) kept direct edges and unresolved indirect sites separate. The configured-image first-barrier table had 1,271 roots whose closures reached unresolved indirect calls after missing-body cases took precedence; 842 of the 1,012 traced roots reached missing bodies or unresolved targets. In the rejection table, `d_same_name`, `memory_open` and `special_mapping_fault` had one-body direct closures labelled `Leaf`, but each explicitly retained an indirect-call barrier. The label described the direct graph, not a closed callback set. Leaf priority ranking excluded unresolved indirect sites and preserved cyclic/dependent residuals. These were graph obligations, not measured verifier rejections. Evidence: [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md), [ea693a21](https://github.com/eunomia-bpf/ebpfos/commit/ea693a21); raw `results/m2-closure-census-20261006.tar.gz`. This was read-only analysis with no new compilation or KVM run.

On 2026-10-10 [2681a447](https://github.com/eunomia-bpf/ebpfos/commit/2681a4473b66b5765a9df00968d52cf73a93fc1f)
exposed fixed local callback records through private helpers before actual-value
specialization. In eight selected canonical bodies, 25 helper calls inline;
`static_call_init`, `groups_sort`, `sort_extable` and `sort_main_extable`
retain their supplied direct callbacks instead of unresolved sorting-helper
edges. `sort` and public callback inputs stay open. Store forwarding before
scalar promotion matters: intermediate `sort_extable` still had eight indirect
calls. Seven compiler boundary controls and existing suites pass, with WK
admission and KVM comparison pending. [Source assessment/CSV](../archive/experiments/sc-static-calls/LOCAL-CALLBACK-RECORDS-20261010.md)
and [archived query/stages](../history/data/sc-local-callback-forwarding-20261010.tar.gz.md)
cite `results/sc-local-callback-forwarding-20261010.tar.gz`.

## Root cause

The analysis treated its link unit as the whole runtime world. Heap objects, escaped storage, registration and externally supplied parameters can carry functions absent from that unit.

## Options and trade-offs

Signature enumeration is cheap but either very large or incomplete. Sealed local storage gives a small sound scope at low coverage. Whole-program field/value flow plus registration effects costs more analysis and must retain every reachable target; it enables typed direct dispatch with potential call savings, but no performance result follows here. A portal containing `callx` preserves host behavior and localizes a diagnostic without making it acceptable to the stock verifier, and consumes a frame. Today's design requires closed targets before admission.

Inlining the private transport and forwarding its real stores costs compiler
work and may expand callers, but exposes supplied values without inventing a
callback pool or granting pointer permission. Applying it only to affected
callers limits unrelated code changes. Leaving those helpers opaque is simpler
but retains avoidable call obligations; signature-wide dispatch repeats the
original unsound option. Capturing or writing callees must retain loads and
effects; incompatible prototypes, operand bundles, optnone and separate
field-write contracts keep their boundaries. The seven source controls cover
these distinctions. There is no measured runtime gain or stock admission from
this host query. This fits [design closed calls](../../docs/design.md#architecture);
the mechanism lives in [the C++ specialization pass](../../tools/componentizer/indirect_calls/specialize.h),
with its contract in [the compiler README](../../tools/componentizer/indirect_calls/README.md).
[Patch and controls](https://github.com/eunomia-bpf/ebpfos/commit/2681a4473b66b5765a9df00968d52cf73a93fc1f).

## Decision and rule location

[Design Calls through function pointers](../../docs/design.md) includes initializers, stores, registrations and value flow, and refuses an open target set. [Indirect callx](indirect-callx.md) records the separate opcode rejection.

## Notice it early

Link a caller that supplies a callback from another unit. Track escape and mutation, distinguish unresolved targets from a proved empty set, and inspect residual `callx` after optimization. Cross-check every direct-leaf label against indirect sites and registrations before calling it closure-complete; the October 6 census preserves those barriers explicitly. [the full October 6 census](https://github.com/eunomia-bpf/ebpfos/blob/b504d861/experiments/m2-busybox-set/IDIOMS.md).

## Related lessons

[Indirect callx](indirect-callx.md), [static-call bindings](static-call-bindings.md), [callable-storage effects](callable-storage-derived-pointers.md).

## Grouped source queries and field summaries, 2026-10-14

The [942-body SC query/CSV](../archive/experiments/sc-static-calls/GREEDY-INPUT-MAPS-20261014.md)
initially calls field-aware sourceFlow before the field fixed point exists,
throwing `map::at`. The final partial reader uses ordinary value flow for
call shapes; it supplies no whole-field closure fact. All selected bodies
remain unchanged and unread source bodies stay outside this diagnostic.
The failed recipe/output and final scope remain compressed in
`results/sc-greedy-input-maps-20261014/evidence.tar.gz`.
