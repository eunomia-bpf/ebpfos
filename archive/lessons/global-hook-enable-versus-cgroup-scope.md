# Global hook enablement affected cgroups without a policy

A globally enabled pathname hook can impose work on tasks with no effective policy when it changes lookup mode before checking the task’s cgroup. A per-cgroup attachment therefore does not by itself establish per-cgroup overhead isolation.

## What happened

The [July 16 review](https://github.com/eunomia-bpf/ebpfos/blob/3022791a/docs/review/技术担忧清单-2026-07-16.md), implementation concern 2, traces the historical global static key and ECHILD fallback before the effective-cgroup check. It explicitly marks the bystander cost’s direction as a source inference and its magnitude as unmeasured; it also notes a root-cgroup attachment did not demonstrate separation. Its 1,065/611-ns comparison changed path depth and timing and was rejected as quantitative evidence. The earlier [June 15 dispatch survey](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-namei-ext-dispatch-context-cost-survey.md) distinguishes global enablement from the current effective program array. These records establish a historical source-level scope concern, not a newly measured slowdown of an unattached cgroup.

## Root cause

The proposed fast-path guard answered whether any policy existed globally, but fallback occurred before the narrower question of whether this operation had a policy. Inference: global activation widened the cost domain beyond the advertised attachment domain.

## Options and trade-offs

A global disabled branch is cheap when no policy exists, but an enabled system needs another decision if unrelated tasks should retain their normal path. Checking actual effective scope earlier can avoid unnecessary fallback at lookup/ordering effort. Object-local marking or separate dispatch can reduce work but needs correct lifetime, inheritance and policy-update semantics. Keeping the broader path is acceptable only with its actual scope and cost disclosed. Today compiling Linux’s actual branches fits P4/P7; neither a zero-work program nor stock admission isolates costs. A faithful optimization needs matched active, inactive and bystander measurements, not a verifier change.

## Decision and rule location

The old hook was retired; the July 16 record left the bystander experiment unfinished. [Design Performance/Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own actual comparisons and scope. The magnitude of this historical bystander effect remains **open**, with no current compiler overhead claim.

## Notice it early

Attach a policy to a non-root cgroup while measuring the identical path in another cgroup. Follow every branch before the effective-policy check, including RCU retry, and compare against a never-enabled control.
