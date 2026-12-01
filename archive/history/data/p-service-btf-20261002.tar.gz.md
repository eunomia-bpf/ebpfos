# p-service-btf-20261002.tar.gz

Recorded 2026-10-10 from `results/p-service-btf-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-archive/experiments/p-planner/effect-classification/service-btf.md](../../../docs/history/retired-archive/experiments/p-planner/effect-classification/service-btf.md):

> The BTF match is only an opaque-pointer ABI check. Static set8 absence is
> evidence against direct built-in kfunc binding of these native names in this
> image; it does not rule out later module registration or a separate generic
> L1 service. No guest verifier or execution result is claimed. Contract
> classification, cut counts and the 337-candidate screen are unchanged.
> Raw per-pair data and image identity are under
> `results/p-service-btf-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-service-btf-20261002/mismatch-result.tsv`: counts.btf_status.coarse_abi_mismatch=1
- `p-service-btf-20261002/mismatch-fixture.tsv`: rows=18
- `p-service-btf-20261002/mismatch-fixture.tsv`: counts.effect_kind.net=3
- `p-service-btf-20261002/mismatch-fixture.tsv`: counts.effect_kind.wake=4
- `p-service-btf-20261002/service-btf.tsv`: counts.static_set8_status.absent_from_vmlinux_set8=18
- `p-service-btf-20261002.tar.gz:artifact-counts`: regular_files=5
- `p-service-btf-20261002.tar.gz:artifact-counts`: member_bytes=9037

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-service-btf-20261002.tar.gz.001.csv](p-service-btf-20261002.tar.gz.001.csv).
