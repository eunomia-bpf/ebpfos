# p-linked-constants-20261010.tar.gz

Recorded 2026-10-10 from `results/p-linked-constants-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Constant-section CSV cites
> `results/p-linked-constants-20261010.tar.gz`
> (expanded `results/p-linked-constants-20261010/`). LLVM 18.1.3, same frozen
> compiler in both arms, canonical inputs read in place; original ELF streamed
> from its existing archive. The linked RIP decoder candidate is withheld:
> the original `.rodata` has flags `0x33`, including `SHF_WRITE`, so it cannot
> establish immutable tables for seven BLAKE/SHA bodies. No name-based inference.
> Controls reproduce stores to constants, NOBITS literals and crossing reads
> accepted by the old rule. The first indexed-frame family rejected pointer OR;
> the next stopped at unsupported XMM-to-EAX extraction. Neither executed BPF.
> The final family uses supported vector stores/fixed stack loads: native runs
> on canonical Linux, BPF separately on retained `070ca0e24`; stock limits unchanged.
> No original execution or separate whole-image compile/load. Completed WK has
> no admission losses; `132432` is pending. Core descriptor/context/prototype
> requirements remain open; WK supplies full-run attribution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-linked-constants-20261010/differential/assembly-report.json`: functions[0].abi_failure=
- `p-linked-constants-20261010/differential/assembly-report.json`: functions[0].decode_failure=
- `p-linked-constants-20261010/differential/admission-verifier.log`: processed 117 insns (limit 1000000) max_states_per_insn 1 total_states 8 peak_states 8 mark_read 0
- `p-linked-constants-20261010/differential/bpf-verifier.log`: processed 117 insns (limit 1000000) max_states_per_insn 1 total_states 8 peak_states 8 mark_read 0
- `p-linked-constants-20261010/baseline.json`: functions[119].decode_failure=
- `p-linked-constants-20261010/baseline.json`: functions[119].failure=no observed caller ABI
- `p-linked-constants-20261010/baseline.json`: functions[119].status=unavailable

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 118 regular files and read 79 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-linked-constants-20261010.tar.gz.001.csv](p-linked-constants-20261010.tar.gz.001.csv), [p-linked-constants-20261010.tar.gz.002.csv](p-linked-constants-20261010.tar.gz.002.csv).
