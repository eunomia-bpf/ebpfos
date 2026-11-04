# Preserve positive and exclusion filters across returning searches

**Question.** Can the unchanged generic loop cut admit Linux
`ops_references_ip` with both hash searches, preserving the rule that a
positive filter must allow an address before the exclusion filter rejects it?
WK `084455Z` records this loop-bound failure on **838 overlapping BusyBox
paths**. The [earlier lookup](../ftrace-lookup-verified-steps/README.md) measured
one hash; this question measures the containing function's gates and serial
searches. No earlier README measures `ops_references_ip`. [Selection](priority.csv).

**Setup.** Extract the original canonical LLVM 18.1.3 function and its one
out-of-line callee, `ftrace_lookup_ip`. Native retains the original call; the
split form inlines its actual body. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 1,767 plans:
chains through 257 entries, three hash widths, zero/high-bit/all-ones queries,
first/middle/last/missing keys, enabled/disabled ops, empty/NULL hashes,
modified-empty classification, inconsistent counts, shared hashes and duplicate
keys. Original and observed native results match an independent filter model.

**Result.** Unsplit rejects its loop at instruction 166 after 188 processed
instructions. Step and grouped form admit independently with the limit unchanged
at 1,000,000. All **3,534 compiled comparisons** preserve results,
**359,872 ordered reads** and complete source bytes, zero errors. Every pending
prefix matches native with the result sentinel unpublished. Done and invalid
phases leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 303 / 1,544 | 435 / 35 | 83,670 |
| 16 | 366 / 1,829 | 494 / 44 | 5,085 |

Both retain sixteen existing full-width spills in a 176-byte record; its
encoding is unchanged. The private map also holds original-layout source tables
and ordered observations.

**What it teaches.** Both loops resume from the address of the last mismatching
entry's next-link field. The next link has not yet been read at the cut.
Positive-filter failure must complete false before any exclusion search. Once
positive membership is established, a later exclusion hit completes false.
The saved phase preserves which search owns the cursor, while the original
query and sampled hash-pair pointer survive re-entry.

## Exact compiler shape for U

The retained `PRE_CUT` listing names both source backedges:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `ops_references_ip.bb.12` → `ops_references_ip.bb.11` | Current entry `%66` after its IP mismatches `%5`; assign it to cursor PHI `%63`. Preserve query `%5` and sampled hash pair `%14`. | Read the saved entry's next link; NULL completes false, otherwise compare the next entry's IP. Do not repeat positive hash classification or bucket calculation. |
| 2 | `ftrace_lookup_ip.bb.5.i` → `ftrace_lookup_ip.bb.4.i` | Current exclusion entry `%102` after its IP mismatches `%5`; assign it to cursor PHI `%99`. Preserve query and source exit values. | Read the saved entry's next link; NULL completes with exclusion absent, otherwise compare the next entry's IP. Do not reload its hash header or bucket. |

Each mismatch takes one cut, including the last mismatching entry in a failed
search. Its NULL next link is read on resumption. A matching entry exits before
reading its next link. The shared cut stores predecessor PHI values before
pending and retains these conservative cross-block cells:

| Record word | Saved `PRE_CUT` value |
|---:|---|
| 6 / 7 | Original ops `%3`; original query `%5`. |
| 8 / 9 / 10 | Sampled hash pair `%14`; positive hash `%18`; positive-hash NULL fact `%19`. |
| 11 | Exclusion hash `%31` sampled for the initial trace-all classification. |
| 12 / 13 | Positive bucket-head address `%62`; current positive entry `%66`. |
| 14 / 15 / 16 | Exclusion hash `%74`, bucket-head address `%98`, current exclusion entry `%102`. |
| 17 | Exclusion-absence result `%109`. |
| 18 / 19 | Positive cursor PHI `%63`; exclusion cursor PHI `%99`. |
| 20 / 21 | Exclusion result-entry PHI `%108`; final boolean PHI `%110`. |

Words 0–1 hold initial ops/query, word 4 selects entry (0), a saved header
(1/2), or complete (3). Word 5 publishes the original boolean only at
`ops_references_ip.bb.14`. Status is pending 0, complete 1, invalid phase/null
record 2. Phase 0 checks ops enabled, then the source's NULL/count/modified-bit
empty classification. A pair of empty hashes completes true. A nonempty
positive hash enters phase 1; exhaustion completes false. Positive success or
an empty positive hash reaches `bb.13`, samples the exclusion hash from the
saved pair, then follows the inlined original helper's empty classification
and phase 2. The helper's exit returns a matching entry or NULL; the containing
function converts NULL to true. These gates and source read repetitions remain
where LLVM placed them, including repeated empty-positive classification when
an initial trace-all check finds a nonempty exclusion hash.

The wrapper calls at most sixteen finite steps and stops on completion; it
sets no search-length cap. An independent native-history parser recovers
**50,640 positive and 33,030 exclusion backedges** and reproduces both forms'
phase counts, including groups crossing from one search to the other.
[Boundaries](boundaries.csv).

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-ftrace-reference-20261013-03/`. Earlier host-only attempts retain
a shadowed C++ function name (`-01/`) and omitted original callee (`-02/`).

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`;
its verifier/JIT semantics and budgets are unchanged. WK uses its recorded L1
context. Private checked reads leave live RCU lifetime, concurrent hash changes,
typed authority and same-context compiled re-entry open. Inconsistent counts
and duplicate keys are source diagnostics. No product edit, original WK gain,
new native-set entry, KOperation or whole-image batch.

```sh
python3 experiments/proto/archive/loops/ftrace-reference-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T140427Z/linker
python3 experiments/proto/archive/loops/ftrace-reference-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed scope including the callee;
`--wk-report` selects the completed ranking report. Canonical IR, libbpf and
image are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
