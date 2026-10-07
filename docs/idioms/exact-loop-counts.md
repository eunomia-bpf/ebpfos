# Exact variable loop counts

The existing constant-loop-count rule now also exposes
`ebpfos-exact-loop-counts` for invariant symbolic counts. LLVM
ScalarEvolution must supply the exact unconditional backedge count, not an
upper bound or a count requiring extra predicates. There must be one latch,
one exiting block (that latch), an existing preheader and a conditional
branch back to the header. Unknown counts and multiple exits remain unchanged.

A symbolic count must be an invariant integer expression of at most 64 bits,
safe for LLVM's SCEV expander to evaluate at the preheader. Direct pointer
conversions and recurrence expansion are excluded. LLVM must also prove a
constant maximum below `2^63`, so an unsigned 64-bit iteration counter cannot
overflow before the exit. These are static proof requirements; none creates
a guard, assumed bound, execution cap or verifier budget change.

For exact backedge count `B`, the original body executes `B+1` times after
the preheader. A new counter starts at zero, increments once at the existing
latch and takes the back edge precisely while the old counter is less than
`B`. This gives the same number of executions of every original instruction
and preserves their order and side effects. The new condition retains the
original branch polarity. Invariant arithmetic is expanded before any loop
conditions change, using only safe computations and existing scalar values.
The old constant-only pass keeps its name and supported subset.

The SHA-256 assembly has an end pointer formed with `nblocks << 6`, then
advances its source pointer by 64 until equality. LLVM proves the exact count
`((64*nblocks - 64) /u 64)`. This preserves even the modular arithmetic of
the decoded machine loop; it does not replace that expression by an assumed
positive block count. The private fixture supplies one or two blocks. Before
this rewrite the stock verifier follows the pointer-end test into a third
block and rejects offset 256/256, despite the actual scalar argument bounds:
`results/p-asm-sha-ni-source-20261007/bpf-verifier.log`.

Host tests compare 1,024 variable pointer-loop return values, output buffers
and guard bytes, including empty and nonempty cases. Data-dependent stops and
early exits remain unmodified and are also compared. The existing fixed-count
diagnostic still passes. These bounded host checks do not establish KVM eBPF
execution or whole-kernel termination; those require the assembly lane's
separate admission and differential evidence.
