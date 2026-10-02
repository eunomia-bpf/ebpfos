# Bounded second-hop native import layout audit (2026-10-02)

The 48 matching one-hop named pointer layouts in the five same-build
consumer/provider pairs contain 296 named pointer target occurrences one
level deeper. Paired object DWARF printed layouts match for 227 occurrences;
51 lack both layouts and 18 lack the consumer layout. No printed mismatch was
observed. These are occurrences, including repeated names and recursive
paths, not 296 distinct types. The two `net_device` import pairs account for
276 occurrences.

This extends the bounded static layout audit by one level. A missing layout
does not imply a type mismatch, and a matching printed layout establishes
neither pointer provenance nor lifetime nor callable admission. Inexact and
transitive accesses remain unresolved. `contract.yaml` and its four cuts were
not changed. No guest execution or verifier admission is claimed.

Raw target statuses and paired `pahole` output are under
`results/p-second-hop-20261002/raw/`; the short console summary is
`results/p-second-hop-20261002-run.log`. Reproduce with:

```sh
python3 tools/componentizer/plan/import_second_hop_compare.py \
  --nested-report results/p-nested-layout-20261002/raw/import-types/layouts/nested-layout-checks.tsv \
  --build results/p-planner-20261001/build \
  --out results/p-second-hop-20261002/raw
```
