# A passing unchanged-mapping test missed DMTCP’s restart scan bug

An upstream positive control can pass without exercising the state change the experiment needs.

## What happened

On 2026-07-28 [69740301](https://github.com/eunomia-bpf/ebpfos/commit/69740301) diagnosed `RESTART_ENV_NOTFOUND` after an A-to-B restart. A disclosed one-line scan-bound patch restored the host transition and the official unchanged-mapping test passed. [The root-cause record](https://github.com/eunomia-bpf/ebpfos/blob/69740301/docs/tmp/2026-07-28-dmtcp-restart-env-root-cause.md) cites `results/workloads/preflight/checkpoint-restore-pathvirt/20260728T-dmtcp-pathvirt-contract-v4/`; this was host dependency evidence, not KVM or a timing result.

## Root cause

A fixed buffer became a pointer, but scanning still used `sizeof(env_buf)` rather than the bytes read. The official test kept the mapping unchanged and did not expose the defect.

## Options and trade-offs

Rejecting the unavailable baseline would be honest. A narrowly disclosed `count`-bound repair recovered the intended upstream mechanism at small effort; silently labelling it unmodified would misstate evidence. Changed-state controls cost fixture work but preserve P4’s oracle. No stock verifier or product compiler changed.

## Decision and rule location

The historical baseline is labelled patched DMTCP. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest identities and [design](../../docs/design.md) owns the separate native oracle.

## Notice it early

Test a changed restart value and inspect both ordinary and restart-environment APIs; audit sizeof after buffer-to-pointer changes.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [measurement identity drift](measurement-identity-drift.md).
