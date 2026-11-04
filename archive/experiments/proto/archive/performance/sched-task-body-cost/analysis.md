# Scheduler task-reader body costs

Raw: `results/proto-sched-task-body-cost-20261015-01/`. Final KVM arms are
`15-direct-native` and `16-direct-compiled`: four vCPUs/1GiB each, controller
on CPU0, actual `tsc` before/after. Both use image SHA256
`9f62f1fef15edcac16128c0aa46121a7b4de7ab476234a3e75adefe56ae1f38f`.
Ordered TSC reads surround only the C call/sum loop. Primary units are TSC
ticks; guest calibrations are2,199,954/2,199,933kHz. The independent guests
may overlap on this shared host; each compiled window also has an interleaved
native control in its own guest. No host isolation or cross-CPU clock proof
is claimed. Samples/outliers are not filtered.

## What runs

The selected source is WK's completed `103846Z/sched` table:175 admissions,
compiler71713b575, original admission imagec431e6a202d5. The113914Z
refresh was pending at selection, then completed during this study:190 admitted
from548 compiled/70 closed, compiler3737fb8a1 on U's2ce9c4a2248f image. Its27
gains/12 losses are retained in cohort-drift.csv. Reconciliation re-emits all20
selected forms from those current inputs, including BTF: every complete ELF is
byte-identical to the measured artifact. The task timings therefore apply to
the 113914Z forms, without claiming a fresh execution of changed code. Borrow its predecessor's
retained narrow source archive, never canonical IR, BTF or images. The initial and latest raw manifests identify both source cohorts. No new whole-image batch is run.

A further WK refresh (`123955Z`) completed during reporting, with198 admissions
and70 closed. Its nine gains and one loss relative to113914Z are recorded in
post-freeze.csv. It retains all five timed originals and the62 historical ones;
PELT remains outside admission. The static census below is explicitly frozen
at190 and does not price or inspect those nine newly admitted bodies.

The execution image is linked from U's existing2ce9c4a2248f machine object
plus `carrier.c`. Original executable section prefixes are byte-identical:
19,925 sections /4,183,909 original bytes, including the existing verifier/JIT.
The five final native function bodies are byte-identical to U's image too.
The carrier adds a misc device for test control; no BPF-callable native helper,
new operation, verifier change or native fallback is added. Original function
addresses are resolved from kernel symbols outside timing. Native originals
remain the oracle; compiled calls reach the actual independently verified
source body, not the native original.

Each source reads one32-bit task field: prio108, flags44, on_rq104, or
thread_info.cpu20. The current task is a real object with a live lifetime
through the non-sleeping window; it is not a private map with a type attached.
Native and compiled controls consume identical recorded words and produce
identical results in all75,840 windows,15,298,080 timed source calls.
Nice values−10/0/10/19 vary prio; the other four bodies follow one valid path.
This is20 named conditions/eight distinct function-and-input cases, not a
representative scheduler workload or every branch.

Linux inline static calls bind native or compiled addresses once. The carrier
checks actual non-root GLOBAL BTF prototypes: int(task*), bool(task*) or
int(task*,int,int), as appropriate. One parent reference remains pinned.
The same complete task producer is checked in the ordinary BPF reachability
entry using bpf_get_current_task_btf. Actual calls pass current with the same
precondition. Binding, mutex, quiescence/ref release, input recording and
preemption/IRQ setup are outside the timed source calls. The clock and loop
cost are amortized, not subtracted. The two C loop sites have different code
placement; this is call-plus-body cost, not isolated instruction latency.

## Exact transformation and result

`shape.cpp` produces three forms. Baseline keeps the original untrusted task
formal and source body. The proof-only form replaces that formal's BTF
`arg:untrusted` with checked `arg:trusted`; every caller must prove it. Its
pre-load `.text` bytecode is identical to baseline for all five functions.
The reachability caller supplies an actual trusted current-task pointer.
Ordinary verification then removes the dead NULL edge and changes the read's
proof: its JIT code no longer needs protected-load address arithmetic and
branches. No custom JIT or bytecode rewrite is involved.

The third form adds an LLVM nonnull fact only while InstCombine/SimplifyCFG
simplify this body, then removes that LLVM attribute so the invalid-caller
control is not made undefined by the host IR optimizer. The checked BTF
contract remains. JIT bodies of proof-only and explicitly simplified forms
are byte-identical in every copy; explicit deletion is not another speed win.
All five literal-NULL callers reject at the global argument check, before
execution. All45 attempts to bind the context root as a body also reject.

| Body | Baseline JIT bytes | Checked-input JIT bytes |
|---|---:|---:|
| task_prio | 74 | 28 |
| task_can_attach | 80 | 34 |
| sched_task_on_rq | 83 | 37 |
| select_task_rq_idle / stop | 71 | 25 |

All45 positive loads retain accepted BTF/global checks, maximum13 processed
under the unchanged1,000,000 limit. Each form has three resident copies and
four cohorts. Calls alternate bound/native sites in every timing condition.
Every result is checked against its same-input native result, including the
separate native guest. Native0 and compiled2-style names in early attempts
must not be mistaken for the final direct-call experiment.

The README's nice0 numbers are medians of three copy medians of1024-call
window means. `latency.csv` retains single-call p50/p90/p99/max and batched
window-mean p50/p90/p99/max separately. Single-call clocks have a substantial
floor; batched p99 is not an individual-call tail. The explicit checked form
improves all60 copy/cohort contrasts against baseline by0.56–1.74ns; medians
across copies improve0.56–1.51ns across20 conditions. Proof-only improves
59/60 strata, with one+0.01ns case and condition medians0.56–1.22ns better.
These are separately placed forms, not an isolated price for one branch.

Keep the anomalies: same native code's control phase sometimes rises from
about2.14 to3.34ns, yielding negative compiled-minus-native differences.
Proof-only sched_task_on_rq is about0.29ns slower than the explicitly optimized
form despite identical JIT bytes. Thus code placement/measurement spread
limits fine attribution; do not call those differences compiler improvements.
There are no LLVM spill slots, source native calls or loop state in these five
bodies. Their extra baseline work is the generated memory/NULL checks.

## Complete-set attribution, including what is unknown

`inventory.csv` contains every190 admitted original in the113914Z freeze.114 functions
contain158 compiler NULL sites;46 have52 native boundary sites; eleven have
natural loops. These source counts are not runtime-cost estimates: the verifier
can remove already-proved checks. The post-register-allocation frame census
finds twenty LLVM spill slots/148 bytes in ten originals. Largest are
cputime_adjust56, select_idle_core24 and vruntime_eligible16; six other
functions have8B each, sched_use_asym_prio4B. Other frame objects are the24-byte iterator local in
__pick_last_entity and72-byte local in cpupri_find. Native callee-save pushes,
including the earlier calc_load_n RBX save, are not LLVM spill slots.

Of63 earlier scalar functions,62 remain admitted. PELT is now not checked at
`kernel-globals: live Linux allocation lacks real kernel storage`; this is a
preparation regression, not a performance result. U/V need to restore its
proper allocation binding before its earlier table optimization is a current
admitted candidate. Their raw source hashes all
changed, but the same C++ scalar normalization emits byte-identical body
bytecode for all62 surviving functions. Their older timing image/driver is different: retain the
historical measurements, do not relabel them as new timings on this image.

Among the five newly timed bodies, carrying the input proof removes the
largest demonstrated cost; an additional explicit NULL simplification has
no JIT/runtime instruction benefit. Earlier calc_load_n weighted-sum factoring
remains an admitted-source register-pressure candidate with mixed measured
timing signs. The earlier PELT table result (0.61–1.82ns/1255→197B) is historical
and outside the frozen admitted set until its storage regression is repaired.
These comparisons cannot supply two proven largest costs across190:123 bodies
remain untimed, including all native-boundary and actual-spill functions and
ten of eleven loop bodies. Their required objects, callback lifetimes, locks
and state/input construction remain measurement work. Missing timing is not
zero cost. No source-loop continuation cost is measured. Exact compiler and
interface shapes go to U/V/P in handoff.md.

## Retained failures and corrected setup

Initial preparation targeted the older scalar image, which lacks terminal
UD2 registration. Further host failures were a compile unit attached to a
native declaration and assuming all native task prototypes had one parameter.
Native-kfunc controls then reject all15 loads because these original task
functions are not registered native BPF targets. No native-call timing follows.
Two initial test-run attempts admit one baseline body but return EPERM: the
normal runtime refuses entry to a program containing a terminal effect, even
on its cold NULL path; adding a sleepable flag does not fix that. The direct
carrier instead invokes the checked body with a real non-NULL current task,
as the earlier direct-binding prototype does; the reachability entry is never
executed, and no generic entry restriction or verifier check is removed.

The first image build used the system pahole, which lacks required BTF
features, and exposed an orphan carrier initcall section. The corrected build
uses P's retained configured pahole and normal initcall-section placement.
Attempt11 retains18 completed loads and12 log-buffer ENOSPC failures from an
unnecessary diagnostic timing loop. The final reachability entry is one call;
all source bodies remain intact. Its old task_prio record also captured
static_prio112 rather than the consumed prio108. Those old comparisons are
superseded; the final carrier/input record is corrected and all five inputs
match across arms. Original failures, partially completed data and source
snapshots remain compressed. The cleaned final source reproduces all20 final
positive/control ELF objects byte for byte, without another KVM run.
