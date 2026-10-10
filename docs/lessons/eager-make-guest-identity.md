# Parsing the guest Makefile eagerly queried source Git

Eager Make expansion can execute a host-oriented Git lookup while parsing a guest’s configuration.

## What happened

On 2026-07-27 [35d24e6a](https://github.com/eunomia-bpf/ebpfos/commit/35d24e6a) replaced immediate `KERNEL_SOURCE_COMMIT := $(shell git ...)` with deferred `?=` assignment. The commit calls this a guest identity repair; its diff supplies no separate guest execution result.

## Root cause

Inference: immediate expansion required the kernel checkout’s Git identity even when the guest target did not need it or supplied captured identity later.

## Options and trade-offs

Deferred lookup removes needless parse-time work with little effort. Explicitly carrying the real build identity is appropriate where it is needed; guessing an identity is not. Deferral is not a substitute for correct build/run attribution. Linux and stock verification remain unchanged; this supports P4/P6 measurement scope.

## Decision and rule location

The historical Make variable is deferred. Current real identity reporting lives in [AGENTS.md](../../AGENTS.md).

## Notice it early

Distinguish parse-time from recipe-time shell execution; test the guest target without the host source checkout.

## Related lessons

[measurement identity drift](measurement-identity-drift.md), [workload artifact path bases](workload-artifact-path-bases.md).
