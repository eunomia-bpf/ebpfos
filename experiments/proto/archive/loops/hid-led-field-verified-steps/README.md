# Preserve the field selected by a nested usage search

**Question.** Can the unchanged generic loop cut admit Linux
`hidinput_get_led_field`, letting report, field and usage loops resume
independently while returning the exact field containing the first LED usage?
WK `084455Z` records this compiled verifier-limit body on **838 overlapping
BusyBox paths**. No earlier prototype measures this function.
[Selection](priority.csv) records reach; original admission remains pending U.

**Setup.** Extract this single canonical LLVM 18.1.3 leaf. It has no external
callee or assembly. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 733 requests on
private original-layout report lists, field arrays and usage arrays. Cases
cover empty levels, first/middle/last/missing LED usages, interspersed empty
fields, multiple LED fields, byte types 0/16/255, the complete 256-field report
array and usage arrays through 257 entries. Read-only usage arrays are shared
by multiple distinct fields; the expected return identifies the field itself.
Original and observed native calls match an independent first-field model.

**Result.** Unsplit rejects its 8,193-jump sequence after 61,481 processed
instructions. Both split forms admit independently with the instruction limit
unchanged at 1,000,000. All **1,466 compiled comparisons** preserve returned
field addresses or NULL, **284,964 ordered reads** and complete source bytes,
zero errors. Every pending prefix matches native with no result published.
Done and invalid-phase calls leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 230 / 1,195 | 336 / 23 | 117,280 |
| 16 | 293 / 1,480 | 399 / 31 | 7,178 |

Both retain seventeen existing full-width spills in a 184-byte record. Its
encoding is unchanged. The private map also holds source objects and histories.

**What it teaches.** The usage cursor is separate from the object selected by
the search. An inner-loop cut must preserve the current field pointer, even
when several fields share the same usage array. A LED match returns that field
before advancing any outer position. Empty usage arrays skip their pointer
read; exhaustion resumes the field/report loops in the original order.

## Exact compiler shape for U

The retained `PRE_CUT` listing names three backedges:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `hidinput_get_led_field.bb.1` → `hidinput_get_led_field.bb.2` | Already-read next report `%11`; report-list sentinel `%4`. | Report PHI `%13` takes the next report. Read its `maxfield`. The list-head comparison already happened. |
| 2 | `hidinput_get_led_field.bb.7` → `hidinput_get_led_field.bb.3` | Incremented field index `%43`; current report `%13`, count `%17`. | Field-index PHI `%19` takes the next index. Read that field pointer and its `maxusage`. The field-count comparison already happened. |
| 3 | `hidinput_get_led_field.bb.5` → `hidinput_get_led_field.bb.6` | Incremented usage index `%34`; usage base `%33`, count `%28`; exact current field `%24`; enclosing report/field positions. | Usage-index PHI `%36` takes the next index. Read its type byte without reloading the current field pointer. The usage-count comparison already happened. |

Each cut is conditional: NULL/list-head or exhausted counters retain their
original exit. Predecessor PHI stores precede pending returns. The unchanged
conservative cut saves these cross-block cells; names refer to `PRE_CUT`:

| Record word | Saved value |
|---:|---|
| 6 | Captured device `%3`. |
| 7–9 | Report-list sentinel `%4`, initial report `%7`, next report `%11`. |
| 10–13 | `maxfield` `%17`, current field `%24`, `maxusage` `%28`, usage base `%33`. |
| 14–15 | Incremented usage index `%34`, incremented field index `%43`. |
| 16–19 | Report PHI `%13`, field-index PHI `%19`, usage-index PHI `%36`, returned-field PHI `%45`. |
| 20–22 | Cross-block copies of report/field-index/usage-index PHIs after demotion. |

Word 0 holds the original device argument; word 4 selects entry (0), a saved
header (1/2/3), or complete (4). Word 5 remains a sentinel until **`bb.8`**
publishes the source pointer result. Status is pending 0, complete 1, invalid
phase/null record 2. A wrapper makes at most sixteen finite calls and stops on
completion; it sets no report, field or usage cap.

**`bb.6`** tests the one-byte usage type against `EV_LED` (17). On a match it
exits directly to `bb.8`, whose return PHI takes saved current field `%24`.
No field-pointer reload, outer increment or next-report read occurs first.
When usage count reaches zero/end, **`bb.7`** advances the field index; when
fields end, **`bb.1`** reads the report's next link. Empty report lists and list
exhaustion return NULL. These completion paths retain their original order.
An independent native-history parser recovers **349 report, 6,671 field and
110,260 usage backedges** and reproduces all individual/grouped phase counts,
including groups crossing between levels. [Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempt](attempts.csv). First-build successful raw:
`results/proto-hid-led-field-20261013-01/`, compressed. The original control's
verifier refusal is retained alongside both admitted forms.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Verifier/JIT semantics and budgets are unchanged; WK uses its recorded L1
context. Finite private records leave live HID construction/lifetime, typed
field authority and same-context compiled re-entry open. Shared arrays are
read-only diagnostics; no live device or NULL-device behavior is claimed.
No product edit, original WK gain, new native-set entry, KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/hid-led-field-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/hid-led-field-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed leaf; `--wk-report` selects the
completed ranking report. Canonical IR, libbpf and image are read in place.
C++ transforms LLVM and controls libbpf; Python orchestrates and reports.
