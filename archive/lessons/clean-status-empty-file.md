# A clean Git status produced an empty report file

A captured command can legitimately emit no bytes; treating an empty file as missing output can reject the desired state.

## What happened

On 2026-06-13 [006b05e3](https://github.com/eunomia-bpf/ebpfos/commit/006b05e3) changed the Phase 1 report from `test -s kernel-repo-status.txt` to file-existence checks for both repository status files. This is corrective Makefile evidence; this workstream claims no reproduced report run.

## Root cause

Inference from the diff: clean `git status` was represented by an existing empty file, so the nonempty check confused clean state with absent capture.

## Options and trade-offs

Checking existence preserves the distinction at negligible effort/cost. Inventing nonempty placeholder status would obscure the raw command output. The fix affects reporting only, with no Linux or stock-verifier change; it fits P4’s honest evidence rather than adding a new provenance gate.

## Decision and rule location

The historical report predicate was corrected. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns accurate raw evidence and useful checks.

## Notice it early

Test absent, empty-success and nonempty-success outputs separately; match the predicate to the command contract.

## Related lessons

[unnecessary admission gates](unnecessary-admission-gates.md), [workload oracle boundaries](workload-oracle-boundaries.md).
