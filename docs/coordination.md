# Coordination runbook

The coordinator (the operator's desktop assistant session) plans and reviews;
assistant implementation lanes do the work. The cluster duty `ebpfos-supervisor`
is a separate contributor-only worker for the items assigned to the contributor duty in
`implementation.md`; it may use contributor local-small subagents, never assistant, and
does not touch the lanes below.
Rules are in `AGENTS.md`; architecture in `design.md`; the lane table and
results in `implementation.md` (the coordinator keeps it current).

## Lanes

- Lane state: `/workspaces/.agent-state/ebpfos-lanes/<lane>/` with `prompt.md`,
  `run.log`, `last.md` (final report), `pid`, `resume-msg.md`.
- Start: `/workspaces/.agent-state/ebpfos-lanes/launch.sh <lane> codex` (assistant
  `assistant model`, reasoning high) or `launch.sh <lane> omp fleet/local-large`.
- Continue a assistant lane in its own session: write `<lane>/resume-msg.md`, run
  `resume.sh <lane>` (stops the old process group first). For contributor lanes run
  `omp --model fleet/local-large --session-dir <lane>/omp-sessions --continue -p "<msg>"`
  detached the same way.
- Running = `ps -p $(cat <lane>/pid)`. Up to ~12 assistant and 2 contributor lanes; the
  machine is 16 cores, so one shared kernel build (`.build/kernel-x86_64`).

## Each run

1. List lanes; for every finished lane read `last.md`, its `STATUS.md` and the
   cited raw KVM evidence; check the claim against the evidence.
2. Never leave a finished lane idle: resume it with the next concrete step, or
   reassign the slot to the highest-value unowned problem.
3. Prefer one generic mechanism over per-case fixes; when several lanes hit
   the same blocker, give it to one lane and tell the others.
4. Reject work that rewrites kernel code by hand or with AI, weakens
   verification, raises verifier limits, hides structure, or adds checks that
   protect no safety property. Delete such material when found.
5. A lane that stops at "next steps" or "blocked on another lane" is resumed
   with the instruction to do it itself unless the blocker is external.
6. Record accepted results (one line, commit id) in `implementation.md` and
   abandoned paths in `history/2026-10-01-abandoned-paths.md`; commit and push.
7. Keep each run short; lanes run detached and outlive the coordinator.
