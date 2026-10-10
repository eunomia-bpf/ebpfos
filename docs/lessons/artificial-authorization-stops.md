# Project prompts stopped already-authorized implementation

A prompt or skill can impose coordinator-only roles, repeated preflights or blanket dirty-tree stops after the operator has authorized useful work. Reporting incompleteness then becomes an artificial stopping point.

## What happened

On 2026-09-08 [commit 85b4d1bf](https://github.com/eunomia-bpf/ebpfos/commit/85b4d1bf) removed artificial continuation restrictions and [commit 34b1dd81](https://github.com/eunomia-bpf/ebpfos/commit/34b1dd81) removed recent progress as an excuse to stop active delivery. [The operator’s 09-08 authorization](../user-instruction.md) explicitly supersedes earlier coordinator/local-model assignments and calls for repairing their owning prompts while preserving active work and genuine constraints. The exact user words remain there; these commits are instruction repairs, not BusyBox progress.

## Root cause

Conflicting inherited workflow rules narrowed authorization and confused progress reports with completion. This interpretation is grounded in the explicit operator repair request.

## Options and trade-offs

Strict roles/gates can reduce collisions but also leave necessary work idle and manufacture approvals. Continuing within authorization, coordinating through committed state and honoring genuine external constraints costs judgment while preserving shared work. It changes neither Linux source nor verifier safety; documentation commits cannot be counted as application delivery or performance gains.

## Decision and rule location

[AGENTS.md Precedence and Rule hygiene](../../AGENTS.md) owns current authorization and one-place rules. The historical restrictions were superseded; this lesson introduces no new continuation policy.

## Notice it early

For each stop, identify the current user instruction and real external dependency. Remove obsolete restrictions at their source and keep progressing on unaffected work.
