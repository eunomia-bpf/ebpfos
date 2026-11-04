# Frame bounds, segment state and transfer review

LS continues the [private progress/future-methods review](2026-10-10-lessons-progress-and-future-methods-followup.md)
from source `4763ec117f9db4aba7e743e42619f03a913c18d0` through
[2288f209dbe7deb251c71462190a3d8d1bf27020](https://github.com/eunomia-bpf/ebpfos/commit/2288f209dbe7deb251c71462190a3d8d1bf27020).
The [adjacent key CSV](2026-10-10-lessons-frames-and-segment-state-followup.csv)
records scope and documentation checks. Raw review observations remain
compressed in `results/lessons-frames-and-segment-state-review-20261010/`.
No compiler, verifier or guest was launched by this lane; these are document
and source readings, not additional executions of the producer experiments.

## Compilation and verification first

One trap receives a separate file: [assembly frame bounds need caller/path
and PHI correlations](../lessons/assembly-frame-bounds-need-path-and-phi-correlations.md).
The complete compiler/control patch and [P report/counts](../../experiments/p-asm-files/BATCH.md)
retain one caller-qualified SHA-NI definition without assigning its range to
the independent entry. Overrun, changed-phase and stale-iteration controls
still refuse. Eight literal-length contexts match 1,024 native/BPF guest pairs;
the actual source definition reaches BPF stack rejection, and its C caller
reaches unsupported stack arguments. A frame proof does not establish source
closure admission. The [loop-range lesson](../lessons/loop-scalar-range.md)
now points to the separate correlation problem.

The completed [jump-threading lesson](../lessons/jump-threading-needs-analysis-proxies.md)
retains the initial missing-analysis-proxy crash, repaired standalone
pipeline and zero frame gain. That diagnostic did not become a product pass.
[P's retained report and CSV](../../experiments/p-asm-files/BATCH.md) distinguish
this host failure from the separate bounded guest comparison.

Two completed machine-state files cover [selector equality versus hidden
bases](../lessons/fs-selector-equality-does-not-preserve-hidden-base.md) and
[exception-type-dependent FS recovery](../lessons/fs-selector-fault-recovery-changes-hidden-base.md).
Native KVM controls discriminate nonzero bases and opposite restoration
orders, then ordinary versus clear-FS recovery of the same instruction.
They establish neither compiled BPF lowering nor scheduler/NMI behavior.
The additional completed [inline MSR exception-record lesson](../lessons/inline-msr-reads-add-exception-records.md)
explains the failed two-entry host audit after the successful 512-call guest:
inline observations add two records, and repairing the auditor needs no rerun.
[Selector/base producer](../../experiments/proto/archive/native-abi/fs-selector-base-restore/README.md),
[fault-recovery producer and key CSV](../../experiments/proto/archive/native-abi/fs-selector-fault-recovery/README.md).

## Components, switching and measurement

The completed [pipe-transfer lesson](../lessons/px1-splice-operations-transfer.md)
separates full-buffer moves without reference callbacks from splits that leave
two stored bindings. Source-only handling and grace leave future destination
calls to old methods. All code remains resident and edits are sequential;
these 72 native cases do not implement concurrent compiled retirement.
The [analysis and 77-row CSV](../../experiments/proto/archive/process-versions/splice-operations-transfer/analysis.md)
also retain the initial client build failure with no guest and one exact
console insertion. The existing [build-warning lesson](../lessons/kbuild-misleading-switch-break.md)
already owns that recurrence; it gets no duplicate file.

Completed [argument-swap work](../lessons/px2-argument-swap-keeps-private-step-work.md)
and [argument-order cycle](../lessons/px2-resident-jit-timing-spread.md#px2-argument-order-cycles-vary-with-work)
files retain physical signatures, code, frames, matching stock counters and
workload-dependent cycle signs. Equal counters predict neither equal paths
nor execution cost. Forty-visit failed prefixes are not eventual-work
measurements; timed final snapshots do not observe every replay. The
[argument producer](../../experiments/proto/archive/loops/bpf-private-continuation-argument-order/README.md)
and [cycle producer](../../experiments/proto/archive/loops/bpf-private-continuation-argument-cycles/README.md)
retain actual identities, budgets, controls and every sample.

The related [stock-load/count lesson](../lessons/new-stock-loads-versus-changed-objects.md)
adds the current-source [compiler checkpoint](wk-runs/wk-20261010T162136Z-compiler-checkpoint.md).
Its 32 original compile gains have no losses; six changed artifacts and eleven
new auxiliaries prevent one-rule attribution. The 1,737.819-second cache clock
excludes admission and publication. Stock loads are pending at this source
boundary, so canonical 13,932/2,904/2,696 counts remain separate. No entry,
memory-model arm or BusyBox execution follows.

## Reading boundary and prior eras

All 49 full parent commit bodies in the named delta and 19 changed data
analyses, 209 blank-separated paragraphs, were read. Seven producer documents
were read completely: two FS READMEs, argument-order and cycle READMEs, splice
README/analysis and the WK compiler checkpoint. The complete scoped assembly
compiler/test/fixture patch and chronological changes in H1/H2 reading records,
H1/current problem records and M2 were read separately. The earlier review's
own publication is inherited rather than counted as a fresh primary reading.
Large unchanged chronological registers are not claimed reread. Membership
and selected summary/CSV observations are not a fresh instruction-level audit
of every producer binary or a full rereading of the 21,320-row WK table.

Source inventory contains 13,875 history files, 3,603 Markdown files and 32
idiom files. Parent history contains 8,047 commits, including 4,989 dated
October 6 onward; design history contains 45 revisions. Design, AGENTS and
idioms have no delta change. These counts describe membership. Complete
project reading follows the predecessor chain, [H1's register](before-2026-10-reading.md)
and [H2's register](2026-10-01-to-06-reading.md), including stopped lanes and
earlier unrelated-workload mappings. H1's later ABI/report qualifications
remain in their existing short files; H2's availability corrections add no
execution. Their histories are not reassigned to this lane. Saved numeric
schema recovery and read-view/sequence retirement in M2 add no guest result
or missing raw reconstruction. [M2 record](2026-10-10-m2-busybox-set-rounds.md).

Publication membership is frozen separately at
[a8700d028](https://github.com/eunomia-bpf/ebpfos/commit/a8700d0284141e6ca1899066ada6c7c02e941a74).
Seven index additions are individual hand edits: the new assembly-frame file
and six missing lines. Three later bodies were read only for indexing:
[moved-page append](../lessons/px1-moved-pipe-page-append.md),
[window-order reversal](../lessons/px2-resident-jit-timing-spread.md#px2-window-reversal-does-not-select-argument-order)
and [TSC_AUX initialization](../lessons/tsc-aux-label-needs-cpu-initialization-contract.md).
Their producer runs remain outside this source audit. Concurrent later files
stay outside this publication membership check; no index generator is used.

## Checks and retained data

One publication recurrence occurred after the technical review: the LS status
commit [39a2d17ad](https://github.com/eunomia-bpf/ebpfos/commit/39a2d17ad)
also captured M2's concurrent row. The ownership assertion failed correctly,
but the outer shell continued to its dependent commit command. The existing
[shared-checkout lesson](../../docs/lessons/shared-checkout-commits.md) records this
third related update, alongside the two technical updates above. M2's text
is preserved without claiming that LS audited its later maintenance. The
corrected operation couples the ownership assertion to the helper through
checked Python control flow; failure stops before staging/commit. The retained
incident record includes the actual mixed diff. No reset, history rewrite or
foreign worktree overwrite was used.

The key CSV records complete sections/dates/evidence for reviewed structures,
unique index summaries and surviving source/publication membership, local
links/anchors and actual historical Git targets. Removed documents and missing
historical raw stay distinct from live files. Foreign dirty documents are
checked at the publication snapshot where available and are not overwritten.
These host documentation checks establish no compiler semantics, stock
admission, execution or switching proof.

Compressed raw retains membership, full delta bodies, changed data analyses,
primary/patch scope, later index-only readings and actual validation results.
This analysis and its CSV are pushed before any possible retirement; this lane
deletes no raw and copies no canonical IR/BTF/image. [AGENTS.md Execution
evidence](../../AGENTS.md) owns retention and honest execution attribution.
