# LLVM JSON objects need explicit ownership when reused

V's source layout-user reader repeats the borrowed-name failure: temporary
Clang `getNameAsString()` results entered JSON as StringRef values. Names were
truncated and the source-user join refused before publication. Store `.str()`
in the returned identity object. The failed host run and corrected source/inline
and folded-offset controls remain in `results/v-l5-users/host.log` and `host02.log`;
the workstream CSV records the separate KVM publication result.

The [October26 scope compiler/CSVs](../../../archive/experiments/compiler/p-verifier-scope-20261026/analysis.md)
returned JSON containing native entry `getName()` references after its local
native Module was destroyed. The full-source report contained invalid UTF-8.
Copy the entry name with `.str()` before returning; the complete repeated
report parses and accounts for all20,965 original names. The exact malformed
report remains under `results/p-verifier-scope-20261026/C-first-report/` and is
excluded from counts. This reporting repair does not establish admission.

RT’s [differential field-admission control/CSV](../../../archive/experiments/rt-linking/differential-admission-20261025/analysis.md) correctly refuses missing original authority before loading, but initially stores `failure.what()` as borrowed JSON text. The exception dies before serialization and the reason becomes corrupted. Copy it into `std::string` inside the catch; the repeated KVM refusal must retain the exact message, zero loaded programs and zero publications. The pre-repair receipt remains in the raw results.

The [native-symbol reader and CSV](../../../experiments/p-asm-files/native-symbols-20261012.md)
initially failed to build: LLVM 18's `json::Array::push_back` accepts a
`json::Value`, while an lvalue `json::Object` does not implicitly convert.
Copy the stored object before moving that copy into the output array;
moving the stored object itself would consume data needed by later requests.

CLEANUP's inherited native-target resolver repeats that build error while
retaining unresolved entries for the real loader. Copy the JSON object and
move the copy into the output array. The focused source-image controls cover
unresolved targets and native imports; raw failure and retry are retained in
`results/cleanup-pipeline/`.

The repaired reader retains identical observations for two requests of
`__memcpy`. A reconstructed failing source/recipe and the passing duplicate
readback are compressed under `results/p-native-symbols-20261012/`.
This is a host API check, with no compiler lowering or KVM execution.

The [October15 module-readiness census/CSVs](../../../archive/history/wk-runs/wk-module-readiness-20261015/analysis.md) repeats the ownership/construction boundary: passing `{{key, value}}` to a function accepting `json::Object` fails because LLVM18 makes the initializer-list constructor explicit. Construct `json::Object{{key, value}}` at the call. The actual failing/passing syntax controls and full reader recipe are compressed under `results/wk-module-readiness-20261015/`; the repaired read-only census joins all20,965 canonical functions without changing IR or measured admission.

## Borrowed names after erasing globals, October 15

The [generic entry framework](../../../experiments/rt-live/analysis.md) retained
`GlobalVariable::getName()` as a borrowed StringRef in JSON rows, then erased
those globals while binding native storage. Serialization emitted corrupted
UTF-8; Python correctly refused the report. Store an owned `.str()` before
mutating or deleting the named IR object. The common storage importer now owns
all such reported names (U commit02b249cd5). The initial failure and corrected
reports remain under `results/rt-live-20261015-01/`; admission and execution
counts come from subsequent real KVM runs, not this host report repair.

The [expanded runtime preparation](../../../experiments/rt-live/matching-analysis.md)
found a third borrowed name in the frozen importer's `source initializer only`
row. The earlier statement that all rows were repaired was too broad: that
frozen header still used `getName()` there. Deleting unused initializers then
made report 4904 invalid UTF-8 and stopped the cohort before execution. Current
U commit f789182ae already uses `.str()` for that row; RT applies the same
ownership correction to its retained compiler headers and adds a control with
64 erased initializer names. The preparation driver retains malformed reports
as explicit failures and continues independent members. The original failing
generator and the later reproducer have different hashes; the report predates
the later binary, so the latter is not attributed as its producer. Raw
`results/rt-live-matching-image-20261015-01/` retains both and the ordering.

The [bulk native-provider replay/CSVs](../../../experiments/p-asm-files/native-provider-bulk-20261015.md)
repeats borrowed JSON storage with batch-local command arguments. LLVM18 JSON
kept char-pointer paths after their local strings were destroyed, producing
invalid UTF-8 after all41 units finished. Own strings in accumulated rows;
the corrected report parses, three swapped-origin requests refuse, and a later
correct request succeeds. Raw results/p-native-provider-bulk-20261015/batch-ownership-failure/
retains the malformed output. The41 complete native objects remain identical
between single and batch forms; this is host evidence, not execution.

The [95-input dispatch replay/CSVs](../../../archive/experiments/sc-static-calls/SCHEDULER-CUT-DISPATCH-20261015.md)
repeats this in a diagnostic that aggregates several LLVM contexts: borrowed
manifest `StringRef` values outlived the loop's line storage, corrupting the
combined UTF-8 report. Per-unit reports and transforms had completed, but the
combined report is excluded. Own IDs/names with `.str()` before accumulating
rows; rerunning both complete arms yields95 parseable matched input rows.
The malformed report and producer binary remain in the cited raw; this is
host reporting evidence, not a compiler/verifier rejection or execution.

The [485-context initializer readback](../../../archive/experiments/sc-static-calls/INITIALIZER-STORAGE-20261016.md)
repeats this in its24-context residual reader: a global's borrowed name outlives
its LLVM module and produces invalid UTF-8. `.str()` retains every139 residual
address with an owned name. The first stdout was lost during Python decoding;
the retained malformed stdout is explicitly a reproduction, alongside its
original reader and corrected output. The485-context storage result was already
parseable and is unchanged; no invalid residual report receives coverage credit.


The [single-record dispatch check/CSVs](../../../archive/experiments/sc-static-calls/IMAGE-RECORD-CALL-ABI-20261015.md)
repeats borrowed JSON names in a diagnostic that frees one image BTF before
serializing both arms. The first arm's parameter names were corrupted despite
all graph comparisons passing. Copy each `btf__name_by_offset` string into an
owned `std::string` while the BTF is alive; the repeated readback retains all
20 matching graphs and exact parameter names. The initial diagnostic receipt
and original reader source remain in
`results/sc-call-registers-20261016/evidence.tar.gz`. This repairs reporting;
it changes no compiler rule, BTF graph or admission result.


The [October16 source-call diagnostic](../../../archive/experiments/sc-static-calls/SCHEDULER-POINTER-TRANSPORT-20261016.md)
finds LLVM18 JSON does not implicitly accept a DWARF enum tag: cast the tag
to an unsigned integer. The failed diagnostic build and corrected reader
remain under `results/sc-callcast-20261016/`; this changes no product rule.

## PP source discovery, 2026-10-17

The [factory-source discovery/CSVs](../../../archive/experiments/pp-process-versions/owner-analysis.md)
repeats the borrowed-name defect when its analysis-only LLVM module is destroyed
before the final projection report is written. The allocator name becomes
corrupted text, while generated projection bytes remain correct. Copy every
accumulated name with `.str()` while its module is alive. The malformed report
and producer remain at `results/pp-owner-discovery-20261016-07/`; the corrected
real-source report and host controls retain the exact allocator name. This
repairs reporting and does not change the policy's machine code.


The [October17 source-context contracts/CSVs](../../../archive/experiments/p-asm-files/native-context-contracts-20261017/analysis.md) repeat borrowed JSON storage: retaining a parsed annotation as `StringRef` outlives the per-file input and corrupts the report's UTF-8. Copy the annotation with `.str()` before retaining it. The failed report is excluded; the corrected source inventory,13 host controls and actual KVM context verdicts are retained under `results/p-native-context-20261017/`. This is a reporting repair,not an execution-context proof.


The [October17 native reference generator/diagnostics](../../../archive/experiments/p-asm-files/native-reference-contracts-20261017/analysis.md) repeats borrowed-name storage after factoring requirement insertion into a helper taking StringRef. The local target name expires before serialization,corrupting both the host inventory and the automatic image report. The metadata writer refuses the malformed report before a usable image is produced. Store name.str() in the retained JSON value;13 host controls and the final KVM receipts use the owned-name build. The actual malformed bytes remain in compressed raw evidence.


The [October17 source-scope generator/CSVs](../../../archive/experiments/p-asm-files/stock-source-scopes-20261017/analysis.md) repeats explicit ownership for arrays:an lvalue json::Array does not construct the json::Value used by a retained output Object. Construct a temporary json::Array copy for the first output,then move the original into the report. The initial tool build fails before execution;the repaired generator emits two identical real alias inventories through both direct and integrated image paths. Raw build-scope-tools and build-scope-tools-final logs retain the failure and correction.


The same [October17 register-object attempt/CSVs](../../../archive/experiments/p-asm-files/native-register-objects-20261017/analysis.md) borrowed a StringRef from ImageTypes.name(),which returns a temporary std::string. Clang18's dangling-gsl warning and the ordinary-record control's0 rather than1 typed formals caught it before source admission loads. Keep an owned string for the entire comparison. The repaired candidate later failed the broad admission audit and was discarded;this host repair establishes no product admission. Its warning,failed control and source variant remain compressed in the cited raw.

The [October18 local-atomic analyzer](../../../archive/experiments/wk-whole-kernel/local-atomic-authority/analysis.md) repeats this with BTF::name():a temporary std::string assigned to StringRef expires before descriptor comparisons. Clang's dangling-gsl warning and the valid local-cmpxchg control catch the first host variant. Use an owned std::string;all40 descriptor controls then pass. A separately labeled host-only reproduction retains the warning/failure in the scope's compressed host logs;the faulty tool is never used for admission.

October24 [native assembly import discovery/CSV](../../../archive/experiments/v-linking/native-asm-imports-20261024/analysis.md): a refusal helper accepted StringRef from temporary toString(Error) results and retained it in JSON. Four negative assembly controls then produced invalid UTF-8 before any module could be admitted. Store owned strings for the root, dependency and reason when accumulating the row. The initial parser failures remain in results/v-native-asm-20261024/planner-host02.log; all159 final controls, including the exact external-symbol and directive refusals, use the repaired producer.

The [October27 V private-record epoch/CSVs](../../../experiments/v-linking/private-record-epoch-20261027/analysis.md) repeats borrowed report storage in module-local names and exception messages. Own names with `.str()` and exceptions with `std::string(error.what())` before their inputs die; the malformed UTF-8 receipt remains a diagnostic. The corrected strict contract compares all 195 emitted functions, and its repeated reports parse before native compilation or KVM execution.

F8's whole-image source join repeated the LLVM JSON borrowing error: an
unresolved callee and a field-access operation retained StringRefs into function
objects that were later moved. Serialization produced invalid UTF-8. Copy those
strings, and own record names before inserting JSON fields. The failed output
and corrected cross-unit source/CFG tests are in
`results/formal-f8-derived/focused-source.log` and `focused-source-owned.log`.
This fixes source metadata ownership; it grants no verifier or lifetime fact.

LINK's binding reader repeated this failure while retaining optimized inline
holders and source storage after releasing each LLVM module. Own record, global,
holder and section names before keeping their JSON rows. The first host control
retains the malformed names in
`results/autobind-l9/binding-source-storage-holders-direct.log`; the corrected
host and real guest controls are recorded in
[the discovery report](../../../experiments/v-linking/l9/discovery/analysis.md).
