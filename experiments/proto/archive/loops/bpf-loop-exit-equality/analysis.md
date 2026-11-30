# Equality versus inequality in a bounded loop's early exit

**Question:** Does changing `i >= records` to `i == records` let LLVM simplify
the loop or change stock verifier work? This follows the
[loop-bound/early-exit prototype](../bpf-loop-bound-exit/analysis.md).

**Setup:** Two ordinary C forms share the same constant 256-iteration bound
and captured `records = (data.records_minus_one & 255) + 1`:

```c
for (unsigned i = 0; i < 256; ++i) { if (i >= records) break; body; }
for (unsigned i = 0; i < 256; ++i) { if (i == records) break; body; }
```

Starting at zero and incrementing by one reaches each requested length
1–256 without skipping it; the captured length is unchanged in the body.
These facts make the two source forms equivalent for this fixture. They
are not an argument for replacing arbitrary kernel loop predicates.

Each form combines with tree/unhinted target-0 guard/probability-0.890625
hinted guard dispatch and inline/shared eight-step recurrences: 12 entries.
Each recurrence step writes a volatile field; counts are masked to 0–127,
with measured counts 0 or 112. Body IR compiles once per style. Only the
exit-comparison macro differs within a pair. Ordinary LLVM optimization
may merge the forms.

A 64-record block has 57 selections of target 0 and one per other target;
hot7 swaps 0/7 while preserving count/seed. Four seeds occur 16 times each
in the whole block. Each count uses a Fisher–Yates permutation with
`mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`. Its sequence repeats four times in the
input table. Both forms, all entries and both distributions share this
order. Every length **1 through 256** is checked once per count/distribution/
entry; shorter prefixes need not preserve target frequency.

Clang 18.1.3, `-O2 -g`, ordinary LLVM 18 BPF v3; entries use
`-fno-jump-tables`, loops disable unrolling. C++/libbpf C API harness and
canonical static library. One one-CPU, 4-GiB KVM guest boots the canonical
image in place: Linux 7.1.8 #10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026,
x86-64. Stock verifier/JIT/budgets remain unchanged. Each entry loads once;
public program information supplies loaded code/function lengths/addresses.

The raw `sys_enter` fixture runs its body only for `getpid`. Native C
versions of both guard/inline forms run separately against an independent
C++ single-step oracle. Admitted BPF entries get restored inputs, one
attached call, detachment and final-value checks. Checks cover sum, final
observed field and unchanged input/length fields. Extraction also checks
complete repeated-block sums modulo 2^64 and final observed values.
This is a toy source control, not Linux functions; bounded matches do not
prove every store, fault or concurrent observation. **No timing is measured.**
Rejections remain verdicts; only admitted programs execute.

**Result:** All 12 stock loads admitted. All **12,288 BPF** and **2,048
native C** checks matched the 1,024 oracle cases. Successful load return
codes are zero; the captured `errno=22` is a leftover value, not a rejection.
The reported processed-instruction limit remains 1,000,000.

LLVM leaves two loop comparisons for `>=`: against 255 and the captured
masked length minus one. For `==`, it emits one comparison at the loop
backedge, testing the current index against that captured value. The
constant-bound comparison disappears. Both forms retain all eight calls
and one switch; only hinted entries retain branch probability weights.

Every equality pair saves **four BPF slots and 32 JIT bytes**. Entry code
shrinks 51→47 ELF slots, 49→45 instructions, ten→nine conditional branches,
and 274→242 JIT bytes; call order and relocation positions change too.
Complete inline programs shrink 643→639 slots and 3,818→3,786 JIT bytes;
shared programs shrink 487→483 slots and 2,781→2,749 bytes. Equality also
preserves one fewer machine register: pushes/pops/leave change 5/4/1→4/3/1.
All 29 LLVM-reported BPF stack frames are zero bytes; machine register
saves are a separate count.

| Style / dispatch | Processed `>=`→`==` | Total states `>=`→`==` | Peak states `>=`→`==` |
|---|---:|---:|---:|
| Inline / tree or guard | 34,891→35,511 | 2,434→2,197 | 215→156 |
| Inline / hint | 52,142→52,084 | 2,248→2,247 | 244→242 |
| Shared / tree or guard | 32,230→32,850 | 2,437→2,201 | 218→157 |
| Shared / hint | 49,481→49,423 | 2,251→2,250 | 244→242 |

Unhinted entries process **620 more** instructions despite the smaller code
and fewer retained states. Their maximum states per instruction fall 29→26.
Hinted entries process **58 fewer**, with one fewer total state and two
fewer peak states; their maximum remains 31. There is no rejection or
limit reached in this fixture.

**What it teaches:** The exact exit predicate can change LLVM's loop
simplification even when the fixture's operation is equivalent. Equality
recovers the single-comparison loop and the same code/state counts observed
for the preceding prototype's runtime bound. Smaller code and lower state
counts still do not imply fewer processed instructions. No verifier time,
memory usage, execution speed, generic predicate rewrite or WK admission
gain follows. See the [lesson](../../../../../archive/lessons/px2-loop-equality-removes-constant-bound.md).
A next question is whether this simplification survives a length that can
be zero, which needs a check before the first body execution.

**Data/raw:** Compressed raw output:
[results/proto-bpf-loop-exit-equality-20261010/](../../../../../results/proto-bpf-loop-exit-equality-20261010).
The **16 adjacent CSVs total 510,305 bytes**, each below 1 MB:
[admission.csv](admission.csv) and [proof-delta.csv](proof-delta.csv) retain
all verdicts/counters and six pair differences;
[execution.csv](execution.csv), [checks.csv](checks.csv),
[native-checks.csv](native-checks.csv), [oracle.csv](oracle.csv),
[inputs.csv](config.csv) and [permutations.csv](permutations.csv) retain
execution counts and every bounded match/input/order;
[code.csv](code.csv), [elf.csv](elf.csv), [jit-entries.csv](jit-entries.csv),
[functions.csv](functions.csv), [native-functions.csv](native-functions.csv),
[ir.csv](ir.csv), [frontend.csv](frontend.csv) and [stack.csv](stack.csv)
retain emitted-code and compiler facts.

Raw has 215 gzip files totaling 4,312,784 bytes, including source snapshots,
full KVM output/verifier logs, public translated/JIT dumps and compiler
output. `derived-work.tar.gz` preserves the 147 generated work files
(4,542,186 uncompressed bytes). Executed source snapshots match the
published sources; the disassembly parser reads each line separately. Archived uncompressed work retires only
after this analysis and extracts are pushed; compressed evidence remains.
No canonical IR/BTF/image copy, product/kernel edit or whole-image batch.
WK's existing guest helper carries only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-exit-equality/run.py --out results/proto-bpf-loop-exit-equality-NEW
python3 experiments/proto/archive/loops/bpf-loop-exit-equality/extract.py --out results/proto-bpf-loop-exit-equality-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-exit-equality
```
