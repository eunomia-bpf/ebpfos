# Saved continuation and source result contracts: lessons review

This 2026-10-10 continuation reviews source through
`a727222b54cee7511d80c118c236cfe5a3ce8037`, following the
[reentry and external rollback review](2026-10-10-lessons-reentry-and-rollback-followup.md)
whose source remains `fcf7e2104c2e37a6f2a39f622c22934152f74343`.
Four current lessons are completed, four related records updated and four
distinct traps given their own files. Eight index omissions are added by hand;
two later producer publications are read solely for indexing at
`d818a51da3db8262a5402db512c76a08d41333eb`.
This documentation workstream runs no compiler, verifier or guest.

Compressed documentation output remains under
`results/lessons-continuation-and-results-review-20261010/`.
The adjacent [key CSV](2026-10-10-lessons-continuation-and-results-followup.csv)
records inventory, reading, publication and documentation checks. This analysis
and extract are pushed before any future raw retirement. No canonical IR,
BTF or image is copied, and no raw from this or another workstream is deleted.

## Fixed-source reading and full-history coverage

The inventory contains 7,676 parent commits, including 4,618 dated October 6
or later; 13,381 history files, including 3,522 Markdown; 32 idiom files;
and 45 design revisions. Expanded history/idiom/design size is 6,334,676,058
bytes. These are inventory counts, not a fresh whole-byte reading claim.
Earlier complete history review remains in the predecessor chain and the
separate [H1](before-2026-10-reading.md) and
[H2](2026-10-01-to-06-reading.md) registers.

This continuation reads all 63 full delta commit bodies, complete prose of
24 changed data analyses comprising 192 paragraphs, and the complete five-chunk
era-owner/idiom patch. It inventories 128 changed history/idiom paths.
No design revision appears in the delta; the integer SRet idiom gains its
private output-storage rule. Repository rules and the complete current design
are read; current workstream status and index locators are scoped reads. The review
reads complete relevant BPF-continuation, SRet, XADD, partial-flags, shared-pipe
and saved-audit reports; changed source excerpts for the SRet pass, scalar
driver, extraction and host fixture; and the complete audit-reader/test patch.
The complete 40-row SRet CSV is read. Larger experiment CSVs and data-index
membership are inventory, not newly claimed full prose/table reading.

## Current lessons and decisions

| Kind | Record | Evidence and resulting distinction |
| --- | --- | --- |
| Compilation and lifting | [Native SRet convention](../lessons/native-sret-is-still-an-aggregate-result.md), new; [BPF call ABI](../lessons/bpf-call-abi.md), updated | `fce8ab116` removes a native hidden-result convention consistently at both endpoints, retaining source result layout and all writes. `build_open_how` independently admits; actual 24-byte results match 4,096 separate native/eBPF pairs in each of two corpora. RTC emits but is not executed; containing WK gain is pending. The distinct trap now has its own file. |
| Compilation and lifting | [Debug tuple iterator addition](../lessons/llvm-debug-containers.md#llvm-debug-tuple-iterator-not-random-access), new; [tuple-to-vector construction](../lessons/llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy), updated | The same producer retains a failed LLVM 18.1.3 build for `begin() + 1`. Indexed tuple copying preserves source parameter types. This API trap is separate from the older constructor mismatch and supplies no admission by itself. |
| Compilation and lifting | [XADD output priority](../lessons/xadd-sum-write-wins-over-old-value-output.md), completed | `6145592d8` retains 400 native comparisons. Reversed output writes differ in 128 same-field cases despite matching arithmetic flags. Snapshot original operands and preserve both disjoint fields or sum-write priority; memory LOCK behavior and BPF replacement remain unmeasured. |
| Compilation and lifting | [Partial flags and AH](../lessons/lahf-sahf-saves-five-flags-and-clobbers-ah.md), completed | `4874de044` retains 512 native comparisons: 256 live SETO differences after intervening XOR, and every partial save writes AH. SAHF leaves current OF unchanged; the saved five-bit representation cannot reconstruct old OF or identify IF. Privileged restoration and compiler replacement are untested. |
| Verification model | [Saved cursor domain](../lessons/px2-bpf-continuation-needs-cursor-domain.md), completed | `7d782f0ef` rejects unchecked one-visit stepping after 31 processed instructions on unbounded cursor access. Checked 1/4/16/40 quanta admit at 3,987/4,660/10,012/17,961 instructions and execute bounded progress comparisons. The fixture defines its public invalid-state returns; this is no automatic Linux continuation rule, pointer-transport proof or WK gain. |
| Components and switching | [Shared-pipe drain ownership](../lessons/px1-rollback-shared-pipe-drain.md), completed | `23b75dd7f` retains 96 native cases and all correct local restores. Full drains lose other output; reversed-order count-limited drains preserve length with wrong bytes. One mergeable native buffer is not a producer boundary. No transaction, compiled rollback or actual switch is implemented. |
| Measurement | [Multi-argument and result sampling](../lessons/multivariate-input-sampling.md), updated | The initial SRet sample matches all pairs but yields five records and no nonzero modes. The wider sample yields 2,056 records, 1,247 nonzero modes and both flag paths. Actual output words, rather than a constant extent return, measure diversity; neither sample is exhaustive. |
| Infrastructure | [Retaining decoded audit inputs](../lessons/archive-audit-retained-whole-decoded-inputs.md), new; [archive recompression](../lessons/cached-log-recompression.md), updated | `0f5025eba` compares every saved member and verdict from `110731`, reducing full-process peak RSS from 6,879,800 to 4,655,080 KiB. Clocks 82.482899/83.064021 seconds establish no speedup or changed-rule latency. The reader-memory trap is separated from archive-writing costs. |
| Infrastructure | [File-object input name](../lessons/tar-file-object-lost-input-name.md), new | The first saved-audit member recorder captures zero members through empty `TarFile.name`, although audit dictionaries match. Correct input-context attribution and a rerun of the host arm match all 42,069 members. The failed recorder/time remain; no compiler or new guest is invoked. |

All new and completed records include the problem, dated evidence, root cause,
design options with source/verifier/cost limits, current rule location, early
diagnostics and related lessons. Existing repeated findings are cross-linked
or updated rather than duplicated. Current compiler/runtime work takes priority;
no unrelated historical workload file is expanded here.

## Other reviewed history and existing coverage

The completed saved-audit comparison reproduces 13,896 compiled, 2,866 own-body
admitted and 2,659 closure-complete from completed `110731`; it is a host readback,
not a new stock run. Load objects had already retired, so equality of stored
keys and raw records is not a fresh object-body comparison. Concatenated gzip,
interleaved/incomplete triplets and trailing footer damage remain represented.
The partial `132432` checkpoint and still-pending containing full-image result
remain distinct at fixed source. [Audit analysis](wk-runs/wk-20261010T132432Z-stream-audit-control.md),
[partial-cohort scope](../lessons/partial-stock-cohort-scope.md).

Recovered SC controls preserve actual source writes, complete MC bit-string
spans, alternatives, overlapping fields and unknown producer sets; they supply
host accounting precision without newly closed fields, KVM differential or
WK credit. Completed merge-dispatch controls are separately connected to their
failed preparation. The October 8 writer-span schema stays held because its
named writer source is absent; positional cells cannot invent column authority.
[SC assembly record](data/sc-assembly-write-domains-20261009.tar.gz.md),
[merge archive](data/sc-merge-dispatch-20261010.tar.gz.md),
[writer-span hold](data/v-type-writer-spans-20261008.tar.gz.md),
[headerless schemas](../lessons/headerless-result-tables.md).

October 4 U/V recovery preserves frozen paired load cohorts, moved failure
frontiers without admission, typed wrappers that still reject and per-CPU VAR
names that do not grant authority to loaded pointers. A loader-success record
with no PROGRAM pass remains an empty-object observation. Derived object
staging, serial interleaving and BTF void sentinel recurrences retain existing
lessons; no new native-import route or current memory-model gain follows.
[Registration feedback](data/u-register-feedback-20261004.tar.gz.md),
[typed-entry recovery](data/v-cut-typed-20261004.tar.gz.md),
[pointer evidence](data/v-type-proof-20261004.tar.gz.md),
[derived-object lifetime](../lessons/derived-object-lifetime-during-guest-batches.md),
[mixed streams](../lessons/stderr-contaminated-data-table.md),
[void sentinel](../lessons/px2-btf-void-pointee-is-type-zero.md).

H1's August PHI/use-list and direct pointer-chain review distinguishes source
inferences from crashes or lifetime proofs. Its September atomic review adds
stale provider obligations and limits the executed result pair to its ordinary
unpacked layout. H2 connects these and the September artificial barrier,
instruction-coordinate correction and host EPERM to October 1 retirement.
Their scopes are historical; generator depth and bookkeeping repairs supply
no current admission. H1 retains 369 targets and all 99 unrelated mappings;
H2 retains 402 dated entries linking 314 files. Their complete changed prose
is reviewed here, while their original source studies remain owned by those
era registers. [Saved users](../lessons/llvm-rewrite-erased-saved-users.md),
[provider obligations](../lessons/stale-provider-obligations-after-llvm-lowering.md),
[result layout](../lessons/atomic-result-aggregate-layout.md),
[host setup](../lessons/host-bpf-capabilities-versus-guest-verdict.md).

The typed-store rollout stays held after the admitted nullable-destination
counterexample; the rejected unchecked continuation is never executed.
This review adds no memory exception, kernel gitlink, stock-budget change,
boot or BusyBox claim. [Memory hold](../lessons/nullable-reload-is-not-a-valid-write-destination.md),
[saved-state report](../experiments/proto/archive/loops/bpf-record-loop-continuation/README.md).

## Separate publication scope and documentation checks

The publication snapshot has 1,214 lesson files and 1,206 index lines before
eight manual additions. Six additions are fixed-source or this workstream's records:
SRet, debug tuple indexing, saved cursor, partial flags, decoded audit memory
and recorder input names. Two later files are read solely for accurate index
summaries: [fault-path byte conversion](../lessons/byte-conversion-must-follow-successful-faulting-load.md)
and [packet-pipe queue effects](../lessons/px1-packet-pipe-read-removes-more-than-return.md).
Their experiments and later compiler/WK work are outside the 63-commit review.
Every other workstream's index line is preserved; no Markdown/index generator is used.

Checks cover complete lesson structures/date/evidence, unique grouped index
entries, surviving source/publication membership, local links/anchors and
real referenced Git commits/paths. Foreign dirty documents are checked at
publication where needed. Removed documents use historical availability
without claiming live presence, and missing historical raw remains explicit.
The adjacent CSV records exact counts and compressed integrity totals.
These are documentation checks, not compiler or guest tests.
The completed check covers 752 lesson structures and all 1,214 publication
targets, including 1,208 surviving fixed-source files. Four structural records
use historical paths; one document target is unavailable live and two historical
raw paths are missing, without being asserted present. All eight retained gzip
files decode successfully. Exact link, commit and compressed-byte counts are
in the adjacent CSV.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns existing publication and shared-checkout rules;
the removed index-writing helper stays absent.
