# Captured runtime stride versus two constant-stride loops

**Question:** Can the stock verifier bound a captured-length traversal whose
runtime stride is one or two? What does selecting separate constant-stride
loops cost? This follows the [captured-bound prototype](../bpf-loop-captured-bound/analysis.md).

**Setup:** Two ordinary C entries capture `records = data.records & 255`
and `stride = (data.stride_minus_one & 1) + 1`, handling zero before the loop:

```c
for (unsigned i = 0; i < records; i += stride) body; // runtime
if (stride == 1) {
    for (unsigned i = 0; i < records; ++i) body;     // split
} else {
    for (unsigned i = 0; i < records; i += 2) body;
}
```

Length and stride stay captured; the positive stride and length 0–255 prevent
index wrap. Both visit the same records. Each uses the same unhinted target-0
guard/eight-target switch, masked array index and eight direct recurrence
functions with volatile writes. Body IR compiles once. Ordinary optimization
and code generation determine the resulting loops; bytecode is not rewritten.

Every length 0–255 and stride 1/2 is checked for recurrence counts 0/112 and
dominant targets 0/7. A shuffled 64-record block repeats four times: the full
block has 57 hot selections, one per other target and four seeds occurring
16 times each. Hot7 swaps selectors 0/7. Fisher–Yates uses `mt19937_64`,
`uniform_int_distribution` and seed `0x72616e646f6d0701 + cohort_index`.
Actual inputs/order are retained. Short prefixes and stride-2 subsequences
need not retain those full-block frequencies.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, loops with
unrolling disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM guest
boots the unchanged canonical image in place. Stock verifier/JIT/budgets
remain unchanged. Each entry loads once; public program information supplies
translated/JIT code and function lengths. No timings are measured.

Native C entries run separately from BPF against an independent C++ single-step
oracle. Each admitted BPF entry gets restored inputs, raw `sys_enter`
attachment, one `getpid`, detachment, then sum/final observed/unchanged
input/length/stride checks. Empty cases retain zero sum and the all-ones
observed sentinel. Extraction checks complete repeated-block results too.
Bounded final snapshots do not prove every store, fault, concurrent
observation or Linux-function behavior. Only the pair in this run is compared;
the changed record helper makes earlier prototype counters unsuitable for
isolating stride alone.

**Result:** Both stock loads admitted in Linux 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026, x86-64. All **4,096 BPF** and **4,096 native C**
checks matched 2,048 oracle cases, including 16 empty checks in each group.
Successful load return codes are zero; recorded `errno=22` is a leftover,
not a rejection. Neither reaches the unchanged 1,000,000 processed limit.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction |
|---|---:|---:|---:|---:|---:|
| Runtime stride | 55 / 55 | 647 / 3,839 | 295 | 50,813 / 2,152 / 203 | 36 |
| Separate constant strides | 90 / 90 | 682 / 3,984 | 440 | 50,333 / 3,386 / 315 | 33 |

Selecting separate loops adds **35 loaded slots and 145 JIT bytes**, while
processed work falls by 480. Total states rise by 1,234 and peak states by
112; maximum states per instruction falls by three. These counters measure
proof work, not verifier time, memory use or execution speed.

Ordinary code generation retains the runtime loop's 32-bit scalar index,
variable increment, masked index and multiply-by-24 address calculation.
The constant-stride loops instead use a 64-bit scalar index and a moving
pointer advanced by 24 or 48 bytes, without the per-iteration mask/multiply.
Their duplicated dispatch yields two switches in optimized IR and 16 static
direct call sites in ELF/JIT, versus one switch and eight call sites. A path
still calls one recurrence per visited record; the eight body functions
are shared, not duplicated. Entry JIT conditionals grow from ten to 19;
pushes/pops/leave stay 5/4/1. All ten LLVM-reported BPF stack frames are zero.
Native entries are 260 versus 462 bytes with eight versus 16 call sites and
ten versus 19 conditionals. No JIT byte equality is inferred from function
lengths or addresses.

**What it teaches:** A captured positive runtime stride in this small range
does not require splitting to obtain stock admission. Specializing the two
strides changes address calculation and duplicates dispatch, but does not
uniformly reduce verifier work: fewer processed instructions accompany more
total and peak states. This is a compiler/verifier fact for this fixture,
not a generic Linux rewrite, speed result or WK admission gain. See the
[lesson](../../../../../archive/lessons/px2-runtime-stride-versus-specialized-loops.md).
A next question is whether a stride that may be zero can be verified when a
separate captured counter bounds the number of iterations.

**Data/raw:**
[results/proto-bpf-loop-runtime-stride-20261010/](../../../../../results/proto-bpf-loop-runtime-stride-20261010)
retains compressed compiler output, executed source snapshots, KVM output,
verifier logs, public code dumps and generated-work archive. **16 adjacent
CSVs total 392,411 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv),
[code.csv](code.csv) and [execution.csv](execution.csv) retain verdicts,
counters, pair differences and unlinked code sizes.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv) and
[permutations.csv](permutations.csv) retain every bounded match/input/order.
The remaining seven CSVs retain function, native, IR, frontend, ELF, JIT and
stack counts. Raw has **67 gzip files totaling 3,947,954 bytes**;
`derived-work.tar.gz` preserves 30 generated files (4,240,015 uncompressed
bytes). All seven executed sources match their published snapshots;
disassembly is parsed one line at a time. Raw remains; byte-exact archived
work retires only after the analysis and extracts are pushed. No canonical
IR/BTF/image copy, product/kernel edit or whole-image batch. WK's guest helper
transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-runtime-stride/run.py --out results/proto-bpf-loop-runtime-stride-NEW
python3 experiments/proto/archive/loops/bpf-loop-runtime-stride/extract.py --out results/proto-bpf-loop-runtime-stride-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-runtime-stride
```
