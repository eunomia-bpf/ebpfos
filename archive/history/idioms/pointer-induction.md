# Coupled pointer and count induction

The decoded backward copy has two pointer PHIs starting at `base + length`
and a count PHI starting at `length - 32`. All three decrease by 32 each
iteration. The verifier loses the pointer/count relation after a back edge,
then rejects a store at `cursor - 32` as possibly before the buffer.
The raw rejection is in
`results/p-asm-memory-identities-20261007/bpf-verifier.log`.

The C++ `ebpfos-pointer-induction` function pass finds affine pointer and
integer recurrences in the same loop header using LLVM ScalarEvolution.
Their steps must be identical and their initial offsets differ by a constant
`K`. The pointer's base must be an existing pointer outside the loop that
dominates its header. The pointer's GEP/PHI/select graph must have only that
origin. Integral pointer width, index width and count width must agree.
Unsupported address spaces, differing steps and changing origins stay unchanged.

Writing the initial recurrences as `P = base + S` and `C = S - K`, the base
case is `P = base + C + K`. Identical recurrence steps preserve this identity
on each back edge, with the existing integer/index arithmetic modulo its width.
The pass replaces the pointer PHI with a non-inbounds byte GEP
`base + (C + K)` after the header PHIs. It adds no overflow flags, pointer
authority, alignment, bounds, assumptions or runtime guards. Existing memory
accesses keep their order and the original loop condition controls iteration.
Analysis finishes before edits; tracked pointer origins follow earlier
substitutions and the integer counts remain. No source function or machine
opcode has a special case.

In the backward copy, this expresses the cursor as `base + (count + 32)`.
The original nonnegative count bounds can then describe the accesses at
negative offsets without depending on a separate pointer induction variable.

LLVM 18's late loop strength reduction recreates independent pointer
recurrences in BPF code generation even after this rewrite. The pilot disables
that optimization with `llc -disable-lsr` when compiling recovered pointer
state. This preserves the scalar-derived addressing in the generated program;
it does not alter loop structure, memory accesses or verifier analysis. The
unchanged negative control is retained in
`results/p-asm-memory-induction-20261007/`.

Host diagnostics compare full buffers and guard bytes before and after the
pass for 1,024 lengths and values, with both forward and backward recurrence
steps and the empty cases. They also exercise excluded forms. These are
bounded compiler diagnostics; the assembly workstream records real stock admission
and separate native Linux versus lifted eBPF KVM execution.
