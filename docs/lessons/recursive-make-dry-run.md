# A Make dry-run executed recursive recipes

GNU Make’s dry-run mode can execute recipe lines containing recursive Make invocations. Treating such a command as parse-only can launch work or fail on runtime prerequisites.

## What happened

The July 13 [Make alignment report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-build-evaluate-make-control-plane-alignment.md) attempted `make -n phase1-legacy-diagnostics`: recursive workload execution reached an absent generated directory and failed. The report preserved this as a validation-method failure rather than a current control-plane failure. It separately used `make -pn help` to inspect conditional legacy includes and actual current-target checks. No guest execution credit follows from those database/dry-run checks.

## Root cause

Recursive `$(MAKE)` recipe lines execute even under `-n`; the report directly identifies this Make behavior and the missing generated directory it reached.

## Options and trade-offs

Inspecting the Make database or reading dependency/recipe definitions answers routing questions without assuming dry-run means no execution. A real build checks more but costs resources and may mutate shared outputs. Disabling recursive behavior for a diagnostic changes what is being inspected and cannot establish the original workflow’s execution. This is orchestration only: it changes neither Linux source semantics nor stock verifier acceptance or runtime performance.

## Decision and rule location

The dry-run failure remained a diagnostic caveat. [AGENTS.md Git workflow and Execution evidence](../../AGENTS.md) own shared-state protection and honest claims; [design Measurement](../design.md) distinguishes actual runs from diagnostics.

## Notice it early

Read recursive recipe lines before using `-n` as a nonmutating check. State whether the check inspected definitions, built products or actually executed the guest workload.
