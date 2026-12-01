# q-kop-port-audit-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-port-audit-20261005.tar.gz`. Run date 2026-10-05 (name); workstream Q; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [tools/componentizer/plan/koperation-data.md](../../../tools/componentizer/plan/koperation-data.md):

> The audit and input-site join are in `results/q-kop-port-audit-20261005/`.
> It uses recorded results and adds no compiler rule or descriptor. The last
> execution evidence remains the 384 four-vCPU pointer/tag executions recorded
> in `results/q-kop-core-catalog-20261005/`; this audit ran no new KVM batch or
> full census. Measured movement for this handoff: **roots unblocked +0; no
> additional admission or composed-function gain established**.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: rows=598
- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: counts.mc_opcode.MOV64rr=598
- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: counts.lowering_status.not_lowered=598
- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: outcomes[595].lowering_status=not_lowered
- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: outcomes[596].lowering_status=not_lowered
- `q-kop-port-audit-20261005/intrinsic-sites.tsv`: outcomes[597].lowering_status=not_lowered

The extract contains 6,616 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [q-kop-port-audit-20261005.tar.gz.001.csv](q-kop-port-audit-20261005.tar.gz.001.csv).
