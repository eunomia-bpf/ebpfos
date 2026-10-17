# Recover a one-retry bound before cutting frequency-table scans

Question: does recovering the Boolean bound of `__resolve_freq`'s efficiency
retry reduce its saved state and verifier work? The earlier
[frequency-resolution prototype](../frequency-resolution-verified-steps/README.md)
already measured cutting all eight loops. This experiment asks about removing
that retry cycle before cutting the remaining scans. WK's named blockers and
next layer already have measurements. Its `184705Z` BusyBox worklist records
this complexity failure on **841 overlapping paths**; [priority.csv](priority.csv).
This experiment adds **zero original WK/BusyBox admissions**.

Setup: reuse the retained selected canonical LLVM 18.1.3 bodies of
`__resolve_freq` and `cpufreq_table_index_unsorted`. The unchanged original runs
natively in one KVM guest. Its observed clone inlines the actual helper and
records every original read/write. A separate KVM guest verifies and executes
three BPF forms: uncut, the earlier eight-cut control, and Boolean-retry peeling
followed by the same generic cut. C++ performs transformations and libbpf calls;
Python orchestrates and reports. No source helper is replaced by a new algorithm.

The private read/write adapters precede peeling in both cut forms. They keep
source accesses observable, including a selected-frequency validation read on
the final attempt whose value ordinary dead-code removal could discard. This
measures bound recovery after checked accesses, with exact original access
order. The measured recipe includes LLVM cleanup after peeling; it has no
separate cleanup-only arm.

Result: **3,270 native originals / 6,540 compiled comparisons, zero errors**.
Both cut forms independently verify; each preserves the same 180,917 source
accesses, returned frequency, selected index, cached target, and all 8,192
input bytes. Every pending prefix preserves the native access sequence, input
bytes, untouched cache fields and result sentinel. Done/invalid re-entry checks
the entire fixture, including saved state. The independent report reconstructs
each source table visit, retry and all thirteen new phase counts. It describes
all saved words from emitted IR; it does not independently simulate every
compiler-private spill at each pending return.

| Form | Verifier work | Saved record | Cuts | BPF slots | JIT bytes | Pending returns |
|---|---:|---:|---:|---:|---:|---:|
| Uncut | rejects after 90,110 | 48 B adapter | 0 | — | — | unrun |
| All eight cuts | 1,906 | 1,120 B | 8 | 1,177 | 6,246 | 115,436 |
| Peel Boolean retry, then cut scans | 2,402 | 1,488 B | 13 | 1,571 | 8,416 | 114,985 |

The uncut body rejects `The sequence of 8193 jumps is too complex.`
The processed-instruction limit remains **1,000,000**. The complete step,
reader and writer have named independent checks. The fixed 208,928-byte map
also contains inputs and traces; it is separate from the saved record sizes.
There is no timing measurement. Peeling saves exactly **451** pending returns,
one for each retry, while duplicating six inner scans and increasing code,
saved state and proof work. Maximum pending returns fall from 515 to 514.

The 3,270 cases cover 1/2/7/17/63/257 rows, unsorted/ascending/descending
tables, three selection relations, duplicate frequencies, invalid rows,
efficient/inefficient filtering, clamped ranges, and 30 NULL-table exits.
There are 1,620 requests without the efficiency flag and 1,650 with it;
451 actually retry. These are private policy/table fixtures; no CPU frequency
is changed. Empty non-NULL tables and live concurrent mutation are unmeasured.

## Exact transformation for U

1. Inline the actual unsorted helper and expose checked accesses. Form
   LoopSimplify and LCSSA before inspecting the loops. Find a single-latch loop
   with a two-input **i1 header PHI**, initial input arbitrary and latch input
   **false**. Prove taking the backedge requires that PHI to be true. Here the
   original shape is `e = phi(initial, false)` at `__resolve_freq.bb.5`, and
   `exit = valid_selection || !e` at `__resolve_freq.bb.51`. Thus at most two
   outer visits are possible, for every defined initial Boolean value.
2. C++ accepts LLVM's implied-condition proof or the exact commuted Boolean
   shapes `exit = other || !e` / `continue = other && e`, with the matching
   branch direction and false latch value. There is no function-name test or
   assumed table length. LLVM 18's implication query returns unknown for this
   actual OR/negation shape; the explicit Boolean pattern supplies the proof.
3. Use LLVM `peelLoop(..., 1, ..., PreserveLCSSA=true)`. Keep its residual
   loop and all exits intact. InstCombine, SCCP and SimplifyCFG then replace
   its PHI by false and remove its retry edge. The first attempt is the
   `.peel` copy; the residual attempt has the original names. Refuse this
   experiment if a containing retry loop survives cleanup. Never redirect a
   live residual edge to completion.
4. The six scans in the first attempt retain the captured efficiency choice.
   The six second-attempt scans use constant false. The unsorted helper stays
   a single separate scan region. Apply the unchanged all-cross-block-SSA/PHI
   spill and backedge cut to the resulting **thirteen** loops. It leaves no
   source loop in an individual step.

Phase 0 captures policy/arguments and reads table, sorting and availability
once. The actual helper separately reads the table pointer on the unsorted
path, as Linux does. NULL table returns the clamped target without cache
writes. Sorted failure with filtering enabled enters the second attempt in
the same step: restart pointer/index/best at table base/0/-1, use filtering
false, and dispatch the captured relation/order again. There is **no pending
return at `bb.51 -> bb.5`** in the peeled form. Subsequent suspension identifies
first versus second attempt by its phase. It never rereads availability,
re-enables filtering, or carries the first attempt's best index into the retry.

Each cut below is only the taken backedge, after pointer +12, i32 index +1,
current-best selection and predecessor PHI stores. Resume at the listed
header to read the next frequency. The three saved PHI words are
**pointer / next index / best index**. `a→b` gives a record-word copy, after
calculating a new pointer/index into its source word. Labels have prefix
`__resolve_freq.` unless explicitly marked otherwise.

| Phase | Latch → header | Pointer / index / best copies | Pending |
|---:|---|---|---:|
| 1 | `bb.31.peel → bb.27.peel` | 19→78 / 20→79 / 81→80 | 12,780 |
| 2 | `bb.26.peel → bb.20.peel` | 23→82 / 24→83 / 85→84 | 10,790 |
| 3 | `bb.18.peel → bb.12.peel` | 27→86 / 28→87 / 89→88 | 12,780 |
| 4 | `bb.11.peel → bb.7.peel` | 30→90 / 31→91 / 93→92 | 10,790 |
| 5 | `bb.48.peel → bb.41.peel` | 34→94 / 35→95 / 97→96 | 12,780 |
| 6 | `bb.40.peel → bb.33.peel` | 38→98 / 39→99 / 101→100 | 10,790 |
| 7 | `bb.31 → bb.27` | 67→129 / 68→130 / 132→131 | 1,873 |
| 8 | `bb.26 → bb.20` | 64→125 / 65→126 / 128→127 | 1,480 |
| 9 | `bb.18 → bb.12` | 60→121 / 61→122 / 124→123 | 1,857 |
| 10 | `bb.11 → bb.7` | 56→117 / 57→118 / 120→119 | 1,472 |
| 11 | `bb.48 → bb.41` | 75→137 / 76→138 / 140→139 | 1,859 |
| 12 | `bb.40 → bb.33` | 71→133 / 72→134 / 136→135 | 1,474 |
| 13 | `cpufreq_table_index_unsorted.bb.18.i → .bb.4.i` | See below | 34,260 |

Phases 1/7 are descending H, 2/8 ascending H, 3/9 descending L,
4/10 ascending L, 5/11 descending closest and 6/12 ascending closest.
H selects highest at/below target; L selects lowest at/above target.
For phase 13 save **53→106** next index, **52→107** next pointer,
**112→108 / 113→109** fallback index/score, **114→110 / 115→111** best
index/score. Resume with all six values; equal-distance unsorted comparisons
retain the source's extra read of the previous best frequency.

The peeled record has **186 full-width words / 1,488 bytes**, 180 spills:

| Words | Values |
|---|---|
| 0–3 | Policy, requested target, minimum, packed maximum-low32/relation-high32 |
| 4 / 5 | Phase / completed source result |
| 6–10 | Captured arguments, with their original truncation widths |
| 11–17 | Clamped target, caller table bits, masked relation, sorting bits, sorted target, ascending predicate, initial filter-disabled predicate |
| 18–40 | First-attempt source temporaries |
| 41–54 | Unsorted-helper source temporaries and returned index |
| 55–77 | Second-attempt temporaries and final source frequency load |
| 78–103 | First-attempt scan/exit PHIs, including candidate and validation joins |
| 104–116 | Unsorted-helper initial scores, scan/update/exit PHIs |
| 117–141 | Second-attempt scan/update/candidate PHIs |
| 142 / 143 | Selected-index join / source result join |
| 144–185 | Additional cross-block PHI reload spills for resuming inside a scan |

Pointers are fixture address bits; original narrow values truncate on load
and zero-extend on save. [saved-state.csv](saved-state.csv) identifies every
word's actual stores, and [source-values.csv](source-values.csv) gives each
pre-cut definition/PHI. [boundaries.csv](boundaries.csv) includes every latch
store and header load for both forms. This conservative layout is unchanged;
no slot sharing or smaller encoding is measured.

Pending returns 0 and preserves the result sentinel. Completion executes the
original cache-index store, cache-target store and final frequency read in that
order, stores the result in word 5, sets phase **14**, and returns 1. Phase 14
re-entry returns 1 without effects; invalid phase returns 2 without effects.
The generic control uses phase 9 for done and its previous eight headers;
its retry stores false into word 69 before phase 1/pending. Its full mappings
are also in the CSVs. The external 65,536-entry diagnostic guard reports an
error on exhaustion; it is no source completion cap.

What it teaches: a source Boolean transition can prove a finite retry without
bounding the table. Peeling exposes that fact to ordinary compiler passes,
but duplicating large inner scans costs more here than the single saved retry
return. U should keep the existing eight-cut form for this measured shape;
this result does not justify a general peel-before-cut policy.

Actual image: Linux **7.1.8 #6**, Ubuntu Clang/LLD **18.1.3**, SHA256
`2ffcf02c2e54b8080a0ccd9c414713df462e1272bf139b2a64193c7f638913bd`.
It contains the project's approved generic typed-store/global-call contracts;
verifier checks and budgets are unchanged. The adapters prove private map
accesses. Live policy/table authority, lifetimes, typed saved pointers,
concurrency and compiled runtime re-entry remain open. This is no whole-image
run, product change, native entry or new KOperation. Canonical IR/BTF/images
are reused in place. No `.build` tree was created; temporary work is removed.

[Short analysis](analysis.md), [measurements](measurements.csv),
[coverage](coverage.csv), [attempts](attempts.csv), [native visits](native-edges.csv),
[native results](native.csv), [compiled comparisons](cases.csv).
All five compressed raw roots are described in the analysis. Reproduce with:

```sh
python3 experiments/proto/archive/loops/frequency-retry-source-bound/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/frequency-retry-source-bound/extract.py --raw results/<fresh-run>
```

The default source is the retained small selected extraction. `--source` selects
another compressed extraction. To regenerate it, use `llvm-extract-18` on the
canonical module with `--func=__resolve_freq` and
`--func=cpufreq_table_index_unsorted`, strip debug information and run
`globaldce`, then compress only that selected output. The controller retains
the older raw column name `quantum`; here 0/1/2 select the three forms above,
and each admitted form performs one step per invocation.
