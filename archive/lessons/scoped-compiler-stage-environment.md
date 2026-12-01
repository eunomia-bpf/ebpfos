# A scoped compiler replay omitted the stage's BTF input

Replaying the compiler command without its required stage environment does not reproduce WK's compilation path. Failure to supply the BTF input stops preparation before the intended rule, assembly checks or stock verification can be compared. [Retained setup failures](../../experiments/v-verifier/VARARGS-RESULTS-20261010.csv).

## What happened

On 2026-10-10 [a028b3bf](https://github.com/eunomia-bpf/ebpfos/commit/a028b3bf5333fa8f5cfb7bcfefa9a62418ddd11b) retains initial before/after attempts on two varargs roots with `EBPFOS_TYPE_BTF required` in assembly logs. Corrected commands/environment in `linux-final-commands.json` then run the normal stages, including required assembly checks: both before roots fail argument codegen; both after roots compile. Raw `results/v-varargs-results-20261010.tar.gz` preserves both attempts. LLVM 18.1.3/BPF v3, unchanged verifier rules/budgets; these scoped Linux outcomes are host compilation, with no Linux load loop. [Analysis and CSV](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

The recovered [historical refcount analysis](../history/data/m2-refcount-inc-round-20261007.tar.gz.md) supplies the same failure with an opcode-table input. Its [structured CSV](../history/data/m2-refcount-inc-round-20261007.tar.gz.structured.003.csv) preserves `replay-lift-missing-table.log:1`, `LLVM ERROR: P_X86_TABLE is required`, and the corrected `replay-commands.json` environment pointing to `opcodes.tsv`. The [original review](../../experiments/m2-busybox-set/REFCOUNT-INC-REVIEW.md) explains that the successful replay supplied the producer's same empty opcode table. This was failed host preparation before the matching replay, not a new source failure or stock-verifier rejection. Recovery adds no execution result; the raw archive was retired only after its analysis and extracts were pushed.

The recovered [inline-source record](../history/data/m2-inline-source-round-20261007.tar.gz.md) preserves the same prerequisite failure in [its structured CSV](../history/data/m2-inline-source-round-20261007.tar.gz.structured.003.csv): `replay-x86-missing-table.log:1`, `LLVM ERROR: P_X86_TABLE is required`. Its original successful by-value and rejected map-context controls retain separate outcomes; the missing-table attempt is failed host preparation. No execution is added by this data recovery.

## Root cause

The initial invocation reproduced the command without an input consumed through its environment. Inference: treating that result as a rule failure would compare different preparation recipes rather than the before/after compiler behavior. The missing input is concrete; this is not evidence that every environment variable must be frozen. [Required-input diagnostic and corrected recipe](../../experiments/v-verifier/VARARGS-RESULTS-20261010.csv).

## Options and trade-offs

Reusing only command text is easy and misses the actual dependency. Supplying the recorded required BTF/pass inputs preserves the selected source layout and stage behavior at small orchestration effort, without copying canonical inputs. An explicit command-line input can make the dependency clearer but needs tool-interface work; it was not implemented here. Bypassing the assembly stage or choosing unrelated BTF changes the comparison and can lose Linux/type fidelity. No stock admission or runtime speed gain follows from repairing host preparation. [Design Compilation/Measurement/P2–P4/P9](../../docs/design.md), [actual scoped result](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## Decision and rule location

The retained `linux-final-commands.json` records the corrected scoped recipe; [implementation workstream rules](../history/2026-10-25-implementation-before-organization.md) require touched-function checks through WK's path, while WK owns the full batch. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution and in-place canonical inputs. This adds no general environment gate, verifier change or alternate product pipeline.

## Notice it early

Read which inputs the selected compiler stage consumes, including its environment, before extracting a command for a quick check. Keep prerequisite errors separate from emitted-function failure and named admission; compare only the corrected matching recipe. These are inferred review steps from the retained failed attempts. [Commands and outcomes](../../experiments/v-verifier/VARARGS-RESULTS-20261010.md).

## Related lessons

[One compiler pipeline](two-pipelines.md), [environment-dependent rebuilds](interrupted-build-intermediates.md), [variadic result eligibility](variadic-argument-lowering-pointer-results.md), [final-recipe ranges](population-count-range-reformation.md).
