# Circular traversal with a direction read on every visit

**Question:** Does the stock verifier admit a counted traversal whose
direction changes on each visit? How do branch and arithmetic cursor updates
compare? This follows the [captured-direction prototype](../bpf-loop-bidirectional-cursor/analysis.md).

**Setup:** Two ordinary C entries capture `records = data.records & 255`,
start at ring index zero and handle an empty count before the loop:

```c
for (unsigned step = 0; step < records; ++step) {
    sum += record(index);
    unsigned reverse = data.commands[step & 255] & 1;
    if (reverse) index = (index - 1) & 255; // branch
    else         index = (index + 1) & 255;
    // other entry: index = (index + 1 - 2 * reverse) & 255;
}
```

These are alternative updates. Unsigned arithmetic and masking implement the
same circular step, including 0→255 and 255→0. The independent counter
advances by one; the source already requests bounded visits. Both forms read
one command after each record call and preserve that order. They share an
unhinted target-0 guard/eight-target switch and eight recurrence functions
with volatile writes; body IR compiles once.

Every count 0–255 runs with forward, backward, alternating and pseudorandom
256-command sequences, recurrence counts 0/112 and dominant targets 0/7.
Pseudorandom steps use `mt19937_64(0x72616e646f6d0a01)() & 1`. The array
repeats a shuffled 64-record block four times; actual inputs, permutations
and commands are extracted below. Ring walks need not retain whole-block
frequencies. [bench.cpp](bench.cpp) defines the full setup.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, unrolling
disabled; C++/libbpf C API harness. One one-vCPU, 4-GiB KVM guest boots the
unchanged canonical image. Each entry loads once; public program information
supplies admitted translated/JIT code. Stock verifier/JIT/budgets stay
unchanged. No timings are measured.

Native forms run separately from BPF against a single-step recurrence oracle
that accumulates signed steps and masks only at reads; its position stays
within ±255. Admitted BPF gets restored inputs, raw `sys_enter` attachment,
one `getpid`, detachment, then sum/final observed/unchanged input/count/commands
checks. Extraction also checks empty sentinels and constant/alternating
repeated results. Bounded snapshots do not prove every store, fault,
concurrent command mutation or Linux behavior.

**Result:** The branch form **rejects** in stock Linux 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026, x86-64. Its load returns `-7`, `errno=7` (E2BIG):

```text
BPF program is too large. Processed 1000001 insn
processed 1000001 insns (limit 1000000) max_states_per_insn 56 total_states 32349 peak_states 565 mark_read 0
```

The first reported failure is the unchanged **processed-instruction limit**,
not the small static text size or stack size. The arithmetic form admits.
Its **4,096 BPF checks** and both forms' **8,192 native C checks** match all
4,096 oracle cases. BPF includes 16 empty checks; native includes 32. Only
the admitted arithmetic entry executes as BPF. Its load returns zero;
recorded `errno=22` is a leftover, not a rejection.

| Form | ELF entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states | Maximum states per instruction |
|---|---:|---:|---:|---:|---:|
| Branch update, rejected | 65 | unavailable | unavailable | 1,000,001 / 32,349 / 565 | 56 |
| Arithmetic update, admitted | 61 | 653 / 3,868 | 324 | 61,081 / 2,411 / 233 | 37 |

Rejected counters describe an analysis stopped at its budget; they are not
the cost of a completed proof. [proof-delta.csv](proof-delta.csv) subtracts
these observed counters, with unavailable loaded/JIT differences left blank.
The counters do not measure verifier time, memory use or execution speed.

The branch form selects increments one or 255 in optimized IR and retains a
32-bit index and direction branch in BPF. Arithmetic narrows the ring-index
calculation to eight bits in IR; BPF uses shift/mask/subtract/increment
without a direction branch. Both keep a separate 64-bit iteration counter.
Both IR entries have one switch and three conditional branches; ELF has 11
versus ten conditionals and eight calls. Call layout/order differs too, so
this does not isolate a branch's cost or establish a pruning mechanism.
All ten LLVM stack frames are zero. Native entries are each 279 bytes; equal
lengths do not establish byte equality. [Lesson](../../../../../archive/lessons/px2-changing-direction-hits-verifier-budget.md)
retains the remaining code counts.

**What it teaches:** A loop can have a small explicit count, bounded ring
accesses and correct native outputs yet exhaust stock verification work.
Per-visit direction changes admit in the arithmetic fixture, while the
source-equivalent branch fixture fails. Representing the circular arithmetic
differently changes compiler layout and verifier work substantially. This
does not authorize a generic kernel rewrite or establish WK admission gain.
See the [lesson](../../../../../archive/lessons/px2-changing-direction-hits-verifier-budget.md).
A next question is how much smaller the branch form's maximum visit count
must be before the stock verifier admits it.

**Data/raw:**
[results/proto-bpf-loop-changing-direction-20261010/](../../../../../results/proto-bpf-loop-changing-direction-20261010)
retains compressed compiler output, executed sources, KVM output, stock
verifier logs, public code dumps and generated work. **17 adjacent CSVs
total 723,966 bytes**, each below 1 MB.
[admission.csv](admission.csv) retains both verdicts, counters and the actual
rejection tail; [proof-delta.csv](proof-delta.csv), [code.csv](code.csv) and
[execution.csv](execution.csv) retain observed pair differences, unlinked
code comparison and execution counts.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv),
[permutations.csv](permutations.csv) and [walks.csv](walks.csv) retain every
bounded match/input/order/command sequence. The remaining seven CSVs retain
function, native, IR, frontend, ELF, JIT and stack counts. Raw has **58 gzip
files totaling 4,180,078 bytes**; `derived-work.tar.gz` preserves 21 generated
files (4,231,432 uncompressed bytes). The full 662,125-byte level-1 branch
rejection log is compressed inside the KVM archive. All seven executed sources
match their published snapshots; disassembly is parsed one line at a time.
Raw remains; byte-exact archived work
retires only after the analysis and extracts are pushed. No canonical
IR/BTF/image copy, product/kernel edit, bytecode rewrite or whole-image batch.
WK's guest helper transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-changing-direction/run.py --out results/proto-bpf-loop-changing-direction-NEW
python3 experiments/proto/archive/loops/bpf-loop-changing-direction/extract.py --out results/proto-bpf-loop-changing-direction-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-changing-direction
```
