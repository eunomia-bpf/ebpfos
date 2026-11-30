# Captured loop bound versus prechecked early exits

**Question:** Does a captured-length loop compile to either prechecked
constant-bound early-exit form? This follows the
[explicit-zero prototype](../bpf-loop-zero-precheck/analysis.md).

**Setup:** Three ordinary C entries capture `records = data.records & 255`
and handle zero with `if (!records) { data.result = 0; return 0; }`:

```c
for (unsigned i = 0; i < 256; ++i) { if (i >= records) break; body; } // ge
for (unsigned i = 0; i < 256; ++i) { if (i == records) break; body; } // eq
for (unsigned i = 0; i < records; ++i) { body; }                    // bound
```

Captured length stays unchanged; index advances by one from zero. These
fixture facts and the 0–255 range make the three source operations
equivalent. All use the same unhinted target-0 guard/eight-target switch
and inline eight-step recurrences with volatile writes; body IR compiles
once. Shared bodies and probability hints are outside this question.

Every length 0–255 is checked for counts 0/112 and dominant targets 0/7.
All entries share the same shuffled 64-record block repeated four times:
57 hot selections, one per other target, four seeds occurring 16 times
each in the whole block. Hot7 swaps selectors 0/7 while preserving count
and seed. Fisher–Yates uses `mt19937_64`, `uniform_int_distribution` and
seed `0x72616e646f6d0701 + cohort_index`. Actual inputs/order are retained;
shorter prefixes need not retain the complete-block frequencies.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`,
loops with unrolling disabled; C++/libbpf C API harness. One one-vCPU,
4-GiB KVM guest boots the unchanged canonical image in place. Stock
verifier/JIT/budgets remain unchanged. Each entry loads once; public
program information supplies translated/JIT code and function lengths.
No timings are measured. All comparisons use the same run.

Three native C entries run separately from BPF against an independent
C++ single-step oracle's 1,024 cases. Each admitted BPF entry gets
restored inputs, raw `sys_enter` attachment, one `getpid`, detachment,
then sum/final observed/unchanged input/length checks. Empty cases retain
zero sum and the all-ones observed sentinel. Extraction checks complete
repeated-block results too. Bounded final snapshots do not prove every
store, fault, concurrent observation or Linux-function behavior.

**Result:** All three stock loads admitted in Linux 7.1.8 #10 SMP
PREEMPT Tue Oct 6 18:08:32 UTC 2026, x86-64. All **3,072 BPF** and
**3,072 native C** checks matched the oracle, including 12 empty checks
in each group. Successful load return codes are zero; recorded `errno=22`
is a leftover, not a rejection. No load reaches the unchanged 1,000,000
processed-instruction limit.

The captured-bound entry compiles to **identical unlinked BPF bytes and
relocation records as inequality**, not equality. Both use an incrementing
index and a less-than backedge; equality becomes a countdown with a nonzero
test. All retain the zero-entry check and eight direct calls in the same
order. Optimized IR has four conditional branches in inequality versus
three in direct bound and equality; the extra inequality branch disappears
during ordinary code generation. IR branch count alone did not predict
the bytecode difference.

| Form | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states |
|---|---:|---:|---:|---:|
| Inequality exit | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |
| Equality exit | 47 / 47 | 639 / 3,788 | 244 | 39,638 / 2,410 / 238 |
| Captured bound | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |

Equality saves three loaded slots, 16 JIT bytes and three processed
instructions. Maximum states per instruction are 37 in all forms. Each
JIT entry has ten conditionals, eight calls and pushes/pops/leave 5/4/1;
all 11 LLVM-reported BPF stack frames are zero bytes. Native entries are
each 246 bytes with eight calls and ten conditional branches.
Byte/relocation equality applies to the **unlinked entries**. Their loaded
map IDs/addresses differ; JIT byte equality is not inferred from equal
sizes. This is code/proof-work measurement, not verifier time, memory use
or execution speed.

**What it teaches:** The direct runtime bound converges with the
prechecked inequality exit in this fixture. Equality retains its different
induction variable and smaller text. Different optimized IR can converge
before stock loading, while equal state counts can accompany different
text and processed work. This does not establish a generic kernel rewrite
or WK admission gain. See the
[lesson](../../../../../archive/lessons/px2-captured-bound-matches-inequality.md).
A next question is whether a captured bound remains easy to verify when
the index advances by a runtime stride rather than one.

**Data/raw:**
[results/proto-bpf-loop-captured-bound-20261010/](../../../../../results/proto-bpf-loop-captured-bound-20261010)
retains compressed compiler output, executed source snapshots, KVM output,
verifier logs, public code dumps and generated-work archive. Adjacent CSVs
**16 CSVs total 235,822 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv),
[code.csv](code.csv) and [execution.csv](execution.csv) retain all stock
verdicts/counters, three pair comparisons and unlinked byte equality.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv),
[permutations.csv](permutations.csv) retain every bounded match/input/order.
The remaining seven CSVs retain ELF, JIT, function, IR, frontend and stack
counts. Raw has 83 gzip files totaling 3,916,742 bytes; `derived-work.tar.gz`
preserves 42 generated files (4,263,280 uncompressed bytes). All seven
executed sources match their published snapshots; disassembly is parsed
one line at a time. Raw remains;
byte-exact archived work retires only after this analysis and extracts
are pushed. No canonical IR/BTF/image copy, product/kernel edit or
whole-image batch. WK's guest helper transports only this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-captured-bound/run.py --out results/proto-bpf-loop-captured-bound-NEW
python3 experiments/proto/archive/loops/bpf-loop-captured-bound/extract.py --out results/proto-bpf-loop-captured-bound-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-captured-bound
```
