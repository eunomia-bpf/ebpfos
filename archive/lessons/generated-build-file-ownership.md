# An earlier root build left generated files unwritable

Reusing generated products across users can stop an otherwise valid experiment before compilation or guest execution. This is a build ownership failure, not a BPF rejection.

## What happened

The 2026-08-18 [historical runtime-graph-result](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) records the first committed-SHA invocation failing before QEMU because root-owned generated BPF objects were unwritable by vscode. After checking `.build` and `results` resolved inside the workspace, ownership was normalized and the clean `16e15341` run completed. Raw `/home/will/workspace/ebpfos/results/provider-graph-combined-committed-20260818a`; the rejected invocation provides no guest evidence.

The [whole graph report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) identifies the successful pair as [parent 16e15341](https://github.com/eunomia-bpf/ebpfos/commit/16e153411f947edab9c9025eaa44f8ec8d35b90a) and [kernel 12c47d2e](https://github.com/eunomia-bpf/ebpfos-linux/commit/12c47d2e4f9fea24deeb2cefaef8201978f4f118). The rerun used the `fault-test` profile and existing `.build/kernel-x86_64-fault-signed-20260817g` output. It completed as `vscode`, exit zero, with the report's signed-admission, recovery, provider-verifier and overall markers. The host descriptor test and bootable-image build are separately reported diagnostics; the retained KVM rerun supplies the guest evidence. The report explicitly found no hosted check runs or commit statuses at inspection time. These are attributed historical results, not new execution.

The [same report](https://github.com/eunomia-bpf/ebpfos/blob/e40a3a1/docs/tmp/provider-split-20260818/runtime-graph-result.md) limits the runtime result to a one-slot combined reader/writer graph; its host representation could describe a split pair, while kernel dispatch still accepted only the combined form. Fixing write permission therefore enabled this particular guest experiment, not all graph shapes or stock-verifier admission of today's compiled runtime.

## Root cause

The build tree retained ownership from an earlier privileged invocation, as the result document explicitly reports.

## Options and trade-offs

A fresh output tree avoids the stale products but spends disk/build effort. Correcting only known generated workspace products preserves reusable inputs; broad recursive permission changes can affect unrelated owners and credentials. The repair changes neither Linux fidelity nor stock verification. Any build-time comparison must separate this preflight failure from execution performance.

## Decision and rule location

[AGENTS.md Git and execution workflow](../../AGENTS.md) owns shared-state protection, credentials and honest evidence. This historical ownership problem was repaired. The [current design](../../docs/design.md) replaces native runtime scaffolding with compiled code. The reusable lesson is to repair the observed generated-file ownership under the actual build user; the old signed fault-test protocol is not an architecture requirement.

## Notice it early

Check write access with the actual build user before launching a guest. Confirm the resolved generated path before changing ownership. Record which generated object was unwritable and which user attempted the build. Successful host compilation and a later guest marker answer different questions; neither makes the refused pre-QEMU attempt an executed control.
