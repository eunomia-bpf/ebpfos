# The last logged instruction was mistaken for a missing exit

The last instruction printed before verifier rejection need not be the program's last instruction. Treating a store-ending log as a missing-exit error sends compiler work toward control flow when the observed failure concerns memory access.

The [October 20 witnessed scaling analysis/CSV](../experiments/eval/witnessed-scale-20261020/analysis.md) retains a statistics-only recurrence: two scheduler-query logs print an optional static-argument type-tag note before their actual jump-sequence complexity rejection, with no instruction trace. Skip that exact note only when a later explicit diagnostic exists; keep it when alone and leave the instruction unknown. Host-only reader replay corrects attribution without changing objects, limits, verdicts or prices.

## What happened

On 2026-10-06 [dd57ab6c](https://github.com/eunomia-bpf/ebpfos/commit/dd57ab6c) reclassified 109 assigned “terminal instruction” failures as 39 atomic and 70 store endpoints. The [whole contemporary report](https://github.com/eunomia-bpf/ebpfos/blob/dd57ab6c/archive/experiments/p-planner/TERMINAL-ENDPOINTS.md) records zero `last insn is not an exit` diagnostics. All 109 returned EACCES during instruction analysis. The field-access callback could reject readonly, untrusted or nullable pointers, or missing field declarations, without identifying its branch in the log; the stock loader supplied no field declarations. Exact individual denial causes remained uncertain.

Replaying retained real-KVM output changed no object, stage, diagnostic or verdict. The source992 control had 111 endpoints; the 1,006-root projection excluded two store cases and still had 27 missing builds, so it was not a matching rebuild. Fifty-eight reporting controls retained explicit missing-exit errors separately. Raw: `results/p-terminal-20261006.tar.gz`, replaying `results/m2-repin-6531-20261006.tar.gz`. No fresh guest or admission gain was claimed.

## Root cause

The [October 10 strict memory-model extractor](../archive/experiments/u-imports/pointer-field-facts-20261010.md)
initially selected a nonfatal `arg#0 reference type('UNKNOWN ')` note in the
hlist add log. Independent global validation followed it and the actual
rejection was `R4 pointer arithmetic on ptr_or_null_ prohibited`. The extractor
now includes that diagnostic and retains the terminal message before processed
instruction counts. The corrected CSV changes cause attribution, not the
admission verdict; no KVM rerun was needed for this report repair.

The reporter confused the endpoint of an unsuccessful analysis with the endpoint of executable control flow. The silent callback also prevented attribution to a particular memory-denial branch.

## Options and trade-offs

Adding an exit is cheap but cannot supply bounds, lifetime or write authority and may change Linux behavior. Reporting the observed instruction kind and preserving the raw error costs little and avoids false attribution. Establishing the actual pointer/field contract requires compiler and memory-model work; the unchanged stock verifier must then admit the actual program. More diagnostics can clarify a real failure, but inventing a reason or changing verifier policy cannot. Today's [typed-memory design](../../docs/design.md) makes permission, type and lifetime separate obligations. Reclassification establishes no runtime performance benefit.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest raw failures; [design.md](../../docs/design.md) forbids hiding structure from the verifier. Preserve genuine control-flow diagnostics and label uncertain log endpoints as observations, not proved causes.

## Notice it early

Compare the printed endpoint with the actual program and search for the explicit verifier diagnostic. Retain errno, stage and raw text. Use a deliberate missing-exit control and distinguish projections from rebuilt cohorts.

The [copy nullability readback/CSV](../../experiments/v-verifier/COPY-NULLABILITY-20261012.md) recurs on the nofault first load: a complete 20,094-byte real-KVM log ends with `Possibly NULL pointer passed to trusted arg0`, but the parser omitted that wording and reported `no_diagnostic`. Recognizing the explicit terminal message changes only cause attribution to pointer provenance at instruction 36. The previous warning/continued-instruction and genuinely silent-store controls stay distinct. No fresh load or changed admission; the older nullable-source receipt and newer checked-window jump-limit receipt are different images.

The 2026-11-12 isolation refusal reader repeated this error before diagnostic
selection: `csv.DictReader(read(path).splitlines())` removes newlines inside
quoted verifier-log fields. The reconstructed field joins the rejection,
`verification time` and `stack depth`, defeating the statistics boundary and
classifying helper refusals as stack failures. Regexes then scan giant joined
lines; job 471 took 4,151 seconds. Reusing the streaming `csv_rows` reader
preserves the quoted field exactly. Job 486 classified the same retained
records in 44 seconds; its regression includes a helper refusal followed by
stack statistics. Raw outputs remain under
`/workspaces/store/trees/edit-loop-native/raw/steps-verified-{global-types,controls2}-20261112/`.
The shared measurement reader now uses this same final-diagnostic extraction.
