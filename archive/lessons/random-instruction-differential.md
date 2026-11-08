# Independent hardware-random calls cannot use word equality as their oracle

Native and compiled invocations of a hardware-random instruction observe different values. Requiring equal words would reject correct instruction semantics; dropping the result from the comparison would miss its relationship with carry and failure. The diagnostic must compare each invocation's defined relationships and retain the independent observations. [Control](../archive/experiments/p-inline-asm/random_driver.c).

## What happened

On 2026-10-10 commit `802859b7cad5d7239c1e481378d8148a8b5f5df6` added generic MC handling for `RDRAND64r`, `RDSEED64r` and one-byte memory `SETcc`. RDRAND had blocked three image bodies, including `extract_entropy`, reached by 175 closures. The RDSEED wrapper used a memory condition output outside the older flag-first recipe. Each instruction now binds its random value and carry through its own descriptor and retains the defined condition outputs. [Emitter](../../tools/componentizer/plan/asm_function_lifter.h).

`results/p-rng-20261010.tar.gz` retains identity, frozen sources, summaries and the separate native/eBPF KVM guests: 1,024 input pairs passed defined flag/value relationship checks. Counts were retained separately rather than comparing random words. With the recorded matching L1 build, four original bodies compiled; only the RDSEED wrapper admitted. The other three stopped on unresolved callees before stock verification. Canonical-image compilation remained a different observation. The memory-output negative control rejected a one-byte store at offset 40 of a 40-byte map value. [Source control](../archive/experiments/p-inline-asm/random_driver.c), [assembly record](../../experiments/p-asm-files/BATCH.md).

## Root cause

Hardware observations are not replayed inputs. The sample checks agreement between explicit carry and condition output, complementary carry conditions, cleared defined flags, and zero data on failure within each invocation. Comparing observations between guests would confuse nondeterminism with a compiler defect. The emitter and retained control in `802859b7` establish this test design; they do not establish a distribution property.

## Options and trade-offs

Exact word comparison is simple but invalid here. Checking defined relationships preserves the source's instruction contract and stock bounds checks, at the effort of a dedicated diagnostic. Replacing randomness with fixed words would permit equality but stop testing the real hardware operation. Statistical distribution testing answers another question and adds cost without proving carry or memory-output fidelity. The selected control fits design P1/P4 and grants no new pointer authority; compilation gains and one admission supply no runtime-performance measurement. [Design](../../docs/design.md#required-properties), [driver](../archive/experiments/p-inline-asm/random_driver.c).

## Decision and rule location

The [family runner](../archive/experiments/p-inline-asm/run-family.py) compares semantic relationships and retains availability observations. The [MC emitter](../../tools/componentizer/plan/asm_function_lifter.h) owns instruction semantics; [AGENTS.md](../../AGENTS.md#execution-evidence) owns honest execution claims. The separate [failure-coverage lesson](random-failure-unobserved.md) records what this sample did not exercise.

## Notice it early

Before comparing native and compiled outputs, identify values supplied by hardware or concurrency rather than by the test input. Check every defined result/flag relationship within an invocation, retain both observations, and distinguish image bindings from opcode support. Those distinctions explain the `802859b7` results.

## Related lessons

[Unobserved random failure](random-failure-unobserved.md), [machine effects](machine-flags-and-atomicity.md), [MC image bindings](mc-rule-without-image-binding.md), [measurement scope](workload-oracle-boundaries.md).
