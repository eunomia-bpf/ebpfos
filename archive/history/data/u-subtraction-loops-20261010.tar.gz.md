# u-subtraction-loops-20261010.tar.gz

Recorded 2026-10-10 from `results/u-subtraction-loops-20261010.tar.gz`. Run date 2026-10-10 (name); workstream U; stored allocation 6,963,200 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/subtraction-loops-20261010.md](../../archive/experiments/u-imports/subtraction-loops-20261010.md):

> LLVM 18.1.3; canonical `2d3e88d9f` guest/BTF read in place. Execution uses
> existing L1 image #32 (`fefd5968…`), unchanged stock verifier. Prepared source
> SHA `f50693df382e2e0d73fb017d89cdb64cc1bda94242e13ee36c97c153d5e1b4dd`.
> Raw: `results/u-subtraction-loops-20261010/`, compressed alongside as
> `results/u-subtraction-loops-20261010.tar.gz`; key CSV.
> It retains commands, exact pass/object identities, scoped source, serial and
> verifier logs, outputs and failed setup attempts. Full inputs/images are not
> copied. An initial 8-MB verbose log saturated; statistics-only logging
> admitted the same wrapper. A subsequent parser read that earlier archive
> by mistake; corrected postprocessing reuses completed native/statistics
> observations. The final guarded implementation emits byte-identical objects
> to the integrated KVM-tested body and wrapper. No independent whole-image
> round was launched. Diagnostic wrappers.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-subtraction-loops-20261010/differential.log`: AssertionError: {'rc': -28, 'errno': 28, 'stage': 'load', 'load_instructions': 94, 'global_functions': 0}
- `u-subtraction-loops-20261010/differential-summary.json`: mismatches=0
- `u-subtraction-loops-20261010/integrated-compiled/linux-summary.txt`: PX3_EXIT=0
- `u-subtraction-loops-20261010/canonical/linux-summary.txt`: PX3_EXIT=0
- `u-subtraction-loops-20261010.tar.gz:artifact-counts`: member_bytes=15686839
- `u-subtraction-loops-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4
- `u-subtraction-loops-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 153 regular files and read 69 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [u-subtraction-loops-20261010.tar.gz.001.csv](u-subtraction-loops-20261010.tar.gz.001.csv).
