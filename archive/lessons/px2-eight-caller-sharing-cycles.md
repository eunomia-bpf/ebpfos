# Smaller eight-caller text left mixed-input timing inconclusive

Sharing a repeated loop body can reduce loaded text and verifier work while
adding calls and changing native code shape. Those savings do not establish
faster execution, especially when paired cycle samples remain noisy.

## What happened

The 2026-10-10 [acb59780](https://github.com/eunomia-bpf/ebpfos/commit/acb59780)'s [prototype and analysis](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/analysis.md),
[summary](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/results.csv),
[paired differences](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/paired.csv),
[all samples](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/samples.csv),
[admission](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/admission.csv),
[function sizes](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/functions.csv)
and [post-run host context](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/host-context.csv)
record one-vCPU/4-GiB KVM on unchanged stock Linux 7.1.8 #10. Clang/LLVM
18.1.3 compiled matching C at O2 for native x86/BPF v3. Raw:
`results/proto-loop-eight-step-sharing-cycles-20261010/`.

Eight distinct bound-127 recurrences control inline versus one shared
eight-step body, with the same countdown and inline 4/2/1 tails. Every
update writes a volatile field. Both programs loaded. All 1,616 timed
BPF/native batches matched the independent single-step oracle, with
unchanged inputs. Hardware cycles and TSC ticks remain separate.

Shared JIT text falls 3,778→2,741 bytes (27.4%), with all eight recurrences
retained and one helper. But paired shared-minus-inline BPF mixed-input
cost is +4.430 cycles/input, middle half −2.953 to +7.652, 71/101 positive
pairs. Native mixed is −0.293, middle half −4.082 to +4.363, 50 positive.
Neither establishes a consistent mixed-input gain. Small-count BPF pairs
give +4.844 (+3.043 to +7.473; 87 positive), while native small spans zero.
Whole-group comparisons also span zero, with substantial outliers retained.

## Root cause

Inlining repeats eight updates in each caller; sharing moves them into a
195-byte helper and introduces loop calls. Actual JIT retains 15 static
stores per inline recurrence, seven per shared recurrence and eight in the
helper. Native inline recurrences are leaf bodies; shared bodies preserve
callee-save registers and make direct loop calls. Native entries use jump
tables; BPF entries use branches. These are different generated paths, not
an isolated measurement of a call instruction.

Shared source group calls/batch are 0/256/3,584/1,920 for zero/small/groups/
mixed inputs. Those are source accounting, not dynamic event counts, and do
not determine cycles. Layout, register allocation, entry/counter glue,
scheduling and frequency remain confounders.
Inference: assigning a universal speed gain to the 27.4% text reduction
would conflate static representation with the separately observed execution
windows. The experiment does not isolate a cause for individual timing
differences. [Measured pairs](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/paired.csv).

All 20 negative adjusted-cycle values and four negative adjusted TSC values
remain. Small/native/shared trial 88 measured 24,676 cycles against a
141,045-cycle baseline, producing −116,369. That is a noisy subtraction,
not negative work. One common baseline cancels exactly in each same-kind
pair: `(shared - base) - (inline - base) = shared - inline`. This protects
the paired placement difference from baseline subtraction, while separate
execution windows still permit noise. BPF-minus-native pairs use different
baselines and need separate caution before interpreting small differences.

No filtering or perf scaling; no timed variant reported multiplexing.
Guest clocksource was unobserved. A manual post-run snapshot observed 17
other QEMU processes; it does not quantify contention within timed windows.
No CPU affinity or host-idle control was imposed.

Processed instructions fall 39,602→36,941 (limit 1,000,000), but total
states rise 2,410→2,413; peak stays 232 and maximum states/instruction 37.
All 19 ELF functions emit zero BPF stack sizes; machine frames remain.
Proof work and text savings do not establish faster execution.

## Options and trade-offs

Sharing can save loaded text while adding calls and caller frames. Inlining
avoids those calls and repeats bodies. Preserve common-baseline pairs and
all raw samples, inspect both target compilers, and measure distributions
before choosing placement. Changing caller order is a separate locality
control. These options fit [Design P2–P4/P6/P9](../../docs/design.md), with
measurement/compiler-placement effort and no general policy selected.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns unchanged stock verification and real
evidence. No Linux-function speed or WK gain follows. Aggregate checks do
not prove every input, dynamic update, fault or concurrent observation.

Faithful Linux compilation must retain store ordering, faults and concurrent
observations, beyond the final-value checks in this toy control. Inlining
avoids group calls at repeated-text cost; sharing costs calls/register saves
and may improve instruction locality. Choosing between them requires compiler
placement and representative timing effort. All loads use stock proof rules
and limits; cheaper proof work is not permission to weaken them. No isolated
call price or general placement threshold was measured. [Actual native/JIT
shapes and scope](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/analysis.md).

## Decision and rule location

Keep text, proof work and execution distributions separate under [design
Performance and Measurement](../design.md). The control chooses no product
placement policy or Linux-function speed claim. [CONTRIBUTING.md](../../CONTRIBUTING.md)
requires real execution evidence and honest limitations.

## Notice it early

Keep complete loaded-function sizes, paired samples and baselines alongside
medians/quartiles. Retain negative adjusted samples and distinguish noisy
subtraction from negative work; inspect whether baselines cancel in the
actual paired comparison. A post-run count of other guests does not measure
contention in timed windows. Vary complete input order separately before
attributing a difference to sharing. [Samples and post-run host scope](../../experiments/proto/archive/loops/loop-eight-step-sharing-cycles/analysis.md).

## Related lessons

[Equal-width sharing](px2-eight-step-sharing-break-even.md),
[performance attribution](performance-attribution.md),
[native call shapes](px2-native-tailcall-comparison.md),
[store events versus final values](store-event-versus-final-value.md).
