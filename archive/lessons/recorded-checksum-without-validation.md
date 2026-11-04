# Archive hashes were recorded without checking the input

Recording a downloaded archive’s hash does not establish that it matches the intended source input. A report can describe the bytes it used while leaving the expected-input comparison undone.

## What happened

The [June 14 source-fetch review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-real-workload-fetch-infrastructure.md) found hashes recorded without checks before extraction. It added expected archive hashes and sha256sum -c before extraction; a forced workload-provenance rerun reported OK for Redis, nginx, PostgreSQL and Prometheus. Raw records: `results/workloads/provenance/redis-source.json`, `nginx-source.json`, `postgres-source.json` and `prometheus-source.json`. The review identified a missing comparison, not an observed corrupted archive or a malicious input.

## Root cause

The original recipe collected the observed value but did not compare it to a declared expected value. The source-fetch report directly establishes that omission.

## Options and trade-offs

Comparing the pinned downloaded archive with its declared expected digest is inexpensive and protects this actual source-input boundary. Recording the observed digest remains useful for diagnosis but cannot replace the comparison. Fetching mutable latest inputs avoids version maintenance but changes the workload over time. Repository-wide signatures or product identity gates do not follow from this fetch bug. Correct input selection supports Linux fidelity and comparable measurements; it supplies no stock verification or performance result.

## Decision and rule location

Historical extraction compared expected and observed archive hashes. [Design Measurement](../../docs/design.md) owns source and experiment identity; [AGENTS.md Execution evidence](../../AGENTS.md) limits checks to real safety properties or observed bugs.

## Notice it early

Distinguish a displayed digest from an executed expected-input comparison. Inspect the download-to-extraction recipe and its actual failure behavior before treating a fixed version label as the selected bytes.
