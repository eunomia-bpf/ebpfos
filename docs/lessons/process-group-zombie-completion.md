# A remaining process-group member did not establish a live Spindle process

Process-group existence and live application execution are different observations; a cleanup predicate can reject a finished workload.

## What happened

On 2026-08-02 [4563b2f3](https://github.com/eunomia-bpf/ebpfos/commit/4563b2f3) records Spindle exiting zero with empty stderr, 94 reads and 92 stores, then an EBUSY check because `kill(-pgid, 0)` still found a member. The final executable scan found no live Spindle binary. [The repair record](https://github.com/eunomia-bpf/ebpfos/blob/4563b2f3/docs/tmp/2026-08-02-w6-spindle-attempt-4-repair.md) retains `results/experiments/spindle-staging-preflight/20260729T164002Z-spindle03/`; no BPF comparison ran.

The August 2 [W5 attempt-4 result](https://github.com/eunomia-bpf/ebpfos/blob/d831e02b/docs/tmp/2026-08-02-w5-attempt-4-result-and-attempt-5-plan.md) separately records the official DMTCP pathvirt autotest completing checkpoint/restart, then finding PID 980 in group 969 after SIGKILL cleanup. The retained artifact lacks process state, executable and parent, so a zombie diagnosis remains unproven. The run stopped before all three focal conditions. The revised plan retained the host source-positive autotest and removed its redundant in-guest repetition; the same-application PathTranslator condition remained required. Raw: results/experiments/checkpoint-restore-preflight/20260802T095000Z-w5-attempt04/. Removing an unrelated prerequisite can reduce effort while preserving the actual oracle; it cannot excuse residual live processes from the focal workload.

## Root cause

The October 11 [SC source/ranking check](../../experiments/sc-static-calls/CORE-FIELD-PREREQUISITES-20261011.md)
records a related completion mistake: a Python `Popen` returned a build PID,
then the tool session ended without a completion status or executable. The
query invocation returned 127. A foreground tool session retained the build's
zero exit status and produced the executable used by the final check. Raw
`results/sc-core-field-prerequisites-20261011.tar.gz` keeps both attempts.
The disappearance's cause is not established; a launch PID alone proves
neither successful compilation nor a surviving application.

A zombie can retain process-group membership. The old predicate could not distinguish that state; the record does not prove the exact remaining PID was a zombie.

## Options and trade-offs

Waiting for the direct child and separately checking live executables preserved completion and leak detection at modest diagnostic effort. Keeping group kill on timeout retained cleanup. Ignoring all descendants would be weaker. Linux and stock verification remain unchanged; P4 claims depend on actual workload completion, not an unrelated group predicate.

## Decision and rule location

The historical runner separates child status from live-process cleanup. [AGENTS.md](../../AGENTS.md) owns honest evidence and its limits.

## Notice it early

Retain PID state, executable and parent together with waitpid status before diagnosing a lingering process.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [unnecessary admission gates](unnecessary-admission-gates.md).
