# Source facts, save effects and completed reporting: lessons review

This continues the [storage/destination review](2026-10-10-lessons-storage-and-destination-followup.md)
from `abdcca4ad3de23ba57ebba55ebf1e982b729a0bd` through fixed source
[`5f221e8d773d16971e42d443d72db404e5868c7f`](https://github.com/eunomia-bpf/ebpfos/commit/5f221e8d773d16971e42d443d72db404e5868c7f).
The [adjacent key CSV](2026-10-10-lessons-source-facts-and-save-effects-followup.csv)
records source scope, readings, retained observations and lesson checks. Later
work is outside this chronological cut; the catalog check has its own publication.

Eight existing lessons are extended, two of them completed with the required
sections. No new lesson file, compiler rule, kernel change, results directory,
compiler/verifier/guest run or raw deletion is performed by LS. The grouped
index is edited by hand. Earlier H1/H2/LS coverage remains inherited from the
[era register](2026-10-06-to-now-problems.md) and predecessor reviews, rather
than claimed as a fresh reading of every earlier document.

## Current compiler and verifier work

- [Constant-storage addresses](../lessons/constant-storage-address-chains.md)
  gains the dense-pointer design trade-offs: select original data addresses or
  NULL with full allocation/offset checks, without invented pointer authority.
  [V's actual Linux control/CSVs](../../experiments/v-verifier/POINTER-TABLE-STORAGE-20261010.md)
  records one scoped stock admission and 32,768 separate native/eBPF pairs;
  its containing WK delta is pending. The original recurrence is moved from
  the cause section into the dated evidence section, preserving its text.
- [Fixed access domains](../lessons/fixed-array-access-domain-before-refinement.md)
  gains the exact scalar/nested-bitmap layout trade-offs. Two scoped bodies
  admit; actual `test_taint` matches 8,192 pairs. The unchanged atomic-call
  rejection remains separate. No cast supplies invented capacity and no
  pointer/write contract changes. [Measured subjects and CSVs](../../experiments/v-verifier/SCALAR-STORAGE-BOUNDS-20261010.md).
- [Nullable destinations](../lessons/nullable-reload-is-not-a-valid-write-destination.md)
  distinguishes old options from the selected strict rule and adds all-writer
  effort/precision trade-offs. [The host analysis/CSV](../archive/experiments/u-imports/pointer-field-facts-20261010.md)
  visits 20,965 functions/65,590 writes, finds 2,824 pointer slots and records
  103,187 conservative events; every effective fact stays nullable. Canonical
  `list_sort` writes NULL, and nonzero poison is no pointee proof. These are
  candidates with zero read promotions, not a landed verifier rule or gain.
- [Machine effects](../lessons/machine-flags-and-atomicity.md) gains the source
  DF transport trade-offs. A proved C entry fact survives extracted fastcc
  declarations; arbitrary fastcc, naked/register entries and unknown/set DF
  gain no such permission. Four original units still stop before loading.
  The representative 1,024 CALL-family pairs do not execute those originals.
  [P's source report/CSV](../../experiments/p-asm-files/BATCH.md).

The [strict memory-model document](../idioms/memory-model.md) now separates the
historical unsafe candidate from the current 12-admit/36-reject diagnostic and
the unfinished generic model. Construction, publication, exclusive mutation,
typed CPU storage and tagged-parent provenance remain obligations; stronger
field facts must be checked across readers/writers and replacement. Existing
lessons retain these traps; no separate duplicate is created.

## Measurement and infrastructure

[Partial stock scope](../lessons/partial-stock-cohort-scope.md) gains the later
completed timing boundary: [WK's audited delta/CSV](wk-runs/wk-20261010T162136Z-delta.md)
records 7,047.635 seconds/117.46 minutes through normal publication, distinct
from the earlier 6,571.792-second pre-report clock. Counts remain 13,964 compiled,
2,910 admitted and 2,699 complete: +32/+6/+3, zero losses, with multiple changed
artifacts. All six admissions are outside frozen CORE (73 admitted/59 complete).
[The next run's start/CSV](wk-runs/wk-20261010T181917Z-start.md) supplies no next
verdict. Canonical `linker.map` is newly consumed, without copying canonical inputs.

[Whole-input audit retention](../lessons/archive-audit-retained-whole-decoded-inputs.md)
gains the distinct consumer trade-off: prior named comparisons need three sets,
while current graph/verdict checks still need complete rows. The
[saved-audit control/CSV](wk-runs/wk-20261010T181917Z-audit-gradient-control.md)
reduces peak RSS 8,006,616→6,060,612 KiB with the complete named delta unchanged.
Its one sequential host clock pair and 117 passing host tests supply no new
KVM verdict, runtime speed or typical changed-rule rerun time.

The [terminal heavy-batch analysis/28 CSVs](../experiments/proto/archive/loops/bpf-private-continuation-heavy-batches/README.md)
is already retained in the consolidated timing lesson: 13/24 BPF middle-half
widths narrow, 11 widen and 12/24 median signs flip. It ends that timing series
without selecting a universal argument order. The [core outlining record](data/proto-core-verifier-loop-cuts-20261010.md)
and [local-callback query](data/sc-local-callback-forwarding-20261010.md) are
preparation evidence at this cut, with no terminal admission result.

## Native save and entered-write controls

[XSAVEC initialization](../lessons/xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image)
and [XSAVEOPT restore history](../lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history)
now have dated evidence, cause, alternatives, decision/rule location, early
controls and related lessons; original producer/data-review text is retained.
[XSAVEC's two-attempt analysis/CSV](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md)
records the failed host build separately from 320 native pairs/640 studied
saves: initial-state payload and reserved header bytes can remain untouched.
[XSAVEOPT history](../../experiments/proto/archive/performance/xsaveopt-save-history/analysis.md)
and [format follow-up](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md)
each retain 288 pairs/576 studied saves. Standard versus compacted restore
changes overwritten-slot updates despite equal measured YMM0/MXCSR. No FPU
stock admission, general fault atomicity, interrupt ownership or isolated opcode
cost follows. The same-history duplicate was already moved in
[`81db7050`](https://github.com/eunomia-bpf/ebpfos/commit/81db7050c5155dec965e94529866b16bb365cc69);
every nonheading donor line is checked in its survivor. LS preserves that merge.

[Entered writer-chain](../../experiments/proto/archive/process-versions/pipe-growth-writer-chain/analysis.md)
and [fresh merging writer](../../experiments/proto/archive/process-versions/pipe-fresh-writer-merge/analysis.md)
are read in full. Their existing resize/wait and reporting lessons already
retain the continuation, slots, byte history, duplicate labels and serial
insertions. Fresh-call success with an older waiter proves no entry restart or
component replacement. The [poll capture](data/px1-pipe-merge-poll-readiness-20261010a.md)
is still awaiting its producer assessment at the source cut. No new trap file
is added for these repetitions.

## Reading and publication boundaries

Fresh reading covers all 82 full parent commit bodies, 28 complete changed
data-analysis bodies, four complete changed idiom documents, 19 complete changed
experiment Markdown bodies, and four complete WK/memory-model history bodies.
P's batch and M2's history are read as complete chronological deltas; the two
older LS-register/link edits are inspected separately. Data INDEX/RETIREMENT
observations use changed inventory/status fields and the full retirement prose;
the large ledgers are not claimed as fresh whole-document reads. Product patches
for source DF, pointer tables, all-writer facts and scalar bounds, plus WK's
gradient reader/audit/test patch, are inspected. Published finite results are
not re-executed and raw payloads are not independently re-audited by LS.

Membership at fixed source is 14,525 history files, 3,687 history Markdown files,
32 idiom files, 8,451 parent commits and 46 design revisions. These are inventory
counts, not this turn's full-reading counts; the design has no new revision in
the interval. The CSV names the fresh and inherited scopes explicitly.

At separate catalog publication `8c849488c88c9f0caa26e94af683b98278fb7db3`, all
1,281 Markdown lesson files are indexed; four CSV companions are excluded from
the lesson count. Must read remains 28. Eight touched lessons pass the six-section
and original-text checks; 177 local document targets/anchors pass. Four historical
raw links retain past coordinates without assuming that retired raw still exists.
The CSV records the four explicit-path lesson commits and the other workstream's
content-preserving merge. Shared uncommitted code/kernel work is left intact.
