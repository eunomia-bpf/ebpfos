# Static calls in the closure measurement

**53 functions leave the unavailable-body barrier. The frozen admission headline remains 73/21,462 (0.3401%).**

This runs M2’s existing configured_coverage, configured_barriers and admitted_closures functions on the original and compiler-lowered graphs. The original saved image denominator is reused; the changed persistent ELF is not recounted. Source bodies and historical admission records are unchanged. Binding entries add candidate target edges and an open edge for every unresolved target set. The 374 original image trampoline symbols retain the no-root-IR-body classification: a compiler binding is not a compiled trampoline function.

| First structural barrier | Original | With bound static calls |
| --- | ---: | ---: |
| `no_root_ir_body` | 497 | 497 |
| `closure_reaches_unavailable_body` | 13,767 | 13,714 |
| `closure_reaches_unresolved_indirect_call` | 1,271 | 1,324 |
| `closed_direct_graph_unverified` | 5,854 | 5,854 |
| `closed_direct_graph_admitted` | 73 | 73 |

| Next barrier for functions leaving unavailable bodies | Functions |
| --- | ---: |
| `closure_reaches_unresolved_indirect_call` | 53 |

The earlier bound-call graph reported 4,998 functions leaving unavailable bodies. Following typed source field initializers and stores restores unavailable-body dependencies for 4,945 of those functions. The trampoline call remains lowered, but candidate target closures can still reach missing bodies. Generic callback fields and dynamic tracepoint registration conservatively connect candidate functions across bindings; these open sets require source effect information before they can be narrowed. The earlier graph omitted these dependencies. Both graphs use the same frozen admission input.

The change removes an assembly-body obligation at the call site. It does not complete the mutable target set, admit a caller, prove tracepoint registration effects or implement runtime publication. NULL/RET0 and mismatched probe prototypes remain open. Compiler selection refuses such entries. Complete subsystem admissions and concurrent switches stay unchanged; all-eBPF boot and BusyBox remain untested.

Raw transitions and the frozen admission input: `results/sc-static-fields-20261007/measurement/`. [Discovery](DISCOVERY.md), [compiler representation](../../tools/componentizer/static_calls/README.md).

Reproduce this graph comparison with the frozen admission input:

```sh
python3 experiments/sc-static-calls/measure.py \
  --lowered results/sc-static-fields-20261007/lowered-census.json \
  --previous-lowered results/sc-static-calls-20261007/lowered-census.json \
  --outcomes results/sc-static-calls-20261007/measurement/outcomes-input.json \
  --out results/sc-static-fields-20261007/measurement
```
