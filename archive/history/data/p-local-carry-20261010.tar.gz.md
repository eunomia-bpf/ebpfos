# p-local-carry-20261010.tar.gz

Recorded 2026-10-10 from `results/p-local-carry-20261010.tar.gz`. Run date 2026-10-10 (name); workstream P; stored allocation 6,860,800 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-asm-files-rounds.md](../../../docs/history/2026-10-10-p-asm-files-rounds.md):

> `results/p-local-carry-20261010.tar.gz`: paired four-function compiler outputs,
> raw stock loads, family differential and all-120 lift overlay/report. L1
> `c8da94d59` adds `local_bit64_carry`; the old void and locked contracts remain.
> Matching image/BTF: `.build/p-local-carry-kernel-20261010/` (60 bindings).
> Canonical BTF lacks the carry descriptor: all four controls remain unmapped.
> WK must select a matching image/BTF explicitly; this is no canonical headline gain.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-local-carry-20261010/scoped.log`: {"id": 1662, "function": "do_clear_cpu_cap", "mode": "baseline", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=BTS64mr; instruction or operand lowering required in do_clear_cpu_cap at line 2147949404", "instructions": null}
- `p-local-carry-20261010/scoped.log`: {"id": 17988, "function": "vt_kdskbsent", "mode": "baseline", "compiled": false, "compiler_stage": "assembly-requirements", "compiler_message": "error: unlowered x86 assembly: opcode=BTS64mr; instruction or operand lowering required in vt_kdskbsent at line 2148952429", "instructions": null}
- `p-local-carry-20261010/units-extra/functions-0.tsv`: rows=2
- `p-local-carry-20261010.tar.gz:artifact-counts`: member_bytes=125205051
- `p-local-carry-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=7
- `p-local-carry-20261010.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=4

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 185 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-local-carry-20261010.tar.gz.001.csv](p-local-carry-20261010.tar.gz.001.csv).
