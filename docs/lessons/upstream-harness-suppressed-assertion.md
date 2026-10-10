# Quiet upstream harness mode discarded the restart assertion

A failure code and timeout preserve that a test failed, but suppressing its stderr can discard the cause. A nearby loader warning is then an unreliable substitute for the missing assertion.

## What happened

The [July 28 DMTCP attempt 1](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-checkpoint-restore-kvm-preflight-attempt-1.md) retained successful checkpoint creation and restored-worker exit 99, but nonverbose mode set JALIB_STDERR_PATH=/dev/null. Raw `results/experiments/checkpoint-restore-preflight/20260728T232936Z/`. [Attempt 2](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-checkpoint-restore-kvm-preflight-attempt-2.md) used verbose mode and copied upstream failure artifacts into its result root at `results/experiments/checkpoint-restore-preflight/20260728T233617Z/`. The assertion proved UID 0 versus checkpoint owner 1000, rather than the nearby libdmtcp_pathvirt.so warning. No first-attempt assertion text or successful restart is claimed.

## Root cause

The upstream harness intentionally redirected assertion diagnostics to /dev/null outside verbose mode. The report directly identifies that loss.

## Options and trade-offs

Verbose raw capture spends disk and reveals the failing predicate; compressing logs preserves evidence economically. Quiet mode reduces output but requires explicit failure-artifact retention. Inferring causality from the last visible warning saves effort and can select the wrong repair. Diagnostics belong outside measured work; capturing them changes neither Linux semantics nor stock admission and establishes no performance gain.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures and observed checks; [design Measurement](../design.md) owns faithful independent outcomes. The historical workload route was retired; these runner repairs establish no stock compilation or product speed.

## Notice it early

Check the upstream test’s failure-output destination before running it. Retain actual assertion stderr and process status, and treat adjacent warnings as hypotheses until causally linked.
