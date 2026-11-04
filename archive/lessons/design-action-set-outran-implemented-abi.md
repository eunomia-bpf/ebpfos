# The described action set exceeded the implemented ABI

A design can describe useful actions that the current program cannot express. Presenting that target as implemented behavior makes workload coverage appear complete even when the required output has no representation in the actual interface.

## What happened

The 2026-07-12 [terminology review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/2026-07-12-iter-refine-writing-round-8-terminology-claim-tone.md) checked both actual ABI headers and found only PASS, REDIRECT and redirect_name, while the draft described hide, deny and registered-object selection. It corrected the paper and current design to same-parent replacement-component redirection and marked the other actions as targets; it changed no implementation. On July 14 [consistency review](https://github.com/eunomia-bpf/ebpfos/blob/179e642a/docs/tmp/bootstrap/step-0002-20260713T004618-0700/02-write-gate/iter-refine-writing-20260714T143346-0700/2026-07-14-round-5-consistency.md) again narrowed registered-target wording to directory targets, because final-file selection remained unavailable. These are dated reporting defects, not evidence that the missing actions were executed.

## Root cause

The specification of the intended boundary was used as the description of the currently representable outputs. The reviews identify the actual enum and target-kind mismatch directly.

## Options and trade-offs

Qualifying current coverage is small documentation effort and preserves useful design goals. Implementing each missing action requires its real VFS behavior, validation and a workload that observes it; substituting a directory for a file does not preserve Linux semantics. Narrowing the goal to the existing ABI saves work but excludes needed behavior. Stock BPF admission checks the submitted program, not whether the API implements the described action. No speed or implementation gain follows from a wording repair; today’s compiled components must retain complete source effects.

## Decision and rule location

The retired hook documents were corrected. [Design Goal, Compilation and Measurement](../../docs/design.md) owns today’s full Linux compilation target and observed coverage; [AGENTS.md Safety invariant](../../AGENTS.md) owns honest limitations. The old hook ABI is retired; closure-complete compiled behavior remains open.

## Notice it early

Compare each claimed action with the actual enum, payload, target types and invoking source path. Use a case whose result requires that action rather than a different action that happens to satisfy a simpler fixture.
