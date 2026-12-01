# Packet state, private calls and compiler mutation: lessons review

This 2026-10-10 continuation reviews source through
`03b7c8ff521fbe8e8f3faa9808b8a4728e6e8fbd`, following the
[saved-continuation/source-results review](2026-10-10-lessons-continuation-and-results-followup.md)
whose fixed source remains `a727222b54cee7511d80c118c236cfe5a3ce8037`.
Two distinct compiler traps receive separate files, six records are completed
and four related lessons updated. Eight index lines are added by hand, including
the new traps; six remaining omissions are found in publication snapshot
`a2b6c83e221a5cf958b71362b52bfe8531fb689b`. Two of those six are later producer
publications read solely for accurate index summaries.

This workstream runs no compiler, host fixture, verifier or guest. Its documentation
collection and checks remain compressed under
`results/lessons-packet-and-private-review-20261010/`.
The adjacent [key CSV](2026-10-10-lessons-packet-and-private-followup.csv)
records actual inventory, reading and checks. This analysis and extract are
pushed before any future raw retirement. No canonical IR/BTF/image is copied;
no raw from this or another workstream is deleted.

## Fixed source and inherited whole-history review

The inventory contains 7,742 parent commits, including 4,684 dated October 6
or later; 13,474 history files, including 3,537 Markdown; 32 idiom files; and
45 design revisions. Expanded history/idiom/design size is 6,362,156,903 bytes.
These counts inventory the corpus; they do not claim a fresh reading of every
byte. Earlier complete review remains in the predecessor chain and separate
[H1](before-2026-10-reading.md) and [H2](2026-10-01-to-06-reading.md) registers.

This continuation reads all 66 full delta commit bodies, complete prose of
24 changed data analyses comprising 252 paragraphs, and all three chunks of
the era-owner/idiom patch. It inventories 125 changed history/idiom paths.
No design or idiom revision occurs in the delta. AGENTS and the complete
current design are read; workstream status and index locators are scoped reads.
Complete relevant private-continuation, word-swap, MOVBE, sleeping-pipe and
packet-rollback reports and the completed WK result/named delta/replay-start
analyses are read. The shuffle report is scoped to its current trial section,
its two failure CSV rows and both complete archived crash/build logs; the
LLVM SmallVector default-capacity helper and no-debug fixture construction
are scoped source reads. Large CSVs are inventory and selected evidence,
not newly claimed complete by-eye table readings.

## Current records and decisions

| Kind | Record | Evidence and resulting distinction |
| --- | --- | --- |
| Compilation and lifting | [IRBuilder anchor](../lessons/irbuilder-insertion-point-erased-by-rewrite.md), new; [saved users](../lessons/llvm-rewrite-erased-saved-users.md), updated | `c2dc96b96` retains an actual insertion crash after deleting the builder's first-load anchor. Fresh builders at live results repair the private trial; saved-user/PHI lifetime remains a distinct trap. Corrected candidates still fail backend code generation. |
| Compilation and lifting | [SmallVector capacity](../lessons/smallvector-large-record-needs-explicit-capacity.md), new; [tuple construction](../lessons/llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy), updated | The same trial's 648-byte record fails LLVM 18's default-capacity guard. Explicit zero capacity builds, without repairing BPF frames or proving a host performance gain. |
| Compilation and lifting | [Fault-path byte conversion](../lessons/byte-conversion-must-follow-successful-faulting-load.md), completed | `42970a8e9` retains 288 native operations: conversion after a failed constituent load changes 40/64 full destinations, including sixteen upper-half clearings. Guarded conversion matches the measured retaining fixup; no BPF lowering/admission is shown. |
| Compilation and lifting | [Word swap/live carry](../lessons/word-byte-swap-rotate-changes-carry.md), completed | `8c68f3dbb` retains 96 three-control comparisons. Complete integer results agree, but rotate changes CF and actual ADC receivers in 16/32 mapped comparisons. Undefined OF is recorded without an expected value; register exchange is not memory atomicity. |
| Compilation and lifting | [Vector stack pressure](../lessons/assembly-stack-and-vectors.md), updated | Four shuffle inventories retain MC definitions while SHA spill counts grow 66→106/97/95; scheduling trials still fail at 65–67. No candidate is a shipped rule or stock gain. Host container and anchor repairs are separate. |
| Verification model | [Private continuation bounds/work](../lessons/px2-private-continuation-preserves-bounds-but-nests-work.md), completed | `e858b05f6` retains initialized stack ranges and physical pointers. Full one/four-visit calls admit at 106,431/189,535 processed instructions; sixteen/forty exhaust 1,000,001. Failed forms never execute; final matches establish no intermediate effect/context proof. |
| Components and switching | [Sleeping-write packet mode](../lessons/px1-sleeping-pipe-packet-mode.md), completed | `b89d4e32b` retains 64 native cases, 32 changed-mode tails and 16 mixed-mode writes. Whole-call code/file identity does not freeze subsequent object loads or erase old per-buffer decisions. No switching, migration or BPF is implemented. |
| Components and switching | [Packet-read queue effects](../lessons/px1-packet-pipe-read-removes-more-than-return.md), completed | `f2bd4947a` retains 192 native cases. Drains copy 672 bytes but remove 688; equal lengths can hide wrong producer history. Packet framing supplies neither a selective inverse nor a transaction. |
| Measurement | [Fresh loads versus changed objects](../lessons/new-stock-loads-versus-changed-objects.md), updated | `88b2261f3` publishes completed `132432` with 14,021 reused/54 fresh loads and +38 own-body/+37 closed originals, zero losses. Multiple artifacts and new unit-context population prevent single-rule cost/gain attribution; the frozen next replay is only started at cutoff. |
| Infrastructure | [Malformed no-debug fixture](../lessons/debug-removal-invalidated-ir-fixture.md), completed | `509faa4fa` distinguishes duplicate-comma parse failure from the completed exclusion. `opt-18 -strip-debug` supplies valid bitcode before the pass assertion. This is host fixture evidence, not another guest or SRet admission. |

All new and completed records include the problem, dated evidence, root cause,
source/verifier/cost trade-offs, decision/rule location, early diagnostics and
related lessons. Existing repeated findings are cross-linked rather than
duplicated. Current compiler/runtime work comes first; historical unrelated
workload summaries and all 99 H1 mappings are preserved.

## Reviewed results that do not create another trap

The completed [WK analysis](wk-runs/wk-20261010T132432Z.md) and
[named delta/CSV](wk-runs/wk-20261010T132432Z-delta.md) give 13,932 compiled,
2,904 own-body admitted and 2,696 closure-complete originals out of 20,965,
with +36/+38/+37 and no losses against `110731`. Its audit includes 14,075
stock records, 1,085 named rejections, 7,160 matched compiler failures and
212 failed whole loads with real global successes. Closure reaches the same
six-round fixed point. Earlier checkpoints overlap and cannot be added.
These are admission measurements with no entry execution, all-eBPF boot or
BusyBox claim. [Partial-cohort lesson](../lessons/partial-stock-cohort-scope.md),
[global attribution](../lessons/global-verification-attribution.md).

The [next replay's start](wk-runs/wk-20261010T152947Z-start.md) changes one
compiler artifact with no changed input key and holds the rest of the baseline
fixed. Its two-pass plugin is not one isolated heuristic; completed latency
and named outcomes remain unmeasured at source. The earlier 35.10-minute
measurement does not become a few-minute result. U's typed-store rollout
stays withdrawn after the admitted NULL-destination counterexample, which
was never executed. [Memory hold](../lessons/nullable-reload-is-not-a-valid-write-destination.md).

SC recovery preserves unresolved producer sets, source views and code-slot
alternatives, with zero credited admissions. Host controls are neither source
closure nor separate KVM differential. The source-dependency build controls
retain missing libbpf headers and unnamed table cells, without current-product
claims. [Code transport](data/sc-code-transport-fields-20261009.tar.gz.md),
[source domains](data/sc-source-domains-20261009.tar.gz.md),
[dependency preparation](data/sc-code-dependencies-20261010.md),
[schema limits](../lessons/headerless-result-tables.md).

October 5 I recovery separates successful storage BTF from unchanged-object
loads with zero admission gain; scalar metadata excludes pointer arguments.
The focused PELT slot's actual map IDs differ from all ELF-created maps, and
its later query EFAULT is distinct. The current indexed map-resource and
query-buffer lessons already own those historical traps. [I entry recovery](data/i-entry-bridge-20261005.tar.gz.md),
[unused maps](../lessons/unused-elf-maps-versus-program-resources.md),
[query buffers](../lessons/jit-info-buffer-query.md),
[flexible-tail storage](data/i-flexible-var-btf-20261005.tar.gz.md).
Native slots, fallback and takeover remain retired.

H1's changed register cross-checks preserve coherent acquisition as an
unexecuted inference, separate generated-header/build-cache failures, sequential
atomic guest scope, profile-specific slab stride and the arena probe's input,
return-register and two observation channels. H2 retains October 4 serial
reconstruction, staged derived objects and native-registration zero gain;
October 1 removal connects inherited constructor failures to retirement.
Both era registers' changed prose is read here, without claiming independent
rereading of every historical source/guest. H1 retains 369 targets and all
99 mappings; H2 retains 405 entries linking 314 files at this cutoff.
[H1 reading](before-2026-10-reading.md), [H2 reading](2026-10-01-to-06-reading.md).

Data analyses that predate producer publication remain preparation snapshots,
not proof that the later work never completed. In particular, this workstream's
previous collection now has its [pushed reading assessment and CSV](2026-10-10-lessons-continuation-and-results-followup.md);
SRet preparation and later actual returned-record comparisons stay separate.
The writer-span source/schema remains unresolved after raw retirement;
the V regression schema is instead recovered from actual saved source before
its retirement. [Writer-span hold](data/v-type-writer-spans-20261008.tar.gz.md),
[recovered regressions](data/v-wk-type-regressions-20261009.tar.gz.md).

## Publication and documentation validation

The publication snapshot has 1,223 lesson files and 1,217 index lines before
six further manual additions. The two new trap entries were added in their
content commit. Four further omissions are fixed-source records: word swap,
private continuation, sleeping packet mode and malformed debug stripping.
Two later records are read solely for indexing:
[early completion](../lessons/px2-early-completion-does-not-uniformly-reduce-work.md)
and [old pipe-buffer modes](../lessons/px1-packet-mode-existing-buffer.md).
Their experiments and later compiler/WK changes are outside the 66-commit
source review. Other workstreams' index entries are preserved; no Markdown/index
generator is used and the old writer helper remains absent.

Checks cover required lesson sections/date/evidence, unique grouped index
entries, surviving source/publication membership, local links/anchors and
real referenced Git commits/paths. Foreign dirty documents are checked at
publication where needed; removed paths use historical availability without
claiming live presence, and missing historical raw remains explicit.
The adjacent CSV records exact counts and gzip integrity totals. These are
documentation checks, not compiler or guest tests.
The first check found the preceding report's fixed-scope link to the derived-object
lesson consolidated before this source cutoff. Its historical deletion-parent
version resolves the reference; the earlier report is not rewritten and no live
file presence is asserted. The initial checker and failure are retained compressed.
The completed check covers 760 required lesson structures and all 1,223
publication targets, including 1,219 fixed-source files. Four structural records
use historical paths; one document target is unavailable live and two historical
raw paths are missing without being asserted present. All nine retained gzip
files decode successfully. Later index additions and foreign dirty prose retain
their separate publication scope; exact counts are in the adjacent CSV.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns shared-checkout and evidence rules.
