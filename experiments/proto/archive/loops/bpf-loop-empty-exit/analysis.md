# Early exit with a length that can be zero

**Question:** Does the equality-exit simplification from the
[preceding prototype](../bpf-loop-exit-equality/analysis.md) survive when the
captured length can be zero? How do emitted code and stock verifier work
compare with the inequality form?

**Setup:** Two ordinary C forms capture `records = data.records & 255`:

```c
for (unsigned i = 0; i < 256; ++i) { if (i >= records) break; body; }
for (unsigned i = 0; i < 256; ++i) { if (i == records) break; body; }
```

The captured length is unchanged in the body; the index starts at zero and
advances by one without skipping a reachable exit. Both forms cover lengths
**0–255**, including an empty loop, and retain the constant 256-iteration
source bound. The preceding prototype used 1–256. This compares the two
predicates within the new domain; differences from that earlier run cannot
be attributed solely to allowing zero.

Each form combines with tree/unhinted target-0 guard/probability-0.890625
hinted guard dispatch and inline/shared eight-step recurrence bodies:
12 programs. Bodies compile once per style, using a masked count and
volatile stores. Measured counts are 0/112, dominant targets 0/7. Every
length is checked once per count/distribution/entry. All entries share
inputs and order: a shuffled 64-record block repeated four times, 57 hot
selections and one per other target, four seeds appearing 16 times each
in the whole block. Hot7 swaps selectors 0/7 without changing seed/count.
Fisher–Yates uses `mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`; actual inputs/order are retained.
Shorter prefixes need not preserve these frequencies.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`, loops
with unrolling disabled. C++/libbpf C API harness, canonical static libbpf.
One one-CPU, 4-GiB KVM guest boots the canonical image in place; the stock
verifier/JIT/budgets are unchanged. Public program information supplies
translated/JIT code and function lengths. WK's existing guest helper
carries only this small fixture; no whole-image batch or canonical copy.

Native C guard/inline versions of both forms run separately from BPF;
an independent C++ single-step oracle supplies 1,024 expected results.
For each admitted BPF entry, restore inputs, attach to raw `sys_enter`,
invoke `getpid`, detach and check sum/final observed/unchanged input and
length fields. Empty cases must retain result zero and the all-ones observed
sentinel. Extraction checks every case and repeated complete-block results.
Checks establish bounded final-value agreement, not every store, faults,
concurrency or Linux-function behavior. **No timing is measured.**

**Result:** One KVM run on Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6
18:08:32 UTC 2026, x86-64. All 12 stock loads admitted; all **12,288 BPF**
and **2,048 native C** checks matched the oracle. The 48 BPF and eight native
empty checks retained zero sum, all-ones observed and unchanged input/length
fields. Load return codes are zero; recorded `errno=22` is a leftover value,
not a rejection. No load reaches the unchanged 1,000,000 processed limit.

Both optimized forms retain the initial zero test and one loop comparison;
the constant-bound comparison disappears from both. Inequality uses an
incrementing index and a less-than comparison; equality becomes a BPF
countdown with a nonzero backedge test. The inequality ELF also has a
constant-valued setup branch; its extra conditional is absent in the JIT.
All entries retain eight direct calls, one switch and the same call order
within each pair. Only the hinted entries retain branch probability weights.

Every equality pair saves **six loaded BPF slots and 28 JIT bytes**.
Unlinked entries change 54→47 ELF slots and 51→45 instructions, while loaded
entries change 53→47 slots. Complete inline programs change 645→639 loaded
slots and 3,816→3,788 JIT bytes; shared change 489→483 and 2,779→2,751.
JIT entries shrink 272→244 bytes, each with ten conditional branches,
eight direct calls and pushes/pops/leave 5/4/1. The separate native entries
are each 246 bytes with eight calls and ten conditional branches. All 29
LLVM-reported BPF stack frames are zero bytes.

| Style / dispatch | Processed `>=`→`==` | Total states `>=`→`==` | Peak states `>=`→`==` |
|---|---:|---:|---:|
| Inline / tree or guard | 39,656→39,638 | 2,411→2,410 | 238→238 |
| Inline / hint | 32,158→32,128 | 2,237→2,234 | 237→240 |
| Shared / tree or guard | 36,995→36,977 | 2,415→2,414 | 238→238 |
| Shared / hint | 29,497→29,467 | 2,241→2,237 | 241→243 |

Equality processes 18 fewer instructions unhinted and 30 fewer hinted;
maximum states per instruction remain 37 in all entries. Hinted equality
has fewer total states but two/three more peak states. This measures proof
work and code size, not verifier time, memory consumption or execution cost.

**What it teaches:** Equality's compact loop survives an empty length by
retaining a check before the first body. The emitted inequality loop also
loses its constant bound in this domain, so the code-size difference is no
longer simply an extra bound test. ELF, loaded bytecode and JIT counts differ;
measure each rather than inferring them from the source. The range changed
at both ends from the preceding prototype; this does not isolate zero as
the cause of any cross-run change or establish a generic kernel rewrite/WK
gain. See the [lesson](../../../../../archive/lessons/px2-empty-loop-exit-code-shapes.md).
A next question is whether handling zero explicitly before the loop makes
the two remaining loop predicates converge.

**Data/raw:**
[results/proto-bpf-loop-empty-exit-20261010/](../../../../../results/proto-bpf-loop-empty-exit-20261010)
retains compressed compiler output, source snapshots, KVM serial/output,
verifier logs, public code dumps and the generated-work archive. Adjacent
**16 CSVs total 510,106 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv) and
[execution.csv](execution.csv) retain verdicts/counters and six comparisons.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv) and
[permutations.csv](permutations.csv) retain every bounded match/input/order.
[code.csv](code.csv), [elf.csv](elf.csv), [functions.csv](functions.csv),
[jit-entries.csv](jit-entries.csv), [native-functions.csv](native-functions.csv),
[ir.csv](ir.csv), [frontend.csv](frontend.csv) and [stack.csv](stack.csv)
retain the compiler and loaded-code counts.

Raw has 215 gzip files totaling 4,311,815 bytes. `derived-work.tar.gz`
preserves 147 generated files (4,540,170 uncompressed bytes). All seven
executed source snapshots match the published sources; disassembly is
parsed one line at a time.
Archived uncompressed work retires only after this analysis and extracts
are pushed; compressed evidence remains. No product/kernel edit.

```sh
python3 experiments/proto/archive/loops/bpf-loop-empty-exit/run.py --out results/proto-bpf-loop-empty-exit-NEW
python3 experiments/proto/archive/loops/bpf-loop-empty-exit/extract.py --out results/proto-bpf-loop-empty-exit-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-empty-exit
```
