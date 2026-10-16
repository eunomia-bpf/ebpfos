| Rule / group | Functions newly admitted | Differential test |
|---|---|---|
| Explain the first incompatible type; complete124 missing-reference class | 0; advanced0; exporter decisions lost0 | 369 controls;124 native decisions unchanged;115 native/124 canonical original bodies unchanged |
| Largest group:99 getters reach `file` (canonical168B/native160B), including all nine scheduler getters | 0; native-provider cohort must match | All124 getters emit on canonical IR/BTF;0 on published P native IR. Canonical exports/definitions identical before/after |

Remaining groups: nine absent native symbols, six `net_device`, five `bpf_verifier_env`, three `bpf_attach_type`, two `btf_kfunc_kop_desc`. [Ranked group counts](REFERENCE-PROVIDER-LAYOUT-20261016-groups.csv), [every reference and source caller](REFERENCE-PROVIDER-LAYOUT-20261016-references.csv), [checks](REFERENCE-PROVIDER-LAYOUT-20261016-checks.csv), [exact inputs](REFERENCE-PROVIDER-LAYOUT-20261016-inputs.csv). Sizes are first failed type comparisons, not a complete list of downstream differences. P must use matching original native definitions/layouts before emitting/registering these providers; existing ABI, full-graph and lifetime refusals remain. No verifier or code-generation rule changes.

This is the retained published P register-class IR (`eb6217751cb1`), not a fresh latest-image compiler run. Scheduler source32/32 match; P native23/32 match. No new KVM, whole-image batch, admission or closure claim. Raw `results/sc-reference-declarations-20261016/`, scratch `.build/sc-reference-declarations-20261016/`; inputs were borrowed and raw receipts compressed. Initial lazy-metadata and printed-slot comparison failures remain in raw. Retire these paths only after this analysis/CSVs are pushed.

The [subsequent complete field readback](REMOVED-ROUTE-TYPES-20261016.md)
identifies the source revision drift:99 file targets name `f_ebpfos_route`,
six network targets name `ebpfos_route`, both deliberately removed in kernel29b9b93fd
after canonical2d3e88d9f. Align post-removal canonical/native layouts; restoring
the old routes is not the repair. Original counts/export decisions remain unchanged.
