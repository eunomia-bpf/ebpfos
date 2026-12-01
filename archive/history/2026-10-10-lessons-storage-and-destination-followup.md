# Physical storage, destination safety and completed batch review

LS continues the [extraction and state review](2026-10-10-lessons-extraction-and-state-followup.md)
from `5130ffb45510a3beaf1c2a2108cb90192a710625` through fixed source
[abdcca4ad3de23ba57ebba55ebf1e982b729a0bd](https://github.com/eunomia-bpf/ebpfos/commit/abdcca4ad3de23ba57ebba55ebf1e982b729a0bd).
The [adjacent CSV](2026-10-10-lessons-storage-and-destination-followup.csv)
records scope, observations and documentation checks. No compiler, verifier or
guest ran in this review; execution evidence belongs to the cited producers.
LS created no results directory, copied no canonical input and deleted no raw.

## Current compiler and verification work

Existing lessons gain the missing trade-offs rather than another file:

- [Hidden aggregate results](../lessons/native-sret-is-still-an-aggregate-result.md)
  distinguishes physical SRet output extent from logical source parameters.
  The [RTC driver repair/CSV](wk-runs/wk-20261010T162136Z-driver-sret-storage.md)
  changes private output storage from one to 36 bytes, retaining all 1,096
  Linux instruction bytes. Both real globals then admit in stock KVM;
  neither executes and the frozen full batch receives no extra credit.
- [Local source effects](../lessons/read-only-merge-local-effects.md) covers
  private helpers and bounded indexed storage as the same confinement problem.
  [Private writers](../archive/experiments/sc-static-calls/PRIVATE-WRITER-EFFECTS-20261010.md)
  reclassify 324 stores; the [indexed continuation](../archive/experiments/sc-static-calls/PRIVATE-INDEXED-EFFECTS-20261010.md)
  reclassifies another 204 of the same 604, leaving 72 unresolved. Source
  bodies remain identical; callback sets stay open and there is no guest gain.
- [Linker storage](../lessons/linker-address-versus-storage.md) separates exact
  existing-object aliases from numeric boundaries, duplicated mutable state
  and invented pointer authority. The [jiffies report/CSVs](../../experiments/v-verifier/LINKER-DATA-ALIASES-20261010.md)
  retains two scoped admissions and 4,096 actual source comparisons in separate
  native/BPF guests, alongside earlier open/build/driver failures.
- [Caller work exhaustion](../lessons/px2-global-record-pointer-caller-exhausts-work.md)
  records the [live-result caller](../../experiments/v-verifier/LIVE-RESULT-CALLERS-20261010.md)
  reaching the unchanged jump limit after its ABI barrier clears. Executable
  bytes stay equal; BTF differs. No caller admission or execution follows.
- [The memory model](../lessons/typed-memory-model.md) integrates the
  [strict-destination retry/CSV](../archive/experiments/u-imports/typed-store-nullable-destination-20261010.md)
  published in [e2039bcf8](https://github.com/eunomia-bpf/ebpfos/commit/e2039bcf8).
  Twelve admissions and 36 rejections preserve the corrected NULL-destination
  refusal; explicitly checked insertion and two-level reads separately match
  64/64. Canonical LRU loses its earlier admission; unresolved hlist prerequisites
  are not verdicts. General image-wide facts and construction/publication remain
  unfinished, and the diagnostic private fixture must not become L1.

The [partial-checkpoint lesson](../lessons/partial-stock-cohort-scope.md) now
leads with the completed [162136 result/CSV](wk-runs/wk-20261010T162136Z.md):
13,964 compiled / 2,910 own-body admitted / 2,699 closure-complete of 20,965
originals, net +32/+6/+3 against [132432](wk-runs/wk-20261010T132432Z.md).
Its selected 32 compilation gains yield only one selected admission and
closure; that selection cannot explain all full-run changes or detect losses
among previously compiled bodies. Multiple artifacts changed. The
6,571.791795-second pre-report clock excludes reporting/audit/publication;
132432's 1,520.383-second single-plugin replay is a different measurement.
Entries were loaded but never executed; eBPF boot and BusyBox remain untested.

## Native controls and repeated preparation traps

Six short existing records now have explicit problem, dated evidence, root
cause, alternatives, decision/rule, early detection and related lessons:
[sleeping pipe resize](../lessons/px1-sleeping-pipe-ring-resize.md),
[capacity restoration](../lessons/px1-pipe-growth-restore.md),
[XRSTOR header selection](../lessons/xrstor-selection-keeps-header-and-mxcsr-obligations.md),
[XRSTOR source mapping](../lessons/xrstor-absent-state-does-not-shorten-mapped-footprint.md),
[XRSTOR fault addresses](../lessons/xrstor-fault-address-is-not-first-unmapped-byte.md)
and [zero-mask XSAVE](../lessons/xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory).
All original text remains. Native entered-call progress, byte history,
standard/compacted headers, measured fault status and limited FPU restoration
remain separate obligations. These controls supply no compiled replacement,
general fault atomicity, stock admission or performance proof.

The pipe observer's retained writer reference extends the existing
[writer-file lifetime lesson](../lessons/px1-sleeping-pipe-views.md). Its timeout
has no case rows; the ownership-cycle explanation is source-derived. Releasing
the observer's writer after joining fixes observation without changing Linux.
Native frame and completion-token failures retain their separate existing
lessons, rather than being interpreted as pipe failures.

The missing `bpf_reg_state::off` records describe the same pinned-API mistake.
The complete `pinned-verifier-register-offset-api.md` content moves into
[version-specific register layout](../lessons/verifier-register-layout-is-version-specific.md),
which also retains the original preparation snapshot. Three incoming Markdown
references are retargeted and two catalog lines become one by hand. The CSV
retains both original paths, word counts and merge commit. No content is lost.
Other timing recurrences stay in the already consolidated
[loaded-copy timing lesson](../lessons/px2-resident-jit-timing-spread.md).
The [extract-volume lesson](../lessons/repeated-diagnostic-extract-growth.md)
also retains the warmup export's failed size assertion and removal of repeated
constant fields, without dropping any measured window or rerunning the guest.

## Reading and publication scope

All 182 full parent commit bodies in the delta and all 55 changed data-analysis
bodies were read. All 32 changed experiment Markdown documents other than
P's batch were read completely; P's chronological batch delta was read separately.
Seven WK history reports and the memory-model idiom were also read completely.
Older retained rows in status documents are historical, not a replacement for
the completed WK report. Selected complete patch paths cover the SRet driver/control,
indexed-effect analysis and linker alias preparation/component-link changes.
The design, test README and P batch chronological deltas were read. Large
CSV tables and binaries were not freshly audited by eye.

Source membership has 14,378 history files, 3,668 history Markdown files,
32 idiom files, 8,369 parent commits and 46 design revisions. Those are
membership counts, not fresh readings of every file. Older whole-history
coverage remains with [H1](before-2026-10-reading.md),
[H2](2026-10-01-to-06-reading.md) and the predecessor LS chain. A combined
display of H1/H2 register deltas was clipped and is not counted as a complete
reading; those lanes' final reviews remain their own evidence. Later live
additions in touched lessons are preserved, without extending this fixed
source audit to their entire producer histories.

At publication snapshot `4de200e65c278df7a44d251f67bf795d62555456`, the catalog
has 1,279 distinct lesson targets, all present; four CSV companions are not
lesson files. The Must read list stays at 28 entries. Local paths and anchors
in touched lessons are checked separately from the catalog. No new lesson or
index generator was created.

One audit bookkeeping race is retained with the
[shared-checkout lesson](../../docs/dev/lessons/shared-checkout-commits.md): a post-helper
`rev-parse HEAD` captured concurrent data commit `4c9ce0b13` instead of LS's
actual `e56eec92f`. The former is the latter's direct child. The uncommitted
audit label was corrected before report publication; no foreign file was
committed by that lesson step. The CSV distinguishes both hashes.

Small explicit-path commits are pushed after documentation checks. This
report and its CSV preserve the review's scope without a new product check,
identity gate, verifier exception or runtime route. The fixed source boundary
is distinct from the final documentation publication boundary.
