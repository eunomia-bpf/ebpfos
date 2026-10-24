# A remaining process-group member did not establish a live Spindle process

Process-group existence and live application execution are different observations; a cleanup predicate can reject a finished workload.

The [October22 eight-caller CRC trial](../../experiments/eval/git-crc-eight-budget-20261022/interrupted/analysis.md) retained two completed calibration guests and one keep decision, but its foreground runner and owned QEMU were absent before any future readback. The saved state still said running; termination cause and lost future cost are unknown. A state file or launch PID did not establish live execution. The replacement uses a detached supervisor that records the real runner exit status; finalization requires that exit and the completed audit. Keep the interrupted attempt and give its missing future no benefit credit.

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

Retain PID state, executable and parent together with waitpid status before diagnosing a lingering process. The [orphan owner test](../../experiments/rt-live/orphan-owner-task-versions-20261023/analysis.md) preserves native EACCES from unprivileged child /proc syscall inspection and a compound first-migration refusal after inherited affinity. Keep privileged observations in the driver and initialize the child starting CPU; distinguish a terminated worker from a reaped parent.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [unnecessary admission gates](unnecessary-admission-gates.md).

The October21 [RT complete process-view request](../../experiments/rt-live/complete-process-views-20261021/analysis.md) first preserves both selected versions but refuses a synchronous probe with EBUSY while an application owns the service's background tree. Sharing that owner's `waitpid(-1)` drain would steal unrelated descendants. A separate subreaper now owns the synchronous tree, closes copied controller descriptors except explicit view exports, and is waited for by PID; the background channel and uncertain-offer leases remain with their original owner. Real host descendants and KVM probes check the separation. The initial host receipt checker also refused this valid overlap; its corrected accounting preserves the background job and leases until their own join. Both failed report runs remain separate from the final native comparisons.

The October21 [RT publication-recovery run](../../experiments/rt-live/publication-recovery-live-views-20261021/analysis.md) exposed the same receipt ownership trap for an execution request blocked before launch. An explicit unknown-selection refusal starts no child and must leave the background owner intact; conversely, a pending-recovery receipt claiming a child or supervisor must fail. Preserve both the real KVM refusal and the forged-receipt regression.

The [October21 observer-release check](../../experiments/rt-live/observer-release-live-views-20261021/analysis.md) initially sent `wait_ms` to a status request that accepts `lifetime_wait_ms`; the ignored option produced one immediate program-ID lookup after application join. Older IDs still present in that sample were not a leak verdict. A fresh native/compiled pair uses the existing polling option and sees the old IDs gone while active counter targets remain. Application descendant ownership, deferred kernel reference release and diagnostic program-ID polling are separate observations; the query does not establish a release barrier. The [retired state-batch check](../../experiments/rt-live/retired-state-batch-process-20261022/analysis.md) initially expected immediate reclamation while two groups still held other retired versions. Use `lifetime_candidates` with `lifetime_wait_ms` to poll only the intended retired handles; the response still lists all IDs, including unrelated versions retained by live tasks. The [zombie-retention check](../../experiments/rt-live/live-batch-zombie-retention-20261022/analysis.md) observes waitid WNOWAIT, /proc state Z and a frozen child counter: nine replacement program IDs remain until waitpid reaps the child while both older versions progress. Its initial native-only fixture returned early even for a live-child poll and stopped parent servicing; continuing parent work until a waitable exit fixed the fixture. The [two-child check](../../experiments/rt-live/live-batch-sibling-retention-20261022/analysis.md) reaps one executed child while the other continues checked queries: all nine replacement program IDs remain until the last child is also killed and reaped, with both older versions progressing through each transition. The [October22 staggered last-thread check](../../experiments/rt-live/staggered-last-thread-retirement-20261022/analysis.md) found the workload parent still owning both inherited view descriptors: output equality and a reaped first group left its old program IDs available through the full diagnostic wait. Close the parent handoff after cloning groups before attributing retention or reclamation to task references alone; preserve the initial pair and qualify the preceding producer-closure report. The [UID addition check](../../experiments/rt-live/uid-addition-live-batch-process-20261022/analysis.md) initially rejected two offered slots naming the same immutable view descriptor. Such aliases are valid: retire each slot through the cooperative API and close each distinct parent handoff descriptor once; do not require distinct descriptors merely because two process groups receive views.

The [October21 orphan-workload check](../../experiments/rt-live/orphan-workload-live-views-20261021/analysis.md) found a failed leader triggering group cancellation during an ordinary drain: an adopted child was reaped with SIGKILL and only 88 of 176 expected output bytes survived. A nonzero leader status reports workload failure; it does not authorize killing descendants that are still completing work. Ordinary completion waits for all owned descendants, while explicit cancellation or a failed leader reap still cancels the group. The corrected KVM run and real-process tests retain background-owner isolation and wrong-readiness cancellation.

The [October23 held-out native CRC comparison](../../experiments/eval/git-crc-heldout-native-20261023/analysis.md) completed both guests and its closed-archive audit, but a separate `/proc` observer arrived after the parent was reaped. Its exit status remains unknown; a vanished PID cannot recover it. Successful guest exits, closed outputs and readers run under direct waits support the retained measurements without another guest, rather than establish that original parent exit. The rerun command now uses a supervisor that owns and waits for its child. The [CSV](../../experiments/eval/git-crc-heldout-native-20261023/results.csv) records matched native jobs; no additional agent decision or credit follows from repairing host readback. The [all-29 16/32-caller readback](../../experiments/eval/witnessed-all32-20261023/analysis.md) also rejected a premature fresh-reader invocation after a zero runner receipt while its supervisor was still finalizing. Wait for those final readers to exit before launching new ones; preserve the guard refusal separately from the healthy runner status.
