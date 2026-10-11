# Fault-observation archive

Raw: `results/p-fault-observation-20261009.tar.gz`. [Original 1](p-fault-observation-20261009.tar.gz.001.csv) retain selected commands, summary fields, original diagnostics and verdicts. [Prior technical narrative](p-fault-observation-20261009.tar.gz.analysis-history.csv) preserves the former report verbatim, including its historical observations and scope.

| Rule / record | Functions newly admitted | Differential test |
| --- | --- | --- |
| Archived fault-observation archive | None newly measured by this maintenance | Saved control/diagnostic observations in the original CSV; no rerun |

## Current result and open problems

No invocation or guest success was recovered in the selected text. Artifact and summary observations remain in the extract; filenames and object inventories do not establish execution.

The original report and CSV refer to the archived inputs and compiler/image identities actually recorded there. Missing identities and invocations remain unknown; no current source state is substituted. Source inventories, object headers, host compilation and verifier processing lines do not by themselves establish executed native/BPF equivalence. Repeated diagnostics do not count as independent experiments. The original bounded control does not establish arbitrary interleavings, whole-kernel admission, all-eBPF boot or BusyBox.

[Lane history](../2026-10-10-p-asm-files-rounds.md). Current per-function admission belongs to WK, separately from these archived observations.

This maintenance changes documentation/storage only. It ran no compiler, verifier, KVM, whole-image round or fixture and copied no canonical IR/BTF/image.

## Retention

Raw removed after this analysis and every linked CSV were pushed (commit `1e16b47b`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
