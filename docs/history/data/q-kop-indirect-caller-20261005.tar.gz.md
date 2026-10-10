# q-kop-indirect-caller-20261005.tar.gz

Recorded 2026-10-10 from `results/q-kop-indirect-caller-20261005.tar.gz`. Run date 2026-10-05 (name); lane Q; stored allocation 36,864 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> Raw caller/tests, C++ data, canonical data comparison and remaining caller
> references: `results/q-kop-indirect-caller-20261005/`. The only remaining
> non-documentation reference found by the audit is the other lane's dirty
> `experiments/m2-busybox-set/rerun.py`; that wrapper was not invoked. Canonical
> IR input: `/workspaces/canonical/20261004-f696333e3/linked-ir.bc`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `q-kop-indirect-caller-20261005/koperation-data/opcode-manifest.tsv`: rows=21
- `q-kop-indirect-caller-20261005/koperation-data/intrinsic-opcodes.tsv`: rows=4615
- `q-kop-indirect-caller-20261005/koperation-data/intrinsic-opcodes.tsv`: counts.mc_opcode.MOV64rr=4615
- `q-kop-indirect-caller-20261005/koperation-data/intrinsic-opcodes.tsv`: outcomes[4612].lowering_status=not_lowered
- `q-kop-indirect-caller-20261005/koperation-data/intrinsic-opcodes.tsv`: outcomes[4613].lowering_status=not_lowered
- `q-kop-indirect-caller-20261005/koperation-data/intrinsic-opcodes.tsv`: outcomes[4614].lowering_status=not_lowered

The extract contains 9,590 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 21 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- q-kop-indirect-caller-20261005/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-indirect-caller-20261005.tar.gz.001.csv](q-kop-indirect-caller-20261005.tar.gz.001.csv), [q-kop-indirect-caller-20261005.tar.gz.002.csv](q-kop-indirect-caller-20261005.tar.gz.002.csv).
