# Scheduler arrivals and switching distinct compiled versions

**Functions linked in place:182 together (+1):kernel/sched141 and41 across11
other source modules.** `dequeue_task_stop` is the arrival. Canonical BusyBox
membership stays49/1,012. These are installed real-entry bindings, not182
observed executions. Execution hits, per-function return/state differentials
and per-call median/tail costs remain unmeasured; no new timing study runs.
[Modules](../../archive/experiments/rt-live/arrivals-data/modules.csv), [every linked function](../../archive/experiments/rt-live/arrivals-data/functions.csv),
[nine candidates and refusals](../../archive/experiments/rt-live/arrivals-data/candidates.csv).

Raw: `results/rt-scheduler-arrivals-20261016-01/`. Extract with
`python3 experiments/rt-live/arrivals_review.py --run RAW --out EXTRACTS
--native EXECUTION_VMLINUX`. This scoped step consumes nine newly admitted
scheduler members from WK's completed032528 refresh, after excluding already
linked names. It also tests actual old-to-optimized code replacement in one
running guest. There is no whole-image batch, kernel rebuild, verifier change,
budget increase or new KOperation.

The retained input is
`results/wk-sched-compiler-refresh-20261016T032528Z/sched/admitted-sources.zip`,
selected by the committed WK `first-stop-functions.csv` movement table.
Source compiler identity is1b25d387c; source BTF is the0307 image4523b5a21be1.
The existing image linker resolves source bindings against RT's preceding
execution image before typed-global lowering. Real Linux/per-CPU storage and
source writes retain their authority. Four new roots emit; five refuse before
emission. All nine exact source hashes and complete preparation diagnostics
are retained. The unchanged execution image uses the historical2,048-subprogram
configuration; this does not establish upstream256-budget admission.

The cold controller now accepts optional `next_object` and `next_fields`
together on each ordinary manifest row. Absent both, the existing same-object
two-load behavior remains. Present both, each ELF loads with its own field
table, and the existing L1 interface checks both against the native entry.
The framework resolves the named export in both BTF objects. The current L1
pair interface carries one compiled BTF ordinal for both program references;
different ordinals therefore refuse with EOPNOTSUPP rather than binding an
unrelated second export. All actual pairs here have matching ordinals.
[Version artifacts and ordinals](../../archive/experiments/rt-live/arrivals-data/versions.csv).

The cold retry key includes both objects and field tables. The guest packager
copies/deduplicates both artifacts by resource kind and host path. No Linux
function names, argument lists, per-function adapters, call-path counters or
timing probes are added. Ordinary native or compiled callers still enter one
five-byte JMP directly into stock JIT machine code. All ELF/BTF resolution,
field checks, version decisions and publication bookkeeping occur outside the
source call path. Streaming snapshots still add new names; changing an already
resident artifact requires its prepared version-switch operation. This is not
an arbitrary late replacement API for resident manifest rows.

The first ready wave publishes all181 prior entries under one journal. Ten
second objects are the preceding private-argument optimization, rather than
another load of their old ELF. A later snapshot offers all four emitted
arrivals together:one loads and binds, while three load refusals retain native
entries. Its own journal covers the new member. Peak occupancy is182; both
journals update and restore in reverse order. This is two arrival waves, not
one182-member publication or a switch of the complete scheduler module.
[Progress](../../archive/experiments/rt-live/arrivals-data/progress.csv), [journals](../../archive/experiments/rt-live/arrivals-data/journals.csv).

The three load refusals are `__pick_last_entity` (replacement requires scalar
or void result), `__trace_set_need_resched` and
`call_trace_sched_update_nr_running` (R1 must be referenced or trusted at the
native tracepoint call). The five earlier refusals are missing compiled
`account_system_time`, missing compiled `__update_load_avg_cfs_rq`, unestablished
checked-dispatch target set for `sched_cgroup_fork`, no source/native entry for
`trace_cpu_idle`, and an instruction/source-binding disagreement for
`cpu_idle_poll`. No missing body, pointer contract or source binding is guessed.
P/U/WK follow-up can use the exact input hashes and refusal logs; this step
leaves those eight originals native. These are preparation/admission failures,
not observed function-differential failures.

Actual first/second JIT dumps from the same guest independently confirm the
previous compiler improvement:140 fewer static scalar-zeroing instructions
across10 roots; all17 private read-helper bodies are byte-identical. For the
scheduler roots, `group_balance_cpu` changes37→29 instructions (106→88 bytes)
and `sd_degenerate`61→45 (185→149). The earlier
[instruction/caller audit](private-arguments-analysis.md) describes their full
native caller paths and why read helpers remain. Here the entry-byte checks
confirm that live version1 selects the old target and version2 selects the
optimized target. The two versions run in one guest, not separate experiments.
[Counts](../../archive/experiments/rt-live/arrivals-data/code-counts.csv), [instructions including native bodies](../../archive/experiments/rt-live/arrivals-data/jit-instructions.csv),
[sequence differences](../../archive/experiments/rt-live/arrivals-data/instruction-diffs.csv),
[JIT exports](../../archive/experiments/rt-live/arrivals-data/jit-roots.csv), [entry bytes](../../archive/experiments/rt-live/arrivals-data/entry-bytes.csv).

The new `dequeue_task_stop` root has44 JIT instructions versus12 in its native
body. Its dump shows the unchanged entry/frame/save sequence, explicit NULL
trap, load/add/store instead of native memory decrement, and two stock JIT
probe-memory guards around the source tracepoint-global loads. Native Linux
also loads that global twice and calls the tracepoint on the enabled branch;
those source effects are not removable overhead. The JIT additionally saves
r13, uses a full-width result move and restores its frame. Its two loaded
copies have the same44 instructions; relocated call bytes differ. No check or
trap is removed by claiming an unavailable pointer fact. These static counts
do not establish execution frequency or a few-nanosecond performance bound.

Three primary four-vCPU/2GB KVM guests run separate native Linux, compiled
linking and forced workload failure. Native completes two BusyBox blocks.
The compiled arm completes20 matching blocks, two begun after the final182
cohort and version checks. The failure arm completes20 matching blocks before
the workload is killed; its199-byte partial tail receives no complete-block
credit. Both compiled arms restore182 native entry prefixes, with zero
controller errors and no kernel fault. CPU hotplug, eight RR workers, nine
interval checks and the shared file/console/process/signal workload are
unchanged. TSC readbacks remain in raw; no timing samples are collected.
[Arms](../../archive/experiments/rt-live/arrivals-data/arms.csv), [bounded workload differential](../../archive/experiments/rt-live/arrivals-data/workload.csv).

A fourth KVM control publishes the181-entry first wave, then receives a
manifest with a second ELF but no second field table. The controller rejects
the incomplete pair before interpreting it, terminates the workload and
restores all181 native prefixes. Its expected controller exit1 is retained;
the outer runner reports that error rather than turning it into a success.
Nineteen complete blocks still match native; its293-byte partial tail gets no
credit. Across the three compiled guests,3,449 entry-byte observations pass.
This tests malformed cold metadata recovery, not a function differential.

Rollback restores entry bindings; it does not undo source memory effects.
Old graphs remain held for suspended frames. The existing ftrace direct
publication and stop-machine completion are unchanged; this step establishes
neither arbitrary scheduler-stack retirement nor layout migration. The next
scope can consume further independent admissions without waiting for a whole
module and can supply arbitrary second-object BTF ordinals through a future
generic L1 pair-interface change.

After publication, retire **260,817,479 logical bytes** from completed arrival
guest/preparation builds and the preceding published private-argument raw.
[Retirement](../../archive/experiments/rt-live/arrivals-data/retirement.csv). Keep the182 current ELF/field-table
artifacts in `arrivals/current-functions.json`, current raw JIT/serial/refusal
evidence, nine compressed source inputs and prepared IR in
`inspected-inputs.zip`, the earlier `prior-poison/` handoff and complete native
caller dumps in `prior-native-callers/`. Only two RT build roots remain. The
shared SDK/provider and native image are retained; no active run uses the
removed staging files.

After the [needed-provider step](provider-analysis.md) is pushed, this run's
remaining raw directory is retired. Its committed extracts remain, with the
small source/fault and native-caller handoff moved to
`results/rt-provider-closure-20261016-01/prior-poison/` and
`prior-native-callers/`. Distinct-version machine-code dumps and retained
inputs move to that run's `prior-arrival-code/` and `prior-arrival-inputs.zip`.
The successor's [retirement CSV](../../archive/experiments/rt-live/provider-data/retirement.csv) records removal.
