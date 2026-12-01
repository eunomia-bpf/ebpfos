# A process changes its own kernel (agent self-change)

This folder holds the committed records of use case A11 of [the use-case inventory](../../docs/evaluation/use-cases.md#a11-a-process-changes-its-own-kernel-agent-self-change): An agent that finds a kernel bug cannot fix the running kernel for its own scope in a stock kernel; a fix needs a rebuilt kernel.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed: `agent-self-change/run.py`, `tworead.c`, `variants/*.c`, `build-workload/{run.py,stage.py,buildctl.c}`, `workload.config.json.gz`.
