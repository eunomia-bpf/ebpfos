# Native code transport: retained alternatives

Raw: `results/sc-code-transport-fields-20261009.tar.gz`. [Key CSV](sc-code-transport-fields-20261009.tar.gz.001.csv); [all companion CSVs](INDEX.md) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Exact code transport retains every native slot alternative | 0 credited; saved full WK admission pending | Same final compiler control passes after the rule and fails before it; saved KVM differential pending. |

## Current result and open problems

The CSV preserves final effect accounting against SC baseline `90154cc3`. Exact code-slot transport retains every native alternative. Existing fields, nominal targets, prototypes, callback arguments, assembly body calls, static bindings, object effects and source identities remain retained. One existing copy source and seven call summaries gain an unresolved-field-write effect; ambiguous fields select no target or prototype. Producer sets expand and no field closes. Effect refinements establish no new admission.

Saved guarded and merged builds and static/indirect compiler suites pass. The identical final C++ control compiles under the baseline and fails the new native code-slot assertion; the candidate passes. Canonical IR/BTF and fixed dependency inputs remain stable. The earlier assembly ELF was read from the existing archive into memory; its comparison with the changed canonical ELF remains recorded.

Saved WK 121314 and fixed CORE priority membership are historical references. The earlier [write-domain record](sc-ambiguous-write-domains-20261009.tar.gz.md) now preserves priority observations in committed CSVs; its raw was retired. No new CORE site, selected target, closed source set, KVM execution or stock admission is inferred. Full WK attribution and separate native/BPF differential remained pending in this saved record.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `4dd39fe3`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
