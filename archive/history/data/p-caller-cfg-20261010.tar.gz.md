# p-caller-cfg-20261010.tar.gz

Recorded 2026-10-10 from `results/p-caller-cfg-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 4,706,304 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Call-context raw/CSV: all 120 real entries processed together; **34 image definitions/47 aliases/39 unavailable plus one call-context definition**, no lost definitions. Eight direct calls in `_copy_mc_to_iter`, `copy_page_range`, `folio_mc_copy` and `handle_mm_fault` use the MC-lifted body; unknown calls remain open. Scoped WK `035509` stages with matching L1/BTF (`286c34d8b`): the new body compiles to six instructions but its global pointer prototype stops checking; `folio_mc_copy` remains 42 instructions and load stops at missing `vmemmap_base` BTF; the other three retain U segmented arithmetic or SC indirect-call failures. ABI correction leaves the all-120 overlay and scoped input byte-identical. LLVM 18.1.3; canonical IR/ELF referenced in place; unchanged limits; native/BPF family runs separate in KVM. No whole-image compile/load batch here; WK supplies full-run attribution.

Recorded command/input/tool observations:

- `p-caller-cfg-20261010/scoped-command.log`: [('baseline', 'folio_mc_copy', True, 'compiled', 'not_checked'), ('baseline', 'handle_mm_fault', False, 'types', 'not_checked'), ('baseline', 'copy_page_range', False, 'assembly-requirements', 'not_checked'), ('baseline', '_copy_mc_to_iter', False, 'assembly-requirements', 'not_checked'), ('candidate', 'folio_mc_copy', True, 'compiled', 'not_checked'), ('candidate', 'handle_mm_fault', False, 'types', 'not_checked'), ('candidate', 'copy_page_range', False, 'assembly-requirements', 'not_checked'), ('candidate', '_copy_mc_to_iter', False, 'assembly-requ

Observed results (source statements, including failed attempts):

- `p-caller-cfg-20261010/assembly-report-abi-final.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-caller-cfg-20261010/assembly-report-abi-final.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-caller-cfg-20261010/assembly-report-abi-final.json`: failure_clusters.exception recovery required at offset 97: type/data 3, fixup section .text offset 107=1
- `p-caller-cfg-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_1=2
- `p-caller-cfg-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_2=2
- `p-caller-cfg-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 161 regular files and read 75 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-caller-cfg-20261010.tar.gz.001.csv](p-caller-cfg-20261010.tar.gz.001.csv), [p-caller-cfg-20261010.tar.gz.002.csv](p-caller-cfg-20261010.tar.gz.002.csv).
