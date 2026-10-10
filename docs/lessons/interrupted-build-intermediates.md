# An interrupted incremental build left unusable kernel products

Existing generated output is not necessarily a completed build product. Reusing an interrupted intermediate or an image without source dependencies can fail or run stale code.

## What happened

The [2026-06-13 attach-ABI report](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-namei-ext-attach-abi-hardening.md) states that an interrupted incremental build left vmlinux.o unusable. Removing that experiment’s generated kernel output and rebuilding its committed configuration repaired the build. The image target also gained dependencies on touched source/UAPI files so it could not reuse a stale bzImage. The subsequent scoped KVM result was `results/phase1/20260613T180909Z-d82e6c0b/`; this collection did not rebuild it.

The 2026-10-04 [e2812a88 atomic-gate comparison](https://github.com/eunomia-bpf/ebpfos/commit/e2812a88) exposed a completed but stale object: restoring old source timestamps let Kbuild reuse the earlier spinlock gate in the image labelled atomic. The [S record](https://github.com/eunomia-bpf/ebpfos/blob/e2812a88/experiments/s-composed-perf/README.md#twenty-five-providers-atomic-acquisition-gate) retains the invalid result under `results/s-composed-perf-20261004/twentyfive-atomic-gate-stale-build/INVALID-COMPARISON.txt`. Refreshing the owned small L1 source directory and copying the private gate header plus all three consumers rebuilt the intended variant. Compiled BTF showed the 32-byte atomic layout rather than the 40-byte spinlock layout; disassembly showed `lock cmpxchg` rather than the IRQ-saving lock call. The corrected final ABBA guest logs and drain checks are in `twentyfive-atomic-gate-final/` and `twentyfive-atomic-gate-final-drain/`. Incremental reuse stayed in one owned build directory; no canonical IR or image copy was required. The corrected ordinary routing gain did not establish a BusyBox speedup, and IRQ fixture admission remained unvalidated.

The July 28 [service V2 attempt 3](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-preflight-attempt-3.md) also records an empty generated vmlinux.unstripped before the counted guest attempt. An owned generated-output cleanup/rebuild repaired that host build boundary; it produced no guest root and supplies no service evidence. The report does not establish why this file was empty, so an interrupted or overlapping build is not a proved cause in this case.

## Root cause

The June report identifies an incomplete intermediate and missing source dependencies. The October record identifies restored timestamps that hid a variant change from Kbuild. Inference: an existing output was treated as evidence of a completed build of the intended inputs.

## Options and trade-offs

Incremental reuse saves considerable time and disk when outputs are complete. Rebuilding only the affected owned products costs work but repairs the actual artifact; blanket cleanup of shared outputs can destroy another lane’s work. Tracking real prerequisites is inexpensive prevention. Build completion still supplies no independent Linux equivalence, stock admission or speed claim.

## Decision and rule location

[AGENTS.md Git workflow](../../AGENTS.md) protects shared work; [design P9 and Measurement](../design.md) owns actual compiler inputs and results. The historical output was repaired without defining a new identity gate.

## Notice it early

When switching variants, inspect the actual compiled layout and instructions rather than trusting source labels or restored timestamps. After interruption, inspect the failed stage and its owned intermediates. Touch a relevant source/header and confirm the actual image consumer rebuilds.
