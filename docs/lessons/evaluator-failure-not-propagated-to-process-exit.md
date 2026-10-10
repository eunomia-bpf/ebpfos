# A zero container exit concealed a failed evaluator result

A wrapper or evaluation script can exit zero while its embedded test-result marker reports failure. Process success alone cannot represent the workload verdict when failure is not propagated.

## What happened

The July 2 [MEnvData language extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-menvdata-swe-language-extension.md) records the C++ row `Tencent__rapidjson-2207`: Docker status zero, but `OMNIGRIL_EXIT_CODE=8` and CTest reported its one test failed. The report classified it as a negative artifact row. Raw: `results/reproduction/2026-07-02-official-workloads/menvdata-swe-language-extension/summary.json` and that row’s `eval.log`/`eval.status`. Other successful rows did not erase this discrepancy.

The earlier [July 1 individual TableFS report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-tablefs-fsbench-individual-workload-reproduction.md) records exit-zero onedircreate with BadCount=5 and exit-zero onedirquery with create/query bad counts. These groups were executable workload shapes, not clean correctness passes. Raw: `results/reproduction/2026-07-01-official-workloads/tablefs-fsbench-individual/`, per-group fsbench.log/status. A later [July 2 Multi-Docker-Eval replay](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-multi-docker-eval-python-manual-replay.md) returned evaluator process zero while reporting F2F for missing pytest and then failed imports. Such an evaluator can intentionally return its semantic result in a report; this does not make those application failures disappear or imply every launcher-zero discrepancy is the same shell bug.

## Root cause

The evaluation’s failed test status was emitted in-band without becoming the container’s final process status. That is directly observed; the report does not diagnose every shell command responsible.

## Options and trade-offs

Propagating child status through an owned runner makes errors explicit at modest effort. Parsing the upstream marker plus actual test output preserves an unmodified artifact but needs malformed/missing-output handling. Treating zero Docker exit as pass is simpler and misclassifies this observed failure. These orchestration fixes do not establish Linux equivalence, stock admission or performance.

## Decision and rule location

The historical report used the actual evaluator/test verdict and kept the row negative. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest raw failures; [design Measurement](../design.md) owns source-level oracles.

## Notice it early

Compare launcher status, embedded evaluator status and test summary. Missing or contradictory verdicts need explicit classification; a successful transport/build/container lifecycle is not automatically workload success.
