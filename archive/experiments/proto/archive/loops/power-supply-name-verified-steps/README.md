# Keep the chosen power-supply name list across re-entry

**Question.** Can the unchanged generic loop cut admit Linux
`__power_supply_is_supplied_by`, preserving the selected name list when both
`supplied_from` and `supplied_to` exist? Linux searches `supplied_from` in that
case and returns its result without falling back to the other list. WK
`084455Z` records this verifier-limit function on **838 overlapping BusyBox
paths**. No earlier prototype measures it. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 function and its real
`strcmp` callee. Native retains the calls; split/observed forms inline the
actual body. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 650 requests:
both directions, both lists present, empty/NULL lists, NULL selected names,
first/middle/last/missing/duplicate matches, aliased names, unused NULL
descriptors, arrays through 257 names and strings through 63 bytes. Original
and observed native calls match an independent selected-list result model.

**Result.** Unsplit rejects its 8,193-jump sequence after 98,314 processed
instructions. Both split forms admit independently with the instruction limit
unchanged at 1,000,000. All **1,300 compiled comparisons** preserve results,
**181,580 ordered reads** and complete source bytes, zero errors. Pending
prefixes match native while the result sentinel stays unpublished. Done and
invalid-phase calls leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 353 / 1,932 | 468 / 34 | 40,680 |
| 16 | 416 / 2,217 | 531 / 42 | 2,403 |

Both retain the existing forty-three full-width spills in a 392-byte record.
Its encoding is unchanged; the private map also holds source objects and history.

**What it teaches.** Re-entry must retain the selected branch, array, query and
count. A miss in the preferred list completes false even when the other list
has a match. The two inlined string comparisons also retain opposite source
operand order: `supplied_from` reads query then candidate; `supplied_to` reads
candidate then query. Each resumed comparison keeps that order.

## Exact compiler shape for U

The retained `PRE_CUT` listing names four backedges:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `__power_supply_is_supplied_by.bb.4` → `__power_supply_is_supplied_by.bb.5` | Next 32-bit index `%28` and sign-extended index `%29`; from-array `%10`, original query `%22`, 64-bit count `%26`. | PHIs `%31`/`%32` take the next indexes; read the next from-candidate pointer. The count comparison already happened. |
| 2 | `strcmp.bb.3.i3` → `strcmp.bb.1.i1` | Advanced query/candidate `%49`/`%48` after equal nonzero bytes; original query `%22`; from-array position and count. | PHIs `%37`/`%38` take the advanced cursors; read query then candidate. |
| 3 | `__power_supply_is_supplied_by.bb.8` → `__power_supply_is_supplied_by.bb.9` | Next 32-bit index `%64` and sign-extended index `%65`; to-array `%15`, original query `%58`, 64-bit count `%62`. | PHIs `%67`/`%68` take the next indexes; read the next to-candidate pointer. The count comparison already happened. |
| 4 | `strcmp.bb.3.i` → `strcmp.bb.1.i` | Advanced candidate/query `%85`/`%84` after equal nonzero bytes; original query `%58`; to-array position and count. | PHIs `%73`/`%74` take the advanced cursors; read candidate then query. |

The phase itself retains the source branch. Resumption never reruns the initial
list-selection or descriptor/name/count reads. The shared cut stores
predecessor PHIs before pending and keeps these conservative cross-block cells;
names refer to `PRE_CUT`:

| Record word | Saved value |
|---:|---|
| 6–9 | Captured supplier `%3`, supply `%6`, from-array `%10`, to-array `%15`. |
| 10–14 | From query `%22`, count `%26`, next indexes `%28`/`%29`, candidate `%36`. |
| 15–20 | From bytes `%41`/`%44`, difference `%47`, advanced candidate/query `%48`/`%49`, equality `%52`. |
| 21–25 | To query `%58`, count `%62`, next indexes `%64`/`%65`, candidate `%72`. |
| 26–31 | To bytes `%77`/`%80`, difference `%83`, advanced query/candidate `%84`/`%85`, equality `%88`. |
| 32–36 | From index PHIs `%31`/`%32`, cursor PHIs `%37`/`%38`, comparison-result PHI `%51`. |
| 37–41 | To index PHIs `%67`/`%68`, cursor PHIs `%73`/`%74`, comparison-result PHI `%87`. |
| 42 | Function-result PHI `%89`. |
| 43–45 | Cross-block copies of from 32-bit index/query cursor/candidate cursor PHIs. |
| 46–48 | Cross-block copies of to 32-bit index/candidate cursor/query cursor PHIs. |

Words 0–1 hold the original arguments. Word 4 selects entry (0), a saved header
(1–4), or complete (5); word 5 publishes the source boolean only at `bb.10`.
Status is pending 0, complete 1, invalid phase/null record 2. A sixteen-call
wrapper stops on completion and otherwise returns pending; it sets no name
count or string cap. Preserve the original 32-bit additions and their 64-bit
sign extensions; the source bounds are `size_t`, with unsigned comparisons.

**`bb.0`** selects from-mode when `supplied_from` is non-NULL. **`bb.1`** checks
`supplied_to` only otherwise. Both-null lists complete false. Each selected
branch checks its own descriptor name and count once before entering its array
loop. Every candidate starts `strcmp` from the original query pointer. A
mismatch advances the selected array; equality or exhaustion goes directly to
**`bb.10`**. A from-mode exit never enters the to-mode blocks.
An independent ordered-history parser recovers **3,968/23,152 from-array/string
and 1,984/11,576 to-array/string backedges**, reproducing all individual/grouped
phase counts. [Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempt](attempts.csv). First-build successful raw:
`results/proto-power-supply-name-20261013-01/`, compressed; the unsplit refusal
is retained alongside both admitted forms.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Verifier/JIT semantics and budgets are unchanged; WK uses its recorded L1
context. Finite private records leave live supply construction/lifetime, typed
field authority and same-context compiled re-entry open. No live device or
unbounded-count proof is claimed. No product edit, original WK gain, new
native-set entry, KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/power-supply-name-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/power-supply-name-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed scope including `strcmp`;
`--wk-report` selects the completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
