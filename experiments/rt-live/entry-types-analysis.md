# One scheduler journal prepares 116 entries, 2026-10-15

**Functions active together: 116**, from one 119-original scheduler object.
Both complete copies verify and the same descriptor switches native → first
→ second, cancels, reactivates and rolls back under BusyBox. Terminating
BusyBox with version two active restores every native binding before closing
the journal. Normal native/compiled controllers exit zero; the injected
failure exits one with its two intentional errors. No guest reports an Oops
or panic. Eight compiled functions execute in each version.

The final emitted-type plan prepares the entire set with **one group open
and zero single-entry preparation probes** in each non-native arm. The
invalid-function negative request leaves no descriptor or active version.
All 232 detached native entry jumps target the actual JIT globals; all 232
JIT prefixes retain their unobserved ENDBR/NOP patch area. Binding adds one
direct entry jump, with no activation lock, atomic, lookup, ticket or counter
in the ordinary call path. Observation instrumentation is removable.

Raw evidence is `results/rt-scheduler-entry-types-20261015-09/`; the final
native/compiled/failure arms are `paired-04/`. The [counts](../../archive/experiments/rt-live/entry-types-data/counts.csv),
[preparation](../../archive/experiments/rt-live/entry-types-data/preparation.csv), [journal](../../archive/experiments/rt-live/entry-types-data/journal.csv),
[admission](../../archive/experiments/rt-live/entry-types-data/admission.csv), [actual entry bytes](../../archive/experiments/rt-live/entry-types-data/entry-code.csv),
[workloads](../../archive/experiments/rt-live/entry-types-data/workloads.csv), and [execution identities](../../archive/experiments/rt-live/entry-types-data/identity.csv)
retain the measurements. Earlier refused loads remain in the same raw run.

## Scope and complete loading

WK's published
[193-admitted scheduler cohort](../../archive/history/wk-runs/wk-sched-compiler-refresh-20261015T194939Z/analysis.md)
supplies every retained original source unit. No whole-image batch runs here.
The [193 requests](../../archive/experiments/rt-live/entry-types-data/requests.csv) and
[all 74 omitted roots and causes](../../archive/experiments/rt-live/entry-types-data/selection-refusals.csv)
preserve missing compiled dependencies, incompatible internal calls, stock
timed-loop context refusals, native register ABI and text-site limitations.
The remaining 119 originals form one ordinary linked BPF library. Inside
calls have actual compiled definitions; outside calls use checked registered
native interfaces. There is no native scheduler fallback or per-function
configuration, adapter, placeholder or rewritten source guard.

Relative to the preceding [103-entry set](context-analysis.md), 99 bindings
remain, 17 enter and four are absent. All four absent bindings were omitted
from WK's changed source selection. Relative to the historical
[110-entry set](entry-callback-analysis.md), 22 enter and 16 are absent.
The [complete deltas](../../archive/experiments/rt-live/entry-types-data/cohort-delta.csv) keep these cohorts
separate; this is not a same-input compiler improvement or pooled count.

Both copies independently verify all **119 originals and 12 support globals**
at **16,560 processed instructions**, under the unchanged 1,000,000 limit.
All **352 actual source-write records** bind before each load through the
matching ordinary libbpf. The [bound-record extract](../../archive/experiments/rt-live/entry-types-data/bound-authority.csv)
contains each arm/version separately. Linux globals and per-CPU storage remain
the real objects. The executed native image is unchanged, pinned to kernel
`e96d53bd85913f540a76d132d39646061aa1befd`. No new KOperation, verifier rule,
budget, interpreter, JIT or code cache is introduced.

## Resolve the actual emitted ABI once

The original DI/register audit admitted three shapes that memory-contract
lowering changes before emission. The final BTF represents `get_avenrun`'s
scalar pointer as a 24-byte window, `min_vruntime_cb_rotate`'s `rb_node *`
as a 240-byte enclosing window, and `splice_balance_callbacks`'s pointer
result as a scalar address. The original native prototypes establish none
of these changed interfaces. Their [exact type refusals](../../archive/experiments/rt-live/entry-types-data/emitted-refusals.csv)
remain explicit; their compiled bodies still receive independent verification.

`entry-points VMLINUX ABI_REPORT.json COMPILED_ELF` now compares the actual
emitted global types with L1's existing cold ABI shapes. The original two-input
form remains available before emission. `component.py` uses the emitted
check for its final activation plan. It reproduces exactly the three previous
KVM refusals on the prior object, before any journal is opened. The kernel
still checks the actual loaded globals and their contexts before publication.
This read-only plan is not a replacement verifier or admission claim.

Nineteen positive/negative type controls agree with the actual L1 comparator:
callback result/arity/arguments, qualifiers, tags, field sizes/offsets,
signedness, byte windows, erased pointer returns and integer widths remain
checked. Equal typedefs, renamed parameter labels and non-capability scalar
inputs retain their existing behavior. [All 43 host controls](../../archive/experiments/rt-live/entry-types-data/controls.csv)
also include the field-source and internal-call checks below.

## Keep the real load refusals and source authority

The initial 120-original object fails at `__init_swait_queue_head` with
`pointer store: field authority missing`, at 662 processed instructions.
All 344 supplied rows reached the load options. Annotated typed formals,
combined with erased unused formals, prevent the old field tool from matching
the complete native function signature. Its ordinary declared-layout fallback
also excluded the typed formal's annotations.

The existing `sourceArgumentStorage` layout-only path now names write
footprints for formals already marked `ebpfos.typed.object`. It still requires
complete matching source/native storage and agreeing physical debug formals.
The field table recovers six exact initializer destinations. It supplies no
nonnull, trusted-pointer, pointee, stored-value or lifetime fact. Ordinary
annotated formals without that marker, const/unknown layouts, dynamic offsets,
crossed fields and out-of-object stores retain their refusals. Nineteen source
controls preserve executable input and infer no pointer lifetime.

That same object then reaches 11,092 instructions and refuses a different
problem: `entity_eligible` calls `vruntime_eligible` with `(scalar, pointer)`,
while the linked definition expects `(pointer, scalar)`. Opaque-pointer LLVM
linking and verification accept this mismatched physical declaration. The
library audit now reports `compiled_call_abi` for mismatched call types or
conventions. The normal reverse-dependency selection excludes the affected
caller rather than manufacturing a bridge. Five controls cover correct calls,
argument order, result width, arity and calling convention. SC/P still need
consistent original/helper physical interfaces to retain this caller.

The resulting 119-original object next refuses at `init_rt_rq`, at 11,279
instructions: terminal-only authority omitted its two source bitmap words.
WK's exact prepared-source authority output survives in the retained cache.
Its complete blob hash and actual source-BTF ELF input match the original
run. Only the selected cohort's 1,155 rows are retained; the terminal source
contributes 1,141 rows and their union has 1,156. The existing image relocator
preserves their named storage coordinates. These rows precede the retry;
they do not come from post-load permissions or a guessed rejected address.

Preserving the two original bitmap rows brings the final bound table to 352.
The 119-original ELF is byte-identical across that authority-only retry.
The [source inputs](../../archive/experiments/rt-live/entry-types-data/source-authority.csv),
[eight recovered destinations](../../archive/experiments/rt-live/entry-types-data/authority-repairs.csv), and
[12 real refused program loads](../../archive/experiments/rt-live/entry-types-data/load-refusals.csv) distinguish
each stage. None publishes a partial replacement set. The final integrated
frontend, using both source tables and the updated tools, reproduces the exact
ELF, authority table, register report and entry plan used in KVM:
[four artifact comparisons](../../archive/experiments/rt-live/entry-types-data/integrated-replay.csv).

## Real-path costs and incomplete differentials

All guests use four KVM CPUs and 2 GiB, with actual `tsc` clocksource readbacks
before and after the workload. Both forms use the same removable
`bpf_ktime_get_ns` observers, paired by task/context/CPU and excluding task
switches. These are TSC-backed spans, not raw cycles or isolated entry-jump
costs. Both identical compiled copies are reported separately.

| Function | Native median / p99 ns | First median / p99 ns | Second median / p99 ns |
|---|---:|---:|---:|
| `account_system_time` | 90 / 500 | 120 / 580 | 120 / 610 |
| `arch_cpu_idle_exit` | 60 / 400 | 140 / 850 | 150 / 870 |
| `avg_vruntime` | 60 / 780 | 60 / 720 | 60 / 720 |
| `calc_global_load` | 280 / 540 | 280 / 450 | 260 / 400 |
| `cputime_adjust` | 70 / 350 | 90 / 500 | 90 / 270 |
| `place_entity` | 670 / 5351 | 760 / 5910 | 580 / 5750 |
| `post_init_entity_util_avg` | 75 / 290 | 120 / 970 | 130 / 330 |
| `vruntime_eligible` | 70 / 520 | 90 / 530 | 70 / 700 |

The [per-function CSV](../../archive/experiments/rt-live/entry-types-data/per-call.csv) retains every original,
with explicit empty cells for unobserved functions. Median spans differ by
-90 to +90 ns in these eight rows. Different inputs/state, code placement and
observer effects remain unresolved; direct-call-equivalent cost is not
established. The normal path with observers removed is checked separately.

The first-2,048-per-CPU/function/version windows retain 26,828 native and
48,106 compiled spans, omitting 253,433 and 203,804 later spans. Quantiles are
bounded observation windows, not complete workload tails. Native records 60
unpaired events and one task-switch exclusion; compiled records neither.
Neither records migration or entry-map insertion loss. The
[sampling CSV](../../archive/experiments/rt-live/entry-types-data/sampling.csv) includes both arms.

Native completes 55 BusyBox blocks and compiled completes 54, all with equal
block contents. Counts are asynchronous and do not establish equal throughput.
One empty-input, no-memory-effect `arch_cpu_idle_exit` case matches in both
versions: one checked function, two versioned comparisons, zero failed
functions. **115 active functions lack a function-level differential.**
The [differential](../../archive/experiments/rt-live/entry-types-data/differential.csv) and
[same-input cases](../../archive/experiments/rt-live/entry-types-data/differential-cases.csv) preserve that limit;
BusyBox completion is not a semantic proof of every installed function.

The existing [protocol limits](entry-analysis.md) remain: stock batch text
synchronization precedes a stop-machine rendezvous. CPUs are not held stopped
throughout every text store; this is not NMI-atomic set publication or an
all-task old-frame drain. Published graphs stay resident; physical retirement
is open. Rollback restores bindings, not completed state effects. Runqueue
and task layouts stay unchanged. This run switches two loaded copies of the
same compiled object, not incompatible data or scheduling-policy versions.

Cleanup (2026-10-15): removed one cited, pushed raw run and 47 inactive build outputs/intermediates (1323986944 allocated bytes); retained one active RT input tree, including the native aggregate consumed by P's image archive; [exact paths](../../archive/experiments/rt-live/entry-types-data/cleanup.csv).
