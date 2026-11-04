# Non-overlapping native bitfields: deferred code transport

Raw: `results/sc-bitfield-code-transport-20261009.tar.gz`. [Key CSV](sc-bitfield-code-transport-20261009.tar.gz.001.csv); [all companion CSVs](INDEX.md) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Non-overlapping native bitfields retain exact code slots; candidate not shipped | 0 credited; no closed target set or call lowering | Saved host build and static/indirect compiler suites pass; KVM differential not executed. |

## Current result and open problems

The saved decision defers the candidate: there is no closed target set, no call lowering and no CORE member effect site. It repairs neither prioritized APIC-read nor clocksource-read hub. Its owned product source was restored to the committed baseline; the historical publication shipped only the report.

Against SC baseline `ba3e7697`, 22 previously unassigned writes become 18 data writes and four scoped callback writes in device construction. Seven object summaries expand; no new field, target producer, null producer, copy source or closed field is credited. Existing fields, targets, prototypes, callback arguments, source identities, assembly body calls, object effects and static bindings remain retained. Field-binding rows retain every target and add writer accounting; the final checks do not claim identical report bytes. These are compiler effects, not newly admitted functions.

The initial comparison-attempt check has `field_binding_targets_and_calls_unchanged=false`; the final checks explicitly separate preserved target/call sets from added writers. Saved guarded build, compiler discovery and static/indirect suites pass. Original commands, image comparisons, early missing-file and assembly failures remain in the CSV. This is historical LLVM 18.1.3 host evidence, with no original Linux-function execution, stock admission or KVM differential inferred. Pending full-WK language in the summary does not override the later deferred/not-shipped decision or attribute today's gains to this candidate. Bounded source checks establish no semantic proof or boot/BusyBox result.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `a99b0e26`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
