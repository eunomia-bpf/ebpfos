# p-source-df-20261010.tar.gz

Recorded 2026-10-10 from `results/p-source-df-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Source DF CSV, raw
> `results/p-source-df-20261010.tar.gz` (expanded run
> `results/p-source-df-20261010/`): LLVM 18.1.3, matched source-unit readers,
> eight original units queried and only four affected prepared units compiled
> with frozen WK `162136` stages plus coherent current MC plugins. No original
> body reached a stock load or execution; no whole-image run. The representative
> has canonical stock admission; native execution uses canonical Linux separately
> from BPF execution on retained L1 `070ca0e24`. Its outputs test the CALL family,
> not the original user-access functions. Extraction preserves a source ABI fact
> before debug scopes disappear; it supplies no unknown/set DF or memory permission.
> WK's newly completed run has no losses and does not contain this repair.
> Its leading P hub is `_copy_from_user` (9,174 overlapping blocked roots),
> whose STAC still needs the user-access execution-context semantics.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-source-df-20261010/family/execution-assembly-report.json`: functions[0].abi_failure=
- `p-source-df-20261010/family/execution-assembly-report.json`: functions[0].decode_failure=
- `p-source-df-20261010/family/admission-verifier.log`: processed 73 insns (limit 1000000) max_states_per_insn 1 total_states 5 peak_states 5 mark_read 0
- `p-source-df-20261010/direction-controls/metadata.json`: functions[0].failure=
- `p-source-df-20261010/direction-controls/naked-entry.json`: functions[0].failure=C ABI call or return requires a clear direction flag
- `p-source-df-20261010/direction-controls/c-call.json`: functions[0].failure=

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1,443 regular files and read 420 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-source-df-20261010/prepared/functions-0.tsv: scalar small_rows[0][2] too large for a key-data record
- p-source-df-20261010/compiler-source/tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-source-df-20261010/compiler-source/tools/componentizer/migrate/rules.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-source-df-20261010.tar.gz.001.csv](p-source-df-20261010.tar.gz.001.csv), [p-source-df-20261010.tar.gz.002.csv](p-source-df-20261010.tar.gz.002.csv), [p-source-df-20261010.tar.gz.003.csv](p-source-df-20261010.tar.gz.003.csv).
