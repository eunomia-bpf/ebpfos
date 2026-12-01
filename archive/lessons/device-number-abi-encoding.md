# Internal device numbers did not match the userspace map-key ABI

A typed hook can execute correctly and still miss every intended object if its compound key uses a kernel-internal device representation while userspace supplies the stat ABI encoding. An earlier filesystem may fail to expose the difference.

## What happened

On 2026-08-01 [3ee783ae](https://github.com/eunomia-bpf/ebpfos/commit/3ee783ae) records an official portal preflight in which BPF dispatched and map updates succeeded, yet SELECT/HIDE counters stayed zero. For loop0 the userspace device value was 1,792 while the internal MKDEV value was 7,340,032. The then-native namei_ext context changed to `huge_encode_dev(s_dev)`; [the retained report](https://github.com/eunomia-bpf/ebpfos/blob/3ee783ae/docs/tmp/2026-08-01-parent-device-encoding-fix.md) records successful host builds and the remaining KVM validation, not a completed repaired run. The failed root is `results/experiments/application-file-sharing-rq2-official-preflight/20260801T111530Z-d8c1654/`.

The later [official preflight review](https://github.com/eunomia-bpf/ebpfos/blob/e183136c/docs/tmp/2026-08-01-rq2-official-xdg-portal-preflight-review.md) closes the repair's runtime scope. In `results/experiments/application-file-sharing-rq2-official-preflight/20260801T113049Z-3ee783a/`, both modified-kernel boots passed their transaction and ext4 cleanup observations. The selected arm's measured `SELECT` count increased from 33 to 333 and its scope-matched visible `READDIR` count from 11 to 111; the review reports complete 27-byte reads after grant and absence after revoke. This establishes bounded key engagement after the encoding change. The overall preflight remained invalid because the portal thread set changed from nine to ten, so it supplies no repaired latency or resource estimate. That unrelated analysis failure does not erase the observed action engagement, and successful engagement does not make the whole comparison valid.

The path-selection hook is historical, not an end-state component mechanism. This workstream reran none of its checks.

## Root cause

The kernel context and userspace map-key API used different encodings for the same compound identity. Earlier tmpfs runs did not exercise the block-device encoding difference.

## Options and trade-offs

Copying internal bits is cheap but violates the public key ABI. Explicit encoding preserves the userspace contract with small conversion cost; separate major/minor fields would clarify a newly designed ABI but require interface changes. Falling back to a broader scope would conceal the mismatch and change semantics. P4 requires exact source/API meaning; successful BPF admission alone does not test key engagement, and the host repair cannot establish runtime performance.

## Decision and rule location

[Design P4](../../docs/design.md) owns semantic fidelity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns real execution evidence. The old hook’s ABI repair is historical; its scope was not weakened. The later review above supplies bounded KVM engagement, while its complete performance comparison remains invalid. A compound device-number ABI still needs its encoding specified; a valid equality test on one representation is not portable evidence for another.

## Notice it early

Compare actual producer/consumer key fields on both pseudo and block-backed filesystems, and check operation engagement separately from load and dispatch success.

## Related lessons

[namei ownership boundary](namei-ownership-boundary.md), [workload oracle boundaries](workload-oracle-boundaries.md), [descriptor id drift](descriptor-id-drift.md).
