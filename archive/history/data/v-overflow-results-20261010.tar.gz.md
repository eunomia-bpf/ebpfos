# v-overflow-results-20261010.tar.gz

Recorded 2026-10-10 from `results/v-overflow-results-20261010.tar.gz`. Run date 2026-10-10 (name); workstream V; stored allocation 11,485,184 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Stock limits unchanged. **Open:** full-image gains, driver regressions,
> typed-memory result; switch-table reads through selected pointers still lose
> offset bounds (failed control retained). Overflow evidence:
> `results/v-overflow-results-20261010.tar.gz` (`summary.json`,
> `adjust-baseline-codegen.log`, `adjust.o`, `host/`, `differential-corner/`).
> Focused controls establish neither image admission nor boot. Read rules retain
> writer/escape/atomic/unknown-call/annotation exclusions; result inlining preserves effects.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `v-overflow-results-20261010/abi-regression.log`: RuntimeError: opt: unknown module pass 'ebpfos-pack-defined-return'
- `v-overflow-results-20261010/adjust-baseline-codegen.log`: error: kernel-src/kernel/bpf/verifier.c:14767:6: in function adjust_scalar_min_max_vals i32 (ptr, ptr, ptr, ptr): A call to built-in function '__multi3' is not supported.
- `v-overflow-results-20261010/abi-regression.log`: run("opt", "-load-pass-plugin=" + str(args.abi_plugin.resolve()),
- `v-overflow-results-20261010/abi-regression.log`: raise RuntimeError(result.stdout + result.stderr)
- `v-overflow-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6
- `v-overflow-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6
- `v-overflow-results-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 138 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-overflow-results-20261010.tar.gz.001.csv](v-overflow-results-20261010.tar.gz.001.csv).
