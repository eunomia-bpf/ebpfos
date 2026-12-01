# u-imports-three-deps-20261002.tar.gz

Recorded 2026-10-10 from `results/u-imports-three-deps-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 4,784,128 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The follow-on pass initially reported zero candidates because it looked for
> the original C slices beside the new result table. The scanner now accepts
> `--candidate-slices` for chained passes and fails if that directory is absent.
> Reusing the original same-build slices, the three-dependency pass examined
> 16 parents and 18 provider names; none closed. The remaining candidates end
> at external references, writable native state, or a missing same-build C
> definition. Raw: `results/u-imports-three-deps-20261002/promotions.tsv`.
> The reconciled coverage and KVM results above are unchanged.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-imports-three-deps-20261002/closed-leaves.tsv`: rows=287
- `u-imports-three-deps-20261002/closed-leaves.tsv`: counts.status.external_reference=257
- `u-imports-three-deps-20261002/closed-leaves.tsv`: counts.status.indirect_call=6
- `u-imports-three-deps-20261002/promotions.tsv`: counts.status.writable_state=5
- `u-imports-three-deps-20261002.tar.gz:artifact-counts`: regular_files=62
- `u-imports-three-deps-20261002.tar.gz:artifact-counts`: member_bytes=31097466

The extract contains 1,536 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 62 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-imports-three-deps-20261002.tar.gz.001.csv](u-imports-three-deps-20261002.tar.gz.001.csv).
