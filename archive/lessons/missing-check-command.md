# A missing search command disabled a negative assertion

A shell assertion that treats every nonzero search status as “pattern absent” also treats command failure that way. A missing executable can therefore disable a check while the surrounding test appears successful.

## What happened

On 2026-10-05 [4c528c17](https://github.com/eunomia-bpf/ebpfos/commit/4c528c17) found the foreign-handle differential's forbidden native-field check using unavailable `rg`. Exit 127 took the same branch as no match, so the assertion never fired. The commit replaced it with available `grep -Eq`, added the existing differential to the aggregate runner, and recorded `DIFFERENTIALS_PASS`. [66db75a7](https://github.com/eunomia-bpf/ebpfos/commit/66db75a7) repaired two KVM-log success assertions affected by unavailable `rg` in subprocess shells. Both full commit diffs retain the affected commands. These are host/script repairs, not new kernel execution or admissions; the commits identify no separate raw-results archive for this repair.

The wider same-day sweep [3a0d9cc1](https://github.com/eunomia-bpf/ebpfos/commit/3a0d9cc1) records 29 workstream scripts affected: the interactive harness exposed `rg` while ordinary bash/sh subprocess PATH did not. Compound assertions silently skipped their check; direct calls under `set -e` aborted, so later checks did not execute. Available equivalent searches repaired those scripts; all 29 passed shell syntax checks, which alone establish no execution result. [a6b48bf6](https://github.com/eunomia-bpf/ebpfos/commit/a6b48bf6) records the same early abort in the component-link diagnostic and the repair that finally reached its later checks and aggregate invocation.

## Root cause

The negative check conflated a search's no-match result with execution failure. The script environment also differed from the interactive tool environment.

## Options and trade-offs

Installing another utility works but adds an environment dependency. Using an available equivalent is simpler for these regular expressions; more generally, inspect search status so a real error cannot mean absence. A positive and negative fixture catches a dead assertion with little effort. This preserves the same Linux and compiler behavior and stock verifier policy; it improves test reliability rather than runtime performance. Today's C++ compiler can still be tested by shell/Python orchestration, provided failed diagnostics cannot be credited as successful verification.

## Decision and rule location

[CONTRIBUTING.md](../../CONTRIBUTING.md) requires honest failures and checks that catch observed bugs. The correction belongs to these assertions, not a new repository-wide dependency gate or admission policy.

## Notice it early

Run the exact subprocess environment with a deliberate forbidden match and with the search command unavailable. Distinguish match, no match and error; inspect stderr rather than relying solely on a final success marker.
