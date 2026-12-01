# A native loader must use the eBPF instruction member

Equal byte sizes do not make classic socket-filter and eBPF instructions
interchangeable as typed fields. A native carrier must use the actual eBPF
member when binding its call relocations.

## What happened

The bootstrap BTF prototype initially addressed `prog->insns` while binding
ELF call relocations. Clang 18 rejected initializing `struct bpf_insn *`
from that member's `struct sock_filter *` with
`-Werror=incompatible-pointer-types`. No guest ran in that attempt.
On 2026-10-10 [71f5e770](https://github.com/eunomia-bpf/ebpfos/commit/71f5e770)
retained that failure in `results/px3-bootstrap-btf-kfunc-20261010-01/build.log.gz`.
The corrected Clang/LLD 18.1.3 native test kernel later executed in four-vCPU
KVM as `Linux 7.1.8-px3-boot-btf #1`, with the source `c8da94d59` overlay.
Its [report](../../experiments/proto/archive/native-abi/bootstrap-btf-kfunc/analysis.md) retains
28 load observations/nine executions separately from the failed build.

## Root cause

`struct bpf_prog` exposes both instruction formats: `insns` for classic
socket-filter instructions and `insnsi` for eBPF. Both instruction formats
occupy eight bytes, so copying raw bytes through the former member had worked
in an earlier constant-return probe. That does not make its typed fields
appropriate for binding eBPF calls. The corrected native carrier copies into
`insnsi` and uses its `src_reg` and `imm` fields for the normal kfunc relocation.

## Options and trade-offs

Using `insnsi` preserves the eBPF field meaning with a small carrier fix and
no change to accepted bytecode. Casting away the error would suppress a
real format mismatch and make later field writes unreliable. Reusing the
earlier raw-copy convention avoided field access only in that tiny constant
probe; it supplies no general typed ABI. Inspecting the configured struct
costs little and fits [Design P4/P8](../../docs/design.md)'s faithful bootstrap
operations. This is prototype setup, with no product or runtime-performance
claim and no verifier change.

## Decision and rule location

This is a native prototype loader mistake, not a compiler or verifier failure.
Use the format's actual union member rather than casting away the diagnostic.
[The boot probe](../../experiments/proto/archive/native-abi/bootstrap-btf-kfunc/probe.c)
implements the correction; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful
execution scope and [Design Bootstrap](../../docs/design.md) owns the end-state
compiled runtime. Native carriers remain diagnostic witnesses.

## Notice it early

Inspect the actual member type before binding `src_reg` or `imm`. Treat
incompatible-pointer diagnostics as format evidence, and distinguish raw
byte copying from typed field access. Keep failed build logs separate from
the corrected guest execution.

## Related lessons

[Bootstrap call registration](bootstrap-btf-call-registration.md),
[call ABI](bpf-call-abi.md),
[libbpf C++ options initialization](libbpf-options-cxx-initialization.md).
