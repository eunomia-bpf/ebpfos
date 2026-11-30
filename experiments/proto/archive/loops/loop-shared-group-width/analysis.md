# Eight-step shared bodies saved text; timing depended on the target

**Question:** How do eight-step and sixteen-step shared loop bodies with
inline remainders trade cycles, JIT text and verifier work on identical inputs?
This follows [entry/helper sharing](../../runtime/entry-helper-text-sharing/analysis.md).

**Setup:** Three placements of the same C recurrence: fully inline sixteen-step
loop plus inline 8/4/2/1 tails; global noinline eight-step body plus inline
4/2/1 tails; global noinline sixteen-step body plus inline 8/4/2/1 tails.
Each update `x = x * 1664525 + 1013904223` writes a volatile field. Each
recurrence bounds count with `n & 127` and uses an unsigned i32 countdown,
with at most 15 eight-step or seven sixteen-step iterations.

Clang/LLVM 18.1.3, O2, native x86/BPF v3. One-vCPU/4-GiB KVM on unchanged
canonical stock Linux 7.1.8 #10 (Oct 6 build), ordinary BTF scalar signatures,
stock verifier/JIT and unchanged limits. Each BPF entry is loaded separately
with its own `.data` map; only the measured entry attaches to raw getpid.
Native entries run separately in guest user space on the same inputs.
Public program information exports actual translated slots and all JIT bytes;
linked native and actual JIT disassembly are retained.

Each batch processes 1,024 inputs from a 256-record table. Eight caller masks
are 65/67/71/79/87/95/111/127, with distinct seed XORs/result additions and
four seeds. Raw counts are zero, 15 (`small`), 112 (`groups`), or `i & 127`
(`mixed`); masks give mean steps/input 0/9.75/78/48.875. `small` uses eight-step
calls but no sixteen-step calls. For each table, 101 trials rotate all six
BPF/native variants, with four warmups per variant. Hardware CPU cycles cover
the guest task's user/kernel execution; TSC ticks are recorded separately.
Subtract unattached getpid or empty native-call baselines in each trial and
divide by 1,024. An independent single-step oracle checks sums, final fields
and unchanged inputs after each timed batch.

**Result:** All three loads returned `rc=0`. Saved `errno=22` on successful
loads is not a failure. All **2,424 batches** matched (1,212 BPF / 1,212 native).

| Placement | Functions | Translated slots | JIT bytes | Processed instructions | Total / peak states |
|---|---:|---:|---:|---:|---:|
| Inline | 2 | 197 | 1,168 | 98,967 | 5,506 / 379 |
| Eight-step | 3 | 149 | 863 | 98,633 | 5,506 / 379 |
| Sixteen-step | 3 | 202 | 1,209 | 98,651 | 5,506 / 379 |

Eight-step saves **346 JIT bytes (28.6%)** against sixteen-step, and 305
against inline. Entry text is 396 bytes in each. Eight-step recurrence/body
are 272/195 bytes; sixteen-step 458/355; inline recurrence 772. The 346-byte
saving combines 186 fewer remainder bytes and 160 fewer helper bytes.
Counts cover reported function text, excluding allocation padding/metadata.
All eight emitted ELF functions have zero BPF stack sizes; machine frames
remain. Actual JIT retains seven/eight static field stores in eight-step
recurrence/body, fifteen/sixteen in sixteen-step, and 31 in inline.

Median adjusted hardware cycles/input, **BPF / native**:

| Table | Inline | Eight-step | Sixteen-step |
|---|---:|---:|---:|
| Zero | 27.060 / 9.091 | 24.709 / 11.733 | 29.083 / 12.021 |
| Small | 38.724 / 27.562 | 39.565 / 32.063 | 39.999 / 31.005 |
| Groups | 274.899 / 278.332 | 277.060 / 278.878 | 279.171 / 277.845 |
| Mixed | 184.002 / 177.679 | 185.834 / 183.042 | 186.417 / 181.380 |

Paired eight-minus-sixteen BPF differences are −0.345 on mixed counts
(middle half −3.141 to +0.937; 43/101 positive) and −0.380 on small counts
(−0.919 to +0.219; 32 positive): neither establishes a consistent benefit.
Groups give −2.131 (−3.229 to −0.022; 25 positive), with substantial outliers
retained. Zero gives −4.287 despite both skipping all helper calls.
Native eight-step costs +1.722 on mixed counts (+0.878 to +3.677;
89 positive) and +1.022 on small counts (+0.756 to +1.282; 91 positive).
Native groups are noisy: +1.243, middle half −21.663 to +2.269.

Mixed source helper calls/batch increase 2,816 to 5,888; groups 4,992 to
9,984; small zero to 512. These are source accounting, not measured call
events. A call-count formula alone did not predict BPF timing. Both native
shared recurrences retain callee-save frames and direct loop calls; native
uses a caller mask table while BPF uses branches. Layout, branch paths,
register allocation, entry/counter glue, scheduling and frequency remain
confounders. All samples, paired quantiles and extremes remain in the CSVs;
no timed variant reported perf multiplexing or a negative adjusted value.
No perf scaling or filtering. Guest clocksource was unobserved (`/sys` unmounted).

**What it teaches:** Group width changes both shared-body and inline-tail
text. Eight steps offered a smaller admitted closure here, with more source
calls and a native mixed-input cost; BPF mixed timing remained inconclusive.
Verifier processed work differed by only 18 between shared widths, with
equal total/peak states; entry batching dominates these counts. This does
not establish a width policy, Linux-function speed, WK admission gains or
whole-kernel performance. Tested aggregate values do not prove every input,
dynamic volatile store, fault or concurrent observation.
[Lesson](../../../../../archive/lessons/px2-loop-shared-group-width.md).

**Data/raw:** [results.csv](results.csv) (24 rows), [paired.csv](paired.csv)
(36), [samples.csv](samples.csv) (2,424), [admission.csv](admission.csv)
(three), [functions.csv](functions.csv) (eight); together **456,676 bytes**.
[Raw](../../../../../results/proto-loop-shared-group-width-20261010): about 3.6 MiB
compressed sources/commands, optimized IR, objects, loader, complete KVM
serial/archive, stock logs, native/JIT code and all timing outputs.
Uncompressed derived work is retained until this analysis and extracts
are pushed; compressed evidence remains thereafter. Canonical inputs stay
in place. One small KVM run; no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-shared-group-width/run.py --out results/proto-loop-shared-group-width-NEW --iterations 1024
python3 experiments/proto/archive/loops/loop-shared-group-width/extract.py --out results/proto-loop-shared-group-width-NEW --csv-dir experiments/proto/archive/loops/loop-shared-group-width
```

**Next:** Does sharing an eight-step body across 1/2/4/8 distinct recurrences
change its text break-even against fully inline code and sixteen-step sharing?
