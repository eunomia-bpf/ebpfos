# sc-port-memory-effects-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-port-memory-effects-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 532,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/port-memory-effects.md](../../archive/experiments/sc-static-calls/port-memory-effects.md):

> CSV. Raw:
> `results/sc-port-memory-effects-20261010.tar.gz` (paired C++ sources and
> executables, build/run commands and logs, MC forms, scoped reports,
> `check.py`, `checks.json`). LLVM 18.1.3; canonical IR read in place. No image
> batch, new closure fixture or execution claim.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-port-memory-effects-20261010/candidate-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-port-memory-effects-20261010/baseline-controls.log`: MC callback memory effects: scalar and bit-string footprints, per-CPU operands, changed/indexed refusals and existing controls pass
- `sc-port-memory-effects-20261010.tar.gz:artifact-counts`: regular_files=65
- `sc-port-memory-effects-20261010.tar.gz:artifact-counts`: member_bytes=1800401

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 65 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [sc-port-memory-effects-20261010.tar.gz.001.csv](sc-port-memory-effects-20261010.tar.gz.001.csv).
