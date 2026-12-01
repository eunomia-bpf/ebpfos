# The public translated dump represents map loads with map IDs

A loaded BPF program's public instruction dump is not its unrelocated ELF instruction stream. Data-map loads receive relocation and a public map-ID representation, so full byte equality can fail during a correct stock load; suppressing the difference or rewriting code would misstate the evidence.

## What happened

On 2026-10-10 [6745f674](https://github.com/eunomia-bpf/ebpfos/commit/6745f674) published the
[Prototype and analysis](../../experiments/proto/archive/loops/loop-volatile-grouping/analysis.md),
[eight-row CSV](../../experiments/proto/archive/loops/loop-volatile-grouping/results.csv), raw
`results/proto-loop-volatile-grouping-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

Earlier scalar callees had no global-map loads and their emitted bytes
matched the public translated dump. Adding a volatile field write makes
that full equality false in all eight cases, although all programs admit
and match their native results and final field values.

The sixteen-step callee's data-load relocation sites start at slots
5/63/92/109/119; the thirty-two-step sites at 5/111/164/193/210/220.
These are exactly the changed slots in the saved public dumps. Every other
byte matches. In case 0 the first emitted LDDW has source register zero
and immediate zero; the public dump has source register two and immediate
three, with the following slot still zero. The ordinary data relocations
are retained in the emitted objects and disassembly.

## Root cause

The local stock source explains the representation:
[kernel/kernel/bpf/syscall.c](../../kernel/kernel/bpf/syscall.c),
`bpf_map_from_imm` and the instruction-dump path, recover map/value loads,
set the pseudo-map source register, replace the immediate with `map->id`
and retain the value offset in the next instruction. A public dump is
therefore not an unrelocated ELF byte stream; the observed ID is specific
to the load, not a universal value.

## Options and trade-offs

Comparing unrelocated ELF with public dumps byte for byte is simple and exposes a difference, but cannot distinguish the expected representation change from a compiler defect. Retaining full equality as false and checking only bytes outside actual recorded relocation slots costs small audit work and identifies unrelated changes. Silently normalizing arbitrary differences risks concealing a real bug; trusting opcode similarity alone loses map/value identity. Rewriting the object to force equality would change the verifier input and violate the task's safety invariant. These choices affect diagnostics, leaving Linux effects, unchanged stock verification and runtime speed intact, and fit [Design P4/Measurement](../../docs/design.md). The qualified comparison does not prove map identity or every runtime access.

## Decision and rule location

The diagnostic records full equality as false, lists actual changed slots
and separately compares bytes outside the recorded data relocations.
It changes no object or verifier input. That qualified comparison can
identify unexpected changes outside relocations; it does not by itself
validate map identity or all runtime accesses. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest evidence scope and unchanged stock verification. No product
check or code rewriting was added. [The prototype audit](../../experiments/proto/archive/loops/loop-volatile-grouping/audit.py) records emitted/dumped bytes and relocation coordinates; the stock kernel owns the public representation.

## Notice it early

Inspect the ELF relocation table and stock dump format before comparing instructions. Preserve the map ID and following value-offset slot, then verify every difference matches a real relocation site. Retain false full equality as an observation; identical nonrelocated bytes alone do not validate a binding.

## Related lessons

[Volatile loop effects](px2-loop-wide-grouping.md#px2-loop-volatile-grouping), [signed probe dump modes](signed-probe-dump-modes.md), [translated bytecode load modes](translated-bytecode-load-modes.md), [internal data-map lookup](internal-data-map-section-lookup.md), [instruction arrays](native-bpf-instruction-array.md).
