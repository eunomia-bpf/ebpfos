# Fixed native stack code transport: deferred control

Raw: `results/sc-stack-code-transport-20261009.tar.gz`. [Key CSV](sc-stack-code-transport-20261009.tar.gz.001.csv); [all companion CSVs](INDEX.md) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Fixed native stack records retain every exact code slot; candidate not shipped | 0 credited; no canonical effect or closed-set change | Saved identical final host control passes candidate and fails baseline; KVM differential not executed. |

## Current result and open problems

The saved decision defers this candidate because canonical target sets, calls, writes and binding/effect reports do not change. It repairs neither prioritized compiler hub, `__ebpfos_bound_apic_call_read` nor `ktime_get_with_offset`. The candidate source paths were restored to their committed baseline; only the historical report was shipped.

The summary compares against SC `ba3e7697`. All existing fields, targets, prototypes, callback arguments, source identities, assembly body calls, object effects and static bindings remain retained. Saved removed/added/scoped/source/field/object deltas are empty; no field closes, no source set or admission is inferred. The C++ unit control distinguishes the stack candidate: baseline builds then fails the same final control, candidate passes; guarded/merged builds and static/indirect suites pass. These are host diagnostics, not executed Linux functions.

The initial comparison-attempt check records `resolved_writes_are_native_data_or_scoped_fields=false`; the final decision keeps no claimed canonical effect refinement. Prior assembly-image comparison is unequal, with both original image hashes retained. The earlier comparison references the published code-transport-field record, whose raw has since been retired; its preserved CSV observations remain available.

Historical WK 121314 regression accounting assigns none of its recorded losses to SC. It is a saved ownership snapshot, not today's admission delta. The original LLVM 18.1.3 commands, identities, failed controls, unresolved effects and early missing-file failures remain explicit in the CSVs. No new target binding, compiler change, stock admission, KVM execution, semantic proof or boot/BusyBox result follows.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `3db5afc7`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
