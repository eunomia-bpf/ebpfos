# The synthetic request used a stale subprogram size

A request generator computed call targets from a separately maintained instruction-count formula. Adding an unconditional register initialization changed every generated subprogram, but the formula counted that instruction only when filler was enabled. Tests using filler concealed the wrong targets in the other shape. [September 20 repair](https://github.com/eunomia-bpf/ebpfos/commit/96e97d12b83b5287b3dadc0ec3a656614081d168).

## What happened

On 2026-09-20 [96e97d12](https://github.com/eunomia-bpf/ebpfos/commit/96e97d12b83b5287b3dadc0ec3a656614081d168) repaired the relocation-coverage generator while adding a three-map request. Its complete patch changes `stride = (4 if filler else 3) + filler + arena_loads` to `4 + filler + arena_loads`. The [whole generator](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/tests/upstream-jit-relocations/make_request.py) emits `r0 = r1`, arena loads, an unconditional `r2 = 0`, optional filler, `r0 += 1`, and EXIT. It sets each target to `main_len + stride * index` and the BPF pseudo-call immediate to `target - call_site - 1`.

**Source arithmetic inference:** without filler, the old formula is short by one instruction per body. The first target, index zero, remains correct; later targets are short by their index, rather than all being exactly one instruction short as the commit body's shorthand suggests. For two subprograms the second starts at `main_len + 4 + arena_loads`, while the old target is one instruction earlier. No failing old-generator guest trace was recovered; this audit did not execute the generator. [Before/after formula and complete emission](https://github.com/eunomia-bpf/ebpfos/commit/96e97d12b83b5287b3dadc0ec3a656614081d168).

The full commit records four-vCPU KVM controls on the historical kernel pin `090ec7f36`. The whole retained [small console](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/results/jit-publish-multiarena-kvm-20260920/stdout.txt) reports nine functions, 28 relocations, 17 exception entries and return 8; the [large console](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/results/jit-publish-multiarena-canonical-kvm-20260920/stdout.txt) reports 1,345 functions, 4,036 relocations, 5,377 entries and return 1,344 on two placements. Both retain `donor_assisted=1 zero_donor=0`. Their raw paths are `results/jit-publish-multiarena{,-canonical}-kvm-20260920/`; this audit read the Git-retained records and created no results directory. These synthetic placement observations do not establish the real Linux request's admission, deep call closure or BusyBox execution. The [whole historical README](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/tests/upstream-jit-relocations/README.md) states the small request's diagnostic scope.

## Root cause

Inference from the [generator](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/tests/upstream-jit-relocations/make_request.py): instruction emission and layout arithmetic duplicated the body shape. A conditional size formula survived an unconditional emitted instruction, and the filler-enabled variant happened to retain the correct count. Correctly encoding a relative call does not repair an incorrect destination boundary.

## Options and trade-offs

Updating the constant formula is inexpensive but requires every later body change to update it. Recording each actual body start while emitting instructions removes that duplication at modest generator effort. Production C++ lowering should use LLVM's block/function labels and relocation machinery rather than revive this hand-built Python request path. Testing filler enabled and disabled, with and without faulting loads, costs diagnostic runs and exposes different layouts; large function counts alone do not cover those variants. Faithful call targets are required by P4; stock admission of a synthetic graph cannot establish the source graph or product performance. [Historical emission/repair](https://github.com/eunomia-bpf/ebpfos/commit/96e97d12b83b5287b3dadc0ec3a656614081d168), [Design Compilation and P4](../../docs/design.md).

## Decision and rule location

The retired synthetic generator's stride is repaired in source and accompanied by the recorded fixed placement controls. The exact old mis-targeted load outcome remains historically **open**. [Design Compilation](../../docs/design.md) owns today's C++/LLVM pipeline; [AGENTS.md Execution evidence](../../AGENTS.md#execution-evidence) owns actual guest scope. The [map-role lesson](map-role-versus-position.md) separately covers the same patch's three-map binding repair.

## Notice it early

Compare every encoded call destination with an actual emitted function start, including index zero and later bodies, before interpreting a forest-size result. Vary optional body features independently; a configuration that happens to count correctly is not coverage of the others. These are proposed controls for the inspected formula, not newly run tests. [Exact generator](https://github.com/eunomia-bpf/ebpfos/blob/96e97d12b83b5287b3dadc0ec3a656614081d168/tests/upstream-jit-relocations/make_request.py).
