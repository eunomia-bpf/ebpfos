# Ambiguous native write domains: compiler effects

Raw: `results/sc-ambiguous-write-domains-20261009.tar.gz`. [Key CSV](sc-ambiguous-write-domains-20261009.tar.gz.001.csv); [all companion CSVs](INDEX.md) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Unknown writes retain every matching native callback field | 0 credited; full WK admission pending | Saved host compiler controls pass after the rule and fail before it; KVM differential pending. |

## Current result and open problems

The CSV preserves the final effect changes against SC baseline `8b28f002`: resolved native writes retain matching fields or null producers, while newly exposed effects remain represented. Existing fields, object effects, source values, call targets, callback arguments, assembly body calls and static bindings are retained. Object producer sets expand; no field closes and no admitted dispatch is inferred.

Saved guarded and merged builds and static/indirect compiler suites pass. The identical final C++ control builds under the baseline and fails at the original per-CPU extent refusal. Initial successful controls are a separate cohort; only final reports define the recorded deltas. Original CPU extents and alternative intermediate merge views remain preserved.

CORE writers include `__page_cache_release` and `mlock_folio_batch`; the fixed CORE membership and latest saved WK graph checks pass. Canonical IR/BTF was referenced in place. The earlier assembly ELF was read from an existing archive into memory; its comparison with the current canonical image is preserved. Host LLVM/compiler diagnostics establish no KVM execution, stock admission, closed source set or semantic proof.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `0f5025eb`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
