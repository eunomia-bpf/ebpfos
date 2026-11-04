# Trace markers worked while the instrumented site format section was absent

Successful workload markers do not establish that inserted source-site instrumentation is active. Kernel tracing also consumes format-pointer metadata; missing that section can leave a plausible trace with none of the intended site events.

## What happened

The 2026-10-01 E2 instrumented-image sequence first failed linking on asm_ebpfos_runtime_irq_vector, then booted without serial output, then produced markers without sites because __trace_printk_fmt was absent. The third KVM run produced 286 E2SITE events, 173 within workload markers, and 98 unique site IDs matching static IR. It reported 300/300 trace entries with no ring loss; CONFIG_EBPFOS was disabled only for that native diagnostic image. Raw: results/e2-kvm-20261001T081017Z/ and results/e2-ir-20261001/. These are ownership observations, not safe cutover or compilation proof. [Whole dated E2 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/e2-ownership/README.md).

## Root cause

The complete E2 report identifies the missing tracing format section. Inference: ordinary marker output was accepted as evidence that the inserted site event path was wired. [Whole dated E2 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/e2-ownership/README.md).

## Options and trade-offs

Retaining actual format metadata and checking a known site costs instrumentation work and preserves native source observations. Repeating a marker-only run cannot establish access counts. Rebuilding an unrelated substrate can distract from the missing tracing consumer. Instrumentation overhead and bounded workload coverage constrain timing and ownership inference; it neither changes stock admission nor proves source memory safety. Today's native oracle remains separate from compiled components. [Whole dated E2 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/e2-ownership/README.md).

## Decision and rule location

E2 retained the failed sequence and used only the populated trace for counts. [Design Measurement](../../docs/design.md), [source census authority](source-census-authority.md) and [AGENTS.md Execution evidence](../../AGENTS.md) keep observation separate from proof. The observed missing-format setup was repaired; complete ownership/lifetime inference remains **open**. [Whole dated E2 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/e2-ownership/README.md).

## Notice it early

Inspect the actual linked trace-format section and trigger one known instrumented site before a long workload. Check site IDs, marker intervals and dropped-event counters separately. [Whole dated E2 report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/e2-ownership/README.md).
