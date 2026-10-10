# Tests inside a container required another container service

A containerized test suite can depend on the ability to start further service containers. The outer image alone does not supply that nested runtime or its control socket.

## What happened

The July 2 [Clojure batch](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-clojure-batch-reproduction.md) passed the declared F2P/P2P oracle for `yogthos__migratus-223`, but its raw row exited 1 with a testcontainers error for `/var/run/docker.sock`. Two other Clojure rows had clean exit zero. Raw: `results/reproduction/2026-07-02-official-workloads/swe-rebench-v2-hf-clojure-batch/yogthos__migratus-223_log.txt` and `eval_report_clojure_batch_v2.json`. The report preserved the caveat rather than crediting a clean full test run.

## Root cause

The test environment did not provide the Docker-socket dependency needed by that nested service test. The exact wider runtime configuration was not repaired or diagnosed in this report.

## Options and trade-offs

Providing a compatible isolated service environment can preserve the original integration test but adds setup and resource cost. A controlled external service or test adapter can be useful with an explicit semantic deviation. Selecting another self-contained row lowers effort while narrowing coverage. Granting access to a host daemon is a substantial environment change, not a test result. None changes stock verification; Linux/service fidelity and performance require the actual complete dependency graph to execute.

## Decision and rule location

The row stayed caveated and clean rows were preferred for later workload seeds. [AGENTS.md Execution evidence](../../AGENTS.md) owns raw failures; [design Measurement](../design.md) owns executed oracle scope.

## Notice it early

Inspect test setup for nested containers and external services. Check required sockets from inside the actual test container, then compare evaluator scope with the raw integration-test outcome.
