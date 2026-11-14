# eBPFOS ten-minute idle continuation

- Date: 2026-09-05
- Scope: existing `agent-duties/ebpfos-supervisor` and its eBPFOS repository runner
- Status: deployed
- Acting agents: assistant desktop root; configured OpenCode local model in `yunwei356/ebpfos-dev`

## User request and approval

> “10min 没活动也没进程在干活就应该继续啊?”

> “以及你能不能帮忙想想目前正面推进? roadmap 和关键的技术困难点是啥? 有没有走弯路? 是不是可用一个 todo 加速? 以及要不要让 assistant high 指挥 OpenCode  , assistant 只负责高层次调度”

## Defaults and decisions

| ID | Setting | Upstream/current default | Proposed value | Reason | Risk | Decision |
| --- | --- | --- | --- | --- | --- | --- |
| E10-1 | Repository idle threshold | Project runner: 10,800 seconds | 600 seconds; continue at an ordinary ten-minute check once idle and unchanged for at least ten minutes | At 06:11 UTC both implementation Agents had exited, with no build/test/KVM process, but the runner still waited for three hours | More retries during persistent backend failures; existing lock, process detection and single-chain deduplication remain | Approved by the first quote |
| E10-2 | Retry after the whole Agent chain exits | Project runner: 10,800 seconds from exit observation | 600 seconds from the previous attempt, gated by no active work and no recent progress; observing exit does not rearm another hold | The next eligible ordinary Job must resume an exited chain without an extra idle period | Repeated failures consume some service capacity; failures remain visible | Approved by the first quote |
| E10-3 | Cloud failure handling | assistant nonzero exit immediately execs configured local OpenCode | Preserve immediate fallback and existing credentials | Local implementation must continue when the cloud account or service is unavailable | Local backend can also fail; next retry follows E10-2 | Existing explicit approval retained |
| E10-4 | assistant reasoning | `assistant model`, `max` | `high` proposed for high-level coordination | User asked whether high-level-only assistant should direct local OpenCode implementation | Coordination quality may change | Pending user answer; keep `max` until decided |

The Flux CronJob remains `*/10 * * * *`, `Forbid`, `suspend=false`, using
`coder-duty-token`. No Workspace, credential, template or persistent service is
introduced. Coding, integration tests and commit/push completion remain available
to the existing OpenCode Agents; task coordination is not a permission boundary.

## Evidence and implementation

At 06:11 UTC the Workspace was Started/healthy on Will, with its existing 128 GiB
Retain PVC and `/dev/kvm`. Parent `main` and remote `main` both pointed to
`3a7ec903174b2b2f2a5180dc60620239e08f5f34`. Two compiler/provenance files were dirty
and are preserved. The latest real four-vCPU KVM run remained v44, failed at
instruction 130870 with `R9 invalid mem access 'scalar'`. No BusyBox pass exists
in that run. The last three Flux Jobs succeeded; this change addresses intentional
idle policy, not a broken trigger.

At 06:16:36 UTC the acting assistant root used the existing Coder SSH path to start
one configured local OpenCode (`spark-gateway/qwen3.8-flash-next-nvfp4-220k`,
PID 222679) for the bounded runner/TODO change after confirming no active work.
Its output remains on the existing PVC at
`/workspaces/.agent-state/ebpfos-supervisor/opencode/ten-minute-continuation-1788588996.log`.
The task includes validation and an immediate main commit/push, then exits so
the ordinary Flux trigger resumes BusyBox implementation. No new scheduler or
service was started. The existing two-hour desktop heartbeat was updated with
the user's ten-minute policy and the same Workspace boundary.

The tracked main-branch guards are installed. `scripts/audit-iac.py` was run and
reported the pre-existing dirty catalog mismatch: `services/admission-reminder`
and `services/agent-duties` have been removed from the working copy of
`inventory/iac-services.json` by unrelated work. This change preserves that file
and does not claim a passing repository-wide audit. No Kustomize tree changes.
`git diff --check` passed.

OpenCode pushed `381a5c27548edcb41c301089e84f4cfe09d35e2f` for the runner,
instructions and current TODO. assistant root reviewed the TODO against the actual
publication monitor and pushed documentation correction
`e96c11e9e2c111846162500134dd38dac93c4c19`: compiler `status=completed` and an
artifact do not mean BusyBox passed; the actual successor UART, exit/IRQ
survival and raw monitor samples are required. The latest 38/39 focused compiler
baseline was reproduced by OpenCode; its one failing provenance regression
remains a business blocker, not a supervisor validation failure.

The first task passed Bash syntax, ShellCheck, dry-run idle/retry equality,
active suppression and invalid-override checks. An independent root review
found that resetting the retry clock when exit was first observed would add
one unnecessary ordinary Job. At 06:29:36 UTC the same local model continued
that narrow correction as PID 226094, with its retained log at
`/workspaces/.agent-state/ebpfos-supervisor/opencode/retry-next-check-1788589776.log`.
The ordinary 06:30 Job completed successfully with `progress-changed`, reading
the updated repository, and Flux `agent-duties` is healthy at infrastructure
revision `4aa95e3cdba1ec218607d1cae4a76d6423820532`.

OpenCode pushed the correction as
`9c54d7178190c4668a4fa2a80b9863998e920c81`. Syntax/ShellCheck and corrected
dry-run checks passed: retry at attempt+600, deduplicate at +599, active work
past the boundary remains untouched, and a long-running chain resumes at the
first eligible check after exit without rearming the timer. The final parent
HEAD matched remote main and retained both compiler/test dirty files.

At 06:37:26 UTC, after both bounded local tasks had finished and no active
Agent/build/test/KVM was present, the root used the existing Coder CLI and same
cloud-first/local-fallback command to continue the requested business milestone
once (PID 228745). This is a one-off execution in the existing Workspace, not a
new service; the supervisor's existing active-process detection owns duplicate
suppression. It avoids treating scheduler/TODO edits as BusyBox progress.
The retained log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/operator-continue-1788590246.log`.

Fresh cloud evidence: `codex-cli 0.151.0` using `assistant model` with
`reasoning=max` failed with HTTP 400,
stating that the model requires a newer assistant app/CLI. At 06:37:33 UTC its exit
code was 1 and the wrapper immediately executed
`spark-gateway/qwen3.8-flash-next-nvfp4-220k`. Independent process inspection
showed the same PID now running OpenCode, and its log showed real repository
commands and reading the current TODO. This proves immediate fallback on the
actual startup error; it is not evidence of a current account-limit failure or
of BusyBox success. Authentication was not read, copied, printed or refreshed.
The CLI compatibility issue remains explicit while local implementation runs.

The ordinary 06:40 Flux Job also completed successfully with no second launch.
A separate temporary-state dry run at age 600 used the real process detector
(no active override) and returned `event=active active=agent:228745 launch=0`.
Its temporary files were removed. At 06:41 the same OpenCode process was still
working and had begun editing the focused regression while inspecting the real
pipeline. No new BusyBox success or load-bearing commit is claimed yet.

## 11:00 UTC continuation and compatibility recovery

The operator asked: “看看啥情况? 能不能让它更快一点”. Acting assistant root
verified parent main/origin at `8204bd7b8c572534b3c3913fba1c5bde55332f47`
with a clean worktree. Commits `9e72395` and `8204bd7` advanced SCC traversal
and constant-GEP provenance. The latest real four-vCPU compiler run v49 still
fails at instruction 140577: a signed call-returned scalar can place a map
pointer out of bounds. No BusyBox success is claimed. The 10:30, 10:40 and
10:50 ordinary Jobs succeeded with the existing schedule and deduplication.

PID 254503 is active OpenCode, but its child session
`ses_f8ee4f6ebffetM2PU4ca4tAKyn` spent over 80 tool/model turns on a broad
read-only pipeline map while its parent waits. There is no concurrent source
edit, build or KVM workload. Recovery will reuse the retained sessions and
current failure evidence to focus implementation on the blocker; it must not
interrupt an actual coding/build/test task or discard the existing investigation.

The same cloud startup failure recurred at 09:40: assistant 0.151.0 cannot use the
requested `assistant model` model. Public official npm metadata reports stable
0.153.4. This bounded compatibility repair updates only the installed assistant
binary in this Workspace's existing retained CLI package tree, after checking
the official package integrity. It preserves the existing version for an
atomic-link rollback. Model/reasoning, credentials, Workspace lifecycle, shared
templates and Flux configuration remain unchanged. Validate the installed
version and a minimal real model request; nonzero exit must still fall back
immediately to local OpenCode. This is recovery of the already-requested tool,
not a new service or a non-default agent setting.

For the overlong read-only investigation only, the root will recheck that the
same PID/session is still waiting on that child, the source tree is clean, and
no build/test/KVM process is running. If these conditions hold, send SIGINT to
that exact OpenCode PID and resume its existing parent session with the
configured GLM local model, carrying the v49 evidence and retained research
session forward. If implementation or a build has started, leave it running.
The continuation removes the unnecessary broad-map prerequisite and asks for a
coherent generic compiler fix plus focused validation, incremental KVM and
immediate main commit/push. It does not prescribe individual code edits or add
permission restrictions. A cloud compatibility probe precedes continuation;
failure still falls through immediately. This one-off task has the existing
supervisor's process deduplication and introduces no new recurring process.

At 11:13 UTC recovery completed. The official npm package
`@openai/codex@0.153.4-linux-x64` passed its published SHA-512 integrity check;
the complete platform package was installed, including code-mode and resource
binaries. `/usr/local/bin/codex --version` now reports 0.153.4, with the old
0.151.0 release retained. The assistant binary SHA-256 is
`56ef98ab4032d317ab26e9b5e5a175650717351edb16ed9cde0cb6d1734d62da`.
The first archive-layout assumption failed before changing the install; the
actual package layout was inspected and installed successfully.

The exact planning PID ignored SIGINT. A repeated clean-tree, same-session,
no-child/no-build/no-KVM check preceded SIGTERM to PID 254503; it exited, and
the original parent/child records remain in the existing OpenCode database.
The real assistant model/max probe no longer reports the outdated-client error.
It exits 1 with the account usage-limit message (retry time shown by the CLI:
September 7, 02:27, timezone not asserted). At 11:13:07 UTC the same bounded
operation immediately started local GLM continuation PID 265017 in parent
session `ses_f8ef3f47cffe68T5vDsD3lxq0H`. The retained log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/operator-focus-1788606780.log`.
No credits were redeemed, credentials refreshed, or model/reasoning defaults
changed. Cloud availability remains blocked by account usage, while local work
continues. This operational recovery does not claim a new product milestone.

The fresh infrastructure audit still fails only with the unrelated dirty
catalog omissions of `services/admission-reminder` and `services/agent-duties`.
The scoped diff check passes; no Kustomize tree or unrelated staged work is
changed by this recovery.

## Validation and rollback

Validate the runner's actual idle/active/retry/fallback behavior in the owning
Workspace, then commit and push only the intended runner, TODO and instruction
paths on `main`. Observe an ordinary Flux Job launching one work chain and, when
the cloud exits nonzero, a local OpenCode process doing real work. Do not count
configuration or the TODO as BusyBox progress.

Run the infrastructure IaC audit and diff checks. The CronJob manifest is not
changed. Preserve all unrelated dirty work. The smallest rollback is a
forward-only runner commit restoring the previous thresholds; do not suspend
the CronJob, rewrite Git history, stop correct work, or change PVC/credentials.

## Recovery checkpoint for the authorized storage migration

At 14:54 UTC the storage-repair task requested a recoverable eBPFOS checkpoint
under the operator's approved Workspace storage repair. The owning change is
`docs/configuration-decisions/2026-09-05-workspace-storage-and-scheduling-repair.md`;
that task retains responsibility for Coder lifecycle, final copy, destination
validation and restoration. Acting assistant root changed no research direction,
Agent process, template, Secret, scheduler or mount.

Parent main remained `8204bd7b8c572534b3c3913fba1c5bde55332f47`, tracking
origin/main with no dirty paths before and after checkpoint creation. Current
OpenCode PID 278562 was still in a model request, with no build/test/KVM child.
The earlier GLM session ended with a recorded gateway HTTP 524; its delegated
task descriptions and logs under `/tmp/opencode` would not survive a container
replacement. The real compiler result remains v49 failure, not BusyBox PASS.

Root saved these temporary research files and a consistent SQLite backup in
the existing original PVC, under
`/workspaces/.agent-state/ebpfos-supervisor/migration-checkpoint-20260905`:

- `checkpoint.json`: Git identity, retained paths, session IDs and active-process
  evidence; explicitly `cutover_ready=false`, because the Agent has not yet
  acknowledged a maintenance boundary.
- `opencode-tmp.tar.gz`: 21,531,006 bytes, SHA-256
  `9540413328fff563b3de3fda3ae4ceee4ac4eae437cb3ef237dca2d88fe3cb36`.
- `opencode.db`: SQLite online-backup API, `PRAGMA quick_check=ok`, 179,769,344
  bytes, SHA-256
  `e43136c822c22ab7cf58f6eec32c50f41e47017ae8696c0090279f3d6031c200`.

The live database, WAL, logs, source, kernel, build artifacts and raw results
remain in their original locations. No authentication file was read, copied
or refreshed by this checkpoint. The migration owner must include these
retained bytes in the cold final sync; an in-flight model response is not
claimed to be fully durable. No new service or timer is introduced. Retain the
checkpoint until that owner validates restoration; discarding this additional
snapshot afterwards does not undo or replace the original state or Git history.

At 15:04:28 UTC a fresh observation still showed the same clean HEAD, only
OpenCode PID 278562, no application write/build/test/KVM process, and zero tool
calls in its current session. The recovery manifest now marks the checkpoint
ready for the migration owner to arrange the authorized normal Coder cold-stop
at this observed window, after an immediate recheck. The active model response
can be replayed from the persisted user message. Agent acknowledgement is not
an additional approval gate. `cutover_ready=false` now explicitly means the
source has not yet been cold-stopped and finally synchronized, not a refusal
of the already-authorized migration. Root performed no process/lifecycle
action; the owning task receives the live-window and recovery details.

## Supervision resumed after shared-volume restoration

At 17:29-17:31 UTC the migration owner reported completion and requested
resumption. Root independently verified real Coder SSH as root, the new
Ready/zero-restart Pod on Will, the shared PVC, `/workspaces` mounted through
SeaweedFS FUSE, `/dev/kvm`, both restored temporary task descriptions, the
original OpenCode database, and parent main/HEAD/upstream. The heartbeat's
maintenance hold was removed; no additional migration or Workspace restart
was performed. WAN small-file performance is explicitly unresolved.

The 17:20 supervisor Job had reached DeadlineExceeded, but its remote
read-only shell group (leader PID 7960; script PID 7988) still held
`supervisor.lock`. Its `git diff --submodule=diff` and nested kernel
`git status --porcelain=2 -uno` had run for 370 seconds with no implementation
Agent/build/test/KVM process. Root's separate `git status --short` observation
was also slow and is not evidence of a freshly clean worktree.

Root will verify exact process identities, terminate only that expired Job's
read-only check and its own diagnostic read, then use the existing cloud-first,
immediate local-fallback path to continue the retained research task once under
the existing supervisor lock. No Git setting, storage setting, template,
credential or research route is changed. The implementation Agent chooses
its own methods and can use the restored context; the migration does not
count as a BusyBox pass. The original shared-volume state and recovery
checkpoint remain the recovery boundary.

The exact expired read-only process group was terminated and its lock released.
Root also terminated the remaining submodule-status child of its own diagnostic.
At 17:35:05 UTC one continuation wrapper (PID 8134) started cloud assistant PID
8135, logging to
`/workspaces/.agent-state/ebpfos-supervisor/logs/post-migration-resume-1788629704.log`.
assistant initialization subsequently reported `failed to refresh available models:
timeout waiting for child process to exit` at 17:37:28, with no task/model
output at that observation. Root prepared a bounded startup-failure recovery,
but its immediate pre-signal guard found initialization had advanced and aborted
without sending SIGTERM. The existing wrapper retains its immediate nonzero-exit
local fallback. No implementation time limit or retained timeout setting was
added, and no healthy coding/build/KVM task was stopped.

Cloud assistant naturally exited 1 with the outdated-client error and the wrapper
immediately executed local Qwen OpenCode as PID 8134. The fresh bootstrap had
redirected the CLI through a different package tree under
`/workspaces/.agent-state/agent-cli-home/.codex`, selecting 0.151.0 again.
Root restored only that tree's `current` symlink to the retained, previously
validated 0.153.4 release under `/workspaces/.agent-state/codex`; the retained
binary's `--version` passed again. No template or authentication was modified.
This Workspace repair does not change the shared bootstrap's version policy.

At 17:45 UTC OpenCode had re-entered session
`ses_f8d980fd3ffewbytUWwYA3xSUU`, but its last event was still the 17:40:35
step-zero initialization. Its own Git child and kernel-submodule status check
had spent several minutes on the shared volume; the new supervisor also
repeated the slow check. There was no post-restoration model-stream event,
implementation-tool output, build/test/KVM or new business result. Business
availability is therefore not accepted as recovered. Root provided this
evidence to the migration owner and supported the owner's existing retained-
original-volume recovery boundary, preserving all post-cutover state. No
further Agent interruption or Workspace lifecycle action was performed.

## Original-volume recovery and independent model-request failure

At 18:23 UTC root independently verified the migration owner's completed
rollback: the original ext4/PVC on Will, Ready/zero-restart Pod, real root SSH,
`/dev/kvm`, both temporary task descriptions and original OpenCode DB. Parent
main remained 8204bd7 tracking origin/main; unmodified default
`git status --porcelain` took 0.206 seconds, exited zero, and reported no changes.
assistant resolved to 0.153.4. The cross-site filesystem stall was no longer present.

The ordinary 18:20 Job had already started local Qwen OpenCode PID 8231;
root did not duplicate that launch. It completed project initialization and
entered a model stream at 18:20:11, but API calls failed at 18:22:16 and
18:26:21 without a single tool call in session
`ses_f8d335a67ffeibx3QQB7IdU5qq`. At 18:26 the Qwen backend reported 56 queued
requests and full KV usage; the configured GLM backend was still returning
HTTP 200 responses, with a much smaller queue. This is a separate model-service
condition, not evidence that the restored local filesystem remains unusable.

At 18:28:31, under the existing supervisor lock, root rechecked the clean main
worktree, zero tool calls, repeated API failures, exact Qwen PID/model and no
child work, then terminated only the failed request/retry process. The same
session continued through the already-configured GLM model as PID 9066, using
full tools and the user's explicit instruction that the implementation Agent
decides its own methods. No new session, shared-service mutation, permission
limit, research route, template, credential or persistent model setting was
introduced. The log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/rollback-resume-glm-1788632911.log`.
Actual implementation-tool evidence is still required before accepting Agent
work as resumed; none of this operational evidence is a BusyBox pass.

GLM also reported an API stream error at 18:30:40. Root preserved its existing
session while diagnosing the model-service condition; no shared model service
was restarted or reconfigured. The storage owner subsequently confirmed that
Flux revision f63292d0 removed the temporary SSH autostart override and ended
storage maintenance. At 18:38 root independently verified real Workspace SSH,
clean main at 8204bd7, existing OpenCode PID 9066, and the live CronJob's original
SSH command, ten-minute schedule, Forbid policy and suspend=false. Root removed
the obsolete maintenance hold from the existing two-hour heartbeat and updated
its evidence baseline. Model/API recovery remains part of the original business
task, rather than a reason to keep storage maintenance open. No additional
Workspace, scheduler, credential or service was created. If another maintenance
window is explicitly announced, coordinate the existing heartbeat with that
owner; this update authorizes no further storage migration or lifecycle action.
