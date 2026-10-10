# A queued experiment worker vanished without an exit record

A detached worker that disappears without recording its phase and exit status leaves no basis for deciding which work completed or why it stopped. A queued or prepared experiment cannot become execution evidence through a resumed report.

## What happened

On 2026-10-06 [4b8b168e](https://github.com/eunomia-bpf/ebpfos/commit/4b8b168e) and the [c850 durable-worker record](../history/m2-busybox-unified-rounds.md) retain the earlier 1,017-root/a402 worker's disappearance while queued, with no exit marker. Cause was explicitly unestablished; no function compilation or new guest result was claimed. Actual preparation diagnostics and interruption record remained in `results/m2-unified-a402-20261006.tar.gz`.

The replacement `run-pin-round.py` recorded argv arrays, persistent phase PIDs and exit codes, and resumed completed phases. Its detached worker survived the tool session; native and measurement phases exited zero. A host failure/resume check recorded exit seven then zero and skipped the already completed phase. Raw new pin evidence: `results/m2-repin-c850-20261006.tar.gz`. Those host checks validate orchestration, not kernel execution or complete source compilation.

## Root cause

The stopping cause remains unknown. The observed reporting failure was absence of durable phase completion/exit evidence; attributing the disappearance to memory pressure, session teardown or the compiler would be an unsupported inference.

## Options and trade-offs

Restarting everything is simple but repeats expensive builds and can overwrite completed evidence. Durable small phase records permit bounded resume with little storage and orchestration effort. Treating an existing output directory or a vanished PID as success is invalid. Retry must preserve failed diagnostics and cannot grant stock admission or Linux correctness. This is compatible with Python orchestration around the C++ compiler and [Design Measurement](../design.md); it has no demonstrated runtime-performance effect.

## Decision and rule location

The historical worker retained phase outcomes and reused completed phases. [AGENTS.md Execution evidence](../../AGENTS.md) owns real guest/raw result claims; [implementation.md](../implementation.md) owns current work. The phase-recording repair was checked; the original disappearance's cause is **unknown**.

## Notice it early

Check that every phase records its actual command, start and final exit outcome. Resume a deliberate host failure and verify completed work stays completed while failed work remains visibly failed until retried.
