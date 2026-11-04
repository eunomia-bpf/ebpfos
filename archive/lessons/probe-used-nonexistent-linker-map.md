# A probe used a linker-map filename that did not exist

A failed source query can leave an empty output file when its required input path is wrong. Parsing that empty file as a completed analysis can obscure the earlier preparation failure.

## What happened

On 2026-10-10 [9649df01](https://github.com/eunomia-bpf/ebpfos/commit/9649df012af40acf54b0f7026697393e87e33db3) retained an MC-index probe's failed first command. It used nonexistent `vmlinux.map`; the canonical map was `linker.map`. `proof.log` says `LLVM ERROR: cannot read linker map`, and `proof.json` is empty. The reproduction note names the corrected input and later probe logs. The [archive analysis and diagnostic CSV](../history/data/p-mc-index-20261010.tar.gz.md) preserve the empty-file failure separately from the completed unchanged-overlay result. Raw: `results/p-mc-index-20261010.tar.gz: proof.log`, `proof.json`, `reproduction.txt`. This is a host preparation failure, not an absent successful JSON result to reconstruct.

## Root cause

The command guessed an input basename rather than using the canonical path. The saved producer failure explains the empty result; no missing caller, source defect or verifier outcome follows from that attempt.

## Options and trade-offs

Using the actual canonical path costs little and reads the large inputs in place. Copying or renaming inputs wastes shared disk and can detach the probe from the real image. Treating parse failure as a completed query invents evidence; retaining the producer error and correcting the command preserves scope. This is orchestration work under [AGENTS.md](../../AGENTS.md) and [Design Measurement](../../docs/design.md), with no Linux change, stock relaxation or measured runtime effect.

## Decision and rule location

The reproduction note records `linker.map`; the failed artifact remains evidence of the earlier command. [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns honest outputs and retained analysis/extracts.

## Notice it early

Read the producer exit and log before consuming its result. An empty file after a failed command is not a valid empty analysis. Confirm the existing canonical filename without duplicating its contents.

## Related lessons

[Linker map data versus code](linker-map-data-as-code.md), [scoped compiler environment](scoped-compiler-stage-environment.md), [report key mismatch](mc-index-extract-used-wrong-function-key.md).
