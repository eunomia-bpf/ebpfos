# Visit-count range and verification work for a branching circular walk

**Question:** Which visit-count masks 7/15/31/63/127/255 allow the stock
verifier to admit the branch-based circular walk, and how does proof work
scale? The [preceding prototype](../../../../../../experiments/proto/archive/loops/bpf-loop-changing-direction/analysis.md)
rejected its 0–255 branch form at the processed-instruction budget.

**Setup:** Six ordinary C entries differ in `MAX_VISITS`:

```c
unsigned records = data.records & MAX_VISITS, index = 0;
for (unsigned step = 0; step < records; ++step) {
    sum += record(index);
    unsigned reverse = data.commands[step & 255] & 1;
    if (reverse) index = (index - 1) & 255;
    else         index = (index + 1) & 255;
}
```

Zero visits return zero before the loop. The independent counter bounds
termination; unsigned arithmetic and masking implement circular indexing.
Each mask defines a separate fixture's source range. Changing it changes
that fixture's allowed work; it is not a proposed cap on Linux work.
All entries share the same unhinted eight-target dispatch and recurrence
bodies with volatile writes; body IR compiles once. Ordinary Clang/LLVM
optimization determines the code.

Every count in each variant's full range runs with forward, backward,
alternating and pseudorandom commands, recurrence counts 0/112 and dominant
targets 0/7. Inputs, permutations and all 256 command bytes per pattern
are retained; [bench.cpp](bench.cpp) defines their seeds and construction.
The input array repeats a shuffled 64-record block four times. Native C
variants run separately from BPF against a single-step recurrence oracle
whose signed position sums command steps and is masked only at record reads.
Its position stays within ±255. The oracle also emits the full 0–255 range
once so all variants share expected values on their overlapping domains.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, unrolling
disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM guest boots the
unchanged canonical image. Each of the six entries loads once. Public
program information supplies admitted translated/JIT code. Stock
verifier/JIT/budgets stay unchanged. No timings are measured.

Each admitted BPF case restores inputs, attaches raw `sys_enter`, calls
`getpid`, detaches, then checks sum, final observed and unchanged inputs,
count and commands. Extraction also checks empty sentinels and repeated
constant/alternating oracle results. Bounded snapshots do not prove every
store, fault, concurrent command mutation or Linux behavior.

**Result:** One KVM run on Linux 7.1.8 #10 produced these
[stock verdicts and counters](admission.csv). Rejected counters stop at the
budget; they are not completed verification costs.

| Visit range | Verdict | Processed instructions | Total states | Peak states | Max states/instruction |
| --- | --- | ---: | ---: | ---: | ---: |
| 0–7 | Admit | 8,666 | 274 | 188 | 14 |
| 0–15 | Admit | 58,806 | 1,571 | 319 | 26 |
| 0–31 | Admit | 976,418 | 30,512 | 493 | 50 |
| 0–63 | E2BIG | 1,000,001 | 31,839 | 437 | 61 |
| 0–127 | E2BIG | 1,000,001 | 31,500 | 446 | 53 |
| 0–255 | E2BIG | 1,000,001 | 32,349 | 565 | 56 |

All three failures report `BPF program is too large. Processed 1000001 insn`
against the unchanged 1,000,000 limit. No rejected entry executes as BPF.
The largest admitted tested mask is 31, with only 23,582 instructions of
verification work remaining; the smallest rejected tested mask is 63.
Intermediate bounds 32–62 were not tested; this is not an exact threshold
or evidence of monotonic verification cost.

All six unlinked entries have 520 bytes, 65 slots, 61 instructions,
11 conditionals and eight direct calls. Their 12 relocation records match;
each adjacent pair differs in exactly one byte, offset 52: the immediate of
slot 6, `r7 &= MAX_VISITS` ([mask-bytes.csv](mask-bytes.csv)). This read-only
inspection isolates the changed source count mask in the compiler's output.
It does not assert equal loaded/JIT bytes or a particular pruning cause.
All 14 LLVM-reported BPF frames are zero. Each admitted closure has 657
translated slots and 3,861 JIT bytes, including a 317-byte entry.

All [896 BPF checks](checks.csv) and [8,064 native checks](native-checks.csv)
match the [oracle](oracle.csv), including 48 BPF and 96 native empty cases.
These cover every allowed count for each executed variant and all 16
input/command combinations; rejected variants have native checks only.
[execution.csv](execution.csv) records the scope. No cycle measurements.

**What it teaches:** Even when generated instruction count, call layout and
stack size stay constant, a wider source count range can exhaust stock
verification work. This fixture's 0–31 range already uses 97.6418% of the
budget. Its result does not justify capping Linux loops or changing verifier
budgets. A next small question is what happens at intermediate bounds,
before studying source-preserving bounded-step re-entry.

**Data/raw:**
[results/proto-bpf-loop-branch-count-range-20261010/](../../../../../results/proto-bpf-loop-branch-count-range-20261010)
retains 106 gzip files (4,323,688 bytes): compiler output, seven executed
source snapshots, KVM output, complete verifier logs, public code dumps,
generated work and the separate post-run inspection/script. The archive
preserves 51 generated files (4,360,967 uncompressed bytes).
The adjacent 18 CSVs total 561,795 bytes, each below 1 MB. Alongside the
linked extracts, [proof-delta.csv](proof-delta.csv), [code.csv](code.csv),
[functions.csv](functions.csv), [native-functions.csv](native-functions.csv),
[ir.csv](ir.csv), [frontend.csv](frontend.csv), [elf.csv](elf.csv),
[jit-entries.csv](jit-entries.csv), [stack.csv](stack.csv),
[inputs.csv](inputs.csv), [permutations.csv](permutations.csv) and
[walks.csv](walks.csv) preserve code and input details. Raw remains;
byte-exact archived work retires only after this analysis and extracts are
pushed. No canonical
IR/BTF/image copy, product/kernel edit, bytecode rewrite or whole-image batch.
WK's guest helper transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-branch-count-range/run.py --out results/proto-bpf-loop-branch-count-range-NEW
python3 experiments/proto/archive/loops/bpf-loop-branch-count-range/extract.py --out results/proto-bpf-loop-branch-count-range-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-branch-count-range
python3 experiments/proto/archive/loops/bpf-loop-branch-count-range/inspect-mask.py --out results/proto-bpf-loop-branch-count-range-NEW --csv-dir archive/experiments/proto/archive/loops/bpf-loop-branch-count-range
```
