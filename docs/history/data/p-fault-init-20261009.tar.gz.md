# Privileged stack-read diagnostic and restored control

Raw: `results/p-fault-init-20261009.tar.gz`. [Key CSV](p-fault-init-20261009.tar.gz.001.csv) preserves saved commands, identities, verdicts and prior technical observations. This review uses saved evidence; it launches no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Discard the extra initialization guard; preserve the existing typed exception-load rule | 0 Linux functions credited; no whole-image admission result | Restored control: 1,024 native/eBPF KVM pairs, zero differences; short and null sources rejected. |

## Current result and open problems

Stock policy permits uninitialized stack reads when CAP_PERFMON applies. Both typed-call and ordinary-byte-load diagnostics admitted the load-only control; neither uninitialized program was executed. The expected rejection was incorrect. Extra initialization reads and their assertion were discarded; the saved record reports committed compiler and L1 code unchanged. See the [existing privilege lesson](../../lessons/privileged-stack-reads.md).

The first `after` attempt failed BPF admission with -EACCES. `after-byte` executed the readable-source family but exited with failure when its uninitialized-source rejection expectation was unmet. These are separate from `restored`, whose summary records matching paired results and both stock rejection controls. Native fault count is zero: type-3 recovery and page-crossing type-20 recovery were not exercised. No undefined-input equivalence claim follows from privileged admission.

The CSV preserves the saved commands, separately generated native/BPF image identities, stock policy, reverted diagnostic source/patch, restored summary and prior report. Its nested configured-image attempt was interrupted before stock admission and has no whole-image result; its controller and interruption records are retained separately. The archived compiler uses LLVM 18.1.3 and the saved four-vCPU guests use Linux 7.1.8+; these images do not replace canonical WK. Complete fault recovery, kernel boot and BusyBox remain open.

Missing identities remain unknown. Extracted log repetitions retain occurrence counts and source coordinates, with no claim to preserve their full ordering. Historical raw paths identify the original record.

## Retention

The shared cleanup removed raw after this analysis and its CSV were pushed (commit `9fcdf0bc`). The linked CSV preserves the selected observations and retirement record. Historical raw paths identify the original run; no rerun or additional deletion is claimed.
