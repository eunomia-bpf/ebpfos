# Live replacement and conditional publication (RQ2)

This folder holds the committed records of use case D3 of [the use-case inventory](../../../docs/evaluation/use-cases.md#d3-live-replacement-and-conditional-publication-rq2): Replacing a kernel function in a running system must not leave a poisoned state; the record covers the allocator crash seen in the minimal configuration and conditional caller publication.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Raw directories are named in each CSV row; `interruption.json`, `controls.csv`, `retirement.csv`, `preflight.csv` and `admission-retry.csv` in the same folder.
