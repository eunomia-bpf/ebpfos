# Preserve first-match type checking and property publication

**Question.** Can the unchanged generic loop cut admit Linux
`acpi_data_get_property`, preserving the first matching property's type check
and publishing its output pointer only on success? WK `084455Z` records the
compiled verifier-limit body on **838 overlapping BusyBox paths**. No earlier
prototype measures this function. The earlier `property_entry_get` and string
studies remain separate source functions. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 function and its real
`strcmp` callee. Native retains that call; the split form inlines its actual
body and reuses the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 1,278 requests
on private original-layout lists and packages. Cases cover empty lists/packages,
first/middle/last/missing names, names through 63 bytes, long common prefixes,
65-property packages, optional NULL output, type mismatch, duplicates and the
source's invalid-argument gates. Original and observed native calls match an
independent result and output-address model.

**Result.** Unsplit rejects its 8,193-jump sequence after 101,034 processed
instructions. Both split forms admit independently with the instruction limit
unchanged at 1,000,000. All **2,556 compiled comparisons** preserve results,
**270,168 ordered reads**, **340 pointer writes** and all other source bytes,
zero errors. Every pending prefix matches native while the result and caller's
output slot remain unpublished. Done and invalid-phase calls leave storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 331 / 1,805 | 585 / 42 | 49,620 |
| 16 | 394 / 2,090 | 648 / 50 | 2,784 |

Both retain thirty-one existing full-width spills in a 296-byte record. Its
encoding is unchanged; the private map also holds source objects and observations.

**What it teaches.** An inner string comparison must retain the current property
pair and both outer positions. A name match exits the search before type checking:
a wrong type at that first match returns `-EPROTO`, even if a later duplicate
has the requested type. The optional pointer store belongs after that check.
No pending return may expose a candidate that could still fail its type check.

## Exact compiler shape for U

The retained `PRE_CUT` listing names three source backedges:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `acpi_data_get_property.bb.3` → `acpi_data_get_property.bb.4` | Already-read next properties-list node `%27`; list sentinel `%20`; original query `%6`, requested type `%9`, output pointer `%12`. | Header PHI `%29` takes the next node. Read its package pointer and count; initialize the package search. The list-head comparison already happened. |
| 2 | `acpi_data_get_property.bb.6` → `acpi_data_get_property.bb.7` | Incremented property index `%44`; elements `%42`, count `%43`; enclosing list node and call arguments. | Header PHI `%46` takes the next index. Load that property's pair and name pointer; start its comparison. The count comparison already happened. |
| 3 | `strcmp.bb.3.i` → `strcmp.bb.1.i` | Advanced query/name cursors `%67`/`%66` after equal nonzero bytes; current pair `%50`; both outer positions and call arguments. | Header PHIs `%55`/`%56` take the advanced cursors. Read and compare the next two bytes, without reloading property metadata. |

All predecessor PHI stores precede pending returns. The conservative cut keeps
these cross-block cells; names refer to `PRE_CUT`:

| Record word | Saved value |
|---:|---|
| 6–9 | Captured data `%3`, original query `%6`, type `%9`, output `%12`. |
| 10–12 | List sentinel `%20`, initial node `%23`, already-read next node `%27`. |
| 13–17 | Current package `%33`, 32-bit count `%37`, elements `%42`, widened count `%43`, next index `%44`. |
| 18–19 | Current pair `%50`, its name pointer `%54`. |
| 20–24 | Compared bytes `%59`/`%62`, difference `%65`, advanced name/query cursors `%66`/`%67`. |
| 25 | Matched value address `%71`. |
| 26–30 | List PHI `%29`, index PHI `%46`, comparison cursor PHIs `%55`/`%56`, comparison-result PHI `%69`. |
| 31–32 | Matched pair exit PHI `%.lcssa`, function-result PHI `%80`. |
| 33–36 | Cross-block copies of list/index/query/name PHIs after demotion. |

Words 0–3 hold the source arguments; word 4 selects entry (0), a saved header
(1/2/3), or complete (4). Word 5 retains a sentinel until `bb.12` sign-extends
the original 32-bit result and completes. Status is pending 0, complete 1,
invalid phase/null record 2. A sixteen-call wrapper stops on completion and
otherwise returns pending after sixteen finite calls; it sets no list, package
or name cap.

On equality, **`bb.8`** retains the matched pair through its loop exit and forms
the value address. Type ANY skips **`bb.9`**; otherwise that block reads and
checks the value's type, returning `-EPROTO` on mismatch. **`bb.10`** handles
optional NULL output; **`bb.11`** performs the sole pointer store; **`bb.12`**
returns 0. Exhaustion or invalid source arguments return `-EINVAL` without a
store. None of these completion operations moves before a cut.
An independent native-history parser recovers **710 list, 10,552 package and
38,358 string backedges** and reproduces every individual/grouped phase count.
[Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-acpi-property-20261013-02/`; the initial wrong fixture size under
`-01/` fails layout validation before either guest runs.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Verifier/JIT semantics and budgets are unchanged; WK uses its recorded L1
context. Private checked access leaves live ACPI object lifetime, package
construction, typed output authority and same-context compiled re-entry open.
No product edit, original WK gain, new native-set entry, KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/acpi-property-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/acpi-property-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed scope including `strcmp`;
`--wk-report` selects the completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
