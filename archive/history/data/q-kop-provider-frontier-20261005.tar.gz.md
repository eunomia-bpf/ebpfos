# q-kop-provider-frontier-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-provider-frontier-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 507,904 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The reporter also runs on the canonical linked IR represented as one
> provider unit: 37,162 sites, 355 distinct forms, zero forms absent from the
> saved table. Its raw inventory is byte-for-byte identical to the recorded
> CPUID batch inventory (`results/q-kop-cpuid-20261005/after-forms.tsv.gz`).
> Missing semantic/status metadata is reported honestly for all forms. Raw
> reporter/tests, canonical commands, compressed inventory and reports:
> `results/q-kop-provider-frontier-20261005/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-provider-frontier-20261005/koperation-data.md`: MCContext is alive. Unresolved fixups are rejected. Literal source bytes are
- `q-kop-provider-frontier-20261005/koperation-data.md`: and symbolic data expressions, require source lifting and are rejected here.
- `q-kop-provider-frontier-20261005/providers.tsv`: rows=1
- `q-kop-provider-frontier-20261005/providers.tsv`: counts.status.compiled=1
- `q-kop-provider-frontier-20261005/koperation-data.md`: `p-x86-koperation-data` module pass emits the existing L1 data headers and
- `q-kop-provider-frontier-20261005/canonical/classes.tsv`: counts.status.not_recorded=1
- `q-kop-provider-frontier-20261005.tar.gz:artifact-counts`: regular_files=12
- `q-kop-provider-frontier-20261005.tar.gz:artifact-counts`: member_bytes=619256

The extract contains 146 observation/field/table rows from 7 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [q-kop-provider-frontier-20261005.tar.gz.001.csv](q-kop-provider-frontier-20261005.tar.gz.001.csv).
