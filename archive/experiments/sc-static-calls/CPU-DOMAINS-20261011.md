# Preserve per-CPU source domains in call analysis

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Recover decoded GS access domains from retained per-CPU templates, canonical BTF membership and full layout; retain callback overlays and unknown inputs | WK pending; APIC/clock remain open | 102 compiler controls and both suites pass; KVM pending |

The paired C++ query materializes only `queued_spin_lock_slowpath`,
`switch_mm_irqs_off` and `console_lock_spinning_disable_and_check` (CORE).
It removes the false callback writer for the four-byte `qnodes` update:
unknown writers **11→10**, none added. All three instruction/call counts
stay equal. Partial callback writes, erased code, missing templates, changed
layouts, overruns and mixed domains retain their effects. Full-width pointer
loads follow actual BTF slots; scalar bits acquire no pointer contract.

The selected bodies' saved first barrier belongs to U's CPU/context lowering;
this source-effect repair predicts no immediate admission gain. Completed WK
`002309` remains **2,958 own-body / 2,737 closure-complete** of 20,965;
APIC read/write and clock block **9,314 / 9,313 / 9,310** overlapping compiled
roots. No SC-owned admission loss or new image batch/guest execution.

[Key CSV](cpu-domains-20261011.csv). Raw:
`results/sc-cpu-domains-20261011/`, retained as
`results/sc-cpu-domains-20261011.tar.gz`: frozen sources, commands, paired JSON,
controls and saved WK rows. Canonical IR/BTF and descriptor image `675d31bd1`
are read in place. A premature progress read of live JSON failed; final
extraction waits for process completion and validates complete records.
