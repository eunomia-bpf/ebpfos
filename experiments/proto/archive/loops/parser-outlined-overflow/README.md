# Outline the integer parser overflow calculation

## Question and selection

Does a separately verified scalar function for the actual overflow arithmetic
reduce proof work after `_parse_integer_limit`'s existing loop cut, while
preserving its guard, sticky overflow flag and output timing?

WK STATUS's current BusyBox blockers/next layer and existing prototype READMEs
were checked first. This is a new outlining question; the
[basic parser cut](../integer-parser-verified-steps/README.md) is already measured.
Selection records must be kept separate:

- WK `175901Z` records a complexity rejection and 12,390 overlapping compiled
  callers. Historical BusyBox coverage records 841 overlapping paths.
- Worklist `184705Z` later admits this body. The latest completed scoped
  caller record `200028Z` is unchecked on 243 paths; it is not a loop verdict.
- This private uncut fixture freshly rejects for complexity. The two cut
  forms compare outlining only. **No current WK admission repair is claimed.**

The first selection assertion wrongly required the historical blocker still
to fail in `184705Z`; it stops before compilation/KVM. The corrected selection
retains all actual states. [Selection](priority.csv), [attempts](attempts.csv).

## Setup

C++ LLVM code transforms the complete original canonical Linux body. C++ uses
libbpf's C API; Python builds, orchestrates and reports. Separate four-vCPU,
1-GiB KVM boots run original native code and JIT-compiled BPF. A native
observation clone agrees with the original and records every byte read.
Both BPF forms use the same checked private input/reader and disjoint output.
There is no source helper substitution or assembly in this function.

The 1,232 cases include bases 0/1/2/8/10/16 and randomized bases 2–16,
zero/small/full-width limits, all leading byte values, uppercase/lowercase
hexadecimal, invalid and out-of-base digits, UINT64_MAX boundaries, repeated
overflow/wrapping updates and 4,095-byte strings. LLVM/BPF is 18.1.3/v3.
The reused image is Linux 7.1.8 #6, Clang/LLD 18.1.3, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the approved generic checker extensions; analyses and budgets
are unchanged. This recipe differs from historical WK and the earlier parser
fixture. No product/kernel change, native registration, KOperation or full batch.

## Exact transformation for U

[shape.cpp](shape.cpp) outlines before the existing SSA demotion/cut:

1. Find the basic block containing the sole unsigned division, here
   **`_parse_integer_limit.bb.8`**. Require an unconditional outgoing edge
   and integer-only binary operations, comparisons and selects, without
   memory, calls, PHIs or other effects. Find the values defined outside the
   block and its sole value used outside; require at most five scalar inputs,
   each at most 64 bits, and one scalar result.
2. Create the global, `noinline`, default-visible function
   **`u32 parser_overflow_count(u64 digit, u64 base, u64 accumulator, u32 count)`**.
   Map external SSA values to these four parameters. Clone every original
   operation in order, retaining exact widths, constants and flags, and
   return the sole live-out. Add matching debug/BTF scalar types.
3. Replace the old block's live-out uses with an ordinary call at that same
   block. Retain its incoming/outgoing edges. Remove the five old operations.
   Validate the helper and caller, then run the unchanged generic loop cut.
   No new predicate, argument contract, saved field or resume boundary.

The five copied operations are exactly:

```text
room = digit XOR UINT64_MAX
threshold = room / base
exceeds = accumulator > threshold
with_overflow = count OR 0x80000000
selected_count = exceeds ? with_overflow : count
```

The original caller first classifies a byte and requires `digit < base`.
It then enters this block only when **accumulator >= 2^60**. The fast path,
division guard and count increment stay in the caller. Base zero exits at
the source digit/base test and never calls the helper. The call uses no
pointer or memory argument and adds no strengthened scalar contract.
The helper returns the entire prior count/flag word, preserving an already
set overflow bit; the caller increments that u32 word afterward.
[Exact inputs](outline-inputs.csv), [source operations](outline-operations.csv).

Outlining also passes the old count once instead of reloading its private
cell twice in this block. The measured change therefore includes that saved
load as well as the new verification boundary. No separate causal delta is
assigned to either part.

**Cut:** both forms cut only
**`_parse_integer_limit.bb.9 -> _parse_integer_limit.bb.2`**. A valid digit has
already updated the wrapped accumulator, count/overflow word and pointer.
The original latch has tested that the decremented full-width limit is
nonzero. Before pending, preserve the source predecessor stores:

| Copy | Meaning |
| --- | --- |
| 10 -> 21 | Next remaining limit |
| 19 -> 22 | Updated u32 count/overflow word |
| 18 -> 23 | Updated u64 accumulator |
| 20 -> 24 | Next input pointer |
| 18 -> 27 / 19 -> 28 | Exit PHI values, stored before the branch as in the generic cut |

Then write phase 1 and return pending. Resume directly at `.bb.2`, with
header cells **21/22/23/24**, retaining captured base 7 and widened base 9.
It reads the next byte, never captures arguments or repeats a previous byte.
A final valid digit exhausting the source limit completes at the latch;
there is no extra zero-count resume. Zero initial limit performs no read.
Invalid/out-of-base bytes leave the previous accumulator/count as the answer.
[Boundary stores/loads](boundaries.csv).

**State:** both use **33 words / 264 bytes**, 27 conservative saved cells:

| Words | Contents |
| --- | --- |
| 0–5 | Input pointer, base bits, full limit, parsed-value output, phase, u32 count/overflow result |
| 6–9 | Captured input pointer/base/limit, widened base |
| 10–13 | Decremented limit, last byte, lowercase byte and widened lowercase value |
| 14–17 | Numeric digit, alphabetic digit, widened selected digit, overflow-block selected count |
| 18–20 | New accumulator, new count/flag word, advanced pointer |
| 21–24 | Header remaining limit, count/flag word, accumulator, pointer |
| 25–28 | Merged digit, maybe-updated count, exit accumulator, exit count PHIs |
| 29–32 | Cross-block reloads of header pointer, accumulator, count, merged digit |

Field 17 holds the helper result in the outlined form. Every store's field
and block remain unchanged. Word 3 is the original output store, recreated
from the typed record argument at its actual source store; its address is
not saved as pointer bits. Both output words 3/5 remain sentinels while
pending and are written only on completion. Words 33–127 remain zero.
Phase 0 starts, 1 resumes, 2 completes. Status 0 is pending, 1 complete,
2 invalid/null record. Done/invalid re-entry changes no byte. The controller
fails at 32,768 entries rather than publishing a shortened result; there
is no new source limit. [Full state](saved-state.csv), [all stores](record-stores.csv).

## Result

| Form | Processed instructions | BPF slots | JIT bytes |
| --- | ---: | ---: | ---: |
| Uncut | Refuses: 8,193 jumps; 65,570 processed | — | — |
| Inline overflow block | 272 | 191 | 1,044 |
| Outlined overflow block | 247 | 194 | 1,075 |

The step, reader and new helper receive actual named independent checks;
the processed limit stays **1,000,000**. Both transformed forms have zero
backend stack, 12 total/peak states, a 264-byte record and the same 74,768-byte
map. IR record loads fall 51->50; stores stay 43, including the source output.
[Measurements](measurements.csv), [record accesses](record-accesses.csv), [stack](stack.csv).

**1,232 native calls / 2,464 BPF comparisons, zero errors.** All 59,870
compiled reads preserve native order/values and inputs remain unchanged.
Each form returns pending **28,816 times**, maximum 4,095. All **60,096
returned snapshots** match independent source-based models of 128 backing
words and two controls. Every one of the **30,048 corresponding records**
also agrees exactly between forms. Both output sentinels survive all pending
returns; completed and invalid-phase re-entry preserves the entire fixture.
[Record audit](record-audit.csv), [source histories](source-histories.csv).

The native histories cover 1,620 entries to the source overflow region per
form, including 20 cases with overflow, 17 with later updates retaining the
sticky flag, and safe high-accumulator comparisons. These region counts are
derived from native source decisions, not helper-call instrumentation.
[Coverage](coverage.csv). Finite cases are preservation evidence, not proof
for every source input or alias arrangement.

## What it teaches

A finite scalar arithmetic block can have a smaller total proof after
outlining even when emitted code grows. Here proof work falls 25 instructions
while code gains three BPF slots / 31 JIT bytes. Preserve the existing guard
and return the complete count/flag word; returning only the newly detected
Boolean would lose prior overflow state. No runtime-cycle gain is measured.

The loop cut already supplies admission. The latest scoped caller still
needs its own repair; this experiment adds no original admission. Private
source/output typing, alias/lifetime obligations and compiled runtime
resumption remain open. [Short analysis](analysis.md), [attempts](attempts.csv),
[code controls](code-control.csv).

```sh
python3 experiments/proto/archive/loops/parser-outlined-overflow/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/parser-outlined-overflow/extract.py --raw results/<fresh-run>
```

Compressed raw: `results/proto-parser-overflow-20261014-{preflight,preflight-02,01}/`.
The first selection refusal is retained; the first actual preparation, KVM
pair and report pass. Executable sections match preparation. Canonical IR,
BTF and images stay in place. Selected workspaces are removed; no build tree.
