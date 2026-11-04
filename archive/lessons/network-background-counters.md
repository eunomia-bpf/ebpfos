# Background packets contaminated a deterministic network oracle

Whole-device traffic counters can include packets outside a test's operation stream. Comparing their deltas as if they belonged only to the submitted workload can produce a false semantic mismatch.

## What happened

On 2026-10-02 [78f18d0b](https://github.com/eunomia-bpf/ebpfos/commit/78f18d0b) introduced deterministic dummy-device traces. The [differential record](../history/toolchain-before-end-state/difftest/STATUS.md) reports extra device-counter observations of two packets/1,024 bytes and a 28-byte IPv6 neighbor-solicitation frame from asynchronous ARP and IPv6 setup. The test engine then counted frames it explicitly submitted. Veth controls kept the peer down/address-free, and skipped unsupported IFLA_CARRIER requests rather than inventing success. Three seeded KVM runs compared full streams and retained component/native/fault counts. Raw: `results/omp-net-difftest-20261002T013257Z/`, `results/omp-net-veth-difftest-20261002T022224Z/` and sibling runs listed in the source. These validate the stated trace subset, not all driver statistics.

## Root cause

The source reports asynchronous background frames. Inference: the measured device population was wider than the deterministic workload population. Link setup and peer state affected both traffic and supported operations.

## Options and trade-offs

Whole-device counters preserve actual device behavior but require controlling or explicitly accounting for unrelated traffic. Engine-owned counters make this submitted-frame oracle deterministic while narrowing the claim; they cannot validate the driver's entire statistics implementation. Separate guest setup, explicit packet attribution and independent expected bytes cost fixture effort and preserve the intended source comparison. [Design P4 and Measurement](../../docs/design.md) requires the separately run native oracle, and this correction changes neither stock acceptance nor product performance.

## Decision and rule location

The historical engine narrowed its observations; native route packages were later retired. [AGENTS.md Execution evidence](../../AGENTS.md) governs honest scope, and [Design Measurement](../../docs/design.md) governs native differential tests. The contamination was repaired for the bounded oracle; wider concurrent network behavior remains unestablished by these runs.

## Notice it early

Record namespace, addresses, peer state and link transitions. Compare engine-submitted frames with device counters and classify unexpected packets before blaming compiled code.
