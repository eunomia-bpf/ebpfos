# A missing preload library did not identify the plugin doing translation

A successful workload does not establish that the launcher activated the mechanism it appeared to request.

## What happened

On 2026-08-02 [d831e02b](https://github.com/eunomia-bpf/ebpfos/commit/d831e02b) records `--pathvirt` trying to preload absent `libdmtcp_pathvirt.so`, while the built-in plugin performed observed A-to-B translation. [The record](https://github.com/eunomia-bpf/ebpfos/blob/d831e02b/docs/tmp/2026-08-02-w5-attempt-4-result-and-attempt-5-plan.md) preserves attempt 4’s separate cleanup failure; it produced no focal comparison.

## Root cause

The launch option belonged to a different plugin packaging arrangement; actual activation came from `DMTCP_PATHVIRT_PLUGIN`.

## Options and trade-offs

Explicitly setting that variable on/off and omitting the obsolete option made mechanism attribution clear with little effort or timing cost. Ignoring the warning would leave ambiguous arm separation. Removing only the redundant in-guest upstream autotest retained the same focal application and oracle. Linux and stock verification remain unchanged; P4 requires identifying the executed baseline.

## Decision and rule location

The historical runner controls the internal plugin explicitly. [AGENTS.md](../../AGENTS.md) owns real identities and bounded claims.

## Notice it early

Inspect installed libraries, compiled plugin registration and activation variables; prove the alternative arm disables the same mechanism.

## Related lessons

[dmtcp restart buffer scan](dmtcp-restart-buffer-scan.md), [workload oracle boundaries](workload-oracle-boundaries.md).
