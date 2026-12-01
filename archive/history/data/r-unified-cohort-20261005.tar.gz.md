# r-unified-cohort-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-cohort-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 266,240 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/p-loop-native-entries/CPP.md](../../../docs/history/toolchain-before-end-state/p-loop-native-entries/CPP.md):

> **No unified-cohort count gain is claimed.** R's preparation round was
> abandoned before code generation and KVM after the generator removal:
> `results/r-unified-cohort-20261005/INCOMPLETE.md`. The latest M2 headline has
> no completed unified round, so compiled, admitted and end-to-end running
> movement is unmeasured. The diagnostic admission above is not cohort credit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `r-unified-cohort-20261005/orchestration-tests.log`: {"cohort": 2, "entry_ready": 1, "entry_failures": {"source_definition_missing": 1}, "built": null, "accepted": null, "loaded": null, "running": null, "compiled_calls": null, "fallbacks": null, "note": "Host LLVM entry diagnostic only; no BPF codegen or guest run."}
- `r-unified-cohort-20261005/build.tsv`: counts.reason.opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3')=1
- `r-unified-cohort-20261005/abandoned-cut-inventory.tsv`: rows=20895
- `r-unified-cohort-20261005/abandoned-cut-inventory.tsv`: numeric.internal_calls.count=20895
- `r-unified-cohort-20261005/build.tsv`: counts.reason.proc_pid_make_base_inode: BTF has 3 arguments; lowered source has 2=1
- `r-unified-cohort-20261005/build.tsv`: counts.reason.extract_entropy: BTF has 2 arguments; lowered source has 1=1
- `r-unified-cohort-20261005/build.tsv`: counts.reason.crng_fast_key_erasure: BTF has 4 arguments; lowered source has 3=1

The extract contains 98 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [r-unified-cohort-20261005.tar.gz.001.csv](r-unified-cohort-20261005.tar.gz.001.csv).
