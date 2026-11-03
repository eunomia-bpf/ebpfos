# Matching native feature input for isolation

## Question

Does capturing the isolation image's boot CPU features repair its Source assembly abort without changing the compiler or substituting another native image?

## Setup

IMAGE used the retained Native37 image, vmlinux and configured source modules under `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched`. Source uses the qualified rung2 global-type compiler and the shared UNITS cache. The copied rung3 recipe assumed a `feature-bits.tsv` sidecar that this isolation capture did not contain.

The assembly pass aborted with `LLVM ERROR: cannot read machine features`. The actual failing IR, command, log and partial Source receipt are retained under `results/rung4-isolation/full-source/missing-machine-features/`. IMAGE intentionally stopped the invalid Source attempt; its outer receipt records signal termination, not a backend refusal or an OOM.

The existing `tools/compiler.py sections capture-features` command booted the same Native37 image in real KVM with a 2 GiB guest. Its helper read the actual boot CPU capabilities. The completed table was retained beside Native37 vmlinux only after the invalid Source attempt ended. The same failing assembly IR then ran through the unchanged production passes with that table. A fresh Source invocation consumes the coherent input and the same shared cache.

## Results

| Check | Verdict | Seconds | Raw evidence |
|---|---|---:|---|
| Original assembly input without the sidecar | SIGABRT; pre-backend pipeline failure | — | `missing-machine-features/assembly.pipeline-bug.json` and `assembly.gz` |
| Matching Native37 KVM feature capture | Pass | 76.726967 | `features-status.json` and `native-feature-capture/guest.log` |
| Same retained assembly input with captured features | Pass | 0.182730 | `missing-machine-features/assembly-after-status.json` |

Raw paths are relative to `results/rung4-isolation/full-source/`. Exact commands and the interrupted Source receipt remain there. No compiler code or native workload was changed.

## Limits

The feature guest executes the native capture helper. The repaired assembly control is a host compiler diagnostic; it does not execute the compiled Linux body. These results pass neither complete rung4 A nor full-image B. The current Source retry and matched export-kernel build remain separate work. The missing frontend-plugin build failure is also a separate retained observation.

## Conclusion

The abort was an omitted input prerequisite. The existing matching-native KVM capture supplies that prerequisite for every Source unit, and the actual failing assembly input now succeeds unchanged. Complete isolation load/export and AOT parity remain pending.
