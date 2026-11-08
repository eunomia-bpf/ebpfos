# Checked stores and core-cut lesson review, 2026-10-10

This continues the [callback/wait-boundary review](2026-10-10-lessons-callbacks-and-wait-boundaries-followup.md)
from `4f47def87df595431d56d6da4ada9bc77ec5ae58` through fixed source
`e155f9f0a011561b62ff64093470e6dbc8451b98`. Five existing lessons gain dated
evidence, trade-offs or complete sections. No new lesson file is added; native
follow-ups remain in their producer's existing lessons. The adjacent
[92-row CSV](2026-10-10-lessons-checked-stores-and-core-cuts-followup.csv),
15,539 bytes, records the reading scope and key observations.

All 32 parent commit bodies and 11 changed data-analysis bodies were read.
Sixteen primary documents were read whole: four idioms, four history reports,
four prototype documents and four current assessments/instructions. M2 history
and implementation were read as full chronological deltas. INDEX received a
changed name/size/status projection, not a whole-ledger or raw re-audit. Kernel
`094d11884`'s body and complete seven-file patch, and the libbpf field binder
and controls, were read. Design is unchanged; its current body was reread.
Earlier stopped-lane, H1/H2, design-revision and LS coverage remains inherited
through the linked predecessor chain.

At this source history contains 14,653 paths, including 3,707 Markdown files;
the parent contains 8,528 commits and design has 46 revisions. These are
membership counts, not fresh whole-body readings. The interval changes 136
paths. Later producer and image outcomes are excluded from this source review.

Current compiler/verifier work comes first:

- [Typed memory model](../lessons/typed-memory-model.md): the generic rule lands
  with 12 admissions, 38 rejections and two unmeasured prerequisites in the
  separate fixture KVM matrix. The unsafe eleven-instruction RCU publication
  never executes. Direct and parent-walk variants now reject because an
  ordinary destination field would erase modeled lifetime. Read and checked
  insertion each match 64 separate native cases; canonical list/tree barriers,
  construction/publication and shared non-null promotions remain open.
  [Landing assessment and CSVs](../archive/experiments/u-imports/typed-store-landing-20261010.md).
- [Field authority before verification](../lessons/field-write-authority-after-verification.md):
  named write rows bind to final function records before loading. Eight host
  controls check owner association; the KVM unrelated-global authority negative
  rejects. Field permission remains separate from stored type, nullability and
  lifetime. These checks do not prove the whole-image source census or supply
  a WK admission gain. [Binder and contract](../../tools/componentizer/idioms/field_authority.h),
  [assessment](../archive/experiments/u-imports/typed-store-landing-20261010.md).
- [Assignment-tracked storage](../lessons/assignment-markers-describe-stack-storage.md):
  the existing short record now has all six sections. Exact complete-allocation
  assignment markers can recover source layout; fragments and adjusted
  addresses cannot invent bounds. Its historical native/BPF comparison and
  old-type-pass refusal remain bounded, with no new current Linux admission.
  [Durable recovery](data/v-pointer-joins-20261009.tar.gz.md).
- [Outlining and proof work](../lessons/px2-cold-outlining-proof-work.md):
  nineteen stock loads admit three scalar globals but gain no admission for
  four actual Linux bodies. Unrolling a proven small allocation loop reduces
  work 323,447 to 81,955 and states 3,854 to 907, while the outer 8,193-jump
  stop remains. Full boundary transport needs pointer/context facts in addition
  to static scalar bytes. No entry executes or runtime speed is measured.
  [Actual-core analysis and CSVs](../../experiments/proto/archive/loops/core-verifier-loop-cuts/analysis.md).
- [Interrupted build products](../lessons/interrupted-build-intermediates.md):
  preserving the exact unfinished attempt and resuming the same committed
  Kbuild output avoids discarding useful work. A detached live process proves
  launch, not image completion. No exit record or process-specific evidence
  establishes why the first build disappeared; cumulative `oom_kill=11` is
  insufficient. [Recovery/CSV](wk-runs/wk-typed-store-image-094d11884-recovery.md).

The clean product-image build excludes private test-fixture changes without
overwriting the shared kernel checkout. Its conditional sole-controller
handoff freezes a completed stock arm and recompiles against new image-local
BTF. At this source it is still building, with no transition request or L1
verdict. Host controls and U's separate fixture guests cannot fill that missing
whole-image result. The completed headline remains 13,964 compiled / 2,910
admitted / 2,699 closed. [Preparation/CSV](wk-runs/wk-typed-store-image-094d11884.md),
[handoff/CSV](wk-runs/wk-20261010-typed-store-handoff.md),
[WK status](../../experiments/wk-whole-kernel/STATUS.md).

The [sentinel archive](data/v-record-sentinel-20261010.tar.gz.md) resolves its
earlier active snapshot: `regs_query_register_offset` gains independent stock
verification while real `strcmp` still rejects. The corrected generic reader
matches 4,096 KVM pairs; the original wrong-name/unrolled control retains its
failed invocation. That is neither execution of the Linux lookup nor complete
closure or WK credit. Its existing [sentinel lesson](../lessons/immutable-record-sentinel-predicates.md)
already retains these recurrences.

Native and older-workload records follow those current obligations. The
[equal-image address control](../../experiments/proto/archive/native-abi/xsaveopt-address-copies/analysis.md)
fully publishes 384 pairs: equal bytes do not remove optimized-save address
history. The producer extends the existing [save-history lesson](../lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
The [exit-release snapshot](data/px1-user-join-exit-release-20261010a.md)
records user join and a first RCU grace period completing before an entered
non-RCU release callback returns; final producer assessment is still pending
at the fixed source. Its completion boundary belongs to the existing
[join lesson](../lessons/px1-user-thread-join-kernel-exit.md), with no actual
code-retirement result inferred here. The [private-helper preparation](data/sc-private-callback-helper-20261010.md)
has no terminal query result; intended source statements are not output.

Historical [preemption binding](data/lk-preempt-binding-20261005.tar.gz.md)
preserves source storage classification but only a synthetic return-7 guest
control; the real component refuses its export contract. Its incomplete setup
log is not an inferred failure. [Fault-store recovery](data/p-stores-20261009.tar.gz.md)
preserves matching valid-destination cases, with fault recovery and concurrent
ordering untested. Repeated cohorts add no independent coverage. Existing
producer lessons retain those traps; the removed native routes remain removed.
[M2 handoff](2026-10-10-m2-busybox-set-rounds.md#pointer-join-retirement-and-store-record-preparation--2026-10-10-1905-utc)
records raw retirement and the shared-index refresh repair. LS deletes no raw.

All five edited lessons have six sections and retain every original nonheading
line. Ninety-seven local document paths/anchors were checked. At the separate
publication inventory all 1,283 lesson files are indexed and Must read has 28
entries. Two verified explicit-path lesson steps are pushed: `1ab4bf394` and
`59a967bfa`. The index is edited by hand and no generator is restored. This is
documentation work: no new results directory, canonical copy, compiler or
guest run, raw deletion, soundness proof or all-eBPF boot/BusyBox claim.


A final full-commit whitespace check detected the CSV writer's CRLF line
endings after publication. The correction normalizes only record endings to
LF; a parsed-record comparison retains all 92 observations and every field.
This documentation check supplies no additional compiler or guest result.
