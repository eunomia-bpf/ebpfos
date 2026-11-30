# Shared sixteen-step groups with inline remainders

**Question:** Can keeping the remainder inline recover mixed-input speed
with less JIT text than the separate helpers in
[the previous prototype](../loop-volatile-remainder-cycles/analysis.md)?

**Setup:** Compile the same C source with Clang/LLVM 18.1.3, O2, for
native x86 and BPF v3. A global noinline recurrence bounds count with
`n & 127`, uses an i32 countdown, and computes
`x = x * 1664525 + 1013904223`, writing a volatile field at every update.
`inline` inlines every update; `chunks` shares sixteen-, eight-, four-,
two- and single-step bodies; `hybrid` shares only the sixteen-step body
and inlines the 8/4/2/1 remainders. Source bounds and effects are toy ones.

One-vCPU/4-GiB KVM runs unchanged canonical stock Linux 7.1.8 #10, with
its stock verifier and JIT. A raw getpid tracepoint runs each BPF batch;
native entries execute separately in user space. Both use the same
1,024 inputs from a 256-record volatile table, eight caller masks
`[65,67,71,79,87,95,111,127]`, four seeds and four count distributions.
Rotate six BPF/native entries across 101 rounds per distribution, with
four warmups per sample. An independent single-step native oracle
supplies batch sums and final fields; input records are checked unchanged.

Task hardware CPU cycles include user/kernel and exclude hypervisor as
reported by guest perf. Subtract unattached getpid for BPF and an empty
native call for native. Paired styles share their baseline. TSC ticks
remain separate; clocksource was unobserved (`/sys` unmounted). All perf
enabled/running times match; no scaling or filtering, and no negative
adjusted sample occurred. Entry/counter glue, different code/data addresses,
branch layout, register allocation, host scheduling and frequency remain
confounders. This does not measure an isolated call price.

**Result:** All three programs passed stock verification (`rc=0`; the
saved `errno=22` on success has no failure meaning). All **2,424 timed
batch sums and final fields** matched: 1,212 BPF / 1,212 native, with
unchanged inputs. These aggregate checks do not compare every individual
input or observe dynamic store events. Median baseline-adjusted hardware
**cycles/input**, BPF / native:

| Inputs / mean source steps | Inline | Chunks | Hybrid |
|---|---:|---:|---:|
| Zero / 0 | 27.841 / 8.956 | 27.161 / 12.047 | 26.977 / 12.054 |
| Remainder only / 9.75 | 38.133 / 27.260 | 49.617 / 31.436 | 38.541 / 30.998 |
| Whole groups / 78 | 276.666 / 275.083 | 276.550 / 276.921 | 276.489 / 276.969 |
| Mixed / 48.875 | 183.633 / 176.998 | 189.881 / 180.847 | 184.646 / 181.311 |

Paired BPF **chunks minus hybrid** saves **5.158** cycles/input on mixed
counts (middle half 4.362–6.031; 94/101 positive pairs) and **11.108** on
remainder-only counts (10.837–11.402; 98/101 positive). Hybrid still costs
**1.312** above inline on mixed counts (0.585–1.984; 87/101 positive), and
0.294 on remainder-only counts (0.051–0.598; 82/101 positive).
Whole-group paired differences span zero in their middle halves.

Native mixed chunks-minus-hybrid is **−0.369** (−1.303 to +0.232;
34/101 positive), so no consistent native mixed-input improvement was
established. Native remainder-only saves 0.414 (0.091–0.643; 78/101
positive); hybrid remains 3.720 above inline there. Fewer source calls
alone do not determine native timing or the BPF/native gap.

| Style | Functions / translated slots / JIT bytes | Processed / total / peak states |
|---|---:|---:|
| Inline | 2 / 197 / 1,168 | 98,967 / 5,506 / 379 |
| Chunks | 7 / 218 / 1,337 | 98,666 / 5,510 / 379 |
| Hybrid | 3 / 202 / 1,209 | 98,651 / 5,506 / 379 |

Hybrid saves **128 JIT bytes (9.6%)** versus chunks: its recurrence grows
146 to 458 bytes, while removing four helpers totaling 440 bytes. It
still costs **41 bytes more than fully inline code**. Hybrid's recurrence
has 76 translated slots versus inline's 123, but its 52-slot group helper
makes the complete program five slots larger. All emitted BPF stack sizes
are zero; JIT helpers still have machine frames. The entry loop dominates
verifier work; the processed limit remains 1,000,000. No WK gain follows.

Source accounting per mixed batch changes 2,816 whole-group plus 1,600
remainder helper calls into **2,816 helper calls**. Remainder-only changes
3,200 to zero; whole groups retain 4,992. These are input/source counts,
not measured dynamic events. Actual JIT code retains all fifteen static
remainder stores in hybrid's recurrence and all sixteen in its helper.
Its remainder branches load the map address once per selected body.
Native chunks tail-jumps for the final odd step; hybrid emits that update
inline and retains its main helper-call frame. Native uses a mask table;
BPF uses a caller branch tree. Full disassembly is retained.

**What it teaches:** Inline remainders reduced the measured BPF penalty
and text versus separate helpers, but did not beat fully inline text or
remove the mixed penalty. The native result differed.
[Lesson](../../../../../archive/lessons/px2-loop-volatile-inline-remainders.md).
No Linux function, kernel-wide speed, fault/concurrent-store proof or
product transformation is claimed.

**Data/raw:** [results.csv](results.csv) (24 rows), [paired.csv](paired.csv)
(36), [samples.csv](samples.csv) (2,424), [admission.csv](admission.csv)
(three), [functions.csv](functions.csv) (12); together 458,037 bytes.
[Raw](../../../../../results/proto-loop-volatile-inline-remainders-20261010):
about 3.7 MiB compressed sources/commands, IR, objects, native/JIT code,
complete KVM serial/archive, stock logs and timings. Originals remain
until this analysis and extracts are pushed; compressed evidence remains
thereafter. Canonical IR/BTF/image stay in place; no whole-image batch.

```sh
python3 experiments/proto/archive/loops/loop-volatile-inline-remainders/run.py --out results/proto-loop-volatile-inline-remainders-NEW --iterations 1024
python3 experiments/proto/archive/loops/loop-volatile-inline-remainders/extract.py --out results/proto-loop-volatile-inline-remainders-NEW --csv-dir experiments/proto/archive/loops/loop-volatile-inline-remainders
```

**Next:** Does sharing a sixteen-step body across several distinct
recurrences save text where sharing it for one recurrence did not?
