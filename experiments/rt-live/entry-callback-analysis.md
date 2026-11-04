# Scheduler group grows from 87 to 110, 2026-10-15

**Functions active together: 110**, with no losses from the previous 87.
All 23 entries enabled by P's callback-prototype comparison now activate in
the same group, rather than merely preparing. The unchanged complete
135-original object is loaded twice. Twelve compiled functions are observed
executing in each version while BusyBox runs; nine also have native samples.
The three additional observations belong to CPU-stopper paths, which the
publication rendezvous itself can exercise. They are not credited as three
new BusyBox execution paths.

The same journal switches the entire set through native → first → second,
cancels to native, reactivates and rolls back. A stale source version refuses
with `ESTALE` and preserves the first version. In the failure arm, terminating
BusyBox while the second version is active triggers cancellation of all 110
entries to native before the journal closes. Both normal controller exits are
zero; the failure arm's exit 1 and two reported errors are intentional.
No guest reports an Oops or kernel panic.

Raw evidence is `results/rt-scheduler-switch-20261015-06/`, with separate
native, compiled and failure arms under `paired/`. The complete scope is in
[counts](../../archive/experiments/rt-live/entry-callback-data/counts.csv),
[all 135 verdicts](../../archive/experiments/rt-live/entry-callback-data/bindings.csv),
[changes from the 87-entry run](../../archive/experiments/rt-live/entry-callback-data/delta.csv),
[admissions](../../archive/experiments/rt-live/entry-callback-data/admission.csv),
[journal](../../archive/experiments/rt-live/entry-callback-data/journal.csv),
[entry bytes](../../archive/experiments/rt-live/entry-callback-data/entry-code.csv),
[workloads](../../archive/experiments/rt-live/entry-callback-data/workloads.csv), and
[identities](../../archive/experiments/rt-live/entry-callback-data/identity.csv).

## Same framework, larger checked set

P's [paired preparation](../p-asm-files/entry-callback-layout-20261015.md)
supplies kernel `e96d53bd85913f540a76d132d39646061aa1befd` and the execution
image with SHA256
`b9ba9ecd07741973925fb246e171e46b6e3fcb3e6a83a666d002679be8caa31c`.
Its complete callback return/parameter comparison adds cold type checks.
The previous source object, authority table, compiled manager, controller and
observer binaries are restored unchanged from the verified RT archive.
No source adapter, function-specific configuration or invocation instruction
is added. Both full objects check all 135 originals and 14 support globals at
15,517 processed instructions under the unchanged 1,000,000 limit. The
compiler table contains 842 write declarations; the [compiler-frontier
follow-up](frontier-analysis.md) finds the restored controller's older libbpf
does not forward that extension. A claim that these rows reached the verifier
is withdrawn; the observed load/activation/workload counts remain actual. Real Linux globals and per-CPU storage remain bound.

Of 111 live entry candidates, only `get_avenrun` still refuses cold preparation:
its scalar-pointer interface does not establish the compiled three-element
output extent. The other 24 originals retain their earlier register ABI,
missing trace-site or freed-init-text refusals. No refusal is overridden.
Preparation probes publish nothing. The 110 accepted entries install in one
batch per transition; one descriptor owns both complete program graphs.

With observers detached, all **220 native entry jumps** across the two
versions resolve to their actual JIT global addresses. All **220 JIT prefixes**
have the original ENDBR/NOP patch area, without observer trampolines. Normal
activation still adds one direct jump, with no per-call activation lock,
atomic, lookup, ticket or counter. The stock JIT prologue remains.

The [previous protocol's limits](entry-analysis.md) still apply: Linux's stock
batch text synchronization is followed by one stop-machine rendezvous. CPUs
are not held stopped throughout every text store; this is not simultaneous
publication to NMIs or an all-task stack drain. Old published graphs stay
resident to protect suspended frames. Physical reclamation and a stronger
whole-call drain remain open. Rollback restores bindings, not completed
scheduling effects or earlier runqueue state. Data layouts remain unchanged.

## Same-clock live observations

Every guest uses four KVM CPUs and 2 GiB RAM. Actual clocksource readbacks
before and after each arm are `tsc`. Both forms use the identical removable
`bpf_ktime_get_ns` observers, paired by task, execution context and CPU, with
task-switch spans excluded. These are TSC-backed observer spans, not raw TSC
cycle counts or an isolated price for the activation jump.

| Function | Native median / p99 ns | First median / p99 ns | Second median / p99 ns |
|---|---:|---:|---:|
| `__accumulate_pelt_segments` | 50 / 640 | 50 / 810 | 50 / 490 |
| `arch_cpu_idle_exit` | 80 / 320 | 100 / 660 | 100 / 700 |
| `avg_vruntime` | 50 / 400 | 60 / 770 | 60 / 760 |
| `calc_global_load` | 210 / 480 | 230 / 360 | 250 / 370 |
| `calc_global_load_tick` | 120 / 700 | 130 / 700 | 130 / 790 |
| `cputime_adjust` | 80 / 350 | 80 / 550 | 80 / 490 |
| `get_rr_interval_fair` | 80 / 240 | 130 / 410 | 140 / 270 |
| `sched_balance_trigger` | 100 / 330 | 160 / 720 | 160 / 800 |
| `vruntime_eligible` | 60 / 370 | 180 / 830 | 90 / 1010 |
| `balance_stop` | unavailable | 690 / 139923 | 575 / 86662 |
| `set_next_task_stop` | unavailable | 460 / 590 | 125 / 570 |
| `task_tick_stop` | unavailable | 165 / 240 | 300 / 320 |

[Per-call CSV](../../archive/experiments/rt-live/entry-callback-data/per-call.csv) retains counts and empty cells
for every unobserved original. The last three rows have only 8/4, 8/4 and 2/2
compiled samples, respectively, and no native samples; they supply no native
cost comparison. Unpaired inputs, code placement and observation effects
prevent assigning any median difference solely to entry binding.

The fixed first-2,048-samples-per-CPU/function/version windows retain 39,787
native and 80,062 compiled spans. They omit 291,997 and 221,668 later spans,
respectively, so these quantiles are **bounded observation windows**, not the
complete workload distribution. Native has 303 unmatched events and one
task-switch exclusion; compiled has none. Neither arm records migration or
entry-map insertion loss. [All sampling counters](../../archive/experiments/rt-live/entry-callback-data/sampling.csv)
include native omissions, which the earlier per-call extract did not expose.
Pure-result records omit no events at their separate capacity.

Native completes 54 BusyBox blocks and compiled completes 55. Each block's
contents match the common expected file/directory/symlink/signal/fork/wait
workload. Asynchronous block counts differ; no equal-throughput or complete
state differential is claimed. The driver also invokes the actual scheduler
interval syscall, with no private source test entry.

## Differential coverage and extraction

All **208 unique shared input cases** match across the two checked functions:
207 scalar PELT cases and one empty observable result for the void idle hook.
There are 235 versioned comparisons and zero failures among these checked
cases. **108 active functions lack a function-level differential**. The void
hook checks no memory effect; workload success does not substitute for a
stateful scheduling oracle. [Coverage](../../archive/experiments/rt-live/entry-callback-data/differential.csv)
and [every shared case](../../archive/experiments/rt-live/entry-callback-data/differential-cases.csv) preserve
unmatched inputs and the narrow result scope.

`entry_extract.py` now derives cohort counts from the selection, ABI report
and successful group journal rather than assuming 87 accepted entries. Its
`--pair` option reads the existing generic runner's output layout. Replaying
the original run reproduces all ten previous CSVs byte for byte. A host
control flips one captured PELT result bit: extraction emits a failed-function
count and case CSV before exiting 3. This deliberately edited record is a
reporting control, not a KVM differential failure. [Controls](../../archive/experiments/rt-live/entry-callback-data/controls.csv).
New execution counters also
distinguish observed entries from calls with usable timing samples.

```
python3 experiments/rt-live/entry_extract.py \
  --raw results/rt-scheduler-switch-20261015-06 \
  --pair results/rt-scheduler-switch-20261015-06/paired \
  --out archive/experiments/rt-live/entry-callback-data
```

Exact commands, restored binaries, the reporting control and the owned guest
trees are retained compressed with verified member hashes. The borrowed P
image/ELF are reused in place and remain unchanged after all three arms; P's
raw replay archive retains their build handoff. The single owned RT build is
removed after this analysis and extracts are pushed. No whole-image eBPF run,
new KOperation, verifier relaxation or source-body rewrite is introduced.
