# A halted Linux guest did not exit QEMU

poweroff -f can halt a minimal Linux guest while leaving QEMU running. Waiting only for emulator exit can misreport a completed experiment as a timeout.

## What happened

The 2026-10-10 [KOperation prototype](../../experiments/proto/archive/native-abi/koperation-instructions/analysis.md) and [contract lesson](koperation-scalar-and-irq-token.md), raw `results/px3-koperations-20261010-01/`, record stopping the runner at the completed serial artifact marker. [WK transport history](../history/2026-10-10-wk-whole-kernel-rounds.md) separately records host-controlled shutdown after WK_COMPLETE to avoid interleaved/truncated output. These are distinct runs using the same principle.

## Root cause

Inference: guest work completion, guest halt and emulator process exit were treated as one event. They are separate transport states.

## Options and trade-offs

Waiting for process exit is simple but may hang after successful work. Killing early risks losing serial evidence. A complete existing artifact marker followed by host shutdown costs orchestration effort and preserves actual observations; missing markers still mean incomplete evidence. It changes no source semantics or verifier rules and makes no runtime speed claim. No product completion gate is added.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires real raw output; the prototype and WK runners own their transport completion behavior.

## Notice it early

Distinguish complete artifacts, halted CPU, boot stall and missing results in timeout reports. Preserve the original console before recovery.

## Related lessons

[guest output attribution](interleaved-serial-records.md), [test run not execution](test-run-not-execution.md), [workspace group oom](../../docs/dev/lessons/workspace-group-oom.md).
