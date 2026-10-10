# p-second-hop-contract-20261002-plan.log

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-second-hop-contract-20261002-plan.log`. Run date 2026-10-02 (name); lane P; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/retired-experiments/p-planner/contract-types/second-hop.md](../../../docs/history/retired-experiments/p-planner/contract-types/second-hop.md):

> Only these new evidence fields and the top-level validation description
> differ from the prior contract. Eight committed planner tables, including
> boundary and 337-candidate coverage, compare byte-for-byte. This was a
> static rerun; no guest execution or verifier admission is claimed.
> Raw reports and regenerated output are under
> `results/p-second-hop-contract-20261002/`; the planner log is
> `results/p-second-hop-contract-20261002-plan.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

No admission or execution outcome was recoverable from the selected retained text. The extract records the available input/storage facts; it cannot support a successful experiment claim.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-second-hop-contract-20261002-plan.log.key-001.csv](p-second-hop-contract-20261002-plan.log.key-001.csv).
