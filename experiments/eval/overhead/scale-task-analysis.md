# RQ2: 21 syscall wrappers in their existing task context

Eight real KVM boots pass 120 complete workload windows. All 21 admitted
original wrappers execute at their actual compiled entry and restore to native
selection. Native runs boot separately on the same task-context image. This
adds 21 common-input names to the earlier 145: **166/266 have common sampled
classes, with 100 still unpriced**. Across the separate image profiles, 183
names have active bindings and 172 have compiled samples; this is a union,
not 183 simultaneously active functions. [Named coverage](scale-coverage.csv),
[task summary](../../../archive/experiments/eval/overhead/scale-task/scale-summary.csv).

The missing registrations were already present in the retained task-context
image. The original 22 selected definitions are retargeted, compiled, checked
and prepared again against that image. A real legal-NULL counterexample
withdraws one unsafe admission: [compiler repair and matched 22-source
comparison](task-null-contract/analysis.md), committed as ef5fc4d4d.
`settimeofday(NULL, NULL)` remains a native functional control in every job;
its 192 timing windows receive no compiled price. The other 21 emitted ELFs
match the freshly built compiler baseline byte for byte. No kernel change,
registration, verifier relaxation or budget increase is made.

Each repeat has native/compiled, ordinary/observed arms. The second repeat
reverses both arm orders. Three rounds per arm run the same five jobs: syscall
fixtures, BusyBox script/scheduling workers, files, pipes and process creation.
All outputs match. [Every job](../../../archive/experiments/eval/overhead/scale-task/scale-workloads.csv),
[ratios and both repeats](../../../archive/experiments/eval/overhead/scale-task/scale-workload-ratios.csv).
Ordinary compiled/native median ratios across the two repeats are:

| Workload | Ratio |
|---|---:|
| BusyBox script and scheduling workers | 1.025–1.036 |
| File write/read/truncate/rename/unlink | 1.154–1.367 |
| Checked pipe messages and EOF | 1.041–1.075 |
| 128 fork/exec/wait sequences | 0.955–1.043 |
| Full syscall fixture command | 0.855–0.997 |

These are partial-kernel cohort costs, not the cost of a complete compiled OS
or a bound on future runs. The process result changes sign; the syscall job's
apparent gain is accompanied by large native-window variation below. Neither
establishes a causal speedup. The earlier 162-function image's workload prices
remain separate. Observation disturbance is [retained](../../../archive/experiments/eval/overhead/scale-task/scale-observer-cost.csv)
and is never subtracted from ordinary timing.

The client uses CLOCK_MONOTONIC for 64- and 256-call windows, four of each per
fixture and round, after 64 checked warmups. Every return/error is checked
outside the timed window. The interval includes syscall entry/exit, user
argument moves, result recording and loop work. Adjacent empty store-loop
windows are retained without subtraction. There are 675,840 timed requests:
645,120 for eligible functions, including 322,560 under compiled selection,
plus 30,720 uncredited native-control requests.
[Costs by repeat and length](../../../archive/experiments/eval/overhead/scale-task/scale-syscall-costs.csv),
[paired windows](../../../archive/experiments/eval/overhead/scale-task/scale-syscall-pairs-00.csv),
[actual argument windows](../../../archive/experiments/eval/overhead/scale-task/scale-syscall-windows-00.csv).
Numbered CSV parts retain all rows and stay below 1 MB each.

Inputs are root credential no-ops, nonexistent-TID signal-zero requests,
invalid-fd error paths, a fixed descriptor for an unchanged ramfs file, and
an already locked 4 KiB page at the same fixed user address. Both arms initialize
and check every page byte as 37, request the same file length/owner and restore
mappings, locks and descriptors. File metadata is not independently snapshotted.
Results match, including every sampled return set.
This covers these fixtures; it does not equate arbitrary mutable kernel objects,
allocation histories or every source input.

The observer reads the actual first five x86 syscall words from `pt_regs`
using the running image's BTF offsets. These 21 calls need at most four semantic
arguments. It does not compare merely a non-NULL frame pointer. Argument capture
precedes the body timestamp. Signatures record period one, despite the runner's
older generic sampling description in the retained method file. A reservoir
retains at most 128 completions per CPU/window; context-switch distinctions
and losses remain explicit.

All 38,304 retained samples are accounted for, with zero observer recursion
loss. The syscall jobs observe 169,362 body entries in each form across its
two observed boots, covering all 169,344 requested calls/warmups plus 18 setup
calls. Exact fixture-word and unswitched CPU/window joins retain 126 comparisons
across all 21 names. [Fixture body spans](../../../archive/experiments/eval/overhead/scale-task/scale-syscall-fixture-body.csv),
[entry counters](../../../archive/experiments/eval/overhead/scale-task/scale-counter-totals.csv).
These spans include probes and exclude task dispatch before body entry.
Rounded 30/30 ns fsync medians do not establish zero overhead: ordinary
256-call fsync windows add 0.799/0.822 ns per request in the two repeats.
Whole-request and body spans are different measurements and are not subtracted.

The largest ordinary 256-call apparent penalty is setgid: 130.277→291.898 ns
in repeat zero, but 143.012→137.387 ns in repeat one. Its root grows from
4 instructions/17 bytes to 22/77; native tail-jumps to `__sys_setgid`, compiled
calls the same helper and returns, with one source NULL guard and two machine
conditional branches. Observed fixture body medians are both 100 ns.
setreuid reverses from 1,146.330→126.137 ns to 133.090→155.297 ns; its root grows
5→34 instructions. Neither reversal supports attributing the entire gap to
those instructions or the binding mechanism.

For steadier examples, mlock adds 10.859/22.188 ns in 256-call windows; its
root grows 8→37 instructions and retains the same native helper. fchown grows
9→47 instructions, with one NULL guard and four conditional branches; its
ordinary additions are 0.994/13.496 ns. Every selected compiled root has one
explicit NULL guard, one native-helper boundary and zero loop-context bytes,
outlined groups or JIT loop-check calls. Loop state explains none of this
cohort's costs. Root size excludes helper bodies and dispatch.
[All 21 roots in every loaded copy](../../../archive/experiments/eval/overhead/scale-task/scale-code-counts.csv),
[actual transfers](../../../archive/experiments/eval/overhead/scale-task/scale-code-edges.csv). A backward native tail jump
in those tables is not a source loop. These are structural attributions, not
timed removals of checks or a universal instruction price.

Raw: `results/u-overhead-task-20261019/primary/`, including consumed objects,
authority, source/dependencies, exact build and KVM commands, selection and
restoration receipts, timestamps/counters and compressed serial/output.
Four corrected pilot boots pass 20 windows with 6,384 retained samples; their
older frame-pointer classes remain [separate](../../../archive/experiments/eval/overhead/scale-task-pilot/scale-summary.csv).
The initial failing compiled guest, refused-row harness failure and three
admission runs remain separately retained and receive no passing timing credit.
Fourteen report controls pass, including changed arguments, missing windows,
absent compiled-entry counts and failed task restoration.
[Replay and archive readback](scale-task-readback.csv) reproduces both report
protocols and all code tables byte for byte. The prepared 21-function IR stays
in `results/u-overhead-task-20261019/task-derived-ir.zip`; only selected units
are archived, with no canonical image, BTF or whole-image IR copy.

Actual image: retained L1 Linux7.1.8 #6, SHA256 c5ec1ded983fae6d…, four vCPUs,
4 GiB, TSC clocksource confirmed before/after; bpf_ktime_get_ns and user
CLOCK_MONOTONIC share the monotonic clock. LLVM18.1.3 emits BPFv4 functions and
BPFv3 manager/observer; the scheduling client uses GCC13.3. Approved verifier
extensions and existing limits remain, including the inherited 2,048-subprogram
ceiling rather than upstream 256. Native means original Linux on this same L1
image. Source contract annotations added: **0**; the earlier single observer-only
type relocation attribute is reused.
