# DNS fast path: baseline and connection-visibility cohorts (12-01)

This folder holds the committed records of use case C9 of [the use-case inventory](../../../docs/evaluation/use-cases.md#c9-dns-fast-path-baseline-and-connection-visibility-cohorts-12-01): The cohorts of C7 and C8 ran DNSperf with 4 connections beside a concurrent wrk load in the guest; the question recorded for these jobs is how Native and Native plus component behave with 16 connections and no concurrent load.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Code commit named in the record: `7a1c57e6aa` (`--trace poll|reset`, `--batch`). Drivers: `tools/eval/workloads/nginx.py` (options as in C7), `dns-stall-20261201/stall_trace.py`, `fastpath-recheck-20261201/summarize.py`; the example run is `run.py` of job 3297 (see `dns-baseline-20261201.md`).
