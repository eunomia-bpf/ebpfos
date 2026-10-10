# The evaluator passed a subset while the full test command failed

Passing the declared fail-to-pass and pass-to-pass sets can coexist with failures elsewhere in the same test command. It establishes that specific evaluator oracle, not a clean full-suite pass.

## What happened

The July 2 [full sample report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-full-sample-attempt.md) attempted 20 rows: 19 were evaluator-positive, but only 11 had clean raw exit zero; eight positive rows retained raw nonzero exits. ExUnit, Go and Maven failures outside matched expected sets explain several caveats. The [language extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-swe-rebench-v2-hf-csharp-elixir-go-extension.md) also records C# 21/22 actual tests with its expected set passed and Elixir six actual failures outside the declared set. Raw: `results/reproduction/2026-07-02-official-workloads/swe-rebench-v2-hf-elixir-go-remaining/` and `swe-rebench-v2-hf-java-remaining/` beneath the same dated root; reports retain expected sets and container logs.

## Root cause

The evaluator intentionally checked a selected expected-test set rather than all tests executed. This is a scope difference, not evidence that every nonzero exit was ignored by accident; causes of individual out-of-set failures remain separately undiagnosed.

## Options and trade-offs

Reporting both the declared oracle and full command outcome preserves the original benchmark semantics. Requiring a clean full suite provides a stronger workload seed but changes the acceptance claim and may cost dependency repair. Replacing the expected set after observing failures biases the experiment. Neither subset nor full userspace success establishes this project’s faithful Linux compilation or stock verifier acceptance; performance claims must say which oracle passed.

## Decision and rule location

The historical inventory preferred the 11 clean rows and preserved eight caveated positives. [AGENTS.md Execution evidence](../../AGENTS.md) owns raw limitations and [design Measurement](../design.md) owns source-level oracles.

## Notice it early

Compare declared expected tests, parsed matches, actual test summary and raw exit. Keep subset success distinct from complete test-command success.
