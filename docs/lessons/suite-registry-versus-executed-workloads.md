# Public suite lists disagreed with executable evidence levels

Separate lists of suite targets, cleanup, clean-source prerequisites and README status can disagree. An aggregate may then be described as formal evidence while including dependency preflights or a blocked service.

## What happened

The July 28 [infrastructure audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-unified-experiment-infrastructure-audit.md) found multiple registration lists and an aggregate mixing formal Agent evidence with dependency gates. It introduced mk/suites.mk and separate preflight/formal aggregates. The [organization recheck](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-repository-organization-recheck.md) then found README still listing Service Configuration Rotation in the current aggregate after its gate closed. It corrected current gates to Agent, Application File Sharing and Build Action, retained blocked service, and withheld public DMTCP registration before its source baseline passed. Host result-contract checks passed; this is target/status maintenance, not a new guest result.

## Root cause

Target and evidence status were copied into several independent consumers. A current target name described implemented gates, while readers could interpret it as completed formal science.

## Options and trade-offs

Derive executable membership from one small registry and keep public status consistent, with modest orchestration effort. Suite-owned semantic oracles must remain separate because protocols differ. A generic template hiding all workload callbacks can reduce lines while obscuring failure paths. Directory reshuffling adds effort without resolving duplicated facts. These choices change no Linux behavior or stock acceptance; an aggregate invocation supplies only the evidence actually executed.

## Decision and rule location

The historical registry separated evidence levels and corrected README. [AGENTS.md Rule hygiene](../../AGENTS.md) gives each present rule one owner, and [implementation.md](../implementation.md) owns current work; [design Measurement](../design.md) distinguishes admission, closure and execution.

## Notice it early

Compare public status with the parsed dependency graph and actual terminal results. Keep dependency preflight, formal correctness and timing outcomes explicit instead of inferring them from target names.
