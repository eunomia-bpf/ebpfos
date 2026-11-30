# Earlier E2 dynamic-key match audit (2026-10-02)

The E2 trace has 103 distinct field keys and 221 observed executions. Against
the planner's saved in-Kbuild exact IR sites, 93 keys (204 executions) match
the full tuple of source basename, function, struct, field, direction and
line. No matched key occurs in more than one source translation unit.

Ten keys (17 executions) do not match. Every one has the same source
basename, function, struct, direction and line in the current IR, but a
different `@bit` field offset. For example, the earlier
`shmem_mmap_prepare` `inode` read at line 2961 was `@bit384` in E2 and is
`@bit576` in this planner build; that one key accounts for eight executions.
The remaining nine keys each account for one. The different offsets are
consistent with layout drift between the measured and planner builds, but
the audit does not establish that they name the same semantic field. The
planner leaves those 17 executions unmatched and uses static weight only
for their current sites. It does not transfer counts across offsets.

`contract.yaml` now records only the aggregate match counts under
`dynamic_key_match`; per-key evidence is in
`results/p-dynamic-key-audit-20261002/keys.tsv`. An exact key match is a
join of recorded identifiers, not proof of state or workload equivalence.
The prior contract and eight committed planner tables compare unchanged
after removing that aggregate field. No new guest was run; the counts came
from E2's earlier KVM trace. No component was admitted or executed.

Reproduce with:

```sh
python3 tools/componentizer/plan/dynamic_key_audit.py \
  --ir results/p-planner-20261001/ir \
  --inventory results/p-planner-20261001/inventory \
  --dynamic archive/history/retired-experiments/e2-ownership/scale-dynamic-sites.tsv \
  --out results/p-dynamic-key-audit-20261002/keys.tsv
```
