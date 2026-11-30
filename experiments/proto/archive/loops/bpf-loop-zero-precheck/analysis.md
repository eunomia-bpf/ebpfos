# Explicit zero check before a bounded loop

**Question:** Does handling an empty length before the loop make the
`i >= records` and `i == records` exit forms compile alike? This follows
[the empty-loop prototype](../bpf-loop-empty-exit/analysis.md).

**Setup:** Two ordinary C entries capture `records = data.records & 255`.
Both execute `if (records == 0) { data.result = 0; return 0; }`, then a
256-iteration source loop whose only difference is the exit comparison:

```c
for (unsigned i = 0; i < 256; ++i) { if (i >= records) break; body; }
for (unsigned i = 0; i < 256; ++i) { if (i == records) break; body; }
```

The captured length cannot change in the body, and the index advances by
one from zero. These fixture facts make both forms equivalent. Each body
uses the same unhinted target-0 guard and closed eight-target switch, with
inline eight-step recurrences and volatile writes; body IR compiles once.
The shared/hinted variants are omitted to keep this question small.

Every length 0–255 is checked for counts 0/112 and dominant targets 0/7.
All entries share a shuffled 64-record block repeated four times: 57 hot
selections, one per other target, and four seeds occurring 16 times each
in the whole block. Hot7 swaps selectors 0/7, preserving seed/count.
Fisher–Yates uses `mt19937_64`, `uniform_int_distribution` and seed
`0x72616e646f6d0701 + cohort_index`. Short prefixes need not retain these
frequencies. Input values and permutations are recorded.

Clang 18.1.3/LLVM 18, `-O2 -g`, BPF v3, entries `-fno-jump-tables`,
loops with unrolling disabled; C++/libbpf C API harness. One one-vCPU,
4-GiB KVM guest boots the unchanged canonical image in place. Stock
verifier/JIT/budgets are unchanged. Public program information supplies
translated/JIT code and function lengths. No timings are measured.

Two native C entries run separately from BPF against an independent C++
single-step oracle's 1,024 cases. Each admitted BPF entry gets restored
inputs, attachment to raw `sys_enter`, one `getpid`, detachment and final
sum/observed/input/length checks. Empty cases must preserve zero sum and
the all-ones observed sentinel. Extraction checks complete repeated-block
results too. These are bounded final snapshots, not proofs of every store,
fault, concurrent observation or Linux-function behavior.

**Result:** Both stock loads admitted in Linux 7.1.8 #10 SMP PREEMPT
Tue Oct 6 18:08:32 UTC 2026, x86-64. All **2,048 BPF** and **2,048 native C**
checks matched the oracle, including eight BPF and eight native empty checks.
Successful load return codes are zero; recorded `errno=22` is a leftover,
not a rejection. The 1,000,000 processed-instruction limit is unchanged.

The forms **do not compile alike**. Inequality keeps an incrementing index
and less-than backedge; equality becomes a countdown with a nonzero test.
Both keep the zero-entry check and all eight calls in the same order.

| Entry | ELF / loaded entry slots | Complete loaded slots / JIT bytes | Entry JIT bytes | Processed / total / peak states |
|---|---:|---:|---:|---:|
| `>=` | 50 / 50 | 642 / 3,804 | 260 | 39,641 / 2,410 / 238 |
| `==` | 47 / 47 | 639 / 3,788 | 244 | 39,638 / 2,410 / 238 |

Equality saves three loaded slots, 16 JIT bytes and three processed
instructions. Maximum states per instruction are 37 in both. Each JIT
entry has ten conditionals, eight calls and pushes/pops/leave 5/4/1;
all ten LLVM-reported BPF stack frames are zero bytes. No limit is reached.

[Postprocessing](compare.py) also compares saved output from the preceding
run `results/proto-bpf-loop-empty-exit-20261010/`; it is not a new baseline
guest. Input records, permutations and all oracle values match exactly.
The explicit precheck leaves equality's unlinked code and relocations
identical, with unchanged loaded sizes and counters. Inequality instead
shrinks 54→50 ELF slots, 645→642 complete loaded slots and 272→260 entry
JIT bytes; processed work falls 39,656→39,641 and total states 2,411→2,410.
Its extra constant-valued setup branch and duplicate mask are absent from
the new ELF. The same observed source behavior therefore has asymmetric
compiler effects across the two predicates.

**What it teaches:** An explicit zero precheck can change ordinary
compilation even when the loop already handles zero. Here it narrows the
code gap without making the predicates converge; equality absorbs it
entirely. Equal explored-state counts still accompany different code sizes
and processed work. These are toy compiler/verifier facts, not a generic
kernel rewrite, runtime speed or WK admission gain. See the
[lesson](../../../../../archive/lessons/px2-explicit-zero-loop-precheck.md).
A next question is whether using the captured length directly as the loop
bound compiles to either of these prechecked forms.

**Data/raw:**
[results/proto-bpf-loop-zero-precheck-20261010/](../../../../../results/proto-bpf-loop-zero-precheck-20261010)
retains compressed compiler output, executed source snapshots, KVM output,
verifier logs, public code dumps and the generated-work archive. Adjacent
**17 CSVs total 176,324 bytes**, each below 1 MB.
[admission.csv](admission.csv), [proof-delta.csv](proof-delta.csv),
[precheck-delta.csv](precheck-delta.csv) and [execution.csv](execution.csv)
retain all verdicts/counters, the current pair and two prior-run comparisons.
[checks.csv](checks.csv), [native-checks.csv](native-checks.csv),
[oracle.csv](oracle.csv), [inputs.csv](config.csv),
[permutations.csv](permutations.csv) retain every bounded match/input/order.
The remaining eight CSVs retain code, relocation, function, IR, frontend
and stack counts. Raw has 69 gzip files totaling 3,859,710 bytes, including
seven executed sources and the separate postprocessing source.
`derived-work.tar.gz` preserves 30 work files (4,230,472 uncompressed bytes).
Published sources match their snapshots. Raw remains; byte-exact archived
uncompressed work retires only after this analysis and extracts are pushed. No canonical IR/BTF/image copy, product
or kernel edit, or whole-image batch. WK's guest helper transports only
this small fixture.

```sh
python3 experiments/proto/archive/loops/bpf-loop-zero-precheck/run.py --out results/proto-bpf-loop-zero-precheck-NEW
python3 experiments/proto/archive/loops/bpf-loop-zero-precheck/extract.py --out results/proto-bpf-loop-zero-precheck-NEW --csv-dir experiments/proto/archive/loops/bpf-loop-zero-precheck
python3 experiments/proto/archive/loops/bpf-loop-zero-precheck/compare.py --out results/proto-bpf-loop-zero-precheck-NEW --prior results/proto-bpf-loop-empty-exit-20261010 --csv-dir experiments/proto/archive/loops/bpf-loop-zero-precheck
```
