# The public translated dump represents map loads with map IDs

[Prototype and analysis](../../experiments/proto/loop-volatile-grouping/README.md),
[eight-row CSV](../../experiments/proto/loop-volatile-grouping/results.csv), raw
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

The local stock source explains the representation:
[kernel/kernel/bpf/syscall.c](../../kernel/kernel/bpf/syscall.c),
`bpf_map_from_imm` and the instruction-dump path, recover map/value loads,
set the pseudo-map source register, replace the immediate with `map->id`
and retain the value offset in the next instruction. A public dump is
therefore not an unrelocated ELF byte stream; the observed ID is specific
to the load, not a universal value.

The diagnostic records full equality as false, lists actual changed slots
and separately compares bytes outside the recorded data relocations.
It changes no object or verifier input. That qualified comparison can
identify unexpected changes outside relocations; it does not by itself
validate map identity or all runtime accesses. [AGENTS.md](../../AGENTS.md)
owns honest evidence scope and unchanged stock verification. No product
check or code rewriting was added; LS owns the lesson index.
