# Generic compiled-code cost attribution and read-path headroom

This folder holds the committed records of use case D2 of [the use-case inventory](../../../docs/evaluation/use-cases.md#d2-generic-compiled-code-cost-attribution-and-read-path-headroom): The record asks which generic costs (frame, addressing, memory lowering) the compiled kernel adds on file-path reads, and how much of a `pread` path a specialization could remove.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

`headroom-config.json`, `stock-build.json`, `stock.config`, `q1_nginx.py` in `experiments/usecases/uc1-specialized/`; per-checkpoint commands in the codegen analyses.
