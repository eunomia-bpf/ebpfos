# p-regression-routing-20261010.tar.gz

Recorded 2026-10-10 from `results/p-regression-routing-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 3,416,064 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> Evidence: `results/p-bitword-20261010.tar.gz`: selected original units,
> paired compiler outputs, raw stock loads and the array family differential.
> Final compiler output equals the executed family object byte for byte.
> This is a sequential differential, not a concurrency stress proof.
> `results/p-regression-routing-20261010.tar.gz`: selected source units,
> CPU-array replay, compiler identities, matching-L1 comparison and raw KVM load.
> Canonical BTF lacks `fault_mov64` (25 bindings); matching L1 supplies it
> (59 bindings). WK must select its matching image/BTF explicitly to measure
> these existing lowerings; this scoped result does not change its canonical headline.
> `copy_from_kernel_nofault` and `_prb_read_valid` still first reach GS (U);
> the former also retains its incoming fault-result context obligation (P7).

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-regression-routing-20261010/matching-l1.log`: _prb_read_valid matching-l1 {'stage': 'assembly-requirements', 'rc': 1, 'message': 'error: unlowered x86 assembly: segmented opcode=MOV32rm; typed CPU/context storage binding required in _prb_read_valid at line 2156437681'}
- `p-regression-routing-20261010/matching-l1.log`: copy_from_kernel_nofault matching-l1 {'stage': 'assembly-requirements', 'rc': 1, 'message': 'error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding required in copy_from_kernel_nofault'}
- `p-regression-routing-20261010/load-sized.log`: {'function': 'sized_strscpy', 'verification': 'verifier_failure', 'rc': -13, 'errno': 13, 'stage': 'load', 'load_instructions': 108, 'global_functions': 0, 'global_root_verified': False, 'admitted': False, 'stock_verifier_attempted': True, 'verifier_message': 'R2 pointer arithmetic on mem_or_null prohibited, null-check it first', 'verifier_instruction': 21, 'verifier_class': 'pointer_provenance', 'load_verification': 'verifier_failure', 'load_verifier_message': 'R2 pointer arithmetic on mem_or_null prohibited, null-check it first', 'load_verifier_instruction': 21, 'load_verifier_class': 'pointer_provenance', 'subprogram_verdicts': [
- `p-regression-routing-20261010.tar.gz:artifact-counts`: member_bytes=7122309
- `p-regression-routing-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=11
- `p-regression-routing-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 211 regular files and read 155 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-regression-routing-20261010.tar.gz.001.csv](p-regression-routing-20261010.tar.gz.001.csv).
