# Repeated bit indices in three admitted scheduler loops

Raw execution: `results/proto-sched-cpu-sum-loop-cost-20261015-01/`, including
`domain-eight/`. The original component is RT's
`.build/rt-scheduler-frontier-20261015-07/context-component/` object. Native
Linux is RT's image-03 machine object, relinked with diagnostic callers;
every original executable-section prefix and the native BTF are unchanged.
[Executable comparison](native-sections.csv), [BTF comparison](native-btf.csv),
[objects and image](artifacts.csv).

`nr_running`, `nr_iowait`, `nr_context_switches` and `nr_iowait_cpu` were
previously untimed in this object. All four remain own-body admitted in
WK `194939Z` (193 own bodies, 82 internally closed). This does not make the
frozen RT object identical to that newer compiler cohort. The linked object
itself is loaded and checked again here, including all 106 original bodies.
[Every current-object member](coverage.csv).

## Inputs and timing

The native source iterates the online mask for `nr_running` and the possible
mask for the other sums. Compiled source has already hoisted the mask load
and bounded its eight-bit scan. This prototype changes neither behavior.
The primary guest configures four CPUs; a further control configures eight
and reaches CPU7. Both keep only CPU0 online. No CPU masks are manufactured.

The diagnostic caller obtains actual `runqueues` through its Linux symbol
and per-CPU offsets. Outside timing, with preemption/IRQs disabled, it saves
each possible CPU's `nr_running`, `nr_iowait` and `nr_switches`, installs
deterministic values, executes an untimed native comparison, executes the
timed calls, checks every returned value and selected counter, and restores
the original counters. Sixteen inputs include zero fields, differing CPU
values and switch totals above 32 bits. Offline CPUs have actual allocated
per-CPU storage. No private map stands for a kernel object.

Native and compiled versions run in separate KVM guests on identical inputs;
compiled guests additionally check every window against the untimed native
answer. The bound call uses an existing patched direct static-call site.
Binding, publisher mutex, lookups, seeding, checking and restoration are
outside timing. Only the batch loop and calls lie between the two TSC reads.
One-call and 32-call windows are both retained, without subtracting a timer
estimate. Kernel BPF statistics are disabled. TSC is read back before/after
each guest; all execute on CPU0. These are body fixtures, not BusyBox weights
or measured live-entry publication costs.

Three resident copies per form and alternating native controls expose code
placement variation. A paired guest rotates all three forms within each
trial, across seven inputs and three copies. The eight-CPU control repeats
the native/paired protocol. All eight guests complete without a kernel
fault. [Clocks and guests](guests.csv), [matching checks](checks.csv),
[median/tails by input/copy](latency.csv), [eight-CPU tails](eight-cpu-latency.csv).

## Exact compiler changes

The original loop calls two pure scalar functions with the same bitmap
word. One returns the low-bit index truncated to i32; the other returns the
same i64 index plus one. It then resumes with the new scan position, the
sum and the existing iteration counter. This is an ordinary bounded loop:
there is no external saved continuation or resumed program.

`shape.cpp` compares the returned expression trees, operand types, argument
numbers, constants and instruction flags. Both functions must be single-block,
memory-free, nonthrowing and terminating, with only scalar arithmetic,
comparisons, casts and selects. The first call must dominate the second,
with identical actual arguments. LLVM known-bit analysis must prove that
the intermediate index fits i32. The second return must be exactly that
expression plus one. Changed expressions, flags, arguments, effects and
wide intermediates refuse. [Nine host controls](controls.csv).

First change: replace the second call with `zext(first_result) + 1`. This
shares an existing value without moving a memory operation or adding a
pointer fact. It removes one arithmetic call and one eight-byte spill slot
from each loop. Second change: inline the remaining complete scalar helper
through LLVM's inliner, then use ordinary InstCombine/SimplifyCFG cleanup.
All NULL failure blocks, per-CPU helper calls and loop exits remain. The
cleanup-only control has identical instructions in all 106 roots after
function-address resolution. Exactly three roots change in either measured
form; the leaf control is unchanged. [Bytecode comparison](bytecode.csv),
[loop/call shapes](loop-shapes.csv), [frames](frames.csv), [JIT code](code.csv).

## Results and attribution

The README summarizes primary medians across input/copy medians. Paired
32-call savings across every input/copy are:

| Body | Sharing | Further inlining | Both |
| --- | ---: | ---: | ---: |
| `nr_running`, one online CPU | 3.44–3.75 ns | 0.63–1.25 ns | 4.06–4.69 ns |
| `nr_iowait`, four possible CPUs | 11.56–14.69 ns | 2.19–3.44 ns | 14.69–17.81 ns |
| `nr_context_switches`, four possible CPUs | 10.94–14.06 ns | 3.44–5.00 ns | 14.69–17.81 ns |

Eight possible CPUs give combined savings 28.13–32.81 ns for iowait and
30.31–35.31 ns for switches. Both compiler changes stay positive in every
tested copy/input. Negative samples and outliers remain in the raw output;
the CSV summarizes their distributions. [Trial-paired gains](paired-gains.csv).
Small movements in the unchanged leaf or native controls are not compiler
gains. These are fixed fixtures on a shared host, not universal call prices.

Sharing changes loop JIT text 235/240 to 220/224 bytes and call sites 3→2;
backend spill bytes 8→0. It jointly removes duplicate arithmetic, one call
and spill traffic, so timing cannot assign separate nanoseconds to those
three effects. Inlining changes text to 306/310 bytes, call sites 2→1,
and branches 7→11. It removes no further spill. The actual native loops
have no calls and one `tzcnt` site. [Native code](native-code.csv).

Remaining compiled/native excess is about 6 ns for one CPU and 20–22 ns
for four-CPU sums. The unchanged leaf costs about 5.94 versus 2.81 ns. It
exposes the combined address-helper/check/code-generation difference, but
does not supply an additive per-iteration subtraction. Per-CPU pointer
resolution and its NULL check, software bit scan, sum/loop bookkeeping and
JIT prologue remain. No registered native scheduler function is called by
these four bodies; the per-CPU address helper is a separate compiler/runtime
operation. Checks must not be removed on the strength of these timings.

The complete object admits at 4,907 / 4,766 / 14,549 processed instructions
for original/shared/inlined forms, under the unchanged 1,000,000 limit.
Loaded functions are 117 / 114 / 111, including 106 originals. Each form
prepares the same 55 write declarations with RT's matching ordinary libbpf.
All three also admit in RT's non-sleepable tracing/replace load context.
Thirty full-object admissions and 2,823,180 timed calls are recorded; the
cleanup-only object is a host code comparison, not an additional admission.
[Load results](admissions.csv), [counts](counts.csv).

Whole-set attribution remains incomplete. The 106-root census contains four
loop roots, 27 roots with named NULL checks, seven spilling roots and three
native-call roots. Sharing reduces spilling roots to four. Historical timing
coverage grows 78→82 in this object, with 24 never timed and 102 not retimed
here. All three native-call roots are still untimed. Historical CPUpri loop
grouping supplied the largest earlier saving on a different linked cohort;
it is not a same-object cost ranking. [Contributor limits](contributors.csv).

Two host diagnostics preceded successful emission: an extraction requested a
nonexistent entry name; the initial scalar scanner asserted on a void return.
Both were repaired before any transformed guest executed. Neither is a
verifier failure or timed result. [Diagnostics](diagnostics.csv).

The completed raw run was deleted after publication under the shared-disk
cleanup instruction. [Removal record](cleanup.md), [pushed citation](retirement.csv).
