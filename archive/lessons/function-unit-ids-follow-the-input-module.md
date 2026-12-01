# Function-unit IDs belong to their input module

WK prepares the image before assigning extraction IDs. An ID from that
prepared module need not select the same function in the original canonical IR.

## What happened

The [October18 named file-cost rebuild/CSV](../../experiments/eval/named-file-costs/source-selection.csv)
repeats this trap inside retained compiled units. Canonical ledger IDs18391,18381
and18384 do not name read_null,write_full andwrite_null in the prepared image.
The existing source-definition check refuses all three before verification;the
prepared inventory maps them to18407,18397 and18400. Select through the inventory
that belongs to the consumed units,even when both inventories contain the same
original function names. The failed selections remain under
`results/wk-named-file-costs-20261018T140548Z/entry/`;no execution is credited to them.

The [October26 matched-loop readback/CSV](../experiments/wk/wk-scope-E-intake-20261026/loads.csv)
repeats this in a host comparison: canonical ordinal 2233 does not select
delay_with_tsc in the prepared census. Instruction inequality stops the first
join before reporting. The prepared compilation inventory selects the same
name at 2237; its instructions and saved loop refusal then match the corrected
L1 control. Both ordinals remain explicit in the CSV and
`results/wk-scope-E-intake-20261026/initial-id-diagnostic.json.gz`.
This repair adds no compilation, KVM run or census admission.

On 2026-10-10, [3be84b8d](https://github.com/eunomia-bpf/ebpfos/commit/3be84b8d64a43934cc53468e88473fd61025fbe4)
published the [scoped check/CSV](../../experiments/p-asm-files/encoded-refusals-20261010.csv), which,
raw `results/p-encoded-refusals-20261010.tar.gz` (expanded
`results/p-encoded-refusals-20261010/`), reused WK `110731` ID 15487 for
`sha256_blocks_phe`. The original-module extractor's manifest instead names
`sha256_blocks_ssse3`; that body compiled, supplying no result for the requested
PHE body. Selecting names from the original module's own inventory finds PHE
at 15484. Its corrected old/new checks both fail before codegen; the candidate
diagnostic names XSHA256. The initial selection and outputs remain in raw,
and the CSV separates them from the corrected checks. All are host diagnostics.

The [remaining-native-binding check/CSVs](../../experiments/p-asm-files/native-binding-bulk-20261014.md)
repeats the original/prepared ID mismatch while extracting44 roots from WK
assembly IR. Withdraw both initial lowering arms, rejoin every name through
the consumed module's `functions-0.tsv`, then rerun. Only that44-name inventory
supports the32→11 withdrawn-marking comparison and32→32 retained definition.
Compressed `withdrawn-original-unit-ids-*.json.gz` and all final attempts remain
under `results/p-native-binding-bulk-20261014/`.

## Root cause

The [October 14 scalar-group check/CSV](../../experiments/v-verifier/SOURCE-SLOT-READ-SLICES-20261014.md)
recurs when reading cached WK verdicts: resolving their origin load IDs against
the active inventory recovers only 18 of 124 requested roots. Those cache
origins span older prepared modules. Reading each log's actual global root
(including its existing encoded source name) recovers all 124. Both attempts
remain in `results/v-scalar-access-group-20261014/source-checks.tar.gz`;
the subsequent scoped run retains named source members and real callees.
This is a readback correction, not an admission gain.

On 2026-10-11 the same mistake recurred while inspecting CLI/STI failures:
WK IDs 1216/1234/20722 selected `arch_install_hw_breakpoint`,
`recalibrate_cpu_khz` and `seq_buf_print_seq` in the original canonical IR.
The intended `pit_timer_init`, `tsc_cs_tick_stable` and `___ratelimit` have
original IDs 1213/1231/20705. The C++ reader now accepts `--select-function`
to select names in the consumed module without assuming ordinal stability.
Existing range, shard and numeric filters still intersect that selection.
Two host controls pass; the three actual named units match corrected numeric
units byte for byte. [Analysis and twelve-row CSV](../../experiments/p-asm-files/BATCH.md),
raw `results/p-named-units-20261011.tar.gz`, retain all six derived bodies,
the build failure and repaired build, and actual selection manifest. No BPF
compilation, KVM or admission gain occurred.

The same selection mistake recurred in the next review: frozen WK ordinal
7360 extracted `apply_trace_boot_options`, while the existing named reader
selected `disable_trace_on_warning` at original ordinal 7352. The
[two-row CSV](../../experiments/p-asm-files/source-selection-review-20261011.csv)
and `results/p-wk-assembly-review-20261011.tar.gz` retain both manifests and
derived units. No passes, code generation or KVM ran on either extraction.
Use the already-published named reader when the frozen WK binary predates
that option; its immutability does not make prepared IDs portable.

The selected ordinal belonged to prepared WK IR, while the extractor consumed
the original module. The actual manifest demonstrates the mismatch; a requested
name in a report cannot change the body extracted. Inference: preparation can
change the function ordering/population, so ordinal correspondence is not a
property of these two inputs.

## Options and trade-offs

Reusing prepared ordinals is quick but gives wrong-body evidence here. Selecting
from the consumed module's own named inventory costs a small lookup and preserves
the exact Linux subject. Rebuilding the entire prepared module for a two-body
check adds work and storage without fixing wrong-module assumptions by itself.
A new identity-gate system is unnecessary: checking the existing extraction
manifest catches this observed bug. P2/P4/P9 and
[design measurement](../../docs/design.md#measurement-and-testing) require actual source
bodies and honest scoped outcomes, with no stock or runtime performance claim.

## Decision and rule location

Use the extractor's named inventory for the module actually being extracted.
This catches an observed wrong-body check; it adds no product identity gate or
admission claim. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence;
[design measurement](../../docs/design.md#measurement-and-testing) requires actual
compiler and stock-verifier outcomes.

## Notice it early

Read the extractor's actual selected function before running passes or labeling
results. Keep requested and observed names beside module-local IDs in the
scoped table; preserve wrong selections rather than crediting the requested
body with another body's compilation.

## Related lessons

[Scoped unit selection](scoped-unit-selection.md),
[function ordering](ir-function-order-reporting.md),
[decoded refusals](mc-byte-directives-need-decoder-refusal.md).

## Saved MOV-family recurrence, 2026-10-09

The [MOV CFG recovery](../history/data/p-mov-cfg-20261009.tar.gz.md) preserves an initial numeric selection that actually named `strncpy_from_kernel_nofault` while reporting `copy_from_kernel_nofault`. Its corrected inventory names the requested body at module-local ID 11053; the final old/new checks both remain uncompiled on typed CPU/context and exception-result/recovery obligations. The [saved diagnostics and original narrative](../history/data/p-mov-cfg-20261009.tar.gz.inspection.001.csv) retain the mislabeled attempt, corrected inventory and missing extraction-path failure. Another body's diagnostic supplies no result for the requested name, and successful selection is not admission. No new compiler or KVM run was made during recovery.


## Compilation-checkpoint denominator, 2026-10-13

SC's [current ranking/CSV](../archive/experiments/sc-static-calls/TARGET-BARRIERS-COMPILATION-20261013.md) initially joins all 21,626 prepared compilation rows against the original denominator of 20,965; the assertion stops the report. Reading WK's original named inventory excludes 661 generated/native entries and reproduces its 18,435 compiled originals. Ten reverse traversals agree; the completed-run reader remains byte-identical. Prepared inventory IDs and rows do not define the original cohort, and compilation supplies no admission verdict. Raw: `results/sc-target-checkpoint-20261013/`.

The [October26 U compiler-class report/CSVs](../archive/experiments/u-imports/direct-compiler-20261026/analysis.md)
repeats the same denominator problem: `source-functions.tsv.gz` contains all
21,594 prepared functions, including 629 generated helpers. The checkpoint
count check stops the first report before publication. Reading the canonical
original `functions-0.tsv` by name reproduces 16,539/20,965 compiled originals;
the 487 compiled helpers remain separate. The failed report receipt and the
retained original inventory are under `results/u-direct-compiler-20261026/`.
This is a host reporting repair, with no new compilation or admission.

The [later 864-program U snapshot/CSVs](../archive/experiments/u-imports/ready-wave03-20261026/analysis.md)
contains four prepared-only functions absent from the original E/F source
inventories. Its all-original assertion stops the first projection. The final
report measures 860 source names and leaves the other four explicitly
unmeasured; missing source rows do not mean no loop or no written type.
Exact field-authority eligibility stays a separate selected request check.
Raw: `results/u-ready-wave03-20261026/{initial-source-join.json,prepared-only.json}`.

## Component export positions are not function identities, 2026-10-16

The [PP export-order run](../archive/experiments/pp-process-versions/exports-analysis.md)
finds the same positional assumption in a runtime consumer. A valid two-export
view publishes, but all five object/measurement consumers refuse its memory
policy when an unchanged scheduler export precedes it. Conflicting duplicate
policy exports are instead accepted by taking the first. The before-image
KVM retains all20 cases at `results/pp-export-before-20261016-01/`.

Resolve the already checked native function identity once during object
preparation. A missing or non-unique export cannot supply its operation slot;
both refuse before any old VMA binding changes. This is a cold function-table
lookup, with the existing file lease keeping the entire immutable table live.
It adds no policy-call lookup, native type identity or verifier assumption.
The corresponding after-image controls and two-process/fork KVM are retained
by the linked analysis and CSVs. Numeric native IDs remain local to their
actual native image; compiled export ordinals remain local to their graph.

The [October18 common entry offers](../history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) repeat a schema trap from the earlier46-offer closure check:ready component rows do not promise a numeric id. The first extractor stops with KeyError:id after all30 preparations finish. Join IDs by function name to the actual consumed manifest;recover all30 records without compiling again. Runtime native IDs andexport ordinals remain image/graph local. The original extractor andfailure are compressed under the cited raw path.

WK’s [October18 memory evolution](../../experiments/eval/agent-evolution-memory-20261018/analysis.md) repeats the identity boundary within one named function: the agent changes the derived12399 unit,so the original digest must not remain in its proposal manifest. Shared preparation correctly refuses the mismatched variant at source intake;an empty assertion hid the cause. Separate exact variant manifests repair intake,andthe existing check now names the function. The real negative control retains status native/stage source withthe explicit mismatch;no compiler/verifier check is removed. [Host refusals](../../experiments/eval/agent-evolution-memory-20261018/host-refusals.csv);raw source-diagnostic-control.json.gz retains the request and reply.

The [October27 WK C/D readback](../experiments/wk/wk-CD-integration-20261027/partition-correction.csv) repeats the positional mistake when dividing originals from compiler helpers: prepared IDs interleave both, so an ID below 20,965 is not an original-function test. The initial published partial-record table overstated the helper totals by six baseline and seven C functions, with equal undercounts of originals. Canonical original-name membership restores 16,539/487 baseline and 16,838/517 C original/helper groups. Context totals, source outcomes, frozen results and STATUS never changed. Initial tables/readers remain in `results/wk-CD-integration-20261027/initial-*`; the corrected host readback adds no compiler or guest run.
