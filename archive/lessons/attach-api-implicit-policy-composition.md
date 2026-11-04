# The chosen attach API enabled undefined policy composition

A convenient attachment API can introduce ordering and hierarchy semantics that the component or policy contract never defined.

## What happened

The 2026-06-13 [attach-ABI review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) found that libbpf’s cgroup link path implied BPF_F_ALLOW_MULTI while namei_ext specified one policy. It also found unrelated expected_attach_type values accepted at load. The repair used direct attach, rejected unsupported composition flags/link creation and tested actual load/attach outcomes. Raw `results/phase1/20260613T180909Z-d82e6c0b/` and `...182237Z-e34d8cfa/`; these were modified-kernel namei tests.

The earlier [whole ABI survey at b3f3e450](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-namei-ext-bpf-abi-survey.md) did propose ordered execution stopping at the first non-PASS result. The [hardening report at the same revision](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) explicitly rejects retaining link attachment with that composition rule: the design had not justified its policy ordering or hierarchy behavior. These are successive design choices collected in the first parent commit, not evidence that both remained supported. The final [Phase 1 design](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/docs/phase1_design.md) permits one policy and no composition. The separate [runner-return lesson](cgroup-runner-return-contract.md) owns the numerical PASS convention.

The report attributes 19 passing functional cases to `20260613T180909Z-d82e6c0b`, then 21 to `20260613T182237Z-e34d8cfa` after adding override/replace rejection coverage. Those are two suite totals with overlapping tests, not 40 distinct composition controls. The [whole functional fixture at b3f3e450](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/tests/functional/namei_ext_functional.c) uses a two-instruction constant-PASS program for raw load/attach probes. It checks a good expected type, wrong ingress type with EINVAL, multi/override/replace flags with EINVAL, and cgroup link creation with EOPNOTSUPP. A probe-load or cgroup-open failure marks the relevant cases failed instead of counting setup failure as rejection. The source is the later PASS/REDIRECT snapshot; it is not a recovered binary of the earlier HIDE/DENY runs. No original serial stream was recovered or rerun in this audit.

## Root cause

Generic cgroup attachment supplied broader composition semantics than the new path-view ABI; its reviewers identified both mismatches.

At the actual shared [070ca0e2 kernel pin](https://github.com/eunomia-bpf/ebpfos-linux/blob/070ca0e24090c5b801ef2430b8fe1a87b7a513c2/kernel/bpf/cgroup.c), the complete generic `cgroup_bpf_link_attach` function still calls cgroup_bpf_attach with `BPF_F_ALLOW_MULTI | attr->link_create.flags`. This corroborates the API distinction on a later source snapshot: passing zero link-create flags does not make that path equivalent to direct single-policy attachment. It is not a reread of the unavailable June kernel implementation or a new load verdict.

## Options and trade-offs

A single-policy restriction made the old ABI cheap and explainable but limited supported composition. Defining ordered policies or changing generic link behavior costs semantics, lifetime and kernel maintenance work. Today’s product uses typed compiled component exports and coherent replacement, rather than rebuilding this subsystem hook. Stock load safety alone does not settle composition or its performance.

The [functional source](https://github.com/eunomia-bpf/ebpfos/blob/b3f3e45085a4fb80c8c0e2dee41a041040d10fe8/tests/functional/namei_ext_functional.c) keeps the program object, program FD and cgroup FD, then explicitly calls bpf_prog_detach2 during cleanup. Direct attachment avoided the undefined composition path but retained explicit attachment ownership work. The report separately leaves an fd-owned link lifetime as an upstream-design question; it does not establish a tested single-link replacement protocol. Defining composition would require conflict ordering, inherited-policy behavior and lifetime rules, with more kernel/testing effort. Restricting attachment traded that flexibility for a smaller claim. No pair of conflicting policies, nested-cgroup transition or replacement-under-load control appears in this fixture; that is a bounded source observation, not an executed negative case. The reported benchmark rows do not isolate attachment or composition cost.

Today [typed exports and coherent publication](../../docs/design.md) must define the actual call/update contract while keeping source behavior and stock admission. The lesson transfers that API discipline, not the retired subsystem route or its custom load restrictions. The old restriction is settled; component replacement/lifetime correctness remains a separate current obligation.

## Decision and rule location

The historical ABI was narrowed and the route retired. [Design typed components and replacement](../../docs/design.md) owns real call/publication contracts; [AGENTS.md Product architecture](../../AGENTS.md) excludes per-subsystem takeover mechanisms.

## Notice it early

Inspect the actual load flags, attach flags, inheritance and update path before choosing an API. Test conflicting decisions and attachment lifetime explicitly where composition is actually intended. Separate program load, runtime attachment and teardown evidence; the historical good-load probe alone did not exercise policy dispatch. These are proposed early checks, not controls executed by this lane.
