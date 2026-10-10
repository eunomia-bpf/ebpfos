# DMTCP private state could not use the host-shared result filesystem

A writable result directory need not support the memory-mapping behavior required by an application’s private runtime state.

## What happened

On 2026-08-02 [44a421b1](https://github.com/eunomia-bpf/ebpfos/commit/44a421b1) records DMTCP asserting on `MAP_SHARED` with EINVAL in KVM. `DMTCP_TMPDIR` pointed inside the host-shared result root. Raw: `results/experiments/checkpoint-restore-preflight/20260802T114500Z-w5-attempt05/`; no checkpoint or focal oracle ran.

## Root cause

The virtme-shared backing filesystem rejected DMTCP’s private shared-data mapping, while host-local and guest-local controls launched successfully.

## Options and trade-offs

Moving only private state to a per-condition guest-local directory preserved the source workload with small setup/cleanup cost; logs and checkpoint evidence stayed in results. Replacing MAP_SHARED or ignoring the error would change semantics. Stock verification is unrelated. This supports P4 and avoids mistaking writable transport storage for an equivalent runtime substrate.

## Decision and rule location

The historical runner sets guest-local DMTCP_TMPDIR. [AGENTS.md](../../AGENTS.md) owns faithful execution evidence; it does not require recreating this old workload.

## Notice it early

Probe required mapping operations on the exact guest backing filesystem before launching the application.

## Related lessons

[benchmark storage backing](benchmark-storage-backing.md), [dmtcp internal plugin activation](dmtcp-internal-plugin-activation.md).
