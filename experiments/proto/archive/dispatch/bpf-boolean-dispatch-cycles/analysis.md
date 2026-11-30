# Boolean BPF dispatch: cycles with expected and unexpected hot targets

**Question:** Does the dispatch layout from the preceding
[BPF code/admission control](../bpf-boolean-dispatch-hint/analysis.md) improve
cycles for short and long bodies, including when target 7 dominates instead
of the expected target 0?

**Setup:** The same original eight-case switch (`tree`), unhinted Boolean
0-guard (`guard`), and Boolean guard with probability 0.890625 (`hint`).
Each uses eight recurrences with inline eight-step groups or a shared
8-step helper; every arithmetic update writes a volatile field. Body IR
compiles once per style; all entry forms link against it. Counts remain
masked to 0–127. This prototype times counts **0 and 112**, 256 records per
batch, with four seeds equally represented within each target. `hot0` has
228 target-0 records and four for each other target; `hot7` swaps 0 and 7,
keeping each record's count and seed. These are workload choices, not source
kernel transformations.

Clang **18.1.3**, `-O2 -g`, BPF v3; entries use `-fno-jump-tables`.
Native C builds use the same sources and entry flags, common bodies once per
style and no LTO. The C++ harness uses the libbpf C API and the existing
canonical static library. One **one-CPU, 4-GiB KVM guest** boots the canonical
image in place: Linux **7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026,
x86-64**. The stock verifier, JIT and budgets are unchanged.

Six programs load once. A raw `sys_enter` attachment selects `getpid`; other
syscalls return without doing the fixture work. BPF timing surrounds that
syscall, native timing surrounds a user-space call. Attachment, map/table
copies, oracle calculation and output checking are outside the window.
Hardware `cpu_cycles` counts user and kernel work for the task, excluding
hypervisor cycles; TSC ticks are retained separately. One unattached syscall
baseline and one empty-native-call baseline per trial are shared by all
corresponding variants. Same-kind paired differences cancel those baselines
exactly. BPF-minus-native uses different baselines and includes tracing/entry
and measurement glue; it is not an isolated JIT-body cost.

There are **101 trials per count**. A Fisher–Yates permutation of complete
records comes from `std::mt19937_64` and `uniform_int_distribution`, seeded
by `0x72616e646f6d0401 + cohort_index*101 + trial`. Each trial uses the same
permutation for both distributions and all 24 variants: three dispatches ×
two body styles × BPF/native × two distributions. Order rotates by trial.
Each variant immediately replays its timed sequence **four times** before
timing; the semantic check covers the timed result. This measures warmed
replay, not fresh input or reset predictor/cache state. CPU frequency,
physical affinity, competing host work and scheduling were not controlled;
guest clocksource was unobserved.

**Result:** All six programs admitted. All **4,848 timed batches** (2,424
BPF and 2,424 native, 256 records each) matched an independent C++ single-step
oracle: sum, final observed value and unchanged inputs. This bounded fixture
check does not establish every store event, faults, concurrency or Linux
function equivalence. No whole-image batch or product/kernel change.

Paired **hint minus guard hardware cycles per record**, median [25th, 75th
percentile] over 101 pairs; negative means the hint was cheaper in this run:

| Count | Dominant target | BPF inline | BPF shared | Native inline | Native shared |
|---|---|---:|---:|---:|---:|
| 0 | 0 | −2.258 [−4.633, +0.289] | −3.391 [−5.191, −1.160] | −1.035 [−1.883, −0.680] | −2.145 [−2.566, −1.809] |
| 0 | 7 | +5.465 [+0.746, +8.129] | +3.750 [+0.562, +5.461] | +1.418 [+0.754, +1.961] | +0.160 [−0.219, +0.656] |
| 112 | 0 | +0.340 [−1.906, +2.363] | +1.480 [−0.562, +2.961] | +2.273 [−0.605, +3.602] | +1.566 [+0.984, +2.039] |
| 112 | 7 | −0.480 [−2.273, +1.285] | +2.641 [+1.402, +4.832] | +1.211 [−1.242, +77.977] | −0.109 [−0.676, +0.457] |

At zero steps, the paired change in BPF hint cost when swapping hot0→hot7
is **+7.324 [+0.703, +12.172] inline**, 77/101 positive pairs, and
**+6.535 [+3.578, +9.023] shared**, 86 positive. The shared zero-step gain
becomes a penalty. No group helper executes at zero count, so this difference
is not a group-call price. At 112 steps, the BPF hint's cost with the expected
target spans zero through its middle half; the shared hot7 case has a positive
middle half. The corresponding long-body hot7-minus-hot0 hint-cost changes
both span zero. Quartiles are descriptive, not confidence intervals or a
proof of equal speed.

The identical-code control matters: native zero/hot0/inline **guard minus
tree = −4.551 [−5.258, −3.938]**, though their unlinked entry text and nine
relocations match exactly. BPF zero/hot0/inline guard-minus-tree is −0.906
[−3.223, +1.336]. Entry locations, JIT copies, call displacements and preceding
execution differ. Hint-minus-guard includes a real code change and those
site/window effects; it does not isolate a prediction mechanism or a price
per branch. Other dispatch, sharing and BPF/native pairs remain in CSV.

The new guest reproduces the previous code/proof sizes:

| Style | Tree/guard slots | Hint slots | Tree/guard JIT bytes | Hint JIT bytes | Tree/guard processed | Hint processed |
|---|---:|---:|---:|---:|---:|---:|
| Inline | 636 | 636 | 3,778 | 3,774 | 39,602 | 31,111 |
| Shared | 480 | 480 | 2,741 | 2,737 | 36,941 | 28,450 |

The hint saves 8,491 processed instructions in either style without changing
the 1,000,000 limit; total states decrease 244 and peak states rise 232→240.
Every BPF entry has 44 slots/42 instructions, eight direct calls and nine
conditional branches. JIT entries decrease **234→230 bytes**, with two→one
near conditional jumps. Native entries decrease **221→185 bytes**, retaining
eight calls/nine conditional branches. Tree/guard text/relocations are equal
on both targets; the hint changes both. Body lengths stay fixed across
entry forms, but each separately loaded BPF program has its own machine-code
copies. Native body callees are common within the linked executable.

All **12 negative adjusted-cycle values**, zero negative adjusted TSC values
and every outlier remain. Zero/hot0/native/inline/hint trial 85 has 17,428
raw cycles against a 24,178 baseline: −6,750 adjusted cycles, not negative
work. Neither timed samples nor baselines reported multiplexing. No filtering,
scaling or attribution of a particular noisy window to host contention.
Baseline cancellation protects same-kind paired algebra, not separate windows.

**What it teaches:** Less stock proof work and four fewer JIT bytes do not
ensure a cycle gain. The short shared BPF workload favors the hinted target
and penalizes the opposite target in this run; long bodies do not give a
consistent gain even with the expected target. Identical-code controls still
move. No general dispatch policy, isolated branch/call price, Linux-function
speedup or WK admission gain follows.
[Lesson](../../../../../archive/lessons/px2-bpf-dispatch-hint-target-mismatch.md).

**Data/raw:** **19 CSVs, 547,927 bytes collectively**. [samples.csv](samples.csv)
(4,848) retains every raw/adjusted cycle/TSC sample and perf enabled/running
interval, with oracle-match flags. [baselines.csv](baselines.csv) (404) and
[oracle.csv](oracle.csv) (404) retain shared baseline intervals and expected
final fields; [inputs.csv](config.csv) (1,024) and
[permutations.csv](permutations.csv) (202) specify every timed and replayed
record order. [results.csv](results.csv) (48), [dispatch.csv](dispatch.csv)
(48), [mismatch.csv](mismatch.csv) (eight), [gap.csv](gap.csv) (24) and
[sharing.csv](sharing.csv) (24) hold summary/pairs. Positive counters in `results.csv` count positive adjusted
samples; positive counters in paired tables count positive differences.
[admission.csv](admission.csv)
(six), [functions.csv](functions.csv) (57),
[native-functions.csv](native-functions.csv) (23, ELF addresses),
[ir.csv](ir.csv) (six), [frontend.csv](frontend.csv) (six),
[code.csv](code.csv) (six) and [execution.csv](execution.csv) (one) come from
`extract.py`. Post-run `inspect.py` produces [shape.csv](shape.csv) (six)
and [native-code.csv](native-code.csv) (six) from saved code/disassembly.

Raw: [results/proto-bpf-boolean-dispatch-cycles-20261010/](../../../../../results/proto-bpf-boolean-dispatch-cycles-20261010),
**4,527,426 bytes in 153 compressed files**: seven executed sources,
compiler/IR/object output, loader, complete KVM serial/archive, all timing
and semantic fields, verifier logs, public JIT and native disassembly, and
the separately saved post-run inspection script. Archived uncompressed work
retires only after analysis and extracts are pushed; compressed evidence
remains. Canonical IR/BTF/image are never copied. The existing WK transport
is used only to carry this small fixture into KVM.

```sh
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles/run.py --out results/proto-bpf-boolean-dispatch-cycles-NEW
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles/extract.py --out results/proto-bpf-boolean-dispatch-cycles-NEW --csv-dir experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles
python3 experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles/inspect.py --out results/proto-bpf-boolean-dispatch-cycles-NEW --csv-dir experiments/proto/archive/dispatch/bpf-boolean-dispatch-cycles
```

**Next:** With timed records unchanged, does replacing replayed warmups with
four different record orders change the BPF hint's benefit and mismatch cost?
