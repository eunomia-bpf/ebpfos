# Removing an absence action left whiteout semantics unexpressed

Reducing an interface to emphasize its distinguishing feature can remove an operation required by the real workload. Aliasing an existing name is not equivalent to making that name absent from both lookup and enumeration.

## What happened

The [June 13 ABI redesign](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-pass-redirect-abi-redesign.md) removed HIDE/DENY and their tests to distinguish pathname redirection from LSM-style mediation. The [July 13 HIDE implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-namei-ext-hide-action-implementation.md) then stated that same-parent REDIRECT could not represent the AgentFS-derived whiteout/delete requirement. It restored HIDE as lookup ENOENT plus readdir suppression; modified-kernel KVM `results/phase1/20260713T014740Z-efb9dc00/` checked stat/open/access absence, continued directory entries, detach restoration and old redirect cases. The record withheld a complete workspace result and left create-over-hidden-name and synthetic enumeration outside its scope.

## Root cause

The June choice was made around mechanism positioning before the later workspace effect requirements were enforced. The July report directly establishes the missing absence operation; calling the earlier simplification a workload-coverage wrong turn is an inference from the two records, not a failed June whiteout execution.

## Options and trade-offs

A small PASS/REDIRECT surface reduces implementation and verifier-interface effort, but cannot satisfy that absence oracle. Explicit HIDE adds one validated result and matching lookup/iteration semantics while retaining lower-FS ownership; it does not supply general authorization, creation semantics or replacement entries. Full filesystem ownership covers more operations at much higher implementation cost. Today’s design compiles the unmodified Linux behavior and retires this custom hook/verifier ABI; it must preserve whiteout and create behavior through source compilation. The historical functional result established no speed or stock closure admission.

## Decision and rule location

The old hook regained HIDE for the scoped workload and was later retired. [Design P2/P4](../../docs/design.md) owns source fidelity; [AGENTS.md Product architecture](../../AGENTS.md) excludes transitional native/eBPF coexistence. [Directory hiding versus authorization](directory-hiding-versus-access-control.md) records the separate security distinction. Full compiled namespace behavior remains open.

## Notice it early

List source-required return values and enumeration effects before simplifying an interface. Test absence, creation, existing descriptors and detach separately; a renamed listing is not evidence that a lower name is absent.
