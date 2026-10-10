# Narrowing an equality loop's source bound did not narrow its comparison

[Prototype and analysis](../../experiments/proto/paired-byte-bound/README.md),
[eight-row CSV](../../experiments/proto/paired-byte-bound/results.csv), raw
`results/proto-paired-byte-bound-20261010/`. LLVM 18.1.3/O2/BPF v3,
unchanged stock Linux 7.1.8 #10 in one-vCPU/4-GiB KVM.

The [preceding equality experiment](px2-paired-byte-equality.md) retained
an i8 loop counter but compared its zero extension against an i64 bound.
This control holds the source counter at unsigned byte and varies only
the bound type/cast between unsigned byte and unsigned 32-bit. The bound
is 0–31, so both preserve the same source iterations without wrapping.
Eight static/global and caller-mask cases loaded and matched 32,768 native
cases; the source narrowing did not change emitted code or proof work.

LLVM still retains the counter as i8 and uses an i64 comparison bound in
both versions. Both BPF loops carry `w3`, copy it to `r6`, mask the copy
with 255 and test equality against `r2`; the carried register remains
unmasked. Callee bytes and caller bytes before relocation match across
bound types. Loaded callee bytes match emitted bytes. Both have 22 callee
slots, 84 program slots and 427 JIT bytes. The result identifies optimized
forms without assigning an individual LLVM pass.

For either bound type, ascending static callers process 569 instructions,
with 24/22 total/peak states and maximum five states per instruction.
Reversed masks process 13,077, with 199/186 states and maximum four.
Named globals verify independently at 322, with 11/11 states and maximum
three for either arrangement. No stock limit was reached; cycles and
verification time were unmeasured. These counts do not identify individual
state-pruning choices.

Equal source widths for the bound and counter did not remove the masked
exit copy or the costly caller arrangement. A source cast is insufficient
evidence for a different verifier-visible progress representation. Inspect
optimized IR and emitted registers before attributing an admission or cost
change to local types. This control adds no product rule or WK gain.
[AGENTS.md](../../AGENTS.md) and [design P2–P4](../design.md) own evidence,
semantic preservation and unchanged stock verification; LS owns the index.
