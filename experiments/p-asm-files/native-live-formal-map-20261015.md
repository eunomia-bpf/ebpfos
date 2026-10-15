# Preserve projected-formal contracts

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Shared Boolean debug mapping; preserve context annotations through both ABI exporters | WK pending; **2 providers advanced**, common set **164/164**, original IR losses **0** | One final frozen KVM native/native family: **8,192 result/store comparisons, 0 differences**; 62 host checks |

All13 live-formal entries regenerate. Context expressions retain exact text,
parameter names and types; erased/changed referenced formals, unknown annotations
and unsupported identifier spellings refuse. `rht_unlock` regains its original
`context_release` tag. All164 parameter/result BTF graphs match; function tags
are compared separately. Changing record layout rejects88 graphs.

The complete provider IR set occupies67 original owning units, each provider
defined once. SC’s combined-image integration and registration remain pending;
no scheduler/BPF execution, new admission or timing is claimed. Matching direct
calls remain unchanged. [Existing cost scope](native-direct-cost-20261015.md).
Raw: `results/p-native-live-formal-map-20261015/`, including initial typed-metadata
iterator failure, both class replays and native guests; `final-family-frozen/`
supplies the execution claim. `final-native-units.tar.gz` is the complete handoff
under `native/`. Final class outputs are byte-identical to the checked units.

[Counts](native-live-formal-map-20261015-counts.csv), [class](native-live-formal-map-20261015-class.csv), [contracts](native-live-formal-map-20261015-contracts.csv), [controls](native-live-formal-map-20261015-controls.csv), [original IR](native-live-formal-map-20261015-original-ir.csv), [replay](native-live-formal-map-20261015-replay.csv), [providers](native-live-formal-map-20261015-providers.csv), [owners](native-live-formal-map-20261015-owners.csv).
