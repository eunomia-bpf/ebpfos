# Per-file ext4 block-allocation policy (mballoc)

This folder holds the committed records of use case A8 of [the use-case inventory](../../docs/evaluation/use-cases.md#a8-per-file-ext4-block-allocation-policy-mballoc): The ext4 multi-block allocator applies one policy to every file; database relation files and log files on one disk cannot get different allocation windows in a stock kernel.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Driver `tools/eval/composition/mballoc.py` (committed); jobs and wrapper in the analysis ("PostgreSQL arm on the project-marked disk").
