# this_cpu_off was a delta, not a typed section base

Reading the CPU’s offset does not return a writable pointer to its per-CPU area. Treating the delta as a base changes both the machine address and the verifier’s bounds claim.

The offset slot can be an external declaration with no initializer. The
production matcher must still recognize its exact GS read; the matching
template supplies the pointer type and layout. Requiring an initializer
prevented the typed selection and left valid source assembly unlowered.
The [production compiler and KVM test](../../experiments/p-compiler/c1/analysis.md)
covers defined and external offset slots without introducing a helper call.

The [October17 core/fair check](../archive/experiments/sch-file-link/cpu-offset-joins-20261017/analysis.md)
finds five offset PHI/select expressions in three of290 compiled/unlinked
source units. The single-load matcher misses those joins. Preserve the
source CPU indices and join edges, require the existing actual immutable
offset-table/template bindings, and leave all ordinary pointer checks intact.
Paired KVM admits update_rq_clock and cpu_util as complete programs;
update_group_capacity retains its earlier write-destination refusal. This is
two admissions, not an in-place link claim. Retained raw WK logs and both
actual KVM arms distinguish the source match from its later obligations. The subsequent
[RT entry check](../archive/experiments/sch-file-link/cpu-offset-joins-20261017/entry-analysis.md)
links update_rq_clock in place, raising scheduler239→240/827; both normal
and forced-failure arms restore all343 native entries. cpu_util remains
at its separate register-entry ABI refusal, despite complete admission.

## What happened

The 2026-10-09 [per-CPU control](../history/idioms/per-cpu-pointers.md), raw `results/u-percpu-base-20261009.tar.gz`, admits an eight-byte `this_cpu_off` slot read as `rdonly_mem(sz=8)` and reports the loaded delta as scalar. Writes reject with `cannot write into rdonly_mem`; dereferencing the delta rejects `invalid mem access scalar`. [a6bd9913](https://github.com/eunomia-bpf/ebpfos/commit/a6bd9913) records the retirement and audit.

The [2026-10-10 regression checkpoint](../archive/experiments/u-imports/wk-regression-checkpoint-20261010.md) finds the same obligation in `init_cea_offsets` and `nr_processes`: saved WK emission already selects constant slots from the eight-entry offset table, then adds the loaded scalar delta to the per-CPU template address. The [two-row extract](../archive/experiments/u-imports/wk-percpu-regression-addresses-20261010.csv) records original sections and saved-unit hashes. Completed WK rejects unbounded map-pointer arithmetic; active IR inspection is diagnostic only. Fixing the table index cannot establish the resulting CPU-area address's provenance.

## Root cause

Linux’s actual base is `__per_cpu_start + delta`. A returned-memory bound starts at the returned address, so relabeling a relocation delta as that address would be unsound; the idiom source audit records this distinction.

## Options and trade-offs

Relabeling a scalar or casting it is cheap but supplies no provenance. Returning bounded memory from a genuine producer could support stock access, but must retain template origin, CPU and lifetime facts. Original areas avoid copies and fit P4/P6; the producer contract needs more proof work. Neither a read-only slot nor successful scalar arithmetic grants field writes.

## Decision and rule location

[Per-CPU idiom](../history/idioms/per-cpu-pointers.md) states the delta/origin and capability obligations; [design P3/P4](../../docs/design.md) requires static safety and unchanged addresses.

## Notice it early

Check whether a machine result is an address, offset or slot containing another pointer. Test the producer’s stock pointer kind and extent before following it.

## Related lessons

[btf datasec pointer](btf-datasec-pointer.md), [loaded pointer is scalar](loaded-pointer-is-scalar.md), [execution context](../../docs/dev/lessons/execution-context.md).

## GS observations under the landed store rule

The [2026-10-11 GS-origin prototype](../experiments/proto/archive/native-abi/percpu-gs-origin/analysis.md),
raw `results/proto-percpu-gs-origin-20261011/`, records 64 native KVM cases
on four CPUs. GS base, RDGSBASE and `this_cpu_off` agree with the relocation
delta. Template plus delta selects the private Linux per-CPU slot; a
GS-relative load reads its expected value. A GS-prefixed LEA, with the prefix
present in the executed module, returns only the template address. It cannot
serve as the proposed one-instruction selected-object address producer.

Eight separate load-only controls on U's landed image admit the known typed
`rcu_data` selection/read and authorized scalar field store; six reject.
Template-plus-delta arithmetic still lacks a checked typed origin. A grant
for offset 520 does not permit a store at 528; a grant for 528 reaches the
independent record-bounds rejection. No admitted store is executed, and no
typed-base KOperation is implemented or credited. The adjacent CSV files
retain every observation and verdict.

Reading GS base is one instruction where FSGSBASE is available and enabled,
but its result alone supplies no object bounds or field authority. The
producer contract must describe the actual selected address, source CPU and
preserved lifetime conditions. Check the result against the original
Linux template/delta relation before attaching a pointer type; an address
prefix or a field grant cannot replace that relation. U owns the contract.

## Original-symbol recurrence, 2026-10-11

[The GS step](../archive/experiments/u-imports/percpu-symbols-20261011.md), raw
`results/u-percpu-symbols-20261011/`, admits five valid producer cases and
rejects six invalid origins/bounds/stores in KVM. JIT bytes retain one GS
MOV per direct read. Review caught a later re-selection before execution:
explicit source offsets must select at their original read, while shared
deltas stay unresolved. Fourteen host controls cover that refusal. The real
RCU global admits; current-task/source task_prio matches five separate native
priority cases. Remote scalar-delta regressions remain open, not promoted.

## Construction publication recurrence, 2026-10-11

The [scoped producer storage query/CSV](../archive/experiments/u-imports/percpu-producer-writers-20261011.md),
raw `results/u-cpu-producer-writers-20261011/`, finds one direct writer each for
the relocation table, allocation base and unit-offset pointer. Original source
publishes the unit-offset pointer before the base and fills the table afterward.
Those separate non-NULL states cannot stand for a completed construction phase.
The possible-CPU mask retains 103 unresolved escapes; the query is not an
all-writer or allocation-lifetime proof. No annotation or KVM gain follows.

## Select the template before its field offset, 2026-10-15

The [three-regression compiler comparison/CSVs](../archive/experiments/u-imports/percpu-selection-order-20261015/analysis.md) finds that generated callers applied a155776-byte original-layout offset before stock `this_cpu_ptr`, which refuses a modified template. The existing core address exposure now selects the whole original CPU area first, then applies only the source's constant in-bounds field displacement. It adds no helper, allocation, scalar-to-pointer authority or verifier relaxation.205 host assertions keep dynamic/negative/out-of-object/nullable selections outside the new reordering. Twelve final KVM loads retain three controls: advanced3/admitted2/lost0; the third caller reaches the independent native write-contract check. Two initial attempts omitted the standard native-boundary pass and are retained separately. No original execution or per-call cost is measured. Raw: `results/u-percpu-selection-20261015/`.


The [checked scheduler counter prototype/CSVs](../experiments/proto/archive/typed-memory/sched-percpu-array-checks/README.md) repeats this ordering requirement on October16. A checked0–9 index still leaves a forbidden variable template offset; ten constant template offsets then reject as modified per-CPU pointers. Keeping the original template and selecting149408+8×index in the existing instruction descriptor reaches the independent source-write check. The frozen source-write compiler derives ten exact counter-element rows before load; identical ELF bytes reject without them and admit with them(141 processed instructions,unchanged1,000,000 limit). The original task write remains. Numeric bounds supply neither a new helper ABI nor field permission; no source execution or runtime cost is measured. Raw: `results/proto-sched-percpu-array-checks-20261016-01/`.

## WK per-CPU layout readback, 2026-10-16

The [7371-ID matching-image readback/CSV](../history/wk-runs/wk-btf-finalized-callback-image-20261016T1052Z.md) initially compared an absolute linked ELF address for __bpf_map_cookie with a section-relative catalog offset137296. That host assertion stopped before any queue mutation; it was not a layout change or verifier refusal. Subtracting the actual linked __per_cpu_start makes all241 symbol offsets/sizes match, including the159040-byte end boundary. Raw results/wk-btf-finalized-callback-image-20261016T1052Z/ retains the initial reader, explicitly labelled tool-return assertion summary and corrected executed reader. No second KVM boot follows from the comparator repair. Preserve each observation's address origin before comparing deltas; normalization of a host layout table supplies no live pointer authority.

## Retained syscall declaration rebase, 2026-10-18

The [RT thread-state arrival/CSVs](../../experiments/rt-live/file-threadbase-analysis.md)
first refuses a whole synthetic `__percpu_layout` comparison before KVM.
The existing field relocator's `--percpu-symbols` mode and IR image linker
then agree on the exact four-byte `__preempt_count` allocation at offset81,964.
The strict refusal stays in the raw archive; no authority prefix is emitted.
A named allocation coordinate can stay equal while the surrounding synthetic
layout changes. Rebase both the IR address and its source field declaration
through the same exact symbol/width contract; neither a global layout guess
nor a matching numeric offset alone supplies write authority. This is host
metadata rebasing, not a live data migration. Three final KVM boots pass
with unchanged kernel layouts and the original store/context checks.
