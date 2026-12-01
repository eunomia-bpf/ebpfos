# Block index lookup completion routes

This folder holds the committed records of use case A7 of [the use-case inventory](../../../docs/evaluation/use-cases.md#a7-block-index-lookup-completion-routes): A five-level index lookup on a dedicated disk returns every intermediate node to user space; a stock kernel cannot complete the lookup inside the block completion path for one process only.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

The userspace reader and `kernel_rule.c` are described in the analysis; the Native completion entry observation uses the finite debugger observer named there.
