# The chosen attach API enabled undefined policy composition

A convenient attachment API can introduce ordering and hierarchy semantics that the component or policy contract never defined.

## What happened

The 2026-06-13 [attach-ABI review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) found that libbpf’s cgroup link path implied BPF_F_ALLOW_MULTI while namei_ext specified one policy. It also found unrelated expected_attach_type values accepted at load. The repair used direct attach, rejected unsupported composition flags/link creation and tested actual load/attach outcomes. Raw `results/phase1/20260613T180909Z-d82e6c0b/` and `...182237Z-e34d8cfa/`; these were modified-kernel namei tests.

## Root cause

Generic cgroup attachment supplied broader composition semantics than the new path-view ABI; its reviewers identified both mismatches.

## Options and trade-offs

A single-policy restriction made the old ABI cheap and explainable but limited supported composition. Defining ordered policies or changing generic link behavior costs semantics, lifetime and kernel maintenance work. Today’s product uses typed compiled component exports and coherent replacement, rather than rebuilding this subsystem hook. Stock load safety alone does not settle composition or its performance.

## Decision and rule location

The historical ABI was narrowed and the route retired. [Design typed components and replacement](../design.md) owns real call/publication contracts; [AGENTS.md Product architecture](../../AGENTS.md) excludes per-subsystem takeover mechanisms.

## Notice it early

Inspect the actual load flags, attach flags, inheritance and update path before choosing an API. Test conflicting decisions and attachment lifetime explicitly.
