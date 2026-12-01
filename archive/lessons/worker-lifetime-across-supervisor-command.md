# A compiler worker disappeared without a completion event

A launched process was counted as ongoing compiler work, then disappeared after reading source without delivering an implementation or a normal completion event. A replacement launch initially had only command-exit survival evidence; a later record reports survival across supervisor turns but no implementation result. Neither establishes why the original process died. Process lifetime and compiler delivery need separate observations. [September 9 recovery](https://github.com/eunomia-bpf/ebpfos/commit/a1b3779e587a9142364741b4ec5e139d73b966a8).

## What happened

At 2026-09-09 14:12 UTC, the [contemporary task record](https://github.com/eunomia-bpf/ebpfos/blob/a1b3779e587a9142364741b4ec5e139d73b966a8/docs/implementation.md) says PID480495 disappeared after source reads, with no implementation result or normal completion event. Its exact termination cause was explicitly unrecorded. The existing OpenCode session was resumed on the configured Qwen27 route as PID482512, with an independent process session, detached stdin and file-backed output. PPID1 and SID482512 were observed after the launch command. The same record explicitly leaves survival across subsequent supervisor turns unverified; these are historical observations, not processes inspected or launched by this documentation workstream.

The recovery retained the worker's cache-publication task and alias findings: `slab.slab_cache` and a field-sensitive stack copy through `detached_freelist.s`. It named the event path `/tmp/opencode/cache-publication-20260909/detached.jsonl`; this temporary path is an attributed historical location, not a retained results dataset or an assertion that it still exists. Source inspection did not complete publication/lifetime closure, produce new product code or supply BusyBox/KVM evidence. The [commit](https://github.com/eunomia-bpf/ebpfos/commit/a1b3779e587a9142364741b4ec5e139d73b966a8) added launch guidance to the [historical milestone skill](https://github.com/eunomia-bpf/ebpfos/blob/a1b3779e587a9142364741b4ec5e139d73b966a8/.agents/skills/ebpfos-milestone-delivery/SKILL.md); that skill is read here as historical evidence, not invoked as a current workflow.

Later on September 9 [4f4560f5's whole task record](https://github.com/eunomia-bpf/ebpfos/blob/4f4560f5a3a5dc98c24d1f29254d29c1c7edef6c/docs/implementation.md) reports PID482512 surviving across supervisor turns, with 21 tools and only source reads over 28 minutes. It was stopped at 14:40 UTC; the same temporary event path was retained. This resolves that earlier unverified boundary for this attempt, without a fresh process inspection or independently preserved event stream in this lesson. The record says direct work resumed on a separate constructor implementation, supported by the [actual source/test changes](https://github.com/eunomia-bpf/ebpfos/commit/4f4560f5a3a5dc98c24d1f29254d29c1c7edef6c) and [retained host comparison](cold-state-pattern-missed-source-constructors.md). Those changes supplied initial-state results, not the absent cache-publication implementation or BusyBox execution. Stale PID ownership did not remain a reason to leave authorized work idle.

## Root cause

The termination cause remains unknown. The demonstrated reporting problem was accepting a prior running process as evidence of durable progress without a completion result. Inference: an independent session and detached I/O address a possible coupling to the launch command's lifetime, but the available process observations do not prove that coupling killed PID480495 or that every future supervisor boundary is safe. [Recovery evidence and explicit uncertainty](https://github.com/eunomia-bpf/ebpfos/commit/a1b3779e587a9142364741b4ec5e139d73b966a8).

## Options and trade-offs

Keeping a long task in the command's attached session is simple and gives immediate output, but its temporary tool identifier does not establish lifetime beyond that command. Relaunching a fresh worker can recover execution but risks losing the existing compiler findings or duplicating ownership. Resuming the same worker session with independent process lifetime and file-backed events preserves continuity with little launch plumbing; it still requires observed progress/completion, and detachment alone cannot diagnose termination. Adding a scheduler would increase infrastructure and maintenance effort without evidence that the recorded recovery needed one. These are organization and availability trade-offs, with no measured throughput or cost in this record. [Historical launch guidance](https://github.com/eunomia-bpf/ebpfos/blob/a1b3779e587a9142364741b4ec5e139d73b966a8/.agents/skills/ebpfos-milestone-delivery/SKILL.md).

Worker recovery changes how authorized compiler work continues; it supplies no Linux semantic equivalence, stock-verifier admission or allocator authority. Preserving existing findings reduces repeated source-analysis effort, while completed compilation and real kernel evidence remain independent product obligations under [design P2/P3/P4](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md).

Waiting longer can preserve a productive owner and avoid duplicate edits; retaining ownership solely because source-read events continue can postpone real delivery. Recovering or replacing the worker after checking its actual edits/results keeps work moving, with coordination effort to avoid overlapping writers. The September record's 28 minutes is an observed duration, not a general timeout rule introduced here. [Contemporary stop/direct-continuation decision](https://github.com/eunomia-bpf/ebpfos/blob/4f4560f5a3a5dc98c24d1f29254d29c1c7edef6c/docs/implementation.md), [current coordination rule](../../CONTRIBUTING.md).

## Decision and rule location

The historical launch was repaired and observed beyond command exit. The original termination diagnosis remains **open in the retained evidence**. Later-turn survival was subsequently reported for PID482512, but it did not deliver the assigned compiler repair before it was stopped; this is one attempt's record, not a general worker-durability guarantee. [Later task record](https://github.com/eunomia-bpf/ebpfos/blob/4f4560f5a3a5dc98c24d1f29254d29c1c7edef6c/docs/implementation.md). Current [CONTRIBUTING.md](../../CONTRIBUTING.md) requires continuing authorized work, coordinating through committed files and reporting execution honestly; [implementation.md](../../docs/implementation.md) owns active tasks. The historical skill contains the specific launch decision, rather than a new rule or runner added by this lesson. The earlier [supervisor activity/retry lesson](automation-activity-and-retry.md) covers stale process ownership and retry timing separately.

## Notice it early

A worker that ceases producing actual progress without a completion event needs investigation before its previous PID is treated as delivery. Observe lifetime after the boundary the launch must cross and preserve existing task/session events on recovery. A post-command PID observation establishes that boundary only; future-turn survival and completed compiler output need their own evidence. These observations follow the recorded failure and recovery, not a newly executed durability test. [September 9 record](https://github.com/eunomia-bpf/ebpfos/blob/a1b3779e587a9142364741b4ec5e139d73b966a8/docs/implementation.md).

## Selected verifier guest recovery, 2026-10-11

The [memcmp prototype](../experiments/proto/archive/native-abi/memcmp-length-proof/analysis.md)
recurs with an experiment runner rather than a compiler agent. Two attached
runners and their QEMU processes disappear without a completion bundle: one
after guest uname, one during compressed result transfer. Continuation messages
occur between launch and inspection; neither termination cause nor causal
connection is observed. The second prefix contains the marker emitted after
all ten loader commands return and recovers one complete JSON result, but no
complete JSON/verifier-log triplet. Partial evidence is retained separately.

Recovery reuses the compiled objects in one fresh guest. Its Python runner
starts in an independent process session with detached stdin and file-backed
output. PID 2816097 is observed with PPID 1 and its own session; it subsequently
publishes all ten completed stock load triplets and the compressed scratch
archive. Its final three rejects and seven admissions are the measured curve;
no BPF entry executes. Raw `results/proto-memcmp-length-proof-20261011/` and
adjacent `attempts.csv`, `partial.csv` and `guests.csv` retain the distinctions.

This completed recovery is stronger evidence than a live PID after launch,
but proves no general survival across future supervisor/user boundaries and
does not diagnose the earlier losses. Reusing selected objects avoids needless
compiler work; retaining incomplete outputs avoids silently counting them as
complete runs. CONTRIBUTING.md owns persistence and honest execution evidence;
this recurrence introduces no worker scheduler, timeout policy or admission gate.

The [October 11 shared-ABI analysis/CSVs](../../experiments/v-verifier/SHARED-MEMORY-ABI-20261011.md)
also records three host extraction/build children launched with `Popen` and no
wait. The next observation finds no PIDs, empty logs and no extracted output;
no completion code or termination cause was observed. Retried commands kept
in tracked tool sessions return successful completion before dependent checks.
Raw `results/v-linked-call-abi-20261011.tar.gz` retains the launch observation,
missing-output failure and completed retry logs. A launch PID is not a build
result; this is no evidence about Linux execution or general process durability.

The October 24 WK census repeated this lifetime gap: the recorded supervisor was gone while its original compiler worker remained alive with pipe-backed stdout. The termination cause was not recovered. The shared tools/eval/whole_image controller now has a detached launch and can adopt the existing worker and pipe without restarting compilation; generated compressed inputs are retained alongside it. Real process readback and three host controls distinguish continued work from completed admission: an orphan exit status remains unavailable, and incomplete results cannot begin entry checks. [Census analysis/CSV](../experiments/wk-whole-kernel/link-census/20261024T054906Z/analysis.md) cites the compressed recovery record.

The operator-reported October 24 07:11 pod eviction subsequently lost both processes and the borrowed /var/tmp image; the workspace retained generated compressed compiler inputs. Detached launch prevents terminal coupling, not pod eviction. The same census analysis/CSV records the restart, missing image and unchanged headline; new WK build defaults use the workspace volume.

The [October26 scope-worker recovery and CSV](../experiments/compiler/p-verifier-scope-20261026/current-source/worker-recovery/analysis.md) repeat this failure: all prior P workers are absent and no full measurement exists, despite the earlier running/queued status. The cause is unrecorded. Independent sessions, detached input and file-backed logs/exit receipts resume the same saved work, recovering 322/361/929 preparations. These process observations are neither a finished comparison nor evidence that detachment prevents every future failure.

The [October26 scope continuation and CSVs](../experiments/compiler/p-verifier-scope-20261026/current-source/continuous-loading/analysis.md) close a related record gap: the earlier finite loader kept its selected IDs only in memory until the batch completed. The continuation saves each selection before loading and resumes those IDs using completed verdicts. A host control starts with four saved IDs, removes a generated paragraph after completion, and restores the report while checking nine disjoint cached KVM outcomes, including an admitted control. This simulates report-boundary interruptions; it is not a forced termination test or a guarantee against pod loss. Exact selections and completed per-root outcomes remain distinct from worker liveness and whole-image completion.

The [October26 U wave06 continuation/CSVs](../archive/experiments/u-imports/wave06-loops-20261026/analysis.md) retains another unrecorded host-preparation exit: twenty compiled objects survive, but field preparation stops after seventeen recorded commands and the source comparison has no completion receipt. The cause is unestablished. File-backed logs, independent sessions and exit receipts resume the unchanged inputs and complete both source preparations and four KVM guests. The initial partial artifacts remain raw. This is a measured recovery, not a forced-termination control or a claim that detachment survives every failure.
