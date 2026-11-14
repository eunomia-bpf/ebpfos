# Preserve active eBPFOS work under the idle continuation trigger

- Date: 2026-09-09
- Scope: existing agent-duties eBPFOS prompt
- Status: approved

## User request and approval

> “Slack 全覆盖和 BusyBox 验收仍未完成  啥情况? 为啥不继续?”

The existing explicit idle request was:

> “10min 没活动也没进程在干活就应该继续啊?”

Standing repository instructions prohibit interrupting or replacing an Agent
solely because investigation is long or tool-call counts are large.

## Defaults and decisions

The existing Cron prompt omitted the no-active-process condition from the
approved idle rule. Restore that condition and state that the idle trigger is
not a deadline for active investigation. Keep the ten-minute schedule, idle
threshold, shared runner, authentication, fallback, Workspace and all runtime
settings unchanged. No new quota, gate or scheduler is introduced.

## Evidence and implementation

At 15:05Z the current project report said Qwen PID482512 was ended at 14:40Z
because it had spent 28 minutes on 21 read-only tools without a patch. That
stated rationale is insufficient under the standing active-work rule. The
session was preserved; the current assistant implementation is active and must
not be interrupted to apply this prompt correction. Remote commits
4f4560f5a3a5dc98c24d1f29254d29c1c7edef6c and
5ed27d83e0182327c3a1a5f64816f168bec16e5b were independently verified. Their
constructor work does not prove BusyBox PASS; the current source-root and
runtime-binding implementation continues.

The matching Workspace Agent is instructed through its owning ordinary
prompt to correct contrary project-rule interpretations. Infrastructure
assistant does not edit application source or create a competing implementation.

## Validation and rollback

Acting owner: assistant task 01a08369-bf6c-7ef2-8a47-16e2001df254.
Validate IaC, render agent-duties, inspect the exact prompt diff, commit/push
main, and verify live Cron arguments. An already running invocation keeps its
existing prompt; do not restart it to force adoption. Verify subsequent normal
invocation adopts the corrected prompt and continues actual work. A forward
correction may repair wording but must preserve the user-authorized idle rule
and no time-only interruption requirement.

IaC audit, Kustomize render and whitespace checks passed. Commit237a7d76 was
pushed and applied by Flux; a live CronJob read confirms the no-active-process
condition and the explicit statement that the idle trigger is not an execution
deadline. The current implementation was preserved. Next ordinary invocation
adoption remains separate from live configuration acceptance.
