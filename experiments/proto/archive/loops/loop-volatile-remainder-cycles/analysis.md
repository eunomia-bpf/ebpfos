# Sharing the eight-, four- and two-step remainders

**Question:** Does sharing remainder bodies reduce the mixed-input penalty
of the sixteen-step helper measured in
[the previous prototype](../loop-volatile-cycles/analysis.md)?

**Setup:** Same C source compiled by Clang/LLVM 18.1.3 at O2 for native
x86 and BPF v3. A global noinline recurrence bounds count with `n & 127`,
uses an i32 countdown, and performs `x = x * 1664525 + 1013904223` with a
volatile field write after every update. Compare three placements:
`inline` inlines all updates; `group` calls a sixteen-step helper and uses
individual step calls for the remainder; `chunks` also shares eight-,
four- and two-step bodies, retaining the final single-step helper.

Run only this fixture in one-vCPU/4-GiB KVM on unchanged canonical stock
Linux 7.1.8 #10, using its stock verifier and JIT. Each entry processes
1,024 inputs from the same 256-record volatile table, eight caller masks
`[65,67,71,79,87,95,111,127]`, and four seeds. Four count distributions
separate zero, remainder-only, whole-group and mixed work. Rotate six
BPF/native entries over 101 rounds, with four warmups per sample. An
independent single-step native oracle supplies each batch sum and final
field. Inputs are checked unchanged. These are toy bounds and effects.

Task hardware CPU cycles include user/kernel, excluding hypervisor as
reported by guest perf. Subtract unattached getpid for BPF and an empty
native call for native. Paired styles share a baseline; TSC ticks are
separate. No sample was filtered or scaled; enabled/running times match
for all 2,424 samples. Eight negative baseline-adjusted cycle samples
remain. Clocksource was unobserved because `/sys` was unmounted.

**Result:** All three BPF programs loaded (`rc=0`). The saved `errno=22`
on successful loads has no failure meaning. All **2,424 timed batch sums
and final fields** matched: 1,212 BPF and 1,212 native. These are aggregate
checks, not per-input comparisons or observed dynamic store sequences.
Median baseline-adjusted hardware **cycles/input**, BPF / native:

| Inputs / mean source steps | Inline | Group | Chunks |
|---|---:|---:|---:|
| Zero / 0 | 27.811 / 9.216 | 27.311 / 12.186 | 27.349 / 12.231 |
| Remainder only / 9.75 | 38.496 / 27.903 | 84.106 / 49.494 | 51.389 / 32.050 |
| Whole groups / 78 | 276.688 / 275.492 | 276.501 / 277.432 | 279.487 / 277.230 |
| Mixed / 48.875 | 183.556 / 176.771 | 199.643 / 186.231 | 189.418 / 181.404 |

Paired BPF **group minus chunks** saves **9.986** cycles/input on mixed
counts (middle half 9.142–11.108; 92/101 positive pairs) and **32.834** on
remainder-only counts (32.091–33.513; 97/101 positive). Mixed chunks still
cost **5.578** above inline (4.806–6.819; 99/101 positive). Native paired
savings are 4.840 and 17.423 on mixed and remainder-only inputs.

Whole-group chunks are **3.101** cycles/input slower than group (middle
half 1.919–4.207; 82/101 pairs slower), despite making no remainder calls.
The native whole-group difference spans zero in its middle half. Code and
data placement, branch layout, register allocation, entry/counter glue,
host scheduling and frequency remain confounders. No universal call price
or causal attribution of that small whole-group penalty follows.

| Style | Translated slots / JIT bytes | Processed / total / peak states |
|---|---:|---:|
| Inline | 197 / 1,168 | 98,967 / 5,506 / 379 |
| Group | 186 / 1,040 | 98,626 / 5,510 / 379 |
| Chunks | 218 / 1,337 | 98,666 / 5,510 / 379 |

Chunks adds 297 JIT bytes (28.6%) over group: its recurrence shrinks from
234 to 146 bytes, but its three extra helpers add 195/115/75 bytes. All
emitted BPF stack sizes are zero; JIT helpers still have machine frames.
The entry loop dominates verifier work; the 1,000,000 processed limit is
unchanged. Admission and these small proof-count differences are separate
from timing and give no WK credit.

Source accounting per mixed batch changes 2,816 group calls plus 4,992
step calls into 2,816 group calls plus 256/384/448/512 calls for 8/4/2/1
remainders: **7,808 to 4,416** helper calls. Remainder-only changes 9,984 to
3,200; whole groups retain 4,992. These are source/input counts, not
measured call events. Actual JIT helpers retain every volatile store and
load the map address once per body. Native retains its mask table and
final odd-step tail jump; BPF retains calls/returns and its caller branch
tree. Native writes user storage; BPF writes kernel map storage.

**What it teaches:** Sharing remainder bodies reduced the measured penalty
where remainders execute, spending text. Identical source call counts did
not establish identical timing on whole groups.
[Lesson](../../../../../archive/lessons/px2-loop-volatile-cycles.md#px2-loop-volatile-remainder-cycles).
No Linux function, kernel-wide speed, store-observer/fault/concurrency proof,
verifier change or product transformation is claimed.

**Data/raw:** [results.csv](results.csv) (24 rows), [paired.csv](paired.csv)
(36), [samples.csv](samples.csv) (2,424), [admission.csv](admission.csv)
(three), and [functions.csv](functions.csv) (13). All extracts together
are under 0.5 MiB. Raw:
[results/proto-loop-volatile-remainder-cycles-20261010/](../../../../../results/proto-loop-volatile-remainder-cycles-20261010),
about 3.7 MiB compressed sources, commands, IR, objects, native/JIT code,
complete KVM serial/archive, verifier logs and timings. Originals remain
until this analysis and extracts are pushed; compressed evidence remains
thereafter. Initial and final extractor sources are retained. Canonical
IR/BTF/image stay in place; no whole-image batch or product edits.

```sh
python3 experiments/proto/archive/loops/loop-volatile-remainder-cycles/run.py --out results/proto-loop-volatile-remainder-cycles-NEW --iterations 1024
python3 experiments/proto/archive/loops/loop-volatile-remainder-cycles/extract.py --out results/proto-loop-volatile-remainder-cycles-NEW --csv-dir experiments/proto/archive/loops/loop-volatile-remainder-cycles
```

**Next:** Can sharing sixteen-step groups while inlining the remainder
recover inline mixed-input speed with less JIT text than separate helpers?
