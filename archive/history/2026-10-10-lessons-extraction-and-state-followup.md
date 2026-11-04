# Extraction, registration and control-state review

LS continues the [physical ABI and live-state review](2026-10-10-lessons-physical-abi-and-live-state-followup.md)
from source `60ba6245403cd2a1b9049c9210621e55051517f6` through
[5130ffb45510a3beaf1c2a2108cb90192a710625](https://github.com/eunomia-bpf/ebpfos/commit/5130ffb45510a3beaf1c2a2108cb90192a710625).
The [adjacent key CSV](2026-10-10-lessons-extraction-and-state-followup.csv)
records reading scope and documentation checks. Compressed review observations
remain in `results/lessons-extraction-and-state-review-20261010/`. This lane
launched no compiler, verifier or guest; cited executions belong to the
producer experiments. The two explicitly named later occupied-pipe documents
below supplement this fixed source audit without extending it to all later work.

## Compilation and verification first

One new file records [registration object pairs versus closed callback sets](../lessons/registration-object-pairs-are-not-closed-targets.md).
The [SC report/CSV](../../experiments/sc-static-calls/REGISTRATION-PAIRS-20261010.md)
retains 289 initialized descriptor/tracepoint pairs at four registration sites,
each initially carrying a 206-function unpartitioned probe domain. Source
projection improves known pairing while public inputs, mutable writers and
unknown residuals keep every binding incomplete. Eleven host variants pass;
forced selection still refuses. Erased slots supply values without callable
field prototypes or pointer authority. No KVM, new image discovery round or
admission gain follows. The related [frozen-header lesson](../../docs/lessons/frozen-compiler-header-layout.md)
moves the SC recurrence under dated evidence and preserves its unresolved
transient header failure, matching later header and successful retry.

Two updated files retain the [memory-bit address counterexample](../lessons/bit-index-address-versus-base-operand.md)
and [multivariate sample limits](../lessons/multivariate-input-sampling.md).
The [single-word control/CSVs](../../experiments/v-verifier/SINGLE-WORD-BOUNDS-CONTROL-20261010.md)
records actual stock rejection and candidate admission with unchanged limits,
plus 4,096 separate native/BPF pairs over bits 0–63 and varied scalar state.
All results match an independent formula. That restriction omits defined
neighboring-word memory BTQ accesses, so the candidate is withdrawn with zero
WK credit. Reusable diagnostic state initialization and exact empty barriers
are retained; independent scalar admission is not source-equivalence evidence.

Completed [XGETBV](../lessons/xgetbv-needs-control-state-and-index-specific-semantics.md)
and [XSETBV](../lessons/xsetbv-masks-have-dependencies-and-read-write-asymmetry.md)
files now state their design alternatives and early controls. Their
[read producer](../../experiments/proto/archive/native-abi/xgetbv-control-state/README.md) records
256 native calls, distinguishing enabled and in-use state and changed exception
classes when OS support is disabled. The [write producer](../../experiments/proto/archive/native-abi/xsetbv-feature-dependencies/README.md)
records 224 calls, including supported subsets that violate dependencies and
a readable but unwritable index. Both preserve actual restoration and Linux
recovery effects. Neither establishes a KOperation proof, compiled BPF
admission, NMI/FPU ownership protocol or boot handoff.

## Components, switching and measurement

The completed [pipe ring/cache lesson](../lessons/px1-pipe-ring-resize-preserves-cache.md)
keeps 48 native empty-ring cases, 60 replacements and two cached pages with
one-slot capacity. The [producer README](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/README.md)
and [analysis/CSV](../../experiments/proto/archive/process-versions/pipe-ring-resize-cache/analysis.md)
retain complete histories, live identities without added page references,
serial repair and the original embedded-CRLF publication failure. Parent
cache fields and the child array require separate ownership treatment.

Two additional completed files cover [occupied-pipe rollback](../lessons/px1-pipe-shrink-rollback.md)
and [case input/snapshot naming](../lessons/case-input-snapshot-name-collision.md).
These are supplemental readings of the later
[81edbafc producer](https://github.com/eunomia-bpf/ebpfos/commit/81edbafce69de7bb09b1d7f15fd296c1cc198a4c),
its complete [README](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/README.md)
and [analysis/CSV](../../experiments/proto/archive/process-versions/pipe-ring-shrink-rejection/analysis.md).
Two native runs total 96 cases: rejected shrink preserves observed queue/cache
and accounting state; successful copying retains pages and stored methods.
The first run's duplicate input/snapshot label produced a strict host-reader
failure and a separate data-reader overwrite. Ordered schema recovery retains
both original values; the second guest tests only the renamed writer.
Before/after snapshots do not observe internal provisional charges, and
resident methods plus grace do not establish compiled migration or retirement.

During LS preparation, DA's
[b215bde3 consolidation](https://github.com/eunomia-bpf/ebpfos/commit/b215bde3d912deefd2dbde7dc4c494b4244b58ee)
removed `duplicate-log-keys-overwrite-inputs.md` in favor of the surviving
case-input/snapshot file. LS preserves that consolidation and repairs its
new related link instead of restoring a duplicate. The original compressed
writer and corrected live writer print loops were read as excerpts, not
whole sources. The fixed-source first-run assessment remains distinguishable
from the later two-run producer. LS deletes no lesson or raw artifact.

Completed [shared-map timing](../lessons/px2-resident-jit-timing-spread.md#px2-shared-data-does-not-remove-load-variation)
and [retained-load phase timing](../lessons/px2-resident-jit-timing-spread.md#px2-retained-load-ranking-across-phases)
files preserve map IDs, stock work, JIT bytes, actual placement and descriptive
quartiles. The [shared-map producer](../../experiments/proto/archive/loops/bpf-private-continuation-shared-map-loads/README.md)
keeps recurrence code identical while argument rankings vary between copies.
The [two-phase producer](../../experiments/proto/archive/loops/bpf-private-continuation-timing-phases/README.md)
keeps all forty loads/map alive and preserves sampled BPF signs in a second
sweep, while fixed native timing slots still vary. Neither isolates one CPU
mechanism or selects a general compiler argument order. Final snapshots do not
observe every replay, source fault or concurrent Linux effect history.

## Infrastructure and scope

The updated [sharded-extraction lesson](../lessons/sharded-extraction-range-amplification.md)
retains the global-range/shard-order mismatch and actual host control. The
[extraction report/CSV](wk-runs/wk-20261010T162136Z-extraction-window.md)
records 305 readers, complete 21,320-unit/graph equality and zero lowering,
codegen or KVM calls. Larger bounded ranges reduce repeated parsing while
raising individual reader RSS. Its 515.217388-second phase sum is extraction,
not full changed-rule timing. CSV publication and generated-unit retirement
remain separate observed steps; the existing CSV lesson owns the recurrence.

The fifth related update, [selected stock scope](../lessons/partial-stock-cohort-scope.md),
retains [seven early objects and CSV](wk-runs/wk-20261010T162136Z-early-gains.md):
zero named successes, two named rejections and five unmeasured bodies. Real
dependencies and an entry limit remain failures rather than placeholders.
The active named-check section controls attribution when a callee appears in
the diagnostic. Its 12.605516-second selected phase excludes the whole image;
25 compilation gains were unprepared at selection. Complete counts and the
25.34-minute single-plugin clock remain separate. The headerless-reader
failure happened before any KVM call.

All 73 full parent commit bodies in the named delta and 24 changed data
analyses, 184 nonempty blank-separated paragraphs, were read. Ten primary
documents were read completely: V/SC reports, the two WK reports, XGETBV and
XSETBV READMEs, empty-ring README/analysis and shared-map/phase READMEs. The
two supplemental occupied-ring documents and two full commit bodies are
counted separately. Ten complete scoped V/WK/SC code/test/document patch paths
and six chronological delta paths were read. Clipped H1/H2 displays were
recovered at their omitted ranges before counting them. The retirement delta
was read; INDEX catalog changes were retained and checked mechanically for
membership/references, not freshly read row by row. Large CSV/binary tables
were not freshly audited by eye. Previous LS publications are inherited.

Source membership contains 14,077 history files, 3,629 history Markdown files,
32 idiom files, 8,187 parent commits, 5,129 commits dated October 6 onward and
45 design revisions. Design, AGENTS and idioms have no source delta. These
counts describe membership, not fresh whole-document readings. Complete older
coverage follows the predecessor chain, [H1's register](before-2026-10-reading.md)
and [H2's register](2026-10-01-to-06-reading.md), including stopped lanes and
short earlier-workload files. Later H1 source-contract qualifications and H2
import/signature recovery remain their own evidence, not LS guest execution.
[M2](2026-10-10-m2-busybox-set-rounds.md) preserves completed metrics and
publication-before-retirement scope. Saved cache, storage-write and signature
archives retain matching-image/partial-inspector/host-only limits; recovered
schemas and absent raw do not become current stock or boot results.

Publication membership is frozen separately at
[80ed9e3e](https://github.com/eunomia-bpf/ebpfos/commit/80ed9e3e744fbbed4afb2677ce874cd328f19494).
One new lesson, seven completed lessons and six related updates are committed
in small steps. Nine index additions were individual hand edits; one duplicated
an already present extraction entry and was removed, leaving eight new targets.
The existing [manual-index lesson](../lessons/shared-index-maintenance.md#shared-document-rewrite-lost-entries--manual-index-duplicate-insertion)
records this sixth update. Commit `1f97c558e` added the duplicate, while the
producer's `439f16f41` line was already in the fixed-source index. The failed
uniqueness check and blame evidence are retained; this was a missed exact-target
search, not a concurrent insertion. The original producer line is preserved.
Four later
lesson bodies are read only for indexing: [group reversal](../lessons/px2-resident-jit-timing-spread.md#px2-group-reversal-does-not-select-argument-order),
[vmalloc declaration](../lessons/vmalloc-page-lookup-needs-mm-header.md),
[XSAVE zero mask](../lessons/xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory) and
[XRSTOR header/selection](../lessons/xrstor-selection-keeps-header-and-mxcsr-obligations.md).
Their producer histories and all other later work remain outside this audit.
No index generator is used.

## Checks and retained evidence

The adjacent key CSV records reviewed structure/date/evidence checks, unique
index summaries and surviving source/publication membership, document links,
anchors and historical Git targets. Removed source documents and absent raw
remain distinct from live availability. Foreign dirty documents are checked
at the publication snapshot where available and preserved. These are host
documentation checks, not source-equivalence, admission or switching proofs.

Compressed raw retains membership, complete delta bodies, changed analyses,
primary/patch scope, supplemental and later index-only readings, and actual
checks. This report and its small CSV are pushed before possible retirement;
LS deletes no raw and copies no canonical IR/BTF/image. [AGENTS.md Execution
evidence](../../AGENTS.md) owns retention and honest attribution. Shared-file
commits use explicit paths and checked ownership assertions before staging.
