# Donor publication did not establish a zero-C kernel

Publishing new code or continuing briefly after a donor cut does not show that all CPUs, live objects, hardware entries and future loads are independent of native Linux.

## What happened

The [June–September phase record](../history/2026-06-to-09-phases.md) traces the 2026-08-21–26 tiny-target and four-CPU publication work: commit `5f98933`, raw `results/selfhost-successor-publication-authoritative-20260825a/`, reported `execution_ready=0`; `c4dd078` recorded bounded nolibc continuation. The [zero-C donor architecture](../history/before-end-state/zero-c-architecture.md) required retirement of native text/data and hardware roots. The [core design study](../history/before-end-state/core-design.md) explicitly marked donor-assisted verifier/JIT service, CR3, interrupt and scheduler ownership, and self-hosting as assumptions. BusyBox success was absent in the [successor retrospective](../history/successor-retrospective.md).

## Root cause

Inference from those explicit assumptions: the publication protocol was tested before its complete execution graph and hardware ownership were established. A donor compiler service is still an external dependency even if it owns no syscall path.

## Options and trade-offs

A donor can cheaply bootstrap experiments and retain native fidelity, but ongoing native execution fails the all-eBPF end state and introduces lifetime obligations. A private successor executor gives control over handoff but violates the stock verifier/JIT architecture. A one-time loader followed by compiled runtime, verifier and JIT fits design P1/P8; it requires substantially more compilation and bootstrap work, and its performance is still an experimental question.

## Decision and rule location

[Design Bootstrap](../design.md) permits a loader that stops running after handoff. The runtime, verifier and JIT thereafter are compiled components; [AGENTS.md](../../AGENTS.md) excludes a project-specific interpreter, JIT or code cache.

## Notice it early

Follow every entry, callback, CPU PC/SP, device root and future component-load dependency. Report bounded continuation and publication separately from a kernel that boots and runs BusyBox.

## Related lessons

[successor verifier frontier](successor-verifier-frontier.md), [native imports](native-imports.md), [switching proof scope](switching-proof-scope.md).
