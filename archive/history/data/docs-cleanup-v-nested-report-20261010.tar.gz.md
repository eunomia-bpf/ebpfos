# docs-cleanup-v-nested-report-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-v-nested-report-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 16,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw: bound public results (three affected core units, frozen compilers, host checks, separate KVM logs and missing-global failure), results/v-type-next-20261010.tar.gz (two affected WK units/stages, frozen compilers, host checks, separate KVM logs, target-order failure and restricted input samples), nested tables, scalar ABI, packed tables, aggregate returns, packed-read diagnostic, frozen reads.
>
> Full table, exclusions, failures and evidence descriptions.
> Preservation audit.
>
>
> ## Checked-product report before condensation

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: | Fold immutable nested-array loads using the complete modular offset; select original addresses/NULL and coalesce equal adjacent cells | Pending WK; targets two offset failures in shared decoder helpers. `inat_get_escape_attribute` / `inat_get_group_attribute` lose four table reads through WK stages; bodies grow 38→103 / 43→432 instruction slots | Generic nested-table control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words; three source globals independently admitted, 297 processed instructions under unchanged limits. 181 host pairs cover implicit row zeroes, narrow indices, dependent lookups, row cr
- `original-report.md`: | Remove native caller-extension promises from independent BPF-global integer formals; keep source widths and caller extensions | Pending WK; targets two recorded unbounded-table failures. `inat_get_opcode_attribute` / `inat_get_last_prefix_id` now emit byte masks through WK stages, with unchanged 7 / 11 instruction slots | Generic scalar ABI control: 4,096 paired separate native/eBPF KVM cases, zero differences across six words. Byte lookup, signed value and halfword lookup independently admitted; 46 processed instructions, unchanged limits. Baseline rejects the byte lookup; first control’s separate signed-offset rejection retained
- `original-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: tools/componentizer/BTF-TYPES.md:183:[earlier standalone trial](../../experiments/v-verifier/BTF-LLVM-PASS.md).
- `docs-cleanup-v-nested-report-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-v-nested-report-20261010.tar.gz:artifact-counts`: member_bytes=66379

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-v-nested-report-20261010.tar.gz.001.csv](docs-cleanup-v-nested-report-20261010.tar.gz.001.csv).
