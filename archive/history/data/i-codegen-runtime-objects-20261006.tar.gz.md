# i-codegen-runtime-objects-20261006.tar.gz

Recorded 2026-10-10 from `results/i-codegen-runtime-objects-20261006.tar.gz`. Run date 2026-10-06 (name); workstream I; stored allocation 217,059,328 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw and decoded KVM logs, all build/entry diagnostics, compile/load tables,
> object digests, measured source, inputs and comparison reports are in
> `results/i-codegen-runtime-20261006.tar.gz`: **35,621
> hash-verified files /18,303,823 bytes**, archive SHA-256
> `c7afbe1186feffd2193643e74c066eee860edb1389aaddc036f2a9b70e22c7eb`. All **827** exact ELF objects are in
> `results/i-codegen-runtime-objects-20261006.tar.gz`: **217,052,682
> bytes**, SHA-256 `38ba1e66f12da88dc61cdcbd8876e2ff455d6062fd11d3893febba2dc0849b48`; every object digest was
> verified through the archive. Owned build and unpacked result directories
> are removed after verification. Large source IR and images remain in their
> canonical artifact directory.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `i-codegen-runtime-objects-20261006.tar.gz:artifact-counts`: regular_files=827
- `i-codegen-runtime-objects-20261006.tar.gz:artifact-counts`: member_bytes=597349664
- `i-codegen-runtime-objects-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=827

The extract contains 4 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 827 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-codegen-runtime-objects-20261006.tar.gz.001.csv](i-codegen-runtime-objects-20261006.tar.gz.001.csv).
