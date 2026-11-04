# Resume an entry iterator around positive and exclusion hash searches

**Question.** Can the unchanged generic loop cut admit Linux
`ftrace_find_tramp_ops_next`, preserving advancement past the supplied entry,
trampoline eligibility, two serial hash searches and the exact returned entry?
WK `140427Z` records this loop-bound failure on **841 overlapping BusyBox
paths**. Existing prototypes measure individual hash walks and
`ops_references_ip`; none measures this containing iterator. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 function and actual
`hash_contains_ip` helper. Native retains the original call; the split form
inlines its original body. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests execute 1,839 plans:
up to 257 successors or hash entries, three hash widths, zero/high-bit/all-ones
queries and trampoline values, first/middle/last/missing matches, advancement
from a middle entry, NULL/end-marker exits, absent hashes, modified-empty
classification, inconsistent counts, shared hashes and duplicate keys.
Original and observed native results match an independent iterator/filter model.

**Result.** Unsplit rejects its loop at instruction 48 after 62 processed
instructions. Step and grouped form admit independently with the instruction
limit unchanged at 1,000,000. All **3,678 compiled comparisons** preserve results,
**579,226 ordered reads** and complete source bytes, zero errors. Every pending
prefix matches native with the result sentinel unpublished. Done and invalid
phases leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 305 / 1,583 | 411 / 32 | 130,175 |
| 16 | 368 / 1,868 | 474 / 40 | 7,736 |

Both retain nineteen conservative full-width spills in a 200-byte record.
The encoding is unchanged. The private map also holds original-layout source
objects and ordered observations. No timing improvement is inferred.

**What it teaches.** The outer cut saves the **already advanced and checked**
next entry. The two inner cuts save the **mismatching current** hash entry,
whose next link remains unread. A nested resumption must preserve the containing
entry independently of its header PHI: otherwise successful exclusion absence
can return a different entry or hash rejection can advance the wrong list node.
A grouped entry can cross both hash searches, advance the containing iterator,
then start another candidate's hashes without re-reading earlier source fields.

## Exact compiler shape for U

The retained `PRE_CUT` listing names the three conditional backedges:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `ftrace_find_tramp_ops_next.bb.2` → `ftrace_find_tramp_ops_next.bb.1` | Next entry `%24`, already loaded from the rejected/skipped entry's `next` and checked against NULL/end marker; assign PHI `%16`. Preserve sampled query `%8`. | Read the saved next entry's trampoline. Do not re-read the preceding entry's link or sample the query again. |
| 2 | `hash_contains_ip.bb.5.i` → `hash_contains_ip.bb.4.i` | Current mismatching positive entry `%63`; assign it to next-link-address PHI `%60`. Preserve containing entry `%16`, query `%8` and sampled hash pair `%31`. | Read that entry's next link, then compare the next non-NULL entry's IP. Exhaustion rejects this candidate and resumes outer advancement. |
| 3 | `hash_contains_ip.bb.11.i` → `hash_contains_ip.bb.10.i` | Current mismatching exclusion entry `%99`; assign PHI `%96`. Preserve containing entry, query, pair and source exit values. | Read that entry's next link. Exhaustion accepts and returns the saved containing entry; a hit rejects it and resumes outer advancement. |

The initial entry captures record/current-op arguments, reads `rec->ip` once,
and advances the current op before any trampoline or hash read. NULL or the
end marker completes NULL immediately. A missing trampoline reaches the outer
advance without reading `func_hash`, including deliberately NULL hash pairs.
Eligible candidates read `func_hash`, classify the positive hash, and search
it only when nonempty. A positive miss skips the exclusion hash. Positive
success or emptiness reaches the original exclusion classification/search.
Exclusion absence returns the containing entry; an exclusion hit advances it.
Both NULL and source count/modified-bit emptiness keep their original meaning.

Outer cuts occur only when the next entry is neither NULL nor the end marker.
A terminal outer link is still read but does not return pending. Each inner
mismatch takes a cut, including the last mismatch in a failed search; its NULL
next link is read on resumption. Matches exit before reading their next link.
The shared cut stores predecessor PHI values before pending. Its exact cells,
using `PRE_CUT` value numbers, are:

| Record word | Saved value |
|---:|---|
| 6 / 7 / 8 | Initial record `%3`, initial current op `%6`, sampled query `%8`. |
| 9 / 10 | First loaded next entry `%12`; later advanced next entry `%24`. |
| 11 / 12 | Sampled hash pair `%31`; positive hash `%35`. |
| 13 / 14 | Positive bucket-head address `%59`; current positive entry `%63`. |
| 15 / 16 / 17 | Exclusion hash `%71`; bucket-head address `%95`; current exclusion entry `%99`. |
| 18 | Exclusion entry's NULL fact `%100`. |
| 19 / 20 / 21 | Containing entry PHI `%16`; positive cursor PHI `%60`; exclusion cursor PHI `%96`. |
| 22 / 23 | Hash-acceptance PHI `%105`; final returned-pointer PHI `%106`. |
| 24 | Cross-block copy of the demoted containing entry PHI, preserving it across either inner resumption. |

Words 0–1 hold initial arguments; word 4 selects entry (0), a saved header
(1–3), or complete (4). Word 5 publishes the normalized original returned
pointer only at `ftrace_find_tramp_ops_next.bb.4`. Status is pending 0,
complete 1, invalid phase/null record 2. The wrapper calls at most sixteen
finite steps and stops on completion. There is no traversal-length cap.
An independent native-history parser recovers **10,987 outer, 70,290 positive
and 48,898 exclusion backedges** and reproduces both forms' pending phase
counts, including groups that cross loop boundaries. [Boundaries](boundaries.csv).

The original end-marker global is used only for address comparison. Native
relocates it to an external 200-byte object supplied by the controller; neither
body dereferences it. Its unused initializer is omitted. The observed native
reader normalizes that address to `0x100000008`; eBPF relocates the same global
address operand to that private identity before observation. This retains the
NULL/end-marker distinction and adds no operation. All other pointer reads
and returned entries normalize from the private source objects in the usual
way. Layout checks cover `dyn_ftrace`, `ftrace_ops`, hash pairs, hashes,
entries and links.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Compressed raw:
`results/proto-ftrace-trampoline-next-20261013-01/` and the prior scoped inspection
`results/proto-ftrace-trampoline-next-inspect-20261013/`.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Private checked reads leave live RCU lifetime, concurrent list/hash
changes, typed authority and same-context compiled re-entry open. Inconsistent
counts and duplicate keys are source diagnostics. No product edit, original WK
gain, native-set entry, KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/ftrace-trampoline-next-verified-steps/run.py --out results/<fresh-run>
python3 experiments/proto/archive/loops/ftrace-trampoline-next-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts the retained compressed scope including the helper;
`--wk-report` selects a completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
