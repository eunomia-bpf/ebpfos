# Physical ABI, live state and repeated-load review

LS continues the [frame bounds and segment-state review](2026-10-10-lessons-frames-and-segment-state-followup.md)
from source `2288f209dbe7deb251c71462190a3d8d1bf27020` through
[60ba6245403cd2a1b9049c9210621e55051517f6](https://github.com/eunomia-bpf/ebpfos/commit/60ba6245403cd2a1b9049c9210621e55051517f6).
The [adjacent key CSV](2026-10-10-lessons-physical-abi-and-live-state-followup.csv)
records scope and documentation checks. Review observations remain compressed
in `results/lessons-physical-abi-and-live-state-review-20261010/`. This lane
launched no compiler, verifier or guest. Producer executions cited below are
existing evidence, not additional runs performed by the review.

## Compilation and verification first

The updated [physical-result BTF lesson](../lessons/physical-void-result-btf.md)
covers both wholly removed and partially retained source returns. The
[pruned-result report and CSVs](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md)
retain an optimized scalar return with stale aggregate debug information,
four-register argument recovery and logical source metadata. Correct physical
BTF changes canonical stock admission from rc −22 to rc 0 at 39 processed
instructions without changing executable sections. There are 4,096 matching
separate native/BPF KVM pairs and 45 results in the stated valid frame domain;
the independently admitted scalar global remains unrestricted. Pointer/float
payloads and ordinary, unoptimized and native descriptions remain excluded.
Containing WK admission credit is pending at the source boundary.

One new file records [request words mislabeled as call arguments](../lessons/differential-request-words-versus-call-arguments.md).
The initial extract shifted names across five transport words and omitted the
effective caller masks. Following the actual C writer and generated caller
repairs those names without changing matching results or rerunning a guest.
The [saved assessment](data/v-pruned-integer-result-20261010.md), corrected
tables and historical bad header remain distinguishable. The related
[multivariate sampling lesson](../lessons/multivariate-input-sampling.md)
keeps diagnostic valid-domain coverage separate from independent admission.

The updated [assembly stack lesson](../lessons/assembly-stack-and-vectors.md)
retains three SHA-NI representations: baseline 59 pre-frame spills, helper
inlining 150 and bound frame-cell replacement 428. All fail code generation
at the unchanged 512-byte limit. The [trial CSV](../../experiments/p-asm-files/sha-inline-pressure-20261010.csv)
and [P report](../../experiments/p-asm-files/BATCH.md) keep the trials withheld;
removing an IR allocation neither supplies a final allocated frame nor
isolates the register allocator's cause. Preparation and experiments assessments
describe the same diagnostics, not further experiments. The separate
[WK checkpoint](wk-runs/wk-20261010T162136Z-compiler-checkpoint.md) still needs
typed source bindings for its segmented CPU storage and literal reads;
spill experiments do not close those contracts or the memory-model work.

Two completed machine-state files cover [OS initialization of TSC_AUX labels](../lessons/tsc-aux-label-needs-cpu-initialization-contract.md)
and [WRMSR parent-register versus full-value widths](../lessons/wrmsr-parent-bits-and-msr-bits-have-different-contracts.md).
The [TSC producer](../../experiments/proto/archive/native-abi/tsc-aux-cpu-labels/README.md)
records 256 native calls: changed labels leave the actual CPU fixed, including
out-of-array values. The [WRMSR producer](../../experiments/proto/archive/native-abi/wrmsr-width-vendor/README.md)
records 128 native calls in each of two guest-vendor profiles: dirty parent
halves do not change results, while high MSR-value bits distinguish successful
discard from Linux safe-write recovery. These are configured KVM observations,
not physical Intel measurements or compiled BPF lowerings. Context restoration,
exception scope and unmeasured ordering remain explicit in their files.

## Components, switching and measurement

Completed [moved-page append](../lessons/px1-moved-pipe-page-append.md)
and [empty-pipe page cache](../lessons/px1-empty-pipe-page-cache.md) files
distinguish page references, buffer byte ranges, merge permission and cached
ownership. The [append analysis](../../experiments/proto/archive/process-versions/splice-moved-page-append/analysis.md)
retains 48 native cases, 98,688 compared bytes and 96 EOF checks. Shared pages
can remain appendable after whole-buffer moves while aliases keep separate
lengths. The [cache analysis](../../experiments/proto/archive/process-versions/pipe-empty-page-cache/analysis.md)
retains 72 native cases, 369,360 compared bytes and 144 EOF checks. Final
consumers cache pages across grace, and rewrites reuse them with new metadata.
Neither sequential resident-code experiment implements concurrent compiled
retirement or measures physical freeing. The inferred migration obligation is
to enumerate cached references as well as queued buffers; stored method
bindings and page storage remain different kinds of state.

Completed [window reversal](../lessons/px2-resident-jit-timing-spread.md#px2-window-reversal-does-not-select-argument-order)
and [repeated loads](../lessons/px2-resident-jit-timing-spread.md#px2-repeated-loads-change-argument-cost)
files keep code, stock work and cycle observations separate. The
[window producer](../../experiments/proto/archive/loops/bpf-private-continuation-window-order/README.md)
retains fixed-code forward/reverse controls whose signs oppose parts of the
preceding guest. The [repeated-load producer](../../experiments/proto/archive/loops/bpf-private-continuation-repeated-loads/README.md)
retains 40 resident stock-admitted programs from the same ELF, with matching
work/stack/JIT sizes but different placed code and argument rankings. Native
reference contrasts are smaller. Quartiles describe these samples; JIT and
map placement, warming and host history are not separately isolated. Final
state checks do not observe every intermediate replay, and these prototypes
provide neither original Linux effect histories nor whole-image gains.

## Reading boundary and prior eras

All 67 full parent commit bodies in the named delta were read, together with
25 changed data analyses containing 211 blank-separated paragraphs. Nine
primary producer documents were read completely: the pruned-result report,
TSC and WRMSR READMEs, append/cache READMEs and analyses, and the two timing
READMEs. Eight complete scoped code/test/report/count patch paths and six
chronological delta paths were read separately. The latter include H1/H2
reading and problem records, the current-era record and M2. The complete C
writer's print loop was read as a scoped excerpt, not a full-source audit.
The earlier review's publications and unchanged large registers are inherited,
not counted as fresh primary readings. Large case tables were sampled for
schema and examples; their producer totals do not establish a fresh row-by-row
or instruction-level audit by LS.

Source inventory has 13,964 history files, 3,617 Markdown files and 32 idiom
files; parent history has 8,114 commits, including 5,056 dated October 6 onward,
and 45 design revisions. These are membership counts. AGENTS, design and idioms
have no delta changes. Current AGENTS and design were reread. Complete historical
coverage follows the predecessor chain, [H1's register](before-2026-10-reading.md)
and [H2's register](2026-10-01-to-06-reading.md), including stopped lanes and
short earlier-workload files. Their later reporting qualifications and saved
availability corrections add no executions. [M2's record](2026-10-10-m2-busybox-set-rounds.md)
preserves evidence retirement without reconstructing absent raw. Static-call
archive/registration assessments still distinguish timed-out partial output,
missing pairing and pending field closure from successful compilation. The
[current implementation plan](../../docs/implementation.md) owns those remaining tasks.

Publication membership is frozen separately at
[e2852bbc1](https://github.com/eunomia-bpf/ebpfos/commit/e2852bbc10004c584e5f0cefc4007835fc1a48bd).
One new and six completed files, plus three related updates, are published
in small steps. Eight index entries are added by hand and one existing
physical-result title/summary is corrected. Four later lesson bodies are read
only for indexing: [pipe ring capacity](../lessons/px1-pipe-ring-resize-preserves-cache.md),
[shared-data timing](../lessons/px2-resident-jit-timing-spread.md#px2-shared-data-does-not-remove-load-variation),
[XGETBV](../lessons/xgetbv-needs-control-state-and-index-specific-semantics.md)
and [XSETBV](../lessons/xsetbv-masks-have-dependencies-and-read-write-asymmetry.md).
Some generic saved raw assessments appear before their later producer
publications; those assessments do not supply the missing source invocation
or establish completed producer coverage. Later work remains outside this
fixed source audit. No index generator is used.

## Checks and retained data

The key CSV records reviewed sections/dates/evidence, unique index summaries
and surviving source/publication membership, document links/anchors and
historical Git targets. Removed paths and absent historical raw are separated
from live availability. Foreign dirty documents are checked at the publication
snapshot where possible; their work is preserved. Ownership assertions and
explicit paths precede each dependent shared-file commit. These documentation
checks establish no compiler semantics, stock admission or switching proof.

Compressed raw retains membership, complete delta bodies, changed analyses,
primary/patch scope, later index-only readings and actual checks. This analysis
and its small CSV are pushed before any possible retirement. LS deletes no raw
and copies no canonical IR, BTF or image. [AGENTS.md Execution evidence](../../AGENTS.md)
owns retention and honest execution attribution.
