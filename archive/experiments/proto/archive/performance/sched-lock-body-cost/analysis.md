# Scheduler lock bodies, 2026-10-15/16

The question extends controlled body timing to five untimed functions; it does
not repeat the previous initializer question. Four contain Linux locking or
preemption operations. `double_rq_lock` is observed in RT's BusyBox run;
`task_prio` is a small real-task control. Latest completed WK215253Z admits all
five. WK225224Z has compiler checkpoints but no completed admission table at
selection. We freeze RT's137 originals,18 support globals and exact baseline
ELF049b3d974c125d4455ee6a1c9b64665f71c270028ada9b5e10e4ede8f1d1eb18.
All372 source-write rows and actual Linux global/per-CPU bindings remain.

Raw is `results/proto-sched-lock-body-cost-20261015-01/`: attempts01-build,
02-forms,03-native,04-compiled,05-context, image-build-01, audit and controls.
Python orchestrates/extracts; C++ LLVM makes transformations and libbpf's C API
loads. `carrier.c` is a native diagnostic caller compiled in the original
kernel C environment, not product code or a hand-written BPF replacement.
No canonical IR/BTF/image copy, whole-image batch or product/kernel edit.

Each native C fixture contains two valid initialized runqueue locks, CPU order
keys1/2, independent clock-update flags and a separate initialized spinlock.
Thirty-two independent fixtures permit1/32 calls without releasing a newly
acquired lock inside the measured window. They are never installed into the
scheduler. Inputs exercise same-first/same-second/distinct/reversed queue
arguments, both CPU orderings and sixteen flag labels. Try-lock tests use
unlocked or legitimately acquired locks; failed acquisition is not simulated
with invalid lock bytes. Nested-lock subclass is0/1. The conditional-reschedule
case holds a real lock under wrapper preemption/IRQ disable and exercises only
its retain-lock path, not scheduling/contended release. `task_prio` reads actual
current with no source write. These are valid diagnostic contracts, not all
scheduler states, contention, hotplug or concurrency coverage.

For every request, call original native code untimed, snapshot the entire
fixture array and preemption depth, unlock, reconstruct identical initial
objects, then time the chosen native/compiled sequence. Compare all bytes,
returns and preemption depth before unlocking; check cleanup returns to the
initial wrapper depth. Try-lock failure's preparation owns the lock; cleanup
releases exactly that lock. Distinct-queue calls acquire/release two locks;
alias calls one. No fake global map, skipped native call, removed atomicity,
new loop cap or relaxed field declaration. Fixture preparation, unlocks,
full-byte comparisons and user/kernel transport lie outside timestamps.

One ordered TSC pair brackets each1/32-call window, including common argument
loads, direct call, loop and result store. Clang/LLVM/LLD18.1.3, Linux7.1.8 #6 SMP PREEMPT (October12 build).
CPU0, four configured CPUs/one online,
2GiB KVM, actual TSC before/after, BPF statistics disabled. Each arm has three
copies; all compiled objects remain resident until final restoration. Per-input
native controls alternate with compiled windows. No heavy host audit/build
ran during the measured guests. Native runs separately on the same image and
inputs; same-guest controls expose timing drift. No timer-cost subtraction.
The single-call quantization is about10ns;32-call means resolve about0.31ns.
Do not price an instruction or spill below that granularity.

Three guests succeed:12 syscall whole-object loads, four non-sleepable native
replacement-context loads, no verifier refusals. All137 originals/18 support functions plus the driver
check normally: baseline18,001; selection17,999; Boolean17,997; combined17,995
processed instructions, unchanged1,000,000 limit.372 writer rows throughout.
225,600 recorded windows /2,532,000 timed calls match;348,000 additional timed
warmup/oracle/preflight calls are not recorded samples. Each request also runs
an untimed native reference sequence. Failed export-index controls refuse
before patching. No preflight mismatch skips or guest faults.

Both transformations are ordinary LLVM IR before BPF emission. First, replace
two pointer selects sharing one condition with one branch and two pointer PHIs,
so both choices join before either lock operation. Original loads, order,
barriers, NULL failures and calls remain. LLVM originally delayed the second
selection across the first call, retaining two CPU numbers and one pointer in
three spill slots (4+4+8 payload bytes,24-byte frame). The branch form removes
those slots and35 JIT bytes; no verifier structure is hidden. It benefits some
alias cases, not all inputs or copies: controlled gain median0.63ns, range
-0.31..1.25ns on same queues; distinct median-0.31ns, range-0.63..0.31ns.
No universal selection-to-branch policy follows. Two native lock calls remain
in both machine bodies; their presence does not imply a large boundary penalty.

The final compiler source freezes the branch condition to preserve LLVM poison/
undefined-value semantics in a general select-to-branch rule. The measured
source remains `shape-measured.cpp`; `replay.py` recompiles the final source
and requires whole-ELF byte equality for all three changed forms. No execution
is claimed for a distinct untested artifact; [replay](compiler-replay.csv)
shows the same already-executed programs.

Second, a native try-lock call already has LLVM result range[0,2). Replace its
`icmp ne result,0` with `trunc result to i1`: equivalent only for0/1. JIT146→141 B,
with no consistent timing gain. Unrestricted and[0,3) input ranges correctly
refuse this transformation before emission; these are host compiler controls,
not verifier failures or execution claims. Combined form composes both changes.
Other135 bodies and global references match in the combined emitted object;
single-change forms leave136 unchanged. Exact RT baseline ELF is retained,
not replaced by an LLVM no-op re-emission. Ordinary changed-object BTF emission
is passed through normal validation; no BTF or bytecode patch bypasses a check.

The [path summary](path-summary.csv) keeps native and compiled medians/p99s.
Same-queue native8.13ns/compiled9.69→9.06; distinct13.13/14.22→14.38.
Single-lock6.88/7.50; try success6.88/8.13, failure9.06/9.38; conditional3.75/5.00;
task-priority2.81/5.31. Unchanged controls move by as much as0.63ns in aggregate;
therefore the Boolean change is code-size evidence, not a speed recommendation.
All five have zero external loop continuation state; only double-lock spills.
The task reader retains the normal typed-read range guard and NULL branch.
Their separate prices are not isolated by this experiment.

[Contributor ranking](contributors.csv) combines current137 static census with
explicitly historical controlled timings; it is not a workload-weighted sum.
Largest demonstrated current-member changes remain the guarded64-step wide
arithmetical division and sharing repeated bit-index computations in per-CPU
scans. Those exact compiler prototypes and negative results remain linked;
the initializer study additionally retimed the exact137 object. Large earlier
`cpupri_find` callback/state costs are outside this137 membership. Do not rank
that excluded function as the current object's bottleneck. Counts of guards,
native calls or spills alone cannot establish wall time. Twenty-five originals
remain untimed;112 names have historical timings, only five are retimed here.

RT's [published group](../../../../../../experiments/rt-live/timing-context-analysis.md) separately has
135 active together:93 logic/42 stubs,22 observed/timed, two function-level
differentials,133 active without a differential. Our diagnostic adds zero real
entries or workload speedup. RT body spans start after the entry jump and use
an observer; different arguments, contention, scheduling and measurement
windows prevent subtracting these values from RT's tails to price that observer.
Its quiescence/journal evidence remains RT's; this fixture only drains its own
callers with a batch mutex and retains program references. It proves neither
all-task/NMI old-frame drain nor physical retirement nor state-effect rollback.

WK225224Z completed during publication:233 own admissions overall. Three newly
timed lock bodies (`double_rq_lock`, `raw_spin_rq_lock_nested`,
`raw_spin_rq_trylock`) now stop **before checking** at native binding:
`btf_prototype: arg## fixed memory cannot erase typed write authority`.
They are admitted/executed in this frozen RT137 image, not in that newer
compiler/image pair. The conditional-lock and task-priority bodies remain
admitted. [Every retained member](latest-WK-readback.csv) records the change.
U/V/P must preserve the real typed runqueue/embedded lock and native write
contract; do not bypass the newer refusal to transplant these timings.

Finished raw output was removed after publication and a zero-reader check;
[retirement record](cleanup.md). Owned `.build` trees remain0.
