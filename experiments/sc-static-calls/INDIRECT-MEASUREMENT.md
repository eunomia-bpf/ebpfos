# Indirect calls in the closure measurement

**8 configured-image functions leave the indirect-call barrier. The frozen admission headline is 73/21,462 (0.3401%).**

This uses M2’s configured_coverage, configured_barriers and admitted_closures on the static-call-lowered graph before and after indirect-call lowering. The saved canonical image denominator and one frozen admission input are used for both. No new source admission is inferred from a direct call or dispatch.

The pass lowers 21 closed target flows in this comparison. Their dispatch bodies retain every candidate as an actual direct call; source call metadata also retains the whole set. Canonical field sets remain open because unattributed writes (including integer representations), copies, opaque call effects and incomplete registration effects still need to be resolved. No source field is encoded in the canonical image. Resolving a call still retains all of its targets’ transitive dependencies. Private callback parameter producers and readers use the same encoded representation.

| First structural barrier | Before indirect lowering | After |
| --- | ---: | ---: |
| `no_root_ir_body` | 497 | 497 |
| `closure_reaches_unavailable_body` | 13,714 | 13,721 |
| `closure_reaches_unresolved_indirect_call` | 1,324 | 1,316 |
| `closed_direct_graph_unverified` | 5,854 | 5,855 |
| `closed_direct_graph_admitted` | 73 | 73 |

| Next barrier for departing functions | Functions |
| --- | ---: |
| `closed_direct_graph_unverified` | 1 |
| `closure_reaches_unavailable_body` | 7 |

Raw per-function transitions and frozen input: `results/sc-source-effects-20261007/measurement-total/`.

[Discovery](INDIRECT.md), [compiler representation](../../tools/componentizer/indirect_calls/README.md).

Reproduce:

```sh
python3 experiments/sc-static-calls/measure-indirect.py \
  --before results/sc-static-fields-20261007/lowered-census.json \
  --after results/sc-source-effects-20261007/lowered-census.json \
  --outcomes results/sc-static-fields-20261007/measurement/outcomes-input.json \
  --out results/sc-source-effects-20261007/measurement-total
```
