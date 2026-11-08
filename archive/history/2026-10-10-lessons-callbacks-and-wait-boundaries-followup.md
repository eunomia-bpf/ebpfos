# Local callback and wait-boundary lesson review, 2026-10-10

This continues the [source-facts review](2026-10-10-lessons-source-facts-and-save-effects-followup.md)
from `5f221e8d773d16971e42d443d72db404e5868c7f` through fixed source
`4f47def87df595431d56d6da4ada9bc77ec5ae58`. Five existing lessons gain dated
evidence or design trade-offs; no new lesson or duplicate file is introduced.
The [107-row key CSV](2026-10-10-lessons-callbacks-and-wait-boundaries-followup.csv)
(18,700 bytes) records reading scope, source observations and publication checks.

All 45 parent commit bodies and all 17 changed data-analysis bodies in this
interval were read. Fourteen primary bodies were read whole: two WK history
reports and twelve experiment documents, including the completed pipe and
optimized-save controls and SC's local-record assessment. M2 history,
CORE/STATUS, implementation and P's assembly batch were read as chronological
deltas against inherited full readings. The data retirement delta was read;
INDEX received a changed name/size/status projection, not another whole-ledger
or raw audit. The C++ local-record specialization patch and its controls were
read. No idiom or design change occurs in this interval. Earlier H1/H2 and LS
history, stopped-workload and design-revision coverage remains in the
[preceding review chain](2026-10-10-lessons-source-facts-and-save-effects-followup.md).

At the fixed source, history has 14,609 paths, including 3,697 Markdown files;
the parent has 8,496 commits and design has 46 revisions. These are membership
counts, not claims that every body was freshly reread in this continuation.
The interval contains 169 changed paths. Later concurrent source and guest
outcomes remain outside this review.

The current compiler and verifier lessons are:

- [Closed callback sets](../lessons/module-local-callback-closure.md): private
  typed local-record transport can expose supplied values through inlining and
  store forwarding. Four sorting callers lose helper dependencies in the host
  query; public inputs remain open. Prototype, writing-callee and interface
  controls constrain the optimization. WK admission and KVM comparison remain
  pending. [SC assessment/CSV](../archive/experiments/sc-static-calls/LOCAL-CALLBACK-RECORDS-20261010.md).
- [Selected stock scope](../lessons/partial-stock-cohort-scope.md): three selected
  original bodies admit, recovering two selected admissions and closures with
  one fresh KVM load and two exact verdict reuses. Four global success records
  are three distinct bodies. The 43.624328-second selected window excludes the
  parent compilation and cannot replace a full-image result.
  [WK assessment/CSV](wk-runs/wk-20261010T181917Z-early-ready-stock.md).
- [Failure causes and source reach](../lessons/failure-cause-clustering.md):
  unchanged 13,964 compiled originals coexist with four changed first failures
  and a new graph edge raising `memremap` reach from 15 to 8,974 overlapping
  compiled roots. Source-graph completeness and ranking movement supply no
  compilation or admission gain. The 1,512.989-second compiler clock excludes
  stock loads and final publication. [Checkpoint/CSV](wk-runs/wk-20261010T181917Z-compiler-checkpoint.md).

The native OS controls extend existing traps after those current compilation
and measurement records:

- [Pipe readiness](../lessons/px1-pipe-poll-slot-readiness.md) retains immediate
  polling and sleeping-consumer histories in one file. Slot readiness, append
  progress and writer notification remain distinct; changing one predicate
  would change Linux's measured masks or continuations.
  [Immediate assessment/CSV](../../experiments/proto/archive/process-versions/pipe-merge-poll-readiness/analysis.md),
  [sleeping assessment/CSV](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md).
- [User join and kernel exit](../lessons/px1-user-thread-join-kernel-exit.md)
  retains the separate completion and exit boundaries, with source ordering,
  sampled-field limitations and retirement trade-offs. Four post-join `on_cpu`
  samples are not instruction traces or proof that the returned poll runs.
  [Assessment/CSV](../../experiments/proto/archive/process-versions/pipe-poll-merge-wait/analysis.md).

Producer additions to the existing [optimized-save history lesson](../lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history)
already preserve header edits and partial-mask restores. Their whole primary
assessments were reviewed: present bits do not establish refreshed payload,
and restore selection affects subsequent component writes. These controls
provide no product lowering, stock admission, larger-layout conversion or
isolated opcode cost. [Header assessment/CSV](../../experiments/proto/archive/native-abi/xsaveopt-header-edits/analysis.md),
[partial-mask assessment/CSV](../../experiments/proto/archive/native-abi/xsaveopt-partial-restore/analysis.md).
A later committed address-copy paragraph changed that file during editing;
the baseline assertion stopped the dependent edit. It was preserved, inspected
only for ownership, and excluded from this fixed-source experiment review.

Historical recovery remains bounded. The [call-ABI archive](data/p-call-abi-20261008.tar.gz.md)
separates host success from a failed final BPF guest; repeated
[indirect-output cases](data/p-indirect-outputs-20261008.tar.gz.md) are not added
coverage. The [parameter-debug recovery](data/lk-parameter-debug-20261005.tar.gz.md)
preserves optional-BTF fallback separately from accurate callable inventory
and execution through a retired route. Existing producer lessons retain these
recurrences. [M2's retirement handoff](2026-10-10-m2-busybox-set-rounds.md#call-abi-and-indirect-output-raw-retired--2026-10-10-1854-utc)
records publication before deletion; LS deletes no raw.

At this boundary [typed-store landing](data/u-typed-store-landing-20261010.md)
has an earlier guest baseline and newly ready host image, without terminal
new-rule guest assessment. The [sentinel candidate](data/v-record-sentinel-20261010.md)
retains actual-source stock failures and a synthetic admission followed by
`MISSING_GLOBAL_ROOT`; it supplies no paired BPF execution. Later completion
must not be inferred from preparation, a host image marker or QEMU's return.

The five edited lessons have all six required sections and retain every
original nonheading line. Eighty-eight local document paths/anchors were
checked. At the separate publication inventory, 1,283 lesson files all have
index targets and Must read has 28 entries. The index is edited by hand;
no helper regenerates it. Two verified explicit-path lesson steps were pushed:
`4e76f645a` and `74a135de8`. This review runs documentation checks only: no new
results directory, canonical copy, compiler/verifier/guest execution, raw
deletion, safety proof or boot/BusyBox claim.
