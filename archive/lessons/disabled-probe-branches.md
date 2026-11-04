# Disabled timing probes still executed branch conditions

Disabling a source static key does not establish that diagnostic sites became NOPs in the configured image. With jump-label patching unavailable, repeated conditions and private control code remain in the ordinary measured call path.

## What happened

On 2026-10-05 [5758321b](https://github.com/eunomia-bpf/ebpfos/commit/5758321b) corrected S's entry-cost instrumentation. The [record](https://github.com/eunomia-bpf/ebpfos/blob/5758321b/experiments/s-composed-perf/README.md#inline-the-shared-root-acquisition-correct-probe-overhead-2026-10-05) states that the earlier 66.608 ns included disabled-key conditions and historical restoration controls. Stock inline static calls replaced the ordered-TSC and scope-drain sites; guest text observations found all 56 disabled sites patched to `0f1f440000` NOPs. The corrected same-image outline/inline comparison was 57.389→55.382 ns. That comparison tested root-acquisition inlining; the larger fall from the earlier baseline was a measurement correction, not a production runtime gain. Raw: `results/s-inline-root-entry-20261005/{outline-a,inline-a,inline-b,outline-b}/`, including `production-entry.s`. Bare uninstrumented production cost was not timed.

## Root cause

The [whole era record](https://github.com/eunomia-bpf/ebpfos/blob/85e2410a/experiments/s-composed-perf/README.md) identifies the earlier `CONFIG_JUMP_LABEL=n` instrumentation. Inference: a source-level disabled-key assumption was substituted for inspection of the configured machine code. Even the corrected NOP sites retained setup, layout effects and one comparison control.

## Options and trade-offs

Keeping conditional probes is convenient but measures their repeated tests. Stock patchable static calls reduced disabled work without modifying the JIT or verifier; enabled probes still serialize execution and require calibration. An uninstrumented matched build measures the production path more directly at rebuild cost, while profiling builds help locate costs but produce nonadditive estimates. Separate the two claims. This preserves Linux source bodies and stock admission but supplies no BusyBox speedup or complete compiled-kernel performance result. Today's policy-free substrate likewise needs measurements of the code that actually runs.

## Decision and rule location

The experiment used observed NOP patching, separated ordinary/profile loops and labelled the changed baseline as a correction. [Design Performance and Measurement](../../docs/design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own honest performance scope; the probes and native route were experimental and are retired.

## Notice it early

Read the actual kernel configuration and disabled-site disassembly. Check whether each diagnostic still loads a key, branches, allocates state or sets up arguments before timing the nominal ordinary path.
