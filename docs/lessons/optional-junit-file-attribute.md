# The oracle parser required a JUnit attribute pytest did not emit

A report adapter can reject a correct source oracle by treating optional output metadata as essential identity.

## What happened

On 2026-07-29 [6fae06d0](https://github.com/eunomia-bpf/ebpfos/commit/6fae06d0) records KVM physical controls producing exactly 39 passes/one intended failure and 40 passes/zero failures. The parser stopped before BPF attachment because pytest 8 omitted JUnit `file`. Raw: `results/experiments/agent-workspace-source-task-rq1-preflight/20260729T-agent-source-task-preflight01/`.

## Root cause

The record identified the failed test by classname and name, but the parser additionally required an optional file attribute.

## Options and trade-offs

Exact classname/name plus unchanged pass/fail totals preserved the substantive oracle at little effort. Accepting arbitrary failures would be weaker; requiring a metadata field unavailable from the actual producer added no semantic protection. Linux and stock-verifier behavior remain unchanged. This supports P4’s source oracle without claiming a successful policy run.

## Decision and rule location

The historical parser uses structured test identity. [AGENTS.md](../../AGENTS.md) owns honest experiment scope.

## Notice it early

Run the adapter against the producer’s actual report version and distinguish optional metadata from the expected semantic outcome.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [unnecessary admission gates](unnecessary-admission-gates.md).
