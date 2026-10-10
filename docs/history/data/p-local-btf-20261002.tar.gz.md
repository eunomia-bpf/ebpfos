# p-local-btf-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-local-btf-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 462,848 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/local-btf-linkage.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/local-btf-linkage.md):

> Raw metadata comparisons and the rejected-global input are under
> `results/p-local-btf-20261002/`; the rebuilt timer and xfrm objects and full
> guest logs are under `results/p-timer-root-internal-20261002/` and
> `results/p-entry-root-local-20261002/`. The helper corrects linkage metadata;
> it does not supply a live state root, an arena pointer graph, or a proof of
> the source retry loop.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-local-btf-20261002/negative.log`: local_btf_linkage.py: error: expected exactly one internal definition

The extract contains 1 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-local-btf-20261002.tar.gz.key-001.csv](p-local-btf-20261002.tar.gz.key-001.csv).
