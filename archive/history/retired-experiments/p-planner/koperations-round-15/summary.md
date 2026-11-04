# KOperation whole-tree round 15

One exact unlocked `btsq` form now uses the existing 64-bit bit KOperation
family. Its eBPF proof performs a checked word load, bitwise OR, and store;
the bound x86 emit performs unlocked `btsq` on the same word and clears the
unused return register. This preserves the source's non-atomic update.
Kernel `914a7825e` was pushed before the parent gitlink.

The real 4-vCPU KVM probe at `results/p-kop-20261001/round15-bit-set/`
accepted the new proof for bit 67, found the native bytes exactly once, and
changed a two-word map from `{8,0}` to `{8,8}`. All six bit-family cases and
the existing KOperation probes passed. The boot image SHA-256 is
`ca69ec5919efb74058598b548a0ac28bc4f3c5eeb01759f8dc0b643cd47c1cb9`;
the guest reported Clang 18.1.3 and Linux
`7.1.8-00190-g9712c1a00783-dirty`. LLVM 18.1.3 emitted BPF ELF for all
**36 ready forms** in `compiler-smoke-round15-current-id/`.

On the fixed original 139 candidates, round 15 remains **35/139 BPF
codegen, 0/139 verifier passes, 0/139 takeovers**. All 35 ELFs were tried
against that image in KVM at `whole-tree-round-15-kvm/`; 31 first miss
external BTF, two have unsupported extern sections, one lacks a program
type, and one has no recognized program. The current shared build also
contains a `null_blk` module absent from the original IR input; its
`missing_x86_ir` row is excluded from the committed 139-row table.

The rebuilt whole-LTO form inventory contains 50,585 functions. Exact
preflight relative to round 14 releases **56 direct-call closures** (39,479
to 39,423 blocked), with no new preflight blocks. Compilation of all 56
released closures through M2's saved IR pipeline emitted **36 BPF ELFs**;
the remaining 20 stop at backend selection (18), `memcpy` (1), or call ABI
(1). Raw output is in `global-round15-{preflight,all}/`. This is a measured
codegen gain on those 56 closures, not a full new 50,585-function census.

The 36 new ELFs were tried in a real 4-vCPU guest at
`global-round15-all-kvm/`: five synthetic entries passed the stock verifier,
one stopped before it on missing extern BTF, and 30 failed admission (20
invalid scalar memory accesses, eight `func_info` layout errors, one
line-info error, and one other verifier rejection). These functions came
from M2's earlier LTO image, so this guest is
**cross-image diagnostic evidence**; no matching-image verifier coverage or
source behavior claim follows. The synthetic entries can bypass the bit
operation on a null-argument path. Arena compat isolation is not verification.

An earlier trial used BTF IDs from a mutable `vmlinux` and all four sampled
ELFs failed before verification because the pinned guest image had different
IDs. Those logs remain under `global-round15-codegen-kvm{,-current-id}/`.
`koperation_image_ids.sh` now reads IDs from the exact `bzImage`; its bit64
ID matched the guest probe. The corrected runs use that ID.
