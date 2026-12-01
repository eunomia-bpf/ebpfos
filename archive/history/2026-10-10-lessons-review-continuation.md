# Lessons review continuation, 2026-10-10

This extends [the first historical review](2026-10-10-lessons-review.md),
whose source cutoff was [144d5fc8](https://github.com/eunomia-bpf/ebpfos/commit/144d5fc8),
through [220aef4fb52e27b3a416c731848e0e0ff4f1d91b](https://github.com/eunomia-bpf/ebpfos/commit/220aef4fb52e27b3a416c731848e0e0ff4f1d91b).
The grouped [index](../../docs/dev/lessons.md) now contains **151 lessons**,
including **31 additional files**. All 34 starting entries remain covered.
Documentation-only formatting and indexing commits after the source cutoff
publish this review; concurrent source findings after it belong to later updates.

## Review performed

Rechecked shared Git status and reread AGENTS.md, design.md, implementation.md
and the lesson index. Read the complete intervening chronological log (44
commits) and inspected corrective source/test diffs, prototype reports and the
newly moved stopped-lane records. Re-scanned every tracked history/idiom blob
at the cutoff: **781 history files**, including
**389 Markdown records**, and
**30 idiom files**. The original design-history review remains in the
first record; there is no intervening change to docs/design.md.

The additional early-history pass inspected actual repairs rather than only
census totals: [the device ABI repair](https://github.com/eunomia-bpf/ebpfos/commit/3ee783ae),
[ConfigMap storage protocol](https://github.com/eunomia-bpf/ebpfos/commit/0b2f127a),
[FUSE cache state](https://github.com/eunomia-bpf/ebpfos/commit/c764e37d),
[loop probe sequencing](https://github.com/eunomia-bpf/ebpfos/commit/9bb94a2b),
[arena probe repair](https://github.com/eunomia-bpf/ebpfos/commit/4ec6c54c),
[placed fault metadata](https://github.com/eunomia-bpf/ebpfos/commit/a003dab5),
[missing output stores](https://github.com/eunomia-bpf/ebpfos/commit/232d79b1),
[spilled frame origins](https://github.com/eunomia-bpf/ebpfos/commit/9c00cbe1),
[signed width](https://github.com/eunomia-bpf/ebpfos/commit/24ebda2c) and
[warning metadata](https://github.com/eunomia-bpf/ebpfos/commit/f28a2289).
These supply further traps missed as individual entries in the first index.

No canonical IR, BTF or image was copied, rebuilt or executed. This lane ran
no compiler, stock-verifier or KVM experiment. Historical/prototype observations
are attributed to their commits/reports; host checks, load-only probes, native
execution and pending work remain distinct. The corpus scan is a review aid,
not evidence of admission or execution. Inferred causes and prospective options
remain labelled in individual lessons.

## Additional lessons

Each file has its problem, dated evidence, root cause, alternatives and their
semantic/verifier/performance/effort trade-offs, current rule location, early
recognition and related lessons. Several distinct findings had been appended
to broader cache, measurement or callx notes; those paragraphs were moved to
their own files, preserving evidence. Repeated stale-snapshot evidence stays
in the existing [rollback lesson](../lessons/switching-rollback-state.md).

| Kind | Additional lesson | Summary |
| --- | --- | --- |
| Components and switching | [JIT return thunks belong to the emitted dependency closure](../lessons/jit-return-thunk-closure.md) | Mitigation-selected return code introduced dependencies absent from the source BPF graph. |
| Components and switching | [Queued callbacks retain code and captured state layout](../lessons/px1-queued-callback-state.md) | An RCU grace period completed while queued jobs still held old code and old-layout payloads. |
| Verification model | [Small loops can exhaust stock verifier proof work](../lessons/px2-loop-proof-work.md) | Ten-to-fifteen-instruction fixtures reached the processed-instruction limit despite tiny static code. |
| Compilation and lifting | [Derived addresses lost the callable-storage effect](../lessons/callable-storage-derived-pointers.md) | A variable record address was classified as data-only after its source object transported code. |
| Infrastructure | [Test snapshots omitted fixtures opened at runtime](../lessons/test-snapshot-runtime-fixtures.md) | Freezing C++ include dependencies missed LLVM IR read by the test runner. |
| Infrastructure | [Importing the CLI module duplicated its live orchestration state](../lessons/python-main-module-state.md) | A second run-module instance had no active cache, so queued replay was silently skipped. |
| Process | [Adding timing overflowed the compact cause-ranked report](../lessons/report-timing-page-budget.md) | Appending another section exceeded the existing one-page publication limit. |
| Verification model | [Kernel privilege did not identify the active GS base](../lessons/gs-and-nmi-entry-state.md#swapgs-active-base-state) | SWAPGS changed the mapped owner without changing CPL, so bounds alone missed the wrong owner. |
| Measurement | [Syscall-driven re-entry did not establish kernel continuation cost](../lessons/bounded-step-context-and-cost.md) | A resumable recurrence matched native values but did not preserve arbitrary kernel contexts. |
| Infrastructure | [A probe’s unsequenced counter update changed its branch target](../lessons/probe-backedge-sequencing.md) | The generated backedge reset the visit counter instead of entering the loop body. |
| Infrastructure | [An arena probe cast a map immediate instead of its mapped address](../lessons/arena-probe-address-origin.md) | The wrong input address made a coherence failure uninterpretable. |
| Measurement | [A 32-bit test-run result could not carry a 64-bit sentinel](../lessons/test-run-return-width.md) | The oracle compared the narrow syscall result with a full-width memory word. |
| Infrastructure | [A store-only BPF probe still needed a defined return register](../lessons/probe-defined-return-register.md) | An unwritten R0 rejected the second arena probe after the first defect was fixed. |
| Compilation and lifting | [A missing producer write looked like a pointer-verifier failure](../lessons/dropped-out-parameter-effects.md) | The caller read a zero-initialized field because the transformed callee never wrote it. |
| Compilation and lifting | [Spills preserved a register class but lost its caller-frame identity](../lessons/caller-frame-origin-through-spills.md) | An effect tracker stopped attributing the callee write after a frame pointer was spilled and reloaded. |
| Components and switching | [Placed JIT instructions also needed matching fault fixups](../lessons/jit-fault-fixup-placement.md) | Resolving text operands alone omitted the exception metadata required at the final address. |
| Compilation and lifting | [Widening an unsigned value lost the intended 32-bit sign](../lessons/signed-width-after-widening.md) | The retired executor treated signed 32-bit shifts and comparisons as positive 64-bit values. |
| Compilation and lifting | [Internal device numbers did not match the userspace map-key ABI](../lessons/device-number-abi-encoding.md) | Kernel s_dev and stat st_dev encoded the same device differently. |
| Components and switching | [An invalidation reply did not establish pathname withdrawal](../lessons/fuse-invalidation-visible-state.md) | Targeted FUSE notification errors coexisted with a still-visible stale cached entry. |
| Measurement | [An ext4 mount could still have memory-backed or shared-host storage](../lessons/benchmark-storage-backing.md) | The visible filesystem type concealed the actual timed I/O substrate. |
| Components and switching | [A workqueue flush did not finish a self-rearming chain](../lessons/px1-work-flush-generations.md) | A later work generation survived the flush that drained the preceding generation. |
| Compilation and lifting | [LLVM’s stack diagnostic included the valid 512-byte boundary](../lessons/px2-stack-diagnostic-boundary.md) | Three diagnosed frames equalled the stock limit rather than exceeding it. |
| Compilation and lifting | [Native extension promises did not bound independent global inputs](../lessons/scalar-entry-extension.md) | LLVM relied on zeroext callers while independent stock verification supplied an unconstrained scalar. |
| Verification model | [Folding a signed-index bias lost the verifier’s address bounds](../lessons/signed-index-bounds-folding.md) | A control for scalar extension also introduced a separate signed table-address failure. |
| Components and switching | [Rollback preserved state but lost a suppressed work invocation](../lessons/px1-rollback-pending-work.md) | Enabling the drained old item did not recreate its rejected tail enqueue. |
| Measurement | [A page cutoff hid required low-frequency failure causes](../lessons/cause-table-mandatory-blockers.md) | A correct full ranking could still publish a misleading truncated cause table. |
| Compilation and lifting | [The same UD2 assembly form represented warnings and terminal BUGs](../lessons/warning-versus-terminal-traps.md) | Callsite exception metadata determined whether the trap could resume. |
| Infrastructure | [Compiler progress reached a missing state-map setup](../lessons/loader-skipped-state-map.md) | A newly emitted jiffies user failed in guest loading because its component .bss map was absent. |
| Verification model | [Stock call-chain stack limits depended on private-stack eligibility](../lessons/px2-private-stack-call-chains.md) | A possible tail call disabled the mode that admitted separate 320-byte frames. |
| Infrastructure | [Clang and llc used different stack-metadata option spellings](../lessons/stack-metadata-tool-options.md) | An initial diagnostic failed before measuring frames because it passed the wrong tool option. |
| Components and switching | [A work enqueue result did not account for source requests](../lessons/delayed-work-and-queue-retirement.md#px1-work-enqueue-not-request) | False scheduling returns covered both pending and disabled work while distinct requests still needed retention. |

## Intervening chronology

| Commit | Date | Work reviewed |
| --- | --- | --- |
| [dd85033f](https://github.com/eunomia-bpf/ebpfos/commit/dd85033f) | 2026-10-10 | proto: expose the stock JIT return-thunk dependency at early handoff |
| [69b45e3e](https://github.com/eunomia-bpf/ebpfos/commit/69b45e3e) | 2026-10-10 | proto: measure queued callback state and code lifetime across rebinding |
| [8a1a0058](https://github.com/eunomia-bpf/ebpfos/commit/8a1a0058) | 2026-10-10 | docs: publish the lesson index and complete historical review |
| [8fb4b341](https://github.com/eunomia-bpf/ebpfos/commit/8fb4b341) | 2026-10-10 | PX2: test stock loop bounds and measure bounded-step re-entry in KVM |
| [42585ad4](https://github.com/eunomia-bpf/ebpfos/commit/42585ad4) | 2026-10-10 | docs: condense typed-memory diagnostic and preserve its complete record |
| [e4060bc3](https://github.com/eunomia-bpf/ebpfos/commit/e4060bc3) | 2026-10-10 | docs: record delivery of the historical lessons lane |
| [d441662f](https://github.com/eunomia-bpf/ebpfos/commit/d441662f) | 2026-10-10 | WK: fit incremental timing into the cause-ranked one-page report |
| [c981adb4](https://github.com/eunomia-bpf/ebpfos/commit/c981adb4) | 2026-10-10 | SC: retain code-storage erasure through indexed pointer origins |
| [92d811e2](https://github.com/eunomia-bpf/ebpfos/commit/92d811e2) | 2026-10-10 | proto: measure GS base state independently of kernel privilege |
| [89137967](https://github.com/eunomia-bpf/ebpfos/commit/89137967) | 2026-10-10 | docs: condense loop-shape diagnostics and retain full technical record |
| [f2625c13](https://github.com/eunomia-bpf/ebpfos/commit/f2625c13) | 2026-10-10 | docs: condense queued-work-layout diagnostic and retain full technical record |
| [11d18d69](https://github.com/eunomia-bpf/ebpfos/commit/11d18d69) | 2026-10-10 | docs: expand JIT dependency, queued callback and loop proof lessons |
| [df00eb56](https://github.com/eunomia-bpf/ebpfos/commit/df00eb56) | 2026-10-10 | docs: separate callable-storage propagation from callx admission |
| [a92b10fe](https://github.com/eunomia-bpf/ebpfos/commit/a92b10fe) | 2026-10-10 | docs: separate missing runtime fixtures from measurement drift |
| [11e49771](https://github.com/eunomia-bpf/ebpfos/commit/11e49771) | 2026-10-10 | docs: record ten PX3 measurements and remaining prototype questions |
| [0c4994a7](https://github.com/eunomia-bpf/ebpfos/commit/0c4994a7) | 2026-10-10 | docs: split live CLI state and report layout from cache validity |
| [7bc762ed](https://github.com/eunomia-bpf/ebpfos/commit/7bc762ed) | 2026-10-10 | WK: retain mandatory low-frequency causes in ranked status pages |
| [4a531e31](https://github.com/eunomia-bpf/ebpfos/commit/4a531e31) | 2026-10-10 | docs(history): archive stopped p-planner/closure-frontier-round12 experiment with working compatibility paths |
| [4ddd1211](https://github.com/eunomia-bpf/ebpfos/commit/4ddd1211) | 2026-10-10 | docs(history): archive stopped p-planner/import-layout experiment with working compatibility paths |
| [2e0fe919](https://github.com/eunomia-bpf/ebpfos/commit/2e0fe919) | 2026-10-10 | V: normalize narrow scalar inputs at independently checked globals |
| [5e232661](https://github.com/eunomia-bpf/ebpfos/commit/5e232661) | 2026-10-10 | docs(history): archive stopped p-planner/bounded-memcpy experiment with working compatibility paths |
| [dcdb1818](https://github.com/eunomia-bpf/ebpfos/commit/dcdb1818) | 2026-10-10 | proto: measure self-rearming work quiescence and state migration |
| [98849b06](https://github.com/eunomia-bpf/ebpfos/commit/98849b06) | 2026-10-10 | docs(history): archive stopped p-planner/percpu-typed experiment with working compatibility paths |
| [3c7ae718](https://github.com/eunomia-bpf/ebpfos/commit/3c7ae718) | 2026-10-10 | docs(history): archive stopped p-planner/jiffies-effect experiment with working compatibility paths |
| [1c916aea](https://github.com/eunomia-bpf/ebpfos/commit/1c916aea) | 2026-10-10 | docs: explain GS ownership and limits of syscall-driven continuation timing |
| [6a74792f](https://github.com/eunomia-bpf/ebpfos/commit/6a74792f) | 2026-10-10 | PX2: measure 17 lowered stack frames and distinguish LLVM boundary errors |
| [f263fb58](https://github.com/eunomia-bpf/ebpfos/commit/f263fb58) | 2026-10-10 | docs: preserve early loop and arena probe defects as separate lessons |
| [349396ed](https://github.com/eunomia-bpf/ebpfos/commit/349396ed) | 2026-10-10 | docs: keep V whole-image rule table within one page |
| [559f1cd0](https://github.com/eunomia-bpf/ebpfos/commit/559f1cd0) | 2026-10-10 | docs: distinguish undefined probe returns and lost caller output effects |
| [ca9c1f99](https://github.com/eunomia-bpf/ebpfos/commit/ca9c1f99) | 2026-10-10 | docs(history): index remaining planner archives and preservation evidence |
| [a764aa48](https://github.com/eunomia-bpf/ebpfos/commit/a764aa48) | 2026-10-10 | docs: record omitted JIT fault metadata and signed-width semantics |
| [b9bccd8e](https://github.com/eunomia-bpf/ebpfos/commit/b9bccd8e) | 2026-10-10 | docs: condense rearming-work diagnostic and retain full technical record |
| [b3756fdd](https://github.com/eunomia-bpf/ebpfos/commit/b3756fdd) | 2026-10-10 | docs: extract early ABI, cache visibility and storage measurement traps |
| [a0c636c5](https://github.com/eunomia-bpf/ebpfos/commit/a0c636c5) | 2026-10-10 | proto: measure rollback state and pending callback resumption |
| [7a620aab](https://github.com/eunomia-bpf/ebpfos/commit/7a620aab) | 2026-10-10 | docs: expand rearming work, stack boundary and scalar entry lessons |
| [bd9028b0](https://github.com/eunomia-bpf/ebpfos/commit/bd9028b0) | 2026-10-10 | docs: condense rollback diagnostic and index its pending-work lesson |
| [1a981dc7](https://github.com/eunomia-bpf/ebpfos/commit/1a981dc7) | 2026-10-10 | WK: publish audited compile delta, stock verdicts pending |
| [a6990bae](https://github.com/eunomia-bpf/ebpfos/commit/a6990bae) | 2026-10-10 | docs: keep signed address bounds separate from scalar entry normalization |
| [9298cac7](https://github.com/eunomia-bpf/ebpfos/commit/9298cac7) | 2026-10-10 | docs: explain suppressed progress on abort and retain rollback negative control |
| [57e9ce99](https://github.com/eunomia-bpf/ebpfos/commit/57e9ce99) | 2026-10-10 | docs: separate cause-table truncation from cause clustering |
| [145c193a](https://github.com/eunomia-bpf/ebpfos/commit/145c193a) | 2026-10-10 | PX2: distinguish private-stack admission from combined call-chain limits |
| [01b39592](https://github.com/eunomia-bpf/ebpfos/commit/01b39592) | 2026-10-10 | docs: extract warning semantics and skipped state setup from stopped lanes |
| [d8e8334f](https://github.com/eunomia-bpf/ebpfos/commit/d8e8334f) | 2026-10-10 | proto: measure request retention across coalesced work enqueues |
| [220aef4f](https://github.com/eunomia-bpf/ebpfos/commit/220aef4f) | 2026-10-10 | docs: explain stock private-stack eligibility and metadata tool options |

## Changed history and idiom records

All history/idiom files were scanned again. This table lists the changed prose
since the first cutoff; the first review retains the baseline source inventory.
New source/TSV archive records are counted by directory below. Moving a record
does not restore its abandoned compiler recipe or native runtime route.

| Changed source | Coverage themes |
| --- | --- |
| [archive/history/2026-10-10-lessons-review.md](2026-10-10-lessons-review.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [archive/history/2026-10-10-proto-loop-shapes-rounds.md](2026-10-10-proto-loop-shapes-rounds.md) | [px2-loop-proof-work](../lessons/px2-loop-proof-work.md), [bounded-step-context-and-cost](../lessons/bounded-step-context-and-cost.md) |
| [archive/history/2026-10-10-proto-queued-work-layout-rounds.md](2026-10-10-proto-queued-work-layout-rounds.md) | [px1-queued-callback-state](../lessons/px1-queued-callback-state.md) |
| [archive/history/2026-10-10-proto-rearming-work-migration-rounds.md](2026-10-10-proto-rearming-work-migration-rounds.md) | [px1-work-flush-generations](../lessons/px1-work-flush-generations.md) |
| [archive/history/2026-10-10-proto-rearming-work-rollback-rounds.md](2026-10-10-proto-rearming-work-rollback-rounds.md) | [px1-rollback-pending-work](../lessons/px1-rollback-pending-work.md), [switching-rollback-state](../lessons/switching-rollback-state.md) |
| [archive/history/2026-10-10-proto-typed-memory-gap-rounds.md](2026-10-10-proto-typed-memory-gap-rounds.md) | [px2-field-authority-value-type](../lessons/px2-field-authority-value-type.md), [px2-optional-program-btf](../lessons/px2-optional-program-btf.md) |
| [archive/history/2026-10-10-v-verifier-rounds.md](2026-10-10-v-verifier-rounds.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [archive/history/README.md](README.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [archive/history/retired-experiments/README.md](retired-experiments/README.md) | [whole-image-course-correction](../lessons/whole-image-course-correction.md), [transitional-removal](../lessons/transitional-removal.md) |
| [archive/history/retired-archive/experiments/p-planner/bounded-memcpy/summary.md](retired-archive/history/retired-experiments/p-planner/bounded-memcpy/summary.md) | [loop-caps-short-io](../lessons/loop-caps-short-io.md), [source-less-admissions](../lessons/source-less-admissions.md) |
| [archive/history/retired-archive/experiments/p-planner/closure-frontier-round12/summary.md](retired-archive/history/retired-experiments/p-planner/closure-frontier-round12/summary.md) | [warning-versus-terminal-traps](../lessons/warning-versus-terminal-traps.md), [zero-gain-probes](../lessons/zero-gain-probes.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/callback-targets.md](retired-archive/history/retired-experiments/p-planner/import-layout/callback-targets.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/image-btf.md](retired-archive/history/retired-experiments/p-planner/import-layout/image-btf.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/missing-target-access.md](retired-archive/history/retired-experiments/p-planner/import-layout/missing-target-access.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/nested-summary.md](retired-archive/history/retired-experiments/p-planner/import-layout/nested-summary.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/scalar-summary.md](retired-archive/history/retired-experiments/p-planner/import-layout/scalar-summary.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/second-hop-image-btf.md](retired-archive/history/retired-experiments/p-planner/import-layout/second-hop-image-btf.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/second-hop.md](retired-archive/history/retired-experiments/p-planner/import-layout/second-hop.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/summary.md](retired-archive/history/retired-experiments/p-planner/import-layout/summary.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/import-layout/typedef-members.md](retired-archive/history/retired-experiments/p-planner/import-layout/typedef-members.md) | [stale-pointee-layouts](../lessons/stale-pointee-layouts.md), [source-census-authority](../lessons/source-census-authority.md) |
| [archive/history/retired-archive/experiments/p-planner/jiffies-effect/STATUS.md](retired-archive/history/retired-experiments/p-planner/jiffies-effect/STATUS.md) | [loader-skipped-state-map](../lessons/loader-skipped-state-map.md), [zero-gain-probes](../lessons/zero-gain-probes.md) |
| [archive/history/retired-archive/experiments/p-planner/percpu-typed/STATUS.md](retired-archive/history/retired-experiments/p-planner/percpu-typed/STATUS.md) | [percpu-instance-arrays](../lessons/percpu-instance-arrays.md), [zero-gain-probes](../lessons/zero-gain-probes.md) |
| [docs/idioms/function-pointer-calls.md](../idioms/function-pointer-calls.md) | [callable-storage-derived-pointers](../lessons/callable-storage-derived-pointers.md), [indirect-callx](../lessons/indirect-callx.md) |
| [docs/idioms/scalar-entry-extension.md](../idioms/scalar-entry-extension.md) | [scalar-entry-extension](../lessons/scalar-entry-extension.md), [signed-index-bounds-folding](../lessons/signed-index-bounds-folding.md) |

| Directory with newly moved source/tables | Files scanned |
| --- | ---: |
| `retired-archive/history/retired-experiments/p-planner/bounded-memcpy` | 2 |
| `retired-archive/history/retired-experiments/p-planner/closure-frontier-round12` | 3 |

## Validation and limits

Document checks passed for all 151 indexed files: index membership, required
sections and dated evidence references, 2,825 local links/anchors, and 140
parent-repository commit references. They validate the
written review, not the compiler or a safety proof. Raw result paths identify
historical evidence; their present existence is not assumed. Experimental
images stay labelled as such, and load-only observations earn no execution
credit. Neither the corpus review nor a prototype supplies a whole-image gain.

Other lanes' uncommitted lesson additions remain untouched. No product rules
were added: decisions point to AGENTS.md, design.md, implementation.md or the
existing idiom arguments. This continuation changes documentation only.
