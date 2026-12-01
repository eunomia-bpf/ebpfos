# MSR DEFAULT archived control

Raw: `results/p-msr-default-20261009.tar.gz`. [Original 1](p-msr-default-20261009.tar.gz.001.csv) retain selected commands, summary fields, original diagnostics and verdicts. [Prior technical narrative](p-msr-default-20261009.tar.gz.analysis-history.csv) preserves the former report verbatim, including its historical observations and scope.

| Rule / record | Functions newly admitted | Differential test |
| --- | --- | --- |
| Archived msr default archived control | None newly measured by this maintenance | Saved control/diagnostic observations in the original CSV; no rerun |

## Current result and open problems

The saved summary reports matching native/BPF cases with zero differences, controls for handler data/register overlap/missing image descriptor, and an unmeasured image admission delta. That bounded control does not establish general MSR behavior or Linux admission.

The original report and CSV refer to the archived inputs and compiler/image identities actually recorded there. Missing identities and invocations remain unknown; no current source state is substituted. Source inventories, object headers, host compilation and verifier processing lines do not by themselves establish executed native/BPF equivalence. Repeated diagnostics do not count as independent experiments. The original bounded control does not establish arbitrary interleavings, whole-kernel admission, all-eBPF boot or BusyBox.

Current per-function admission belongs to WK, separately from these archived observations.

This maintenance changes documentation/storage only. It ran no compiler, verifier, KVM, whole-image round or fixture and copied no canonical IR/BTF/image.

## Retention

Another workstream recorded raw retirement at `88b402a10` after evidence publication. M2 did not delete this raw. The analysis and every linked CSV were already pushed at that recorded retirement; the original paths are historical and no rerun is claimed. The shared index records raw availability; companion links are reconciled separately.
