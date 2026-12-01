# Lessons review continuation, 2026-10-10

The [small CSV extract](2026-10-10-lessons-current-continuation.csv) records the retained documentation-check counts from `results/lessons-current-review-20261010/checks.log.gz`. It was extracted on 2026-10-10 under the updated data rule; no guest run was performed and the compressed raw log remains retained. These are document checks, not compiler or execution results.

This continues the [ordered end-state review](2026-10-10-lessons-end-state-review.md),
[first review](2026-10-10-lessons-review.md) and
[second review](2026-10-10-lessons-review-continuation.md). The source boundary is
[e9bd3a3d03fc571b9ebfcc04e254bf5543fb5746](https://github.com/eunomia-bpf/ebpfos/commit/e9bd3a3d03fc571b9ebfcc04e254bf5543fb5746).
Later concurrent source commits are outside this review; their index entries
are retained. Delivery commits complete sections and repair the index after
the source boundary.

## Scope and evidence

Rechecked Git status first and reread AGENTS.md, design.md, implementation.md
and lessons.md. Reviewed the parent chronology from the first commit through
the boundary: **4,686 commits**, including **55** after the preceding source
boundary `bce656d7`. Scanned every tracked history and idiom blob at the new
boundary: **797 history files**, including **405 Markdown records**, and
**30 idiom files**. Archived source, tables and the compressed manifest were
read in place from Git; compressed content was expanded only in memory.
Inspected detailed corrective diffs and reports for the findings below.

Revisited all **44 design-file changes**, including the deletion at
[1e9d979e](https://github.com/eunomia-bpf/ebpfos/commit/1e9d979e), whose prior
contents were inspected in its parent. No design-file change occurs between
the preceding and current source boundaries. The first review's full phase,
design-change and source inventories remain the architecture history; this
continuation adds the current findings and evidence limits. The successor,
donor, compatibility layers, imports and substitutions are historical routes,
not alternatives newly authorized by the current design.

There are **231 lesson files committed at the source boundary**. Every one
is now indexed and has the requested problem paragraph, dated evidence, root
cause, options and trade-offs, decision/rule location, early recognition and
related lessons. Compared with the previous 188-entry delivery at `9b95b0b8`,
**35 files are new** and **eight existing files had been absent from its
index**. Those eight are the bootstrap descriptor and timer-resolution
lessons, exclusive wait order and flags, timer deadline state, call-live
spills, global-map layout and zero-stack JIT frames. Their records have now
been expanded and indexed. The libbpf C++ setup trap and the shared-index
rewrite failure add **two further complete lessons**, for **233 reviewed
records**. This is a fixed review count, not the live index's size while other
lanes add later findings. All 34 actual starting entries remain represented;
the first review explains why that source file contained more than the
operator's initial count of 28.

This lane executed documentation checks only. It ran no compiler, verifier,
KVM or application experiment and copied no canonical IR, BTF or image.
Recorded host controls, stock loads, modified-kernel diagnostics and actual
native/eBPF execution are distinguished in the lesson files. Raw paths name
the original artifacts without asserting that every historical artifact
still exists. Inferred causes and prospective alternatives are labelled.

## Current compiler and verification findings

| Finding | Evidence and limit |
| --- | --- |
| [Oracle module stack alignment](../lessons/native-oracle-module-stack-alignment.md) and [source load width](../lessons/source-load-width-and-alignment.md) | [84fbdb97](https://github.com/eunomia-bpf/ebpfos/commit/84fbdb97): remove a kernel-only stack override from the separate libc oracle; restore actual alignment instead of splitting an eight-byte GS read. Corrected device reads executed; per-CPU typed controls were load-only. |
| [Array-member bounds](../lessons/array-member-bounds-versus-allocation.md) | [ee0b236f](https://github.com/eunomia-bpf/ebpfos/commit/ee0b236f): whole-allocation inbounds does not exclude an adjacent callback member. Signed source ranges reopened nine exclusions; the host analysis alone earns no KVM or admission gain. |
| [Raw BTF pointer width](../lessons/raw-btf-pointer-width-inference.md) | The same SC control distinguishes missing raw-BTF pointer size from an actual eight-byte integer type; the host 64-bit comparison remained unchanged. |
| [Configured layout cohort](../lessons/configured-btf-layout-cohort.md) and [unnamed BTF parameters](../lessons/unnamed-btf-function-parameters.md) | U's first typed-memory setup used a NET configuration different from the canonical cohort and emitted an unnamed global parameter. Correcting both answers the diagnostic's intended question; config hashes alone are no layout theorem. |
| [Typed helper versus single-instruction emission](../lessons/typed-helper-versus-instruction-emission.md) | The admitted per-CPU helper remained a native JIT call. Its native GS load/add sequence is no evidence that a dedicated single-instruction KOperation was emitted. |
| [Destination permission versus value safety](../lessons/px2-field-authority-value-type.md) and [optional-BTF fallback](../lessons/px2-optional-program-btf.md) | U repeated the destination-only gap: permitted pointer-field scalar 7 admitted, missing/wrong fields rejected. The unsafe program never executed and the candidate patch was reversed. Reader loads after discarded BTF do not establish the global typed contracts. |
| [Complete constant-storage address chains](../lessons/constant-storage-address-chains.md), [target selection before a pass](../lessons/target-triple-before-specific-pass.md), [multivariate sampling](../lessons/multivariate-input-sampling.md) | [8a3bd107](https://github.com/eunomia-bpf/ebpfos/commit/8a3bd107): chained GEPs and dense record fields require actual storage offsets. A native module triple skipped the diagnostic BPF pass; sequential seeds hid an input axis. Corrected decoder execution matched 4,096 separate KVM pairs; full WK gain was still pending. |
| [Partial user-copy prefix](../lessons/user-copy-partial-prefix.md) and [residency/sleeping semantics](../lessons/user-memory-residency-and-sleeping.md) | [910a0618](https://github.com/eunomia-bpf/ebpfos/commit/910a0618): helper success, faulting, nofault and native copy semantics differ. Seven prefix differences in 48 native-carrier cases were expected negative findings, not a faithful lowering. The dirty repository image is named. |
| [Inherited protection versus a local unlock](../lessons/inherited-protection-and-local-unlock.md) | [8d6e80d3](https://github.com/eunomia-bpf/ebpfos/commit/8d6e80d3): 36,864 balanced calls preserved task/hard-interrupt state; four negative programs rejected and never ran. Zero explicit task RCU nesting did not mean lack of interrupt-side protection. Arbitrary entry and pointer-lifetime contracts remain untested. |

The underlying memory-model question remains open. A destination whitelist,
correct BTF, successful helper call or bounded host analysis supplies only
its stated fact; none proves the design's complete object, value, lifetime
and per-function authority contract. The [kernel-write idiom](../idioms/kernel-writes.md)
and [typed-memory lesson](../lessons/typed-memory-model.md) retain that gap.

## Components, switching and measurement

| Finding | Evidence and limit |
| --- | --- |
| [Bootstrap descriptor publication](../lessons/bootstrap-file-descriptor-publication.md) and [early timing resolution](../../docs/dev/lessons/early-boot-timing-resolution.md) | [cdb43ece](https://github.com/eunomia-bpf/ebpfos/commit/cdb43ece): early file publication reaches unready anonymous-inode infrastructure. Direct execution of a pre-admitted private program avoids that dependency in the tested stage; zero/jiffy early clocks cannot isolate loader cost. |
| [Call-live spills](../lessons/px2-call-live-value-spills.md) and [global-map layout](../lessons/px2-global-map-layout.md) | [ed0c0215](https://github.com/eunomia-bpf/ebpfos/commit/ed0c0215): loop state and retained input addresses consume preserved registers; the fixture's assumed global order disagreed with ELF. Corrected sums establish the fixture, not arbitrary source storage regrouping. |
| [Zero-stack machine frames](../lessons/px2-jit-zero-stack-frames.md) and [visible callee boundaries](../lessons/px2-visible-callee-call-boundary.md) | [30453f15](https://github.com/eunomia-bpf/ebpfos/commit/30453f15) and [cda58973](https://github.com/eunomia-bpf/ebpfos/commit/cda58973): zero BPF local storage still has a machine frame; stronger callee attributes did not remove noinline spills. Actual inlining changed those costs. These controls do not price a general Linux call. |
| [Cold outlining and proof work](../lessons/px2-cold-outlining-proof-work.md) | [4a2077ef](https://github.com/eunomia-bpf/ebpfos/commit/4a2077ef): the worker frame shrank to zero, total JIT text grew, and 596 explored states remained. Hot timing spreads crossed zero; all-error penalties changed with the guest/batch recipe. |
| [Exclusive wait ordering](../lessons/px1-exclusive-wait-order.md) and [exclusive flags](../lessons/px1-exclusive-wait-flags.md) | [cbe8d647](https://github.com/eunomia-bpf/ebpfos/commit/cbe8d647) and [187c9bf2](https://github.com/eunomia-bpf/ebpfos/commit/187c9bf2): appending a retained waiter changed who received the first resource; clearing its flag changed the wake budget. Eventual consumption did not establish either property. |
| [Future timer deadline](../lessons/timer-lifetime-and-deadlines.md#px1-timer-deadline-state), [overdue notification](../lessons/timer-lifetime-and-deadlines.md#px1-overdue-timer-notification), [periodic expiry count](../lessons/px1-periodic-expiry-count.md) | [a8b6af07](https://github.com/eunomia-bpf/ebpfos/commit/a8b6af07) and [eab7c143](https://github.com/eunomia-bpf/ebpfos/commit/eab7c143): restarting duration shifts a deadline; skipping past expiry loses its event; counting readiness as one loses periodic progress. These are three traps, each with its own file. |
| [Unread timer state during rollback](../lessons/timer-lifetime-and-deadlines.md#px1-timer-disarm-unread-count) | [84564c7d](https://github.com/eunomia-bpf/ebpfos/commit/84564c7d): querying/restoring schedule omits unread count, and disarm clears it. Retaining registration or transferring count matched the bounded native reference; crossing deadlines and concurrent readers remain open. |
| [epoll file identity](../lessons/px1-epoll-file-identity.md) | [e9bd3a3d](https://github.com/eunomia-bpf/ebpfos/commit/e9bd3a3d): the same descriptor number is a different file after replacement; MOD failed, ADD recovered retained level-triggered readiness for the original sleeping waiter. Aliases and other notification modes were not tested. |

The native timer/wait controls replace payloads or registrations, not kernel
code. They identify obligations for the compiled runtime without restoring
native/eBPF coexistence or claiming switching correctness in general.

## Further findings in the retired compiler routes

The concurrent historical lanes supplied records that bear directly on the
current compiler obligations. Their dated evidence and explicit limits were
reviewed, and the missing related-lesson sections were completed:

- [Private generated storage identity](../lessons/compiler-private-storage-identity.md),
  [source caller observations](../lessons/source-caller-observations.md),
  [copy intrinsics reconstructed by optimization](../lessons/memory-loop-idiom-reformation.md),
  [static helper scratch allocation](../lessons/static-helper-scratch-allocation.md),
  [loop invariant snapshots](../lessons/checkpoint-scalar-snapshots.md) and
  [exhaustion-edge PHIs](../lessons/checkpoint-exit-phi.md) distinguish source
  semantics from native-entry fixture success and host emission.
- [BTF unsigned encoding](../lessons/btf-integer-encoding.md),
  [pointer tags in type versions](../lessons/btf-pointer-tag-versions.md),
  [arena atomic instruction selection](../lessons/arena-atomic-read-selection.md)
  and [arena lease sharing](../lessons/arena-map-lease-sharing.md) preserve
  exact historical compiler/verifier facts without reviving compatibility tiers.
- [Address substitution](../lessons/address-representation-substitution.md),
  [module-local callback closure](../lessons/module-local-callback-closure.md),
  [verified/executed program divergence](../lessons/verified-executed-program-divergence.md),
  [JIT retirement](../lessons/jit-placement-concurrent-lifetime.md),
  [entry rejection status](../lessons/entry-rejection-status.md) and
  [state meaning despite equal layout](../lessons/state-layout-versus-meaning.md)
  preserve counterexamples, withdrawn gains and unresolved general obligations.

Earlier unrelated workloads retain the short individual files delivered in
the preceding review. The current-work lessons were completed first; this
continuation adds no unrelated workload to the implementation plan.

## Archive and infrastructure follow-through

The two large idiom narratives moved to
[kernel-write history](2026-10-10-kernel-writes-before-typed-control.md) and
[per-CPU history](2026-10-10-per-cpu-pointers-before-typed-control.md); current
idiom files retain their end-state arguments. The new detailed records for
[bootstrap](2026-10-10-proto-bootstrap-loader-stages-rounds.md),
[call-live values](2026-10-10-proto-call-live-values-rounds.md),
[callee visibility](2026-10-10-proto-callee-visibility-rounds.md),
[wait flags](2026-10-10-proto-exclusive-wait-flags-rounds.md),
[wait ordering](2026-10-10-proto-exclusive-wait-order-rounds.md),
[periodic counts](2026-10-10-proto-periodic-timer-count-rounds.md),
[timer rollback](2026-10-10-proto-periodic-timer-rollback-rounds.md),
[user memory](2026-10-10-proto-syscall-user-memory-rounds.md) and
[deadline migration](2026-10-10-proto-timer-deadline-migration-rounds.md)
retain the commands and limits behind shortened current reports.
WK's unchanged preparation-cache check at
[27285ce0](https://github.com/eunomia-bpf/ebpfos/commit/27285ce0) is reuse
evidence, not a new admitted-count increase.

Two additional traps found during this review have separate files:
[strict C++ libbpf options initialization](../lessons/libbpf-options-cxx-initialization.md)
and [shared-index regeneration](../lessons/shared-index-maintenance.md#shared-document-rewrite-lost-entries).
The first is a host build failure; the second was this lane's own mistake.
The index was restored with individual line edits and its scratch writer
deleted. No generated index replaces the hand-maintained document.

## Checks and limits

All 233 reviewed records passed the required-section, dated-evidence and
index-membership checks. The live index passed duplicate-link checks and
retains later entries. Relative document links, anchors, cited parent commits
and exact historical Git paths passed. `git diff --check` passed; only explicit
documentation paths were staged for each small commit, and each step was
pushed on main. Compressed check output is retained at
`results/lessons-current-review-20261010/checks.log.gz`.
These are documentation checks, not execution or safety proofs. Later source
work needs a subsequent review; its presence in the shared index is not a
claim that it was reviewed within this frozen boundary.
