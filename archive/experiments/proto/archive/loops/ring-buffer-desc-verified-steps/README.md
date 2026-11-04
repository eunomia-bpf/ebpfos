# Preserve variable descriptor strides after the indexed hint

**Question.** Can the unchanged generic loop cut admit Linux `ring_buffer_desc`,
resuming its fallback CPU scan with each current descriptor's own size after
the initial indexed hint fails? WK's latest completed `140427Z` records this
verifier-limit body on **841 overlapping BusyBox paths**. No earlier prototype
measures it. [Selection](priority.csv).

**Setup.** Extract this one canonical LLVM 18.1.3 leaf using the available
scoped linker from `184705Z`. Reuse the parser's [C++ cut](../integer-parser-verified-steps/shape.cpp)
unchanged. Separate four-vCPU, 1-GiB native/eBPF KVM guests run 381 private
packets: contiguous/sparse/reversed CPU IDs, uniform and variable descriptor
sizes, zero page tails, lists through 257 records, empty/NULL packets, large
queries, duplicate-ID and shortened-end diagnostics. Original and observed
native calls match an independent model of hint-first selection followed by
the linear scan.

**Result.** Unsplit rejects its 8,193-jump sequence after 163,784 processed
instructions. Both split forms admit independently with the instruction limit
unchanged at 1,000,000. All **762 compiled comparisons** preserve returned
addresses or NULL, **52,864 ordered reads** and complete source bytes, zero
errors. Every pending prefix matches native and leaves the result sentinel
unpublished. Done and invalid-phase calls leave all storage unchanged.

| Calls per entry | BPF slots / JIT bytes | Processed instructions / states | Pending returns |
|---:|---:|---:|---:|
| 1 | 206 / 1,058 | 271 / 20 | 12,377 |
| 16 | 269 / 1,343 | 326 / 28 | 753 |

Both retain twelve existing full-width spills in a 144-byte record. Its
encoding is unchanged; the private map also holds source records and history.

**What it teaches.** The first descriptor's size supplies an indexing hint,
while the fallback advances by each current descriptor's size. Re-entry must
keep the already-advanced pointer and index, rather than restart the hint or
reuse its stride. `struct_len` guards the hint; `nr_cpus` bounds the fallback.
Treating those two source checks as one bound requires construction facts that
this leaf does not establish.

## Exact compiler shape for U

The retained `PRE_CUT` listing contains one backedge:

| Phase | Taken edge | Saved source state | Resumption |
|---:|---|---|---|
| 1 | `ring_buffer_desc.bb.6` → `ring_buffer_desc.bb.5` | Next index `%39`; next record `%47`, already computed from the current record's `nr_page_va`; cached count `%10` and query `%6`. | Header PHIs `%33`/`%34` take the saved index/record. Read that record's CPU. Do not repeat the indexed hint, metadata initialization or preceding size read. |

`bb.6` increments the 32-bit index, reads the current descriptor's 32-bit
`nr_page_va`, widens it unsigned, advances by **16 + 8 × nr_page_va**, and
compares the next index with the cached count. Only its nonexhausted successor
is cut. The size read and predecessor PHI stores occur before pending.
The same size read also occurs on the final failed record, before returning
NULL; it remains part of the source read sequence.

The conservative cut retains these cross-block cells; names refer to `PRE_CUT`:

| Record word | Saved value |
|---:|---|
| 6–8 | Captured packet `%3`, 32-bit CPU query `%6`, cached record count `%10`. |
| 9–10 | First descriptor `%16`, indexed-hint address `%26`. |
| 11–12 | Incremented index `%39`, already-advanced record `%47`. |
| 13–15 | Index PHI `%33`, record PHI `%34`, returned-record PHI `%49`. |
| 16–17 | Cross-block copies of index/record PHIs after demotion. |

Words 0–1 hold the original arguments; word 4 selects entry (0), saved header
(1), or complete (2). Word 5 publishes the source pointer only at `bb.7`.
Status is pending 0, complete 1, invalid phase/null record 2. A sixteen-call
wrapper stops on completion and otherwise returns pending; it sets no scan cap.

`bb.0`/`bb.1` reject NULL and zero-count packets. `bb.2` reads `struct_len` and
the first descriptor's page count, computes the hint using the sign-extended
CPU query, and checks the hint against the end pointer. `bb.3` checks its CPU;
a match returns the hint directly. Otherwise `bb.4` starts the fallback at
the first descriptor when count is positive. `bb.5` compares the current CPU;
equality returns that descriptor before reading its size. Neither the end
pointer nor the first stride becomes a fallback termination rule.
An independent history parser recovers **12,377 backedges** and reproduces all
individual/grouped phase counts. [Boundary](boundaries.csv).

Three duplicate-ID diagnostics return a later hint-selected descriptor rather
than the first linear match. Nine shortened-end diagnostics still find the
record by the source's count-bounded fallback; their allocated storage remains
complete. These are source-behavior controls, not valid live-packet claims.

[Analysis](analysis.md), [measurements](measurements.csv), [coverage](coverage.csv),
[comparisons](cases.csv), [attempts](attempts.csv). Successful compressed raw:
`results/proto-ring-buffer-desc-20261013-02/`. Attempt `-01/` stops on the retired
WK `084455Z` report path before compilation or KVM.

The existing #63 dirty diagnostic image has SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
Verifier/JIT semantics and budgets are unchanged; WK uses its recorded L1
context. Finite private packets leave live construction/lifetime, typed field
authority and same-context compiled re-entry open. No product edit, original
WK gain, new native-set entry, KOperation or full batch.

```sh
python3 experiments/proto/archive/loops/ring-buffer-desc-verified-steps/run.py --out results/<fresh-run> --linker .build/wk-whole-kernel/20261013T184705Z/linker --wk-report results/wk-20261013T140427Z
python3 experiments/proto/archive/loops/ring-buffer-desc-verified-steps/extract.py --raw results/<fresh-run>
```

`--source` accepts a retained compressed leaf. Canonical IR, libbpf and image
are read in place. C++ transforms LLVM and controls libbpf;
Python orchestrates and reports.
