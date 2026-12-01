# A process matcher selected its own shell command

A process's argument text can contain the very search strings used to stop another process. Matching those strings alone can terminate the orchestration shell instead of the intended VM, losing the diagnostic's completion. Shared-workstream cleanup must identify the actual executable before selecting a task's guest. [Control](../../tests/record-copy-regression/README.md).

## What happened

During the scoped 2026-10-10 U copy control, a stop command searched `ps` argument text for both a QEMU command and the test's initrd path. The invoking shell contained those literal strings, selected itself and exited on signal 15 (tool exit 143). Commit `9d4e5e8a739449578d9b2b327e8dd9753792cd11` retains `process-stop-diagnostic.json` in `results/u-copy-regression-20261010.tar.gz`; the associated retry was not counted as a verifier verdict. [Control](../../tests/record-copy-regression/README.md).

## Root cause

Command text includes scripts and their match expressions, so string coincidence did not establish executable identity. The corrected selector checked `ps`'s `comm` field before matching the task initrd path. This diagnoses process selection, not a kernel or compiler failure. [Recorded diagnostic](../../tests/record-copy-regression/README.md), `9d4e5e8a`.

## Options and trade-offs

Argument-only matching is short but selected the wrong process here. Filtering the actual executable first requires a little more orchestration and avoids this observed self-match. A broad QEMU kill would risk other workstreams' guests and evidence. Retaining a launched process handle can avoid a later text search when available, but that is an alternative rather than the recorded fix. These choices leave Linux source, stock verification and runtime performance unchanged; they protect the design's execution evidence. [Design](../../docs/design.md), [shared-work rules](../../CONTRIBUTING.md#git-workflow-and-roles).

## Decision and rule location

The U diagnostic uses the executable filter before the initrd match, recorded in `9d4e5e8a`. [CONTRIBUTING.md](../../CONTRIBUTING.md) already owns shared work and raw evidence requirements; no product process-selection rule was added.

## Notice it early

Inspect the selected PID and executable before sending a signal, and include a shell containing the literal match strings in the diagnostic reasoning. Distinguish a terminated host command from a completed guest verifier load. This catches the signal-15 failure retained in `process-stop-diagnostic.json`.

## Related lessons

[Guest output attribution](interleaved-serial-records.md), [quit versus service termination](historical-workload-oracles.md), [guest memory failures](guest-memory-without-host-oom.md).
