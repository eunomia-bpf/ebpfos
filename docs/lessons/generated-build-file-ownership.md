# An earlier root build left generated files unwritable

Reusing generated products across users can stop an otherwise valid experiment before compilation or guest execution. This is a build ownership failure, not a BPF rejection.

## What happened

The 2026-08-18 [historical runtime-graph-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) records the first committed-SHA invocation failing before QEMU because root-owned generated BPF objects were unwritable by vscode. After checking `.build` and `results` resolved inside the workspace, ownership was normalized and the clean `16e15341` run completed. Raw `/home/will/workspace/ebpfos/results/provider-graph-combined-committed-20260818a`; the rejected invocation provides no guest evidence.

## Root cause

The build tree retained ownership from an earlier privileged invocation, as the result document explicitly reports.

## Options and trade-offs

A fresh output tree avoids the stale products but spends disk/build effort. Correcting only known generated workspace products preserves reusable inputs; broad recursive permission changes can affect unrelated owners and credentials. The repair changes neither Linux fidelity nor stock verification. Any build-time comparison must separate this preflight failure from execution performance.

## Decision and rule location

[AGENTS.md Git and execution workflow](../../AGENTS.md) owns shared-state protection, credentials and honest evidence. This historical ownership problem was repaired.

## Notice it early

Check write access with the actual build user before launching a guest. Confirm the resolved generated path before changing ownership.
