# Typed exception loads: saved control

Raw: `results/p-fault-loads-20261009.tar.gz`. [Key CSV](p-fault-loads-20261009.tar.gz.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| MC MOV64rm type 20 keeps the typed eight-byte source and original zero-padding handler | 0 in the saved scoped check; WK attribution unmeasured | Saved family-final-v3: 1,024 separate native/eBPF KVM pairs, zero differences; seven-byte map and null source rejected. |

## Current result and open problems

The source-derived exception-load rule compiles `sized_strscpy` in the saved WK pipeline; its independent check still rejects nullable-pointer arithmetic. `copy_from_kernel_nofault` retains type-3 register/recovery and GS-storage obligations. The archived hub replay preserves each before/after compiler result, not an admitted-function delta. File lifting adds `csum_partial_copy_generic` with no lost lifted rows; aliases and unavailable bodies remain explicit. Lifting and overlapping blocked-closure rankings are not admissions.

The final family control exercises readable typed sources with no native faults. Type-3 recovery and page-crossing type-20 recovery remain untested; unknown kernel addresses and P7 incoming register context remain open. Null-source and undersized-source stock rejection are separate negative controls. No probe-read substitution is inferred. The CSV retains final control scope, compiler commands, generated guest image identities, hub replay and initial failed attempts, plus the prior report. Its native and BPF guests use separately recorded images; neither substitutes for canonical WK's image or establishes whole-kernel boot/BusyBox. Existing host controls are diagnostic; M2 launched no execution.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

Raw was retired by DA after this analysis and its CSV were pushed (commit `1b60c9bc`). The [INDEX](INDEX.md) records retirement. Historical raw paths identify the original run; the linked CSV preserves its selected evidence. No additional deletion or execution is claimed here.
