# Captured forward or backward traversal with a separate visit counter

**Question:** Does stock verification handle captured backward as well as
forward cursor movement when an independent count bounds the visits? Does
computing the index from the iteration change code or proof work? This
follows the [zero-stride prototype](../bpf-loop-zero-stride/analysis.md).

**Setup:** Two ordinary C entries capture `records = data.records & 255`
and `reverse = data.reverse & 1`, returning zero for an empty count:

```c
int index = reverse ? 255 : 0, stride = reverse ? -1 : 1;
for (unsigned step = 0; step < records; ++step) {
    sum += record(index); index += stride;            // cursor
}
for (unsigned step = 0; step < records; ++step) {
    sum += record(reverse ? 255 - step : step);       // ordinal
}
```

`records` is the requested number of visits. Forward reads indices
0 through `records-1`; backward reads 255 through `256-records`.
Captured values stay unchanged. The final cursor update remains in 0–255;
neither signed index nor unsigned counter wraps. Both source forms visit
the same records in the same order. The source is already counted; no cap
is added. Both forms mask the array index and use the same unhinted target-0
guard/eight-target switch and eight direct recurrence functions with volatile
writes. Body IR compiles once; ordinary optimization determines loop shape.

Every visit count 0–255 and direction is checked for recurrence counts
0/112 and dominant targets 0/7. A shuffled 64-record block repeats four times;
the full block has 57 hot selectors, one per other target and four seeds
occurring 16 times each. Hot7 swaps selectors 0/7. Fisher–Yates uses
`mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`. Actual inputs/order are retained;
shorter traversals need not retain whole-block frequencies.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, loops
with unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM
guest boots the unchanged canonical image in place. Each entry loads once;
public program information supplies translated/JIT code and function lengths.
Stock verifier/JIT/budgets remain unchanged. No timings are measured.

Native C entries run separately from BPF against a C++ single-step recurrence
oracle. Each admitted BPF entry gets restored inputs, raw `sys_enter`
attachment, one `getpid`, detachment, then sum/final observed/unchanged
input/count/direction checks. Empty cases retain zero sum and the all-ones
observed sentinel. Extraction checks repeated complete-block results and
equal full-block sums in opposite directions. Final observed values are
checked separately because visit order can change them. Bounded snapshots
do not prove every store, fault, concurrency or Linux behavior. Earlier
prototype counters cannot isolate direction alone: starts and source
stride semantics have changed.

**Result:** Both stock loads admitted in Linux 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026, x86-64. All **4,096 BPF** and **4,096 native C**
checks matched 2,048 oracle cases. Each build includes 2,048 backward checks
(2,040 positive visit counts) and 16 empty checks across both directions.
Successful load return codes are zero; recorded `errno=22` is a leftover,
not a rejection. Neither reaches the unchanged 1,000,000 processed limit.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction | Entry BPF stack bytes |
|---|---:|---:|---:|---:|---:|---:|
| Incremented cursor | 64 / 64 | 656 / 3,883 | 339 | 98,411 / 4,749 / 252 | 37 | 8 |
| Index from iteration | 62 / 62 | 654 / 3,877 | 333 | 72,945 / 5,085 / 278 | 29 | 8 |

Ordinary BPF code generation keeps the masked scalar index in both forms.
The cursor uses one 32-bit index with a four-byte signed step spilled at
stack offset -8. Ordinal indexing maintains two 32-bit indices, one rising
from zero and one falling from 255; it selects one each visit using a
spilled eight-byte direction. Both then mask to 255 and multiply by 24 to
calculate the address. The eight-byte entry stack frame is unchanged.
Both optimized IR entries have one switch and three conditional branches;
ELF/JIT has 12 conditionals for cursor versus 11 for ordinal. Both have
eight direct call sites in the same order and JIT pushes/pops/leave 5/4/1;
all eight body stack frames are zero bytes. Native entries are 272 versus
284 bytes, each with eight calls and ten conditionals.

Ordinal indexing saves **two loaded slots, six JIT bytes and 25,466 processed
instructions**, while total states rise by 336 and peak states by 26.
Maximum states per instruction falls by eight. These counters do not measure
verifier time, memory use or execution speed; no individual pruning cause
is established.

Order matters even when sums match. For count-112/hot0 at 64 visits, both
directions sum to `5960609723937284600`, but the final observed value is
`8047654209843178735` forward versus `2727370782368878341` backward.
[oracle.csv](oracle.csv) preserves both values; every native/BPF check uses
its requested direction's result. A sum-only comparison would miss this
observed ordering difference.

**What it teaches:** Captured backward movement admits with an independent
visit counter and explicit index bounds in this fixture. The compiler keeps
different index/spill representations; reducing processed work does not
reduce every explored-state count. Direction-sensitive observations remain
necessary even when aggregate sums agree. This is no generic kernel rewrite,
speed result or WK admission gain. See the
[lesson](../../../../../archive/lessons/px2-bidirectional-counted-cursor.md).
A next question is whether direction may change on each visit while the
independent count remains bounded.

**Data/raw:**
[results/proto-bpf-loop-bidirectional-cursor-20261010/](../../../../../results/proto-bpf-loop-bidirectional-cursor-20261010)
retains compressed compiler output, executed sources, KVM output, stock
verifier logs, public code dumps and a generated-work archive. **16 adjacent
CSVs total 396,398 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv),
[code.csv](code.csv) and [execution.csv](execution.csv) retain verdicts,
counters, pair differences and unlinked code comparison.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv) and
[permutations.csv](permutations.csv) retain every bounded match/input/order.
The remaining seven CSVs retain function, native, IR, frontend, ELF, JIT and
stack counts. Raw has **67 gzip files totaling 3,963,212 bytes**;
`derived-work.tar.gz` preserves 30 generated files (4,234,828 uncompressed
bytes). All seven executed sources match their published snapshots;
disassembly is parsed one line at a time. Raw remains; byte-exact archived
work retires only after the analysis and extracts are pushed. No canonical
IR/BTF/image copy, product/kernel edit, bytecode rewrite or whole-image batch.
WK's guest helper transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-bidirectional-cursor/run.py --out results/proto-bpf-loop-bidirectional-cursor-NEW
python3 experiments/proto/archive/loops/bpf-loop-bidirectional-cursor/extract.py --out results/proto-bpf-loop-bidirectional-cursor-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-bidirectional-cursor
```
