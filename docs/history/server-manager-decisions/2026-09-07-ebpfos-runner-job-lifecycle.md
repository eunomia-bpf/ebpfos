# eBPFOS runner and Job lifecycle

- Date: 2026-09-07
- Scope: existing eBPFOS Workspace runner and `agent-duties/ebpfos-supervisor`
- Status: caller default restored and verified; runner source acceptance pending
- Acting coordinator: assistant task `01a0702c-e93d-7002-8142-bed28b7180be`

## User request and approval

> “是不是应该 assistant gpt6 负责高层次规划, opencode 负责干脏活”

The existing runner-repair owner relayed these additional user instructions:

> “都去修掉啊”

> “然后提交 commit push, 并且明确说禁止这种额外的复杂度.”

This event restores a Kubernetes default needed by the requested simple,
foreground execution chain. It does not record itemized approval of a new
non-default setting or a new infrastructure entity. The risks and proposed
default restoration were disclosed in the coordinating task before editing.

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| L1 | Job active deadline | Kubernetes leaves the active deadline unset; this CronJob currently sets 600 seconds | Remove `jobTemplate.spec.activeDeadlineSeconds` | A foreground runner must await the actual Agent/fallback exit without an arbitrary ten-minute termination | A hung Job continues to occupy `Forbid`; existing supervision must diagnose and recover actual failures | Restore upstream default within the authorized execution-chain repair |

The ten-minute schedule, `Forbid`, `suspend=false`, start deadline, retry count,
Workspace, credentials, placement and storage retain their existing values.
The project prompt carries the requested model collaboration. The runner must
not grow background-result collectors, unnecessary checks, fixed model lanes,
per-model budgets or hidden helpers to avoid the physical-line limits.

## Evidence and implementation

At 03:47 UTC the Workspace was on main at `d55bb30`. Its 19-line launcher
bypassed assistant, backgrounded OpenCode, and treated survival after 60 seconds as
successful launch. The live CronJob and Git both still specified
`activeDeadlineSeconds: 600`. The existing BusyBox process was retained.

[Kubernetes Job documentation](https://kubernetes.io/docs/concepts/workloads/controllers/job/#job-termination-and-cleanup)
states that Jobs run without an active deadline by default and that an explicit
active deadline terminates running Job Pods. Thus a simple foreground runner
would inherit the current ten-minute cutoff through `coder ssh`. This is a
prospective incompatibility of the repaired chain, not a claim that the cutoff
caused the separately observed model API errors.

The smallest infrastructure correction removes that one override. The
existing `agent-duties` Flux Kustomization owns reconciliation; no direct
workload patch, second scheduler or persistent helper is needed. Existing Jobs
and correct Agent/build/KVM processes must not be deleted or restarted to adopt
the change. The separate model-request recovery is recorded in
`incident-logs/2026-09-06-ebpfos-model-api-stall.md`.

## Validation and rollback

Acceptance requires source line counts and meaningful primary-success,
primary-failure/fallback, fallback-failure and concurrent-invocation checks;
an actual installed-route tool result; preserved active work; and the next
ordinary scheduled Job using the reconciled template. A successful launcher,
syntax check or process alone does not prove BusyBox or duty completion.

Run `scripts/audit-iac.py`, render `services/agent-duties`, inspect the exact
diff, commit/push the owning paths, and verify the applied Flux revision and
live template with no active deadline. The initial audit attempt hit a local
subprocess access denial. A normal-access rerun reaches the pre-existing
catalog mismatch: `services/admission-reminder` and `services/agent-duties` are
missing from the service catalog. This is not a passing audit; unrelated
catalog entries are not silently edited as part of the runner repair.

The scoped Kustomize render passed for all five objects. Assertions confirmed
the eBPFOS schedule, concurrency policy and suspend value, and the absence of
the active deadline. Independent review found no blocker or scope expansion
in this one-field default restoration. Runner-source and live-route acceptance
remain separate pending checks.

Commit `cc560607` removed the deadline override. Flux `agent-duties` reported
Ready/Healthy and applied `main@sha1:cc560607c907aad58f82827f5bd53059c0334a01`
at 04:13:31 UTC. Read-only checks confirmed the live CronJob had no active
deadline. The ordinary 04:20, 04:30 and 04:40 UTC Jobs used that template and
succeeded, with no existing Job or Workspace restarted. Those Jobs still
used the old launcher's process guard; their success does not establish the
new runner or BusyBox execution. At the user's explicit direction, task
`01a0712f-ff07-79c0-865c-823eea42bfe1` took ownership of the remaining runner
source and acceptance; the prior implementation CLI was stopped at a safe
tool boundary as recorded in the existing model-API incident log.

The existing heartbeat owns stalled-chain recovery while `Forbid` prevents
overlap. Reintroducing the old cutoff would again limit future foreground Jobs;
if rollback is required, use a forward-only source correction after reviewing
that tradeoff. Do not change or terminate an active Job as incidental rollback.
Final source commits, checks and live evidence will be recorded here.

## 2026-09-08 research continuation and skills integration

The user requested assistant/local-model research iteration and a real submodule
of `yunwei37/academic-writing-skills`. Acting supervisor task
`01a0702c-e93d-7002-8142-bed28b7180be` used the existing central runner to
continue Workspace session `01a07be1-fbde-71e1-8c43-49ccdd9f6e45` after its
active turn naturally completed. No active implementation was interrupted.
The Workspace assistant installed and pushed parent commit
`4568780fb38d457f306eb3a905009d1e7d0cad79`; independent checks confirmed the
remote main revision, `.gitmodules`, mode-160000 gitlink
`867d61c2fd50c506b5727067186b5ee4ff120f0d`, 48 readable relative skill links
and preservation of the local milestone skill. Project instructions retain
the new goal and the existing BUILD_AND_EVALUATE phase and paper location.
The same assistant session continued research and its local OpenCode collaborator
had completed nine real tools by 05:00 UTC. This is working collaboration,
not a claim of BusyBox completion or OSDI acceptance.

The existing `ebpfos` heartbeat prompt was updated with the new authorized
research goal and this dated baseline. Its two-hour frequency, ACTIVE state
and target task `01a00980-fdf0-7840-b389-d7628fd95b26` were preserved. A live
snapshot identified a platform safety-system error on that target; it was
not bypassed by moving or replaying the blocked request in another task.
At 05:00 UTC the independent Flux CronJob still used the central runner with
`*/10`, `Forbid` and `suspend=false`. No scheduler, Workspace, credential or
runner copy was added. Any correction uses the existing prompt update path
or a forward-only source commit; retain research data and active workers.

## 2026-09-08 09:48 UTC immediate real-execution continuation

The user newly requested “ebpf os 这个让它尽快去推进和去跑”. Acting supervisor
`01a0702c-e93d-7002-8142-bed28b7180be` delivered this through the same central
runner and original session `01a07be1-fbde-71e1-8c43-49ccdd9f6e45`. The active
v72/v72b build and repair completed naturally; the single waiting continuation
then entered that session at 09:48 UTC, where assistant acknowledged the exact
request and retained it in the existing project instruction/TODO files. No
working Agent was interrupted and no second writer or scheduler was created.
The old platform-blocked outer automation was not replayed or changed.

The Workspace Agent built `.build/upstream-jit-compiler-kvm-v72b/` and called
`scripts/run-upstream-jit-compiler-kvm.sh` with the retained compiler kernel,
that compiler binary, `/tmp/opencode/v72b-request-complete` and result directory
`results/upstream-jit-busybox-compiler-20260908-v72b`. Its recorded command used
`qemu-system-x86_64 -enable-kvm -cpu host -smp 4`. Independent raw inspection at
09:54 UTC found 412 verifier instructions processed and rejection at 108464:
`R9 invalid mem access 'scalar'`, after the preceding state-map pointer load.
`status=failed exit=0` and guest `FAIL exit=1` mean compiler admission failed;
BusyBox execution did not pass. assistant continued diagnosing the real pointer
storage/load path in the same session. Retain the source, raw result and active
work; use the existing continuation path for subsequent repair and reruns.

## 2026-09-09 six-hour outer supervision

The user requested “得定时 6h 看看, 出问题就要修一下”. Acting supervisor
`01a0702c-e93d-7002-8142-bed28b7180be` updated the existing assistant app heartbeat
`ebpfos` from two hours to six hours and explicitly retained proactive repair
and real recovery verification. The saved automation was reread: ACTIVE,
six-hour interval, original target `01a00980-fdf0-7840-b389-d7628fd95b26`.
That target still reports a platform safety-system error; saving the schedule
does not establish successful execution. No blocked request was replayed or
rerouted to bypass that decision. Further schedule correction uses the same
automation update path; no second scheduler was created.

Read-only checks at 12:55 UTC confirmed the independent Flux CronJob remains
`*/10 * * * *`, `Forbid`, and `suspend=false`. The preceding three Jobs failed
with `BackoffLimitExceeded`; the current Job `ebpfos-supervisor-29815500` has
an active retry. Its central runner recorded assistant usage exhaustion followed
immediately by OpenCode fallback at 06:40 UTC. OpenCode PID 453873, session
`ses_f7b1a0147ffe0nu5u2zV0qgNli`, was still performing source investigation
with recent completed tools. It was preserved; no competing writer, build,
credential operation, Workspace restart, or runner copy was introduced.
The existing infrastructure owner in task
`01a0712f-ff07-79c0-865c-823eea42bfe1` was notified with this evidence and is
already handling the separately authorized assistant account repair. Its dirty
binding and decision-record paths were left untouched.

That owner subsequently reported a successful native account/quota query
and real `assistant model` `AUTH_OK` response with exit zero from the selected
existing account, with OpenCode preserved. See the separately owned
`2026-09-09-ebpfos-codex-account-selection.md` for its credential-change audit;
this supervisor did not read or transfer authentication. The existing general
coordinator was asked to merge the verifier root-cause and safety-guarantee
instruction into its in-flight implementation handoff, without a second writer.

Workspace `main` and `origin/main` both resolved to
`de0c47de6f8b6a9e8bf0e946644eb46be0414d2e`. The latest recorded full KVM
result remained v82: instruction 23496 dereferences R6 after a scalar load;
the verifier rejected it after 402 instructions and 28 states. Raw guest
`FAIL exit=1` and host `status=failed exit=0` do not establish BusyBox PASS.
Real workload recovery and a successful outer heartbeat remain distinct
unverified outcomes.
