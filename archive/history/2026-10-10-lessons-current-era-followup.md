# Current-era lessons follow-up, 2026-10-10

The [small CSV extract](2026-10-10-lessons-current-era-followup.csv) records retained check counts from `results/lessons-era-followup-20261010/checks.log.gz`. Extraction on 2026-10-10 adds the data record required by CONTRIBUTING.md; it changes no earlier scope or execution claim. The compressed raw log and source inventory remain retained.

This extends [LS's October 6–10 collection](2026-10-06-to-now-problems.md)
from `d3f05b5f` through
[e9c50b0432f96483de3ea6e566f1c1bbb50c4343](https://github.com/eunomia-bpf/ebpfos/commit/e9c50b0432f96483de3ea6e566f1c1bbb50c4343).
H1 still owns [pre-October history](before-2026-10-problems.md); H2 owns
[October 1–6](2026-10-01-to-06-problems.md). The [grouped index](../../docs/dev/lessons.md)
retains all eras and concurrent entries. The source boundary is fixed;
later prototype/compiler findings indexed during delivery are outside this
review rather than silently included in its evidence claims.

## Review performed

Rechecked shared Git status first and reread CONTRIBUTING.md, design.md,
implementation.md and the index. Read the **44 intervening commits** and
their corrective reports/diffs, with particular attention to stock load
scope, assembly result contracts, packet-frame measurements and retirement
controls. The complete parent chronology through the boundary contains
**4,843 commits**, including **1,785 dated October 6 or later**.

The in-place history/idiom scan covered **817 history files**, including
**425 Markdown records**, and **30 idiom files**, reading **70,630,987 bytes**
after expanding compressed text in memory. Revisited all **44 design-file
changes**; none occurs between these boundaries. The earlier
[full source inventories](2026-10-10-lessons-review.md),
[second pass](2026-10-10-lessons-review-continuation.md),
[ordered review](2026-10-10-lessons-end-state-review.md) and
[prior continuation](2026-10-10-lessons-current-continuation.md)
retain the older phase and stopped-workstream reviews. Counts establish review
scope; the individual conclusions below rely on their linked evidence.

No canonical IR, BTF or image was copied. This workstream ran documentation checks
only; it reran no compiler, verifier, KVM or application control. Historical
raw paths identify the artifacts without assuming their continued presence.
Host-only corrections, stock rejection, actual native/eBPF execution and
unmeasured original bodies remain distinct. Prospective alternatives and
unisolated causes are labelled in the individual lessons.

## Further current-work traps, one file each

Eight new files separate findings previously appended to broader records or
found during this review. Each contains the problem, dated evidence, root
cause, semantic/verifier/performance/effort trade-offs, current rule location,
early recognition and related lessons. No product policy is added here.

| Kind | Lesson | Evidence and outcome |
| --- | --- | --- |
| Compilation and lifting | [Unlocked carry contract](../lessons/unlocked-bit-carry-contract.md) | [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8): unlocked void/locked-result operations both missed the source meaning; one unlocked result-bearing instruction matched 1,024 separate KVM pairs; four bodies compiled, zero scoped admissions. |
| Compilation and lifting | [Duplicate extracted state](../lessons/separate-extractions-duplicate-state.md) | [f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e): independent extractions duplicated `__per_cpu_offset`; selecting both functions from one module corrected the host setup only. |
| Measurement | [Module packet count versus frame](../lessons/module-packet-count-versus-frame.md) | [98c9234e](https://github.com/eunomia-bpf/ebpfos/commit/98c9234e): fifteen sites across nine functions did not clear `bpf_is_state_visited`'s stack failure; no object or load verdict. |
| Infrastructure | [Watcher input omission](../lessons/compiler-watcher-input-omission.md) | [27cbae8c](https://github.com/eunomia-bpf/ebpfos/commit/27cbae8c): ownership sources omitted from watching were already actual linker dependencies; host controls passed, active frozen run unchanged. |
| Infrastructure | [Catalog header count](../lessons/catalog-header-count-assumption.md) | [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8): eleven-header expectation rejected twenty-two actual descriptions; exact per-header pinned-data comparison retained. |
| Infrastructure | [Interleaved serial records](../lessons/interleaved-serial-records.md) | [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce), [48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e): exact notice reconstruction affected parsing only; all cases, outliers and untouched compressed consoles retained. |
| Infrastructure | [Required test input](../lessons/test-runner-required-input.md) | [f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e): exit 2 was missing IR input before checks, not a lowering failure or execution result. |
| Process | [Kernel upstream ref](../lessons/submodule-upstream-ref.md) | [9064e0f8](https://github.com/eunomia-bpf/ebpfos/commit/9064e0f8): parent `main` did not exist in the pinned kernel; its actual upstream was published before the parent gitlink. |

## Existing current records completed

Seven recently committed records now have the full requested structure.
Their original evidence is retained; successful controls do not erase the
failed attempts or imply a general repair.

| Kind | Lesson | Evidence and limit |
| --- | --- | --- |
| Compilation and lifting | [Pointer OR baseline](../lessons/bpf-stack-index-or-selection.md) | [7cf8d5b0](https://github.com/eunomia-bpf/ebpfos/commit/7cf8d5b0): baseline stack indexing selected prohibited pointer OR before testing an atomic; changing fixture storage isolated the later question only. |
| Verification model | [Stack atomic range loss](../lessons/stack-atomic-range-loss.md) | Same control: executed values matched while stack range facts became untracked bytes; bounded-index negative rejected and never ran. |
| Components and switching | [Call-local nested-entry storage](../lessons/stack-barrier-nested-entry.md) | Same control: 2,074 actual interruptions with the compiled word live preserved values; shared storage produced 2,104 outer errors; no NMI/adaptive-private-stack or ordering proof. |
| Components and switching | [Late futex waker](../lessons/futex-address-and-wait-state.md#px1-futex-address-reuse) | [bd4006ce](https://github.com/eunomia-bpf/ebpfos/commit/bd4006ce): empty old queue did not drain an actor holding the address; all twelve reuse-before-drain cases woke the new waiter without predicate progress. |
| Components and switching | [Unmapped queued waiter](../lessons/futex-address-and-wait-state.md#px1-futex-unmap-registration) | [48b5b01e](https://github.com/eunomia-bpf/ebpfos/commit/48b5b01e): an old private registration survived unmap and consumed the replacement's first wake; no code replacement or general reclamation algorithm. |
| Measurement | [Recovery nonmonotonicity](../lessons/px2-history-recovery-nonmonotonic.md) | [d6d856c2](https://github.com/eunomia-bpf/ebpfos/commit/d6d856c2): one recovery call removed positive medians, 2–64 reversed them, 256 returned to zero; TSC ticks and mixed mechanisms. |
| Measurement | [Complete batch context](../lessons/px2-direct-history-batch-context.md) | [f40cf396](https://github.com/eunomia-bpf/ebpfos/commit/f40cf396): earlier reversals did not recur even in the new indirect batch; instructions/addresses/window also changed, so individual jump cost is unisolated. |

## Recurrences and existing open obligations

[f495c54b](https://github.com/eunomia-bpf/ebpfos/commit/f495c54b) repeats the
[prepared-inventory trap](../lessons/px2-prepared-inventory.md): 9,418 selected
IDs named a different function in the prior inventory, and the numeric
threshold included eleven assembly auxiliaries alongside 9,963 originals.
The unpublished ready checkpoint now compares the same original source-name
scope on both sides. Existing early/full name-joined comparisons were
unaffected. The frozen report's 7,305 reused verdicts and 2,669 queued loads
are preparation counts, not completed successful admissions.

[ef12fc4d](https://github.com/eunomia-bpf/ebpfos/commit/ef12fc4d) repeats
[missing loaded callee bodies](../lessons/missing-load-group-bodies.md).
Nine further compilation gains stopped in libbpf opening in 9.554 seconds;
six first named `mod_node_page_state`, one `down_write`, and two named
compiled functions absent from their open load groups. Across the recorded
checkpoints, 13 of 17 compilation gains had load attempts: one own body
admitted, twelve unmeasured, four unprepared. This neither assigns the full
delta to one rule nor supplies whole-image incremental timing.

[f187c14e](https://github.com/eunomia-bpf/ebpfos/commit/f187c14e) removes dormant
per-variable CPU-array selection, with seven host controls/1,436 checks and
builds of both compiler consumers. It does not solve the
[section-base producer](../lessons/btf-datasec-pointer.md) or authorize a
[different per-CPU representation](../lessons/percpu-instance-arrays.md).
The [typed-memory contract](../lessons/typed-memory-model.md) and
[canonical global BTF ambiguity](../lessons/canonical-global-btf-ambiguity.md)
also remain open at this boundary.

H2's newly published retrospective records about actual imports, structural
unit types, retained private bodies and source call summaries remain linked
in the shared index. Their October 5–6 compiler controls do not become
current admission gains merely because their lesson files were committed
now. In particular, [optimizer attributes](../lessons/optimizer-attributes-effects.md)
still require facts about the actual compiled body or typed interface after
replacement; identical BTF alone does not preserve native allocator noalias.

The last completed whole-image result remains WK `212020`:
**2,829 own-body / 2,602 closure-complete**, +20 with 21 gains and one
unmeasured loss, no per-rule attribution. The source-boundary
[WK report](https://github.com/eunomia-bpf/ebpfos/blob/e9c50b04/experiments/wk-whole-kernel/STATUS.md)
keeps new preparation and partial feedback separate from it. All-eBPF boot,
BusyBox execution and complete compiled switching remain unestablished.

## Checks and shared-index handling

The index was edited only with individual literal patches. H1/H2 and later
prototype entries remain; concurrent additions received summaries and their
proper groups without claiming their source experiments within this review.
The index writer remains deleted. Each verified step stages explicit paths,
commits on main and pushes normally; other workstreams' product changes remain
untouched.

Checks passed for required sections, dates and evidence in **278 reviewed
records**, including this follow-up and the preceding reviewed corpus;
unique index membership and
summaries; every lesson at this source boundary; local links/anchors; and
cited parent commits/exact historical paths. Check output and source inventory
counts are compressed under `results/lessons-era-followup-20261010/`.
These are document checks, not compiler, execution or safety proofs.
