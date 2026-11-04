# A compound lifecycle assertion hid its failed condition

A held-call and drain test can report failure without establishing whether call state, duration or another condition failed. A passing retry cannot supply the missing observation from the failed run.

## What happened

On 2026-10-05 commit 6479978a retained a preliminary final-image KVM run that failed the existing held-call/drain assertion before reaching the pointer-result test. The assertion included a 150-ms minimum, but the run did not print its individual conditions. The unchanged assertion passed on retry: held calls were about 200 ms and observed drains were 161.721–199.977 ms. The commit added duration output in slot-run.c and preserved both failed and passing guests in `results/s-pointer-channel-20261005.tar.gz`. Those later timings describe the retry; they do not identify the failed condition in the earlier run. [Whole contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/6479978a/experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05), [commit and fixture diff](https://github.com/eunomia-bpf/ebpfos/commit/6479978a).

## Root cause

The fixture combined three conditions: no held-call error, a result equal to s_slot_mix(seed), and drain_ns greater than 150,000,000. The established diagnostic defect is missing constituent observations for that assertion. The report explicitly leaves the failed condition unknown; a passing retry does not recover it. The independently demonstrated October 6 [hold-window bug](lifecycle-probe-hold-window.md) must not be retroactively assigned to this failure. [Whole contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/6479978a/experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05), [commit and fixture diff](https://github.com/eunomia-bpf/ebpfos/commit/6479978a).

## Options and trade-offs

Logging the already observed hold and drain durations costs small fixture effort and makes later failures interpretable without changing the test threshold. Recording each constituent result when available gives stronger attribution. Blind retry preserves the assertion but loses the explanation of the failed attempt; lowering 150 ms removes the tested requirement. Linux call lifetime and stock verifier semantics remain unchanged. Test observations support today’s whole-call epochs and retirement rules, while the historical native bridge is retired. No runtime speed or complete switching proof follows from the passing retry. [Whole contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/6479978a/experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05), [commit and fixture diff](https://github.com/eunomia-bpf/ebpfos/commit/6479978a).

## Decision and rule location

The historical fixture retained the assertion and added raw duration diagnostics. The earlier failed condition remains **open as an unestablished diagnosis**, rather than a known runtime bug. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest raw failures; [Design Safety and Measurement](../../docs/design.md) owns call lifetime and bounded claims. No new admission gate or production hook follows. [Whole contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/6479978a/experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05), [commit and fixture diff](https://github.com/eunomia-bpf/ebpfos/commit/6479978a).

## Notice it early

Before combining lifecycle predicates, retain the active-call observation and measured intervals used by each predicate. Report the first failed condition when it is known, preserve the original failed attempt, and label a retry separately. A later pass establishes that run’s result only. [Whole contemporaneous report](https://github.com/eunomia-bpf/ebpfos/blob/6479978a/experiments/s-composed-perf/README.md#declared-typed-pointer-return-channel-2026-10-05), [commit and fixture diff](https://github.com/eunomia-bpf/ebpfos/commit/6479978a).
