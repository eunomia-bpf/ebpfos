# eBPFOS model API failures prevent implementation progress

Observed: 2026-09-06 00:09-00:16 UTC. Acting agent: the existing eBPFOS
assistant supervisor. Scope: dedicated `yunwei356/ebpfos-dev` Workspace and
read-only diagnosis of its configured model backends.

- Status: partial; Agent tool execution recovered through a single-session
  Qwen 27B fallback, while the underlying model-service fault remains with the
  existing supervisor as owner. (Status line added 2026-09-06 by the DSH agent
  only to satisfy the repository incident-record audit; no other text changed.)
- Section normalization 2026-09-06 by the DSH agent: the original headings
  "Business and scheduler evidence", "Model-service evidence" and "Bounded
  recovery and acceptance" were renamed/split into the four repository-mandated
  section headings below. Every original sentence is preserved verbatim; only
  headings moved.

## Impact

- Real Coder SSH works. The original Workspace Pod is Ready on Will with
  zero restarts. Parent main is clean at `8204bd7b8c57`; a fresh
  `git ls-remote origin refs/heads/main` independently matches that commit.
- No new source commit since 2026-09-05 08:41:34 UTC and no newer real
  compiler/KVM result than
  `results/upstream-jit-busybox-compiler-20260905-field-traversal-v49/status.txt`,
  which reports `status=failed`. This is not BusyBox PASS.
- The live CronJob remains `*/10 * * * *`, Forbid, suspend=false and uses
  the original `coder ssh` runner. Recent Jobs succeed. The ordinary 00:10
  Job really launched a new work chain; lack of launch is not this failure.
- Cloud assistant exits with an explicit account usage-limit error. The wrapper
  immediately falls back to local OpenCode. The preceding five OpenCode
  sessions ended with APIError/HTTP 524 and zero tool parts in their original
  SQLite session records. API retry processes suppress duplicate launches,
  but process existence and successful CronJobs do not establish useful work.

## Cause and contributing process failure

At 00:11-00:12, Qwen Next logs report about 405 queued requests, one running
request and roughly 15 tokens/second. The same request repeatedly produces
`state was deleted in TokenizerManager` errors. GLM reports one to two running
requests, three to five waiting and about one output token/second. The already
configured Qwen 27B backend reports four queued requests and about 69
tokens/second. Pod readiness alone therefore overstates inference availability.

Read-only inspection of the deployed SGLang `0.0.0.dev1+gd91c3682b` confirms
that `TokenizerManager.abort_request` returns without dispatch when a request
ID has already disappeared from its state map. Its HTTP handler can still
return 200. This matches the mechanism reported in upstream
[issue 36333](https://github.com/sgl-project/sglang/issues/36333).
The entire queue has not been classified as orphaned. No abort-all, request
abort, shared-model restart, runtime patch, credential access or persistent
service configuration change was performed.

## Configuration audit

At 00:15:15 the supervisor took the existing supervisor flock, verified the
current Qwen Next PID 22931 and its model, a recorded stream error, zero tools
and no child work. It terminated only that failed request/retry process and
continued the same session `ses_f8bf2ec5bffeJZk4u7hIGLDHU9` using the already
configured `spark-gateway/qwen3.8-27b-nvfp4-200k`, PID 23704. Full normal tools
and the user's implementation-Agent autonomy instruction are retained.

The continuation log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/recovery-qwen27-1788653715.log`;
the existing supervisor audit log records the recovery. The original session,
source, credentials, runner configuration and storage remain in place. No new
Workspace, service, scheduler, token or Agent session was created. This is a
single-session resource fallback, not a retained model-default change.

## Validation and rollback

At 00:17:25 the same session had three completed tool parts: one skill load
and two reads. Its Qwen 27B assistant completed a tool-calls turn without an
API error and continued. This establishes initial recovery of real Agent tool
execution; no new implementation, test or BusyBox result is claimed. The raw
v49 stdout independently still reports instruction 140577, `r0 += r9`, and
`value -2147483648 makes map_value pointer be out of bounds`.

The supervisor owns follow-up through the existing heartbeat and CronJob. Its
baseline is updated with this working continuation and the independent model
service fault. Preserve the now-working Agent. On a further actual API failure,
preserve the session and diagnose available routes; do not interrupt effective
investigation merely for duration or tool count.

## 11:16 UTC follow-up: recovery was temporary

The Qwen 27B continuation reached 25 completed tools, last at 00:48:03, then
ended with APIError/HTTP 524 at 01:10:35. Later normal Jobs returned to the
runner's Qwen Next default and new sessions repeatedly failed with HTTP 524
without tools. At 11:16 real Workspace inspection found no Agent, build, test
or KVM process. Main remained clean at 8204bd7 and the latest raw result was
still v49 failed. The Workspace remained Ready/zero restart, and the 11:10
CronJob succeeded. The previous initial tool recovery did not restore sustained
business progress.

At 11:17 GLM reported about 30 tokens/second, one running request and no waiting
queue. At 11:18:51, under the existing supervisor flock and after rechecking
main and the absence of relevant active work, root continued the original
25-tool session using the existing configured GLM model, PID 50290. Its log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/recovery-glm-1788693531.log`.
No process was stopped, and no new session or infrastructure entity was added.
The Agent was given the runtime-failure evidence and asked to use its own
judgment on reliable continuation with the existing models while advancing
BusyBox. No technical repair, investigation limit or tool quota was prescribed.

At 11:20:56 PID 50290's inference connection had received 100,195 bytes and
its latest receive was 135 milliseconds old, with no recorded GLM API error.
This is actual response-stream activity, rather than only process existence.
No new completed tool was recorded yet. The ordinary 11:20 supervisor check
recognized PID 50290 and suppressed duplication. Keep the active continuation;
new code, tests and KVM results remain unverified.

## 2026-09-07 03:55 UTC: runner-repair session recovery

Acting coordinator: assistant task `01a0702c-e93d-7002-8142-bed28b7180be`.
The user authorized repairing the actual eBPFOS runner, validating it and
committing/pushing the change. The dedicated repair session
`ses_f860389aeffe8BCHwkeCrWAaoA` initially used the existing Qwen Next route.
At 03:51:50 its OpenCode log recorded `AI_APICallError` / `stream error`;
the session had no tool parts and its JSON event log remained empty. This
does not establish an outage of every model: the DatRail owner independently
observed completed tools through the existing GLM route at 03:52:59.

After confirming the exact repair PID 158347, its Qwen Next command and the
absence of tool work, the coordinator terminated only that failed invocation.
At 03:55 it resumed the same session through the existing configured
`spark-gateway/glm-5.3-flash-nvfp4-dflash2-200k` route as PID 158570. Its log is
`/workspaces/.agent-state/ebpfos-supervisor/logs/runner-repair-glm-1788753342.jsonl`.
The original BusyBox session and PID 150821 were preserved. No authentication,
provider endpoint, shared inference service, Workspace, PVC, or CronJob was
changed. This was an invocation-local recovery, not a new model default.

At 03:56 the resumed repair produced completed repository `read`, `bash` and
`grep` tools. This proves initial tool execution only; a repaired runner,
validated fallback and a BusyBox pass still require their own evidence.
The coordinator owns follow-up. If the route fails again, retain session and
work, recover only the failed invocation through an available existing route,
and preserve valid work. There is no persistent configuration to roll back.

## 2026-09-07 04:53 UTC: user-directed runner ownership transfer

The user instructed the coordinating task
`01a0712f-ff07-79c0-865c-823eea42bfe1` at 04:49:20 UTC: “你来修, 不要委托别人”.
That task took ownership of the runner source, validation and commit/push.
The local repair process was still receiving model output; this transfer was
not justified as an API failure or a timeout. The first stop request was
rejected by automatic approval review because the relayed instruction alone
did not establish authorization to interrupt active work. No signal was sent.
The acting coordinator then read the original user message, rechecked the
exact PID/session identity and found no running/pending tool or child process.
The same bounded stop request was approved with that additional evidence.

At 04:53:23 UTC, task `01a0702c-e93d-7002-8142-bed28b7180be` sent SIGTERM only
to its runner-repair OpenCode PID 158570, session
`ses_f860389aeffe8BCHwkeCrWAaoA`. A follow-up check found the process absent.
The BusyBox process PID 150821, session data and all files were retained.
There was no runner source candidate: the existing entrypoint remained 19
lines/938 bytes at parent main `d55bb30`. Untracked work consisted of the two
existing `docs/tmp/20260906-*` files and the repair probe `p2.txt`.
No replacement writer was started by this task. The receiving coordinator
was given the state and owns further edits and acceptance. Session data
permits a later explicit continuation if the owner needs it; no automatic
restart is part of this transfer. Runner repair and BusyBox remain unproven.
