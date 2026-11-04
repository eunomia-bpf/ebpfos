# Enclosing atomic: historical regression control

Raw: `results/v-enclosing-atomic-regression-20261009.tar.gz`. [Key CSV](v-enclosing-atomic-regression-20261009.tar.gz.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Previously published a03e02b1 type repair; no new rule | Original internal_container_klist_get recovery pending in this snapshot; fixture acceptance is separate | Saved separate native/eBPF four-vCPU KVM: 4,096 pairs, zero differences; old-type BPF rejected. |

## Current result and open problems

The saved WK 121314 row rejects `internal_container_klist_get` at an access beyond `struct klist_node`, offset 96, size 4. The compiler comparison requires the enclosing 504-byte span and records unchanged executable sections. Original Linux-body execution is unmeasured; this historical archive does not itself establish a subsequent full WK recovery. The current [M2 STATUS](../../../experiments/m2-busybox-set/STATUS.md) owns the completed WK join without per-rule attribution.

The saved differential control uses `v_native_atomic_outputs` under LLVM 18.1.3 and separately boots native and eBPF runners with four vCPUs. It records 4,096 paired cases and zero differences; the old-type baseline fails stock admission with EACCES. Saved initial/final host controls recognize seven positive and ten excluded views, retain executable bytes and distinguish source checks from guest outcomes. The source repair was already published as `a03e02b1`; this is regression evidence, not a new compiler rule.

The identity record preserves the actual execution image hash, canonical input reference and compiler hashes. Its named compiler archive has since been retired; the [published type-regression record](v-wk-type-regressions-20261009.tar.gz.md) preserves its selected diagnostics and source-format recovery. Process exit zero alone is not a guest success, and neither this bounded control nor the historical fixture establishes all-input equivalence, concurrent correctness or kernel boot/BusyBox.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `9e5ff407`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
