# Six state functions, two compiler changes, and RT's current object

Raw: `results/proto-sched-global-state-cost-20261015-01/`. The primary compiler
comparison uses the106-original object retained at task start; the later
`current-119/` run uses the exact ELF and352-row table published by RT for its
116-entry group. All six native/compiled call interfaces agree. Their original
instructions also agree across these objects after function-address resolution;
this does not make their whole libraries or timing placements identical.
WK completed its newer234-admission table during this study; all six remain
admitted there. The executed119-member object remains RT's193-source selection,
not a retiming of that newer compiler/image.
[Artifacts](artifacts.csv), [call selection](selection.csv),
[current-object code](current-119-code.csv), [body comparison](current-119-bytecode.csv).

## Actual Linux state and timing

The four-vCPU KVM guests keep only CPU0 online. A controlled caller saves and
restores the actual offline CPU1 runqueue and affected globals with preemption
and IRQs disabled. Inputs vary RT/DL utilization, bandwidth, idle predicates,
NULL/aliased output pointers, visit cookies, polling increments/decrements and
scaling modes. Source globals, root-domain cookie and per-CPU storage remain
the real Linux objects. Sixteen inputs include32-bit overflow boundaries and
values above32 bits; output buffers are native C scalar storage.

Each window executes an untimed native reference sequence, restores its
initial state, times native or compiled calls, checks every return, complete
runqueue/output bytes and all affected globals, then restores Linux state.
Native and compiled primary guests run separately on identical inputs. An odd
cookie input misses once then hits; its32-call median includes that sequence,
not32 independent misses. Polling counters evolve identically in both versions.
Separate one-call windows retain the first-call behavior. No warning/error path
is manufactured. Native and compiled results/state agree across guests.

The timer brackets only the shared batch loop and fixed direct calls. Binding,
lookups, mutex, seeding and checks are outside it. BPF statistics are disabled;
actual clocksource is TSC before/after every guest, and execution stays on CPU0.
One-call and32-call distributions retain all samples, without timer subtraction.
Three compiled copies and native rounds measure placement spread; a paired
guest rotates forms within each trial. These are controlled body costs, not
BusyBox weights or isolated activation-jump costs. [Primary tails](latency.csv),
[current119 tails](current-119-latency.csv), [guests](guests.csv), [checks](checks.csv).

## Compiler shapes and results

`shape.cpp` selects source bodies without loops. Repeated pointer-to-NULL
comparisons identify a candidate for ordinary InstCombine, SimplifyCFG,
CorrelatedValuePropagation, JumpThreading, GVN and dead-code cleanup.
`effective_cpu_util` loses one named NULL check/terminal block:73→70 IR
instructions, five→four named NULL checks. Physical JIT size stays609 bytes,
with eight address-range guards,34 branch sites and an eight-byte spill.
Code layout changes; timing signs change between copies. Do not adopt it as
a demonstrated speed improvement. Cleanup alone changes no original root.

The second change guards a variable unsigned32-bit division with `denominator
==1`. That arm returns the numerator; the other retains the original division,
including its exact flag. It does not move any memory operation, assume a
pointer fact, remove a failure path or alter a loop bound. It adds five JIT
bytes and one branch to `sched_update_scaling`; its three address guards stay.
Signed,64-bit and constant divisions are unchanged. [Twelve host controls](controls.csv),
[IR](ir.csv), [frames](frames.csv), [code](code.csv), [root changes](bytecode.csv).

Initial32-call gains were not consistently positive across resident copies.
A longer, separately labelled fixture uses256 calls/window and five copies.
For numerator `UINT32_MAX` with NONE/LINEAR scaling, original-minus-fast-path
paired medians are1.21–2.11ns across copies; comparison against the unchanged
cleanup control gives1.21–2.15ns. Small numerators range−0.27 to+0.63ns against
original, including neutral cases. The other unchanged-code comparison can
itself move by about0.9ns. Logarithmic-mode large cases have much smaller gains.
These data support a narrow benefit, not a general policy or additive division
price. [Long distributions](long-latency.csv), [all paired gains](long-gains.csv).

All actual source CPU counts are one, so the computed divisor is one in each
mode. The retained other-division arm is checked normally but its runtime cost
is unmeasured. Do not infer multi-CPU performance from these windows. Long and
primary fixtures use different diagnostic images; compiler deltas are computed
within each fixture, never by subtracting those images' medians.

## Whole object, proof and activation scope

The original/check/division106-root objects admit at4,907/4,929/4,959 processed
instructions, with the same55 prepared write declarations. All forms also
admit in RT's non-sleepable tracing/replace load context. The exact119-original
object prepares352 declarations and admits at16,560 processed instructions;
program info lists132 functions including its load driver,119 originals and12
support globals. All limits, field checks and argument contracts stay unchanged.
[Every admission](admissions.csv), [counts](counts.csv).

Current119 census:40 roots with named NULL checks, nine spilling roots/144
bytes, six root loops and five roots with native source calls. These counts
cannot price their execution. The largest new measured gap is the combined
record-read/address/check cost in `effective_cpu_util`. None of these six has
a source native call or external loop continuation; its eight-byte spill is
not removed here. Historical wide arithmetic in `cputime_adjust` remains a
larger measured candidate, but has not been retimed in this current object.
Its56-byte frame and `place_entity`'s24-byte frame are priorities, not measured
nanosecond attributions. [Contributor scope](contributors.csv).

Historical body coverage is98/119, with six retimed here and21 lacking controlled body timings.
Three untimed entries always call `BUG()` and have no returning-call latency.
The remaining unknowns prevent a whole-set speed ranking. RT separately
publishes116 entries together with one journal and workload-failure rollback;
all six selected functions are in that group but have no recorded BusyBox
execution there. These fixtures add body differentials, not six new real-entry
activations or BusyBox-path coverage. RT retains its documented stack-drain,
retirement and stateful-oracle limitations.

RT retired the old native aggregate after primary execution, before the final
prefix audit. This run instead compares the six original native code sections
with the unchanged canonical native base: all match exactly. Its BTF matches
the previously pushed RT digest; no full retired-aggregate comparison is
claimed. The long image links from this run's active derived aggregate without
copying canonical inputs. [Six sections](native-sections.csv), [BTF](native-btf.csv).

Diagnostics remain explicit: a native-fixture field-name compile error, a host
test pointer-type error, the retired-input audit stop, a duplicate long-fixture
init stub, and a controller that opened the32-call device before requesting256
calls. That guest loads15 full objects, records zero timing windows, and has
64 timed warmup calls plus64 untimed native comparison calls. The corrected
guest succeeds. None is a verifier refusal. [Diagnostics](diagnostics.csv).

Completed raw output was deleted after the analysis and CSVs were pushed,
under the shared-disk instruction. [Removal record](cleanup.md).
