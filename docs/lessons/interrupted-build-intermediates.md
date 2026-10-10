# An interrupted incremental build left unusable kernel products

Existing generated output is not necessarily a completed build product. Reusing an interrupted intermediate or an image without source dependencies can fail or run stale code.

## What happened

The [2026-06-13 attach-ABI report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) states that an interrupted incremental build left vmlinux.o unusable. Removing that experiment’s generated kernel output and rebuilding its committed configuration repaired the build. The image target also gained dependencies on touched source/UAPI files so it could not reuse a stale bzImage. The subsequent scoped KVM result was `results/phase1/20260613T180909Z-d82e6c0b/`; this collection did not rebuild it.

## Root cause

Build freshness omitted source changes and inherited an incomplete intermediate, as the report directly records.

## Options and trade-offs

Incremental reuse saves considerable time and disk when outputs are complete. Rebuilding only the affected owned products costs work but repairs the actual artifact; blanket cleanup of shared outputs can destroy another lane’s work. Tracking real prerequisites is inexpensive prevention. Build completion still supplies no independent Linux equivalence, stock admission or speed claim.

## Decision and rule location

[AGENTS.md Git workflow](../../AGENTS.md) protects shared work; [design P9 and Measurement](../design.md) owns actual compiler inputs and results. The historical output was repaired without defining a new identity gate.

## Notice it early

After interruption, inspect the failed stage and its owned intermediates. Touch a relevant source/header and confirm the actual image consumer rebuilds.
