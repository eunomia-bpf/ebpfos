# A counted traversal whose data stride may be zero

**Question:** Can the stock verifier prove termination when an array cursor
may stay still but a separate captured visit count bounds the loop? Does
computing the index from the iteration change code or proof work? This
follows the [positive-stride prototype](../bpf-loop-runtime-stride/analysis.md).

**Setup:** Two ordinary C entries capture `records = data.records & 255`
and `stride = data.stride & 1`, returning zero for an empty count:

```c
unsigned index = 0;
for (unsigned step = 0; step < records; ++step) {
    sum += record(index); index += stride;         // cursor
}
for (unsigned step = 0; step < records; ++step) {
    sum += record(step * stride);                  // ordinal
}
```

Here `records` is the number of visits, not a bound on the advancing cursor.
Stride zero repeats record zero for the entire requested count; stride one
visits consecutive records. Captured values stay unchanged and neither the
counter nor index can wrap in this range. This is an originally counted
source operation, not a cap added to an unbounded Linux traversal. Both
forms mask the array index and use the same unhinted target-0 guard/eight-target
switch and eight direct recurrence functions with volatile writes. Body IR
compiles once; ordinary optimization/code generation determines loop shape.

Every visit count 0–255 and stride 0/1 is checked for recurrence counts
0/112 and dominant targets 0/7. A shuffled 64-record block repeats four times;
the full block has 57 hot selectors, one per other target and four seeds
occurring 16 times each. Hot7 swaps selectors 0/7. Fisher–Yates uses
`mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`. Actual inputs/order are retained;
short prefixes and repeated record-zero visits have different frequencies.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, loops
with unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM
guest boots the unchanged canonical image in place. Each entry loads once;
public program information supplies translated/JIT code and function lengths.
Stock verifier/JIT/budgets remain unchanged. No timings are measured.

Native C entries run separately from BPF against a C++ single-step recurrence
oracle. Each admitted BPF entry gets restored inputs, raw `sys_enter`
attachment, one `getpid`, detachment, then sum/final observed/unchanged
input/count/stride checks. Empty cases retain zero sum and the all-ones
observed sentinel. Extraction checks repeated complete blocks and, for every
positive zero-stride count, the one-visit sum multiplied by the visit count
modulo 64 bits with the same final observed value. Bounded final snapshots
do not prove every store, fault, concurrent observation or Linux behavior.
Earlier prototype counters are not a paired comparison: count and stride
semantics have changed.

**Result:** Both stock loads admitted in Linux 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026, x86-64. All **4,096 BPF** and **4,096 native C**
checks matched 2,048 oracle cases. Each build includes 2,048 zero-stride
checks (2,040 positive visit counts) and 16 empty checks across both strides.
Successful load return codes are zero; recorded `errno=22` is a leftover,
not a rejection. Neither reaches the unchanged 1,000,000 processed limit.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction | Entry BPF stack bytes |
|---|---:|---:|---:|---:|---:|---:|
| Incremented cursor | 55 / 55 | 647 / 3,843 | 299 | 41,603 / 2,411 / 234 | 37 | 8 |
| Iteration times stride | 55 / 55 | 647 / 3,837 | 293 | 61,043 / 4,615 / 276 | 24 | 0 |

The forms have equal BPF slot counts but different unlinked bytes and
relocations. The cursor becomes a pointer incremented by zero or 24 bytes;
its increment spills at BPF stack offset -8. A separate 32-bit counter
advances by one and tests the captured visit count. The ordinal's multiply
by a 0/1 stride becomes a select between index zero and a 64-bit iteration
counter, then multiply-by-24 address calculation. Its BPF/JIT retains an
extra conditional for this select: 11 versus ten. Both optimized IR entries
have one switch and three conditional branches; both ELF entries have 52
instructions occupying 55 slots, with eight calls in the same order.

Ordinal indexing saves six JIT bytes and the eight-byte spill, while
processed work grows by **19,440**, total states by **2,204** and peak states
by **42**. Maximum states per instruction falls by 13. JIT pushes/pops/leave
stay 5/4/1; the eight body stack frames are zero bytes. Native entries are
260 versus 279 bytes, each with eight calls and ten conditionals. These
counts do not measure verifier time, memory use or execution speed.

**What it teaches:** Data-index progress is unnecessary for termination when
the source already has a bounded independent visit counter. Both generated
representations admit with zero stride. Saving a spill and JIT bytes does
not imply cheaper verification; equal BPF slot counts conceal different
proof work. No individual pruning mechanism, generic kernel rewrite, speed
result or WK admission gain is established. See the
[lesson](../../../../../archive/lessons/px2-zero-stride-counted-traversal.md).
A next question is whether variable backward as well as forward cursor
movement remains admissible when the visit counter stays bounded.

**Data/raw:**
[results/proto-bpf-loop-zero-stride-20261010/](../../../../../results/proto-bpf-loop-zero-stride-20261010)
retains compressed compiler output, executed sources, KVM output, verifier
logs, public code dumps and a generated-work archive. **16 adjacent CSVs
total 396,540 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv),
[code.csv](code.csv) and [execution.csv](execution.csv) retain verdicts,
counters, pair differences and unlinked code comparison.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv) and
[permutations.csv](permutations.csv) retain every bounded match/input/order.
The remaining seven CSVs retain function, native, IR, frontend, ELF, JIT and
stack counts. Raw has **67 gzip files totaling 3,963,390 bytes**;
`derived-work.tar.gz` preserves 30 generated files (4,231,752 uncompressed
bytes). All seven executed sources match their published snapshots;
disassembly is parsed one line at a time. Raw remains; byte-exact archived
work retires only after the analysis and extracts are pushed. No canonical
IR/BTF/image copy, product/kernel edit, bytecode rewrite or whole-image batch.
WK's guest helper transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-zero-stride/run.py --out results/proto-bpf-loop-zero-stride-NEW
python3 experiments/proto/archive/loops/bpf-loop-zero-stride/extract.py --out results/proto-bpf-loop-zero-stride-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-zero-stride
```
