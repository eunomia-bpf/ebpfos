# Private progress, future methods and saved-evidence review

LS continues the [binding/replay review](2026-10-10-lessons-bindings-and-replay-followup.md)
from fixed source `9606dcfe6a813db2c9561a838f885ea1126b9157` through
[4763ec117f9db4aba7e743e42619f03a913c18d0](https://github.com/eunomia-bpf/ebpfos/commit/4763ec117f9db4aba7e743e42619f03a913c18d0).
The [adjacent CSV](2026-10-10-lessons-progress-and-future-methods-followup.csv)
records source membership, complete reading, publication and documentation
checks. Compressed collection/check output remains under
`results/lessons-progress-and-future-methods-review-20261010/`.
LS ran no compiler, stock verifier or KVM guest, copied no canonical
IR/BTF/image and deleted no raw.

Compiler and current runtime findings came first: eight short lesson files
are completed with separate problem, dated evidence, root cause, inferred
trade-offs, current rule, early detection and related lessons. Two existing
lessons are updated. No further distinct trap is invented where another
lesson already records it. Six missing index lines are added individually
by hand; three later publications are read only for indexing. Other workstreams'
entries remain. No Markdown/index helper is introduced or regenerated.

## Findings and limits

The completed [byte-progress](../lessons/px2-byte-progress-does-not-restore-admission.md),
[caller-index](../lessons/px2-caller-index-preserves-cursor-return-admission.md)
and [fifth-sum](../lessons/px2-fifth-sum-argument-keeps-frame-and-admission.md)
lessons retain private fixture admission and complete code/interface costs.
All byte/wide packed forms hit 1,000,001 processed instructions and never
execute. Caller-read index and sum retain one/four/sixteen-visit admissions
and reject forty visits. One-visit index work rises 68,460 to 123,852 despite
fewer states; moving sum leaves total/peak states and frames unchanged while
some work grows. Selected verifier paths are not execution traces; rejected
prefixes estimate no eventual work. Native final comparisons and admitted
BPF snapshots prove no general volatile-effect history, pointer authority,
fault/concurrency/lock/IRQ/RCU safety, product lowering, runtime speed or WK
gain. Each lesson cites its producer report, adjacent extracts and separate
saved-run assessment.

The completed [PTE A/D lesson](../lessons/cleared-pte-bits-do-not-reset-cached-translation.md)
retains 384 native trials: all 192 warm, non-invalidated samples keep both
bits clear, even after real loads/stores. The locally invalidated controls
rearm hardware state; same-value stores leave page bytes unchanged. The
failed print-type build remains separate. The completed
[FS-base lesson](../lessons/fsbase-width-and-canonicality-do-not-grant-pointer-authority.md)
retains 192 native calls: narrow writes lose upper bits, an unmapped
canonical base installs successfully, and noncanonical wide recovery
retains prior state without a traced exception vector. No FS dereference
occurs. Both observations require source-faithful instruction/state order;
neither supplies compiled admission, remote protocol, authority or an
isolated instruction clock. [PTE report/CSV](../../experiments/proto/archive/native-abi/pte-access-dirty-rearm/analysis.md),
[FS report/CSV](../experiments/proto/archive/native-abi/fsbase-width-faults/README.md).

The completed [PTE format-type lesson](../lessons/pte-value-print-format-type.md)
keeps equal-width C types distinct for variadic format checking. The initial
GCC error is a host build failure; the display-only cast changes no PTE
operation, disables no warning and inherits no later KVM execution result.
[Failed-build assessment and diagnostic CSV](data/px3-pte-access-dirty-rearm-20261010-01.md).

The completed [two-queue rebinding lesson](../lessons/px1-tee-operations-rebind.md)
and [descendant lesson](../lessons/px1-tee-descendant-retirement.md) retain
actual stored targets and later native method entries. Editing an original
leaves its duplicate old; editing/draining/closing both known predecessors
still leaves an earlier grandchild old. Each 72-case matrix has 24 old-target
cases and 48 controls selecting new targets; all byte histories match.
Page retention, entered-call grace and future method holders are distinct.
All code stays resident and edits have no concurrent pipe user; no compiled
replacement, concurrent publication, unload, rollback or reclamation proof
follows. Timing windows and watchdog/outliers establish no general pause
bound. [Two-queue analysis/CSV](../../experiments/proto/archive/process-versions/tee-operations-rebind/analysis.md),
[three-queue analysis/CSV](../../experiments/proto/archive/process-versions/tee-descendant-retirement/analysis.md).

The updated [used-function-value dependency lesson](../lessons/used-initializer-code-dependencies.md)
retains the binding-metadata follow-up: actual eight-body inventories add
1,313 edges across three bodies, remove none and change no unresolved-call
or assembly count. Direct collector totals are separate because some
candidates are already present in the inventory. Broad tracepoint targets
remain open; retaining them is not proof that every target can be stored.
Initial `WK_UNITS` selection failure is a host error. Immediate gain is
predicted zero and no KVM run occurs. [SC report/CSV](../archive/experiments/sc-static-calls/BINDING-DEPENDENCIES-20261010.md),
[saved archive/named extracts](data/sc-binding-dependencies-20261010.tar.gz.md).

The updated [generated-input replay lesson](../lessons/frozen-replay-used-live-assembly-catalog.md)
retains U's saved-plugin readback: the deliberately prior `87d2925b…` artifact
lacks the subtraction pass accepted by canonical `fcdfd7aa…`. The completed
replay's `tk_xtime_add` loss is not a current-source regression. Current
`162136` restores the canonical artifact, with its verdict pending at this
source cut; no registration test or KVM run is repeated by the readback.
The completed diagnostic remains 25.34 minutes, net +5 own-body admissions
and one closure loss, separate from canonical coverage and the unmet
few-minute goal. [U diagnosis and artifact CSV](../archive/experiments/u-imports/subtraction-loops-20261010.md).

Already documented recurrences get no duplicate lesson. The complete saved
[WK report-reader comparison/CSV](wk-runs/wk-20261010T155611Z-report-stream-control.md)
retains 21,309 full rows, 14,075 loads and exact named evidence equality.
Peak complete-process RSS falls 5.165 GiB, while the sequential instrumented
clock rises slightly; this supplies no speedup, fresh admission or changed-rule
clock. The [archive-memory lesson](../lessons/archive-audit-retained-whole-decoded-inputs.md)
already records the shared reader and 116 host tests. V's actual time-return
comparison retains 4,224 matching native/BPF pairs and the initial successful
load with zero BPF executions due to the wrong expected name; the
[named-global lesson](../lessons/global-verification-attribution.md) already
records that trap. [Producer time report/CSV](../../experiments/v-verifier/CORE-TIME-RESULT-20261010.md).
Extensionless compressed stage-log selection and an overlapping LK retirement
refresh are already covered by the [compression lesson](../lessons/nested-compressed-table-extraction.md)
and [saved-observation lesson](../lessons/refresh-overwrote-published-observations.md).

## Reading scope

All 77 full parent commit bodies in the named delta and all 24 changed data
analyses, 178 paragraphs, were read. Thirteen primary producer documents
were read completely: SC dependencies, U subtraction, V core time results,
WK report streaming, three progress READMEs, two machine-state READMEs and
both tee READMEs/analyses. The complete dependency-collector/control patch,
H1/H2 chronological changes and M2's 39 added lines were read separately.
The predecessor review preserves its own complete readings; large unchanged
chronological/reading registers and the 1.7-MB M2 predecessor were not reread.

Source membership contains 13,817 history files, 3,590 Markdown files and
32 idiom files. Parent history contains 7,998 commits, including 4,940 dated
October 6 onward. The 45 design revisions and idioms have no delta change.
These are inventory counts, not claims that this continuation read every
historical byte. Complete project coverage follows the earlier review chain,
[H1](before-2026-10-reading.md) and [H2](2026-10-01-to-06-reading.md), including
the stopped workstreams and earlier unrelated-workload mappings. Their detailed
evidence and existing short summaries are preserved; no era is reassigned.

Publication membership is frozen separately at
[a2ff65dc8](https://github.com/eunomia-bpf/ebpfos/commit/a2ff65dc8d8ff95b0b17ff307610a26924c7d40f):
1,258 lesson files, six missing index lines before this edit. The later
selector/base, whole/partial splice-transfer and argument-swap lesson bodies
were read only to place their single index entries; their producer runs are
outside the fixed source and are not newly audited here. Later concurrent
publications remain outside this membership check.

## Documentation checks and retention

The adjacent CSV records complete-structure/date/evidence checks, unique
one-line summaries and surviving source/publication index membership, local
links/anchors and historical Git targets. Historical removed documents and
raw availability stay separate from current files. Foreign dirty documents
are checked at the named publication source when available; their work is
not overwritten. These are host documentation checks, not product safety
gates, semantic proofs, compiler tests or guest execution.

Compressed raw retains source membership, full delta bodies, selected data
analyses, primary reading/patch scope, later index-only reading and actual
checks. Its small adjacent CSV is published with this analysis before any
possible retirement; this workstream deletes no raw. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns that rule. Typed-store rollout remains held; no boot/BusyBox or
replacement progress follows from this documentation work.
