# Nonnull contracts, retained assembly context and pending OS state

This 2026-10-10 continuation reviews fixed source
[`e12f6f9a02e01f459ebcdd96a27c92565ff589ba`](https://github.com/eunomia-bpf/ebpfos/commit/e12f6f9a02e01f459ebcdd96a27c92565ff589ba)
after the [preceding review](2026-10-10-lessons-pointer-and-carry-followup.md)
at `7399801f`. Three distinct compiler traps receive new files, seven short
records receive complete problem/evidence/cause/options/decision/detection/
related sections, and four related records receive scoped updates. Current
compiler, verifier and replacement obligations were reviewed first. Shared
index lines were edited by hand.

Raw: `results/lessons-contracts-and-pending-state-review-20261010/`. Compressed
inventory, full delta bodies, changed-analysis reading scope, era-owner patches,
publication membership and checks remain untracked and retained. The adjacent
[CSV extract](2026-10-10-lessons-contracts-and-pending-state-followup.csv) records
small audit counts. This lane ran no compiler or KVM guest, copied no canonical
IR/BTF/image, changed no product code and deleted no raw. Execution statements
below cite each experiment owner's existing evidence.

## Source and reading scope

The inventory accounts for 7,370 parent commits from the first commit, 4,312
dated October 6 onward, 13,018 history files (3,469 Markdown), 32 idiom files
and all 45 design revisions. Expanded bytes including design snapshots total
6,255,588,034. Inventorying bytes is not a new whole-document reading claim.
The preceding chain retains earlier whole-history coverage. This continuation
reads all 65 new full commit bodies and 30 changed data analyses, with 191
distinct complete paragraphs retained in the reading register. Repeated text
is read once. The large data inventory table is excluded from whole-analysis
reading: its metadata and changed paths are inventoried, not claimed freshly
read row by row. The retirement prose is read separately.

Current AGENTS/design were read in full; relevant implementation and index
sections were read. There are no design or idiom revisions in this fixed
delta; later working-tree idiom changes remain outside it. Complete era-owner
patches, the changed cache/scan/signature lesson paragraphs and M2 maintenance
paragraph were read. Whole primary readings include both nonnull prototypes,
cross-component drain and pending-wake analyses, full-product and MULX reports,
the compilation checkpoint and SC's core type-flow report. Assembly reading
covers the new retained-input comparison and complete preparation/rebinding/
host-control patch, not a fresh whole reading of the long assembly report.
Clipped displays were resumed or replaced by bounded reading chunks.

H1's new boot-reservation, direct-map permission, physical-reclamation,
call-activation-storage and GEP-scale lessons were read for coordination.
The era retains its 940-path/1,203-parent-body register and three unrelated
summaries with 99 preserved mappings; LS does not repeat its historical
kernel experiments or adopt the retired donor executor. H2's provider parser
and incompatible splitter option remain distinct, with its retained
3,852-revision/2,031-parent/252-kernel reading scope. Evidence:
[H1 coverage](before-2026-10-reading.md), [unrelated mappings](before-2026-10-consolidation.csv),
[H2 coverage](2026-10-01-to-06-reading.md),
[GEP scale obligation](../lessons/gep-index-is-not-byte-displacement.md).

The changed data analyses retain stages and source identities. The pinned
provider's ordinary candidate, BTF retry and older-plus-candidate selection
remain different cohorts; damaged serial tokens are not repaired into intact
returns. Exact forwarding's must-alias/no-clobber controls remove false source
writers but grant no field authority. Ten read-view records preserve their
generic differential fixtures separately from failed original Linux bodies.
Atomic alignment's nested experiments adds saved 1,024-pair native/eBPF evidence,
with separate admission/execution images; atomic-region and byte-flag trials
still have no attributed image gain. New preparation-only records remain
preparation-only at their inspection versions. Evidence:
[provider recovery](data/m2-u-provider-pinned-20261004.tar.gz.md),
[exact forwarding](data/m3-exact-forwarding-20261004.tar.gz.md),
[atomic alignment](data/p-atomic-access-align-20261009.tar.gz.md),
[returned read views](data/v-read-results-20261009.tar.gz.md).

## Compiler and verifier findings

| Lesson | Evidence and design consequence |
| --- | --- |
| [Lost relocation context](../lessons/linked-instructions-lost-relocation-context.md) | Linked executable extents lacked some local literal relocations and sized recovery labels. Restoring 29 retained objects changes all-120 definitions/aliases/unavailable from 19/47/54 to 29/47/44, with eight new compilations and zero scoped original admissions. |
| [Rebinding against a rebuilt image](../lessons/assembly-rebind-used-rebuilt-image.md) | The old tool selected the vmlinux beside its map. Streaming the original archived ELF repairs this actual wrong-input path; a different same-sized host body discriminates the regression. |
| [Equal storage at a callback merge](../lessons/equal-storage-graphs-do-not-close-callback-merge.md) | Three firmware ops reads lose their field across distinct nominal BTF input identities despite equal complete storage. One clock field survives; open APIC/clock effects remain separate barriers. Four host queries supply no product rule or admission. |
| [Nonnull global record read](../lessons/px2-global-record-pointer-needs-nonnull-contract.md) | Isolating one visit reaches the ordinary global's nullable read rejection at 20 processed instructions; the source-justified stock tag admits at 3,909 with equal unlinked executable bytes. |
| [Nonnull caller work](../lessons/px2-nonnull-contract-does-not-reduce-caller-work.md) | Both bound-40 globals stop at the same caller slot with 1,000,001 processed instructions and identical state counters/tails. Neither reaches independent callee validation; static completes at 889,951. |
| [Static physical versus debug signature](../lessons/px2-static-record-specialization-retains-pointer-btf.md) | Constant-argument specialization removes the static IR parameter while its source/debug BTF retains the pointer, so its admission is not an identical physical-interface control. |

The assembly [report](../../experiments/p-asm-files/BATCH.md) and
[CSV](../../experiments/p-asm-files/assembly-inputs-20261010.csv) retain a separate
restored-object family with 1,024 native/BPF KVM matches and stock load at 117
processed instructions; no restored canonical Linux body executes. The
[SC source-contract report/CSV](../archive/experiments/sc-static-calls/CORE-TYPE-FLOW-20261010.md)
retains the actual firmware identities and unknown effects rather than guessing
a producer set. The [one-visit](../experiments/proto/archive/native-abi/bpf-record-pointer-nonnull/README.md)
and [bound-40](../experiments/proto/archive/loops/bpf-loop-record-nonnull-work/README.md)
reports retain 64 and 656 admitted BPF checks respectively. Only targets zero
and seven execute in the one-visit control; verified closure membership is
different from runtime coverage. Rejected globals never execute. No pointer
chain, field authority, arbitrary Linux annotation rule or WK gain follows.

## Defined instruction and replacement state

| Lesson | Evidence and design consequence |
| --- | --- |
| [Full multiply product](../lessons/multiply-high-half-and-signed-overflow.md) | All 160 matched unsigned/signed pairs share the low product, while 96 high halves and 48 CF/OF pairs differ. Signed overflow is sign-extension equality, not high-nonzero; narrow implicit register footprints remain exact. |
| [MULX overlapping outputs](../lessons/mulx-input-snapshot-and-high-destination.md) | All 384 input-overlap calls use original inputs; all 192 equal-destination calls retain the high half, with 168 discriminating products. Complete registers and preserved flags remain separate from the product. |
| [Cross-component drains](../lessons/px1-drain-cross-component.md) | Origin-only permission stalls sixteen cases. Pair permission with local draining makes sixteen old entries after publication; known-pair draining avoids those entries in sixteen controls. A local zero count is insufficient. |
| [Pending wake state](../lessons/px1-wait-transfer-pending-wake.md) | Twenty-four zero-return callbacks set the pending bit; eight cleared-state transfers lose the event, while sixteen unchanged/preserved controls consume it without sleeping. Equal callback/task pointers are insufficient. |

These are native KVM controls with separate
[multiply](../../experiments/proto/archive/native-abi/multiply-full-product-sign/analysis.md),
[MULX](../../experiments/proto/archive/native-abi/mulx-overlapping-registers/analysis.md),
[drain](../../experiments/proto/archive/runtime/drain-cross-component/analysis.md) and
[wake-transfer](../../experiments/proto/archive/runtime/wait-transfer-pending-wake/analysis.md)
analyses and adjacent CSVs. They run no compiled replacement or BPF protocol.
Undefined arithmetic flags remain unasserted. Instrumented medians do not rank
lowerings. Drain stalls use bounded observation and diagnostic rescue; all old
code remains resident and safe reclamation is untested. Its watchdog notice
has no traced cause. The failed wake run supplies no case result: its detached
node assertion repeats the existing membership lesson; the corrected run checks
authoritative queues. [Design P4/Safety](../../docs/design.md) owns stronger source and
replacement obligations.

## Checkpoints, related records and publication

The [complete compilation checkpoint/CSV](wk-runs/wk-20261010T132432Z-compiler-checkpoint.md)
accounts for all 21,309 outcomes: 13,932 originals plus 217 auxiliaries compiled,
36 original gains and no losses. Full admission/closure and changed-plugin replay
remain pending. Its 1,864.085743-second clock excludes later stock phases.
Zero prior original input hashes match after serializer/source-contract changes;
21,308 terminal misses and one hit are not warmed incremental timing or one-rule
attribution. Its first saved-log audit repeats inventory construction per row
and is interrupted with exit 130; the corrected 1.971111-second audit supplies
no unmeasured comparative speedup. Existing cache and repeated-scan lessons
already own those recurrences.

Four related updates link the split obligations or retain scope:
[retired-object recovery](../lessons/retired-assembly-object-image-recovery.md),
[actual signature records](../lessons/signature-btf-records.md),
[selected checkpoint limits](../lessons/partial-stock-cohort-scope.md), and
[shared-checkout commits](../../docs/dev/lessons/shared-checkout-commits.md).
The first lesson batch also captured another lane's index line before its
`native-record-padding-and-debug-slices.md` target was committed. LS preserved
the line, checked the owner's later
[2f4a6c4d publication](https://github.com/eunomia-bpf/ebpfos/commit/2f4a6c4d94ccb9ac95eb5d0cc478c9c3b55b5d21)
and records the staging error rather than attributing that compiler work to LS.
Subsequent shared-file commits select inspected hunks only.

Index membership freezes separately at
[`08d51ac49038ec8b08739fdacd5476b6f0571606`](https://github.com/eunomia-bpf/ebpfos/commit/08d51ac49038ec8b08739fdacd5476b6f0571606).
Six files lacked index lines. Two are completed above; three later owner
publications are read only for indexing:
[BZHI count/flags](../lessons/bzhi-index-does-not-wrap-at-register-width.md),
[completion state](../lessons/px1-completion-state-transfer.md) and
[smaller-bound nonnull dispatch](../lessons/px2-nonnull-record-loop-admits-eight-groups.md).
The sixth was a duplicate BZHI file: its data-analysis reference is redirected
to the more detailed prototype lesson, and the duplicate is removed without
losing a distinct trap. Five lines are added by hand; later pending lines stay
outside named-publication link scope. The later experiments and short structures
are not promoted into this fixed-source review.

The retained validator checks complete structures/date/evidence, unique index
summaries and surviving source/publication membership, local links/anchors and
historical Git references. Removed files are checked historically; absent raw
is not claimed available. Foreign dirty documents are pinned to publication.
The adjacent CSV records exact counts and raw bytes; each gzip is decoded for
integrity. No generated index helper is retained. Analysis and CSV are pushed
before any possible raw deletion; all review raw remains retained.

The checks cover 713 complete structures and 1,171 surviving publication
targets, including 1,164 fixed-source lesson files. The consolidated BZHI file
is the one removed publication target; four older reviewed structures are
checked historically and two absent historical raw links are not claimed
retained. The CSV has 35 data rows below 1 MB. All eight compressed audit files
decode. Later index targets are excluded from this named publication's link
scope, while their lines remain preserved. These are documentation checks only.
