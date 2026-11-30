# Loop-shape prototype — retained report

Archived on 2026-10-10. The [current report](../../experiments/proto/archive/loops/loop-shapes/analysis.md) remains one page. Original technical content below is preserved verbatim; commands retain repository working-directory context.

## Original README

# Stock loop bounds and bounded-step re-entry

Question: which common kernel loop shapes can the stock verifier bound, and
what does re-entering a bounded step cost?

Setup: eight small source fixtures isolate loop shapes without the unrelated
pointer/assembly problems of full kernel bodies. These are representative
shapes, not rewritten kernel functions or a kernel-wide admission census.
Clang/LLVM 18.1.3, BPF v3, canonical stock `2d3e88d9f` in real KVM, limits
unchanged. Shape entries are loaded only, never attached or executed.

| Shape | Load | BPF instructions | Processed instructions / total states |
|---|---|---:|---:|
| fixed count 32 | admitted, named global success | 12 | 197 / 5 |
| input count clamped to 32 | admitted, named global success | 18 | 547 / 12 |
| unconstrained 64-bit count | rejected at 1,000,001 processed | 12 | 1,000,001 / 9,806 |
| shift right until zero | admitted, named global success | 10 | 326 / 5 |
| 32-bit recurrence until zero | rejected at 1,000,001 processed | 10 | 1,000,001 / 10,002 |
| recurrence, at most 32 retries | admitted, named global success | 13 | 227 / 6 |
| indexed walk until sentinel | rejected at 1,000,001 processed | 15 | 1,000,001 / 9,618 |
| indexed walk, at most 32 links | admitted, named global success | 18 | 321 / 6 |

Counts include the entry and real shape body. The rejected runs' verbose logs
retain the terminating limit and statistics; their named start messages are
not retained in the log tail, so only the accepted cases claim named global
success. The indexed fixtures mask array indexes, isolating the termination
problem from out-of-bounds access. Maximum states per instruction: 3–4.
What it teaches: a tiny loop can exhaust proof work despite using only 10–15
static instructions. A monotonically shrinking scalar works here; arbitrary
input counts, a long recurrence and a data-dependent walk do not fit the stock
budget. A visible step counter admits the tested shapes.

For re-entry, an admitted BPF step performs a 32-bit recurrence, saves value,
sum and progress in a map, and returns. The guest harness triggers it again with
`getpid` until exactly 4,096 iterations finish. Every one of 31 samples matches
the native recurrence's value, sum and progress. This is **userspace-triggered
re-entry through a syscall tracepoint**, not a measurement of the eventual
compiled runtime's direct re-entry on one CPU.

| Iterations per entry | Entries | Hardware cycles/iteration, including counter bracket | After subtracting unattached syscall batch |
|---:|---:|---:|---:|
| 1 | 4,096 | 242.092 | 58.699 |
| 16 | 256 | 21.316 | 6.762 |
| 64 | 64 | 10.627 | 4.298 |
| 256 | 16 | 8.898 | 4.190 |
| 4,096 | 1 | 7.802 | 4.184 |

The corrected column still includes tracepoint entry and state-save work. The
uncorrected column also includes the two hardware-counter reads, amortized over
the whole 4,096-iteration job. Medians are measured on one guest CPU; host
frequency and scheduling are uncontrolled. Larger steps amortize re-entry in
this fixture; 64 iterations already approaches the one-entry corrected cost.
This does not prove that re-entry preserves locks, interrupt state or arbitrary
kernel side effects.

Raw: `results/proto-loop-shapes-20261010/`: `shapes.json.gz`, compressed KVM
shape logs, and per-chunk timing archives with all samples and verifier output.
All five timing fixtures were admitted and actually executed.

```sh
python3 experiments/proto/archive/loops/loop-shapes/run.py \
  --loader .build/wk-whole-kernel/20261010T001808Z/loader \
  --out results/proto-loop-shapes-repeat
```
