# Cycles of inline, shared-step and shared-group volatile loops

**Question:** Do the three placements differ in cycles on identical inputs?

**Setup:** Compile the same C source at O2 for native x86 and BPF v3 with
Clang/LLVM 18.1.3. A global noinline recurrence accepts two 64-bit scalars,
bounds count with `n & 127`, uses an i32 countdown, and groups sixteen
updates `x = x * 1664525 + 1013904223`. Every update writes a volatile field.
Styles inline all steps, call a shared step, or call a shared sixteen-step
body while retaining step calls for 8/4/2/1 remainders. These are toy bounds.

A 1,024-input batch reads a 256-record volatile table with eight caller
masks `[65,67,71,79,87,95,111,127]`, four seeds and four count distributions.
The same table feeds all six BPF/native entries. One-vCPU/4-GiB KVM,
unchanged canonical stock Linux 7.1.8 #10; only a raw getpid tracepoint
attachment runs the BPF batch. Native entries run separately in user space.
An independent single-step oracle computes each batch sum and final field.

Rotate all six entries over 101 rounds per distribution, with four warmups
per sample. Task hardware cycles include user/kernel and exclude hypervisor
as reported by guest perf. Subtract unattached getpid for BPF, an empty
native call for native; paired style differences share their baseline.
TSC ticks stay separate. All samples have equal perf enabled/running times;
no scaling or filtering. Kernel clocksource was unobserved (`/sys` was not
mounted); it is not the reported cycle counter. Counter/syscall glue,
different data addresses, host scheduling/frequency and code layout remain
confounders; this is no isolated instruction/call price.

**Result:** All three BPF programs loaded. All **2,424 timed batch sums and
final fields** matched (1,212 BPF / 1,212 native), with unchanged input
records. These are aggregate checks, not per-input comparisons or observed
dynamic store sequences. Median baseline-adjusted **cycles/input**:

| Inputs / mean source steps | Inline BPF / native | Step BPF / native | Group BPF / native |
|---|---:|---:|---:|
| Zero / 0 | 27.236 / 9.290 | 28.938 / 12.171 | 27.731 / 12.140 |
| Remainder only / 9.75 | 37.893 / 27.678 | 82.699 / 50.376 | 84.339 / 50.435 |
| Whole groups / 78 | 274.734 / 275.329 | 560.791 / 360.004 | 275.186 / 276.967 |
| Mixed / 48.875 | 182.603 / 176.794 | 372.626 / 249.507 | 198.678 / 186.714 |

Paired BPF **step minus group** is **285.720** cycles/input (middle half
285.103–286.396) on whole groups and **173.877** (173.228–175.241) on mixed
inputs; all 101 pairs positive in each. Group minus inline on whole groups
is **0.363** (−0.106 to +0.972): no consistent difference established.
Mixed group minus inline is **15.745** (15.114–16.875), positive in 97/101
pairs. Remainder-only group is **1.497** cycles slower than step despite
identical source helper-call counts; layout and other differences matter.
Ten negative baseline-adjusted cycle samples and all outliers are retained.

Source accounting per batch: whole groups change 79,872 step calls to
4,992 group calls; mixed changes 50,048 step calls to 2,816 group plus
4,992 remainder calls. Remainder-only retains 9,984 step calls for both
outlined styles. These are input/source counts, not measured call events.

| Style | Translated slots / JIT bytes | Processed / total / peak states |
|---|---:|---:|
| Inline | 197 / 1,168 | 98,967 / 5,506 / 379 |
| Step | 164 / 812 | 98,812 / 5,537 / 379 |
| Group | 186 / 1,040 | 98,626 / 5,510 / 379 |

The benchmark's entry loop dominates these proof counts. All emitted BPF
stack sizes are zero. Actual JIT functions/bytes and native object/linked
disassembly are retained: native uses a mask table and tail-jumps for the
final odd step, while BPF uses a branch tree and calls/returns. The JIT step
has a map-address load and frame setup/teardown. These differences prevent
attributing the native gap solely to BPF's call instruction.

**Initial failure:** The 4,096-input harness's first (inline) load failed
`rc=-7`, `errno=7`, `The sequence of 8193 jumps is too complex.` It processed
73,727 instructions (limit 1,000,000), with 825 total/peak states. Step/group
loads were not attempted; zero timed batches. The measured 1,024-input
harness changes benchmark size for both targets; it does not admit the
original harness or change stock limits. Its complete failure is retained.

**What it teaches:** Shared groups recover much of the per-step overhead
when inputs execute groups, spending text. Remainders retain their call
costs. Matching sums, code size, verifier work and timing are separate facts.
[Lesson](../../../../../archive/lessons/px2-loop-volatile-cycles.md). No Linux function,
WK gain, near-native kernel claim or general transformation follows.

**Data/raw:** [results.csv](results.csv) (24 rows), [paired.csv](paired.csv)
(36), [samples.csv](samples.csv) (2,424; 446,622 bytes),
[admission.csv](admission.csv) (six). All CSVs together are under 0.5 MiB.
[Measured raw](../../../../../results/proto-loop-volatile-cycles-1024-20261010)
and [failed-harness raw](../../../../../results/proto-loop-volatile-cycles-20261010):
about 7.7 MiB compressed sources/commands, IR, objects, native/JIT code,
KVM serial/archives, logs, timings and analysis inputs. Originals retained
until analysis/extract push; compressed evidence remains thereafter.
Canonical IR/BTF/image stay in place; no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-volatile-cycles/run.py --out results/proto-loop-volatile-cycles-NEW --iterations 1024
python3 experiments/proto/archive/loops/loop-volatile-cycles/extract.py --out results/proto-loop-volatile-cycles-NEW --csv-dir experiments/proto/archive/loops/loop-volatile-cycles
```

The initial failure can be repeated with `--iterations 4096` in a fresh
path. `admission.py --failed-out <failed> --measured-out <measured> --csv
<admission.csv>` extracts both attempts from their saved records.

**Next:** Does sharing 8/4/2 remainder bodies reduce the mixed-input penalty?
