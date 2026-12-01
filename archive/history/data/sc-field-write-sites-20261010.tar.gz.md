# sc-field-write-sites-20261010.tar.gz

Recorded 2026-10-10 from `results/sc-field-write-sites-20261010.tar.gz`. Run date 2026-10-10 (name); workstream SC; stored allocation 811,008 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/sc-static-calls/write-sites.md](../../archive/experiments/sc-static-calls/write-sites.md):

> LLVM 18.1.3 controls retain exactly discovery's write rows (0/2/1), reproduce
> reason counts and emit byte-identical IR with reporting enabled or disabled.
> No new fixture or image batch. Controls;
> observed WK counts.
> Raw: `results/sc-field-write-sites-20261010.tar.gz` (74 frozen source files,
> build commands/log, `check.py`, checked IR/BTF/reports, `checks.json`,
> `observed-WK.json`; initial assertion failure retained).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `sc-field-write-sites-20261010/opaque_fixture-discovery.json`: unattributed_writes[0].reason=opaque_call_memory_effect
- `sc-field-write-sites-20261010/clobber_fixture-discovery.json`: unattributed_writes[0].reason=unmapped_code_residence
- `sc-field-write-sites-20261010/clobber_fixture-discovery.json`: unattributed_writes[1].reason=unmapped_code_residence
- `sc-field-write-sites-20261010.tar.gz:artifact-counts`: member_bytes=2742935
- `sc-field-write-sites-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `sc-field-write-sites-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=3

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 103 regular files and read 16 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- sc-field-write-sites-20261010/key.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [sc-field-write-sites-20261010.tar.gz.001.csv](sc-field-write-sites-20261010.tar.gz.001.csv).
