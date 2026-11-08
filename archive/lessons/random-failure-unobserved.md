# A passing random-instruction sample never exercised failure

A conditional assertion about an instruction's failure result says little when every sampled instruction succeeds. Availability counts are needed to state which path the execution actually covered. A large passing corpus cannot silently become evidence for an unobserved hardware branch. [Control](../archive/experiments/p-inline-asm/random_driver.c).

## What happened

On 2026-10-10 commit `802859b7cad5d7239c1e481378d8148a8b5f5df6` retained 1,024 separate native/eBPF KVM input pairs for RDSEED/RDRAND semantic relationships. Both guests observed zero instruction failures. The driver includes the condition `!cf && value` as an error, but this sample never took the carry-clear failure branch. `results/p-rng-20261010.tar.gz` retains both availability observations, exact sources and logs. [Driver](../archive/experiments/p-inline-asm/random_driver.c).

## Root cause

The test can check zero data on failure only when failure occurs. Passing success samples establish their observed flag/value relationships; the conditional failure assertion remains unexercised. Treating it as tested would be inference unsupported by the availability counts in `802859b7`.

## Options and trade-offs

More real hardware samples may expose failure but cost guest time and guarantee no particular event. A controlled diagnostic can check code that handles a declared failure, but supplies a different observation from an actual hardware failure. Claiming full coverage from success samples is cheap and incorrect. Keeping the limit explicit preserves design P4's semantic obligation while separating compiler reasoning, stock admission and executed paths; none of these samples establishes distribution quality or speed. [Design](../../docs/design.md), [control](../archive/experiments/p-inline-asm/random_driver.c).

## Decision and rule location

The current family result remains success-path evidence with zero observed failures, under [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence). The [emitter](../../tools/componentizer/plan/asm_function_lifter.h) retains the instruction contract; `802859b7` does not claim the failure-return path was exercised. No verifier rule or product admission check was added.

## Notice it early

For each conditional output assertion, record how many executions reached its premise. Publish zero coverage as zero rather than deriving branch coverage from total input pairs. The availability counters in the [driver](../archive/experiments/p-inline-asm/random_driver.c) reveal this limitation directly.

## Related lessons

[Hardware-random differential](random-instruction-differential.md), [passing matrices with missing cases](passing-matrix-with-missing-cases.md), [machine effects](machine-flags-and-atomicity.md).
