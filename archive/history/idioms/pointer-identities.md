# Pointer identities across scalar loops

The original backward copy advances its cursor to `base + length`, decrements
the cursor and count together, then subtracts the remaining count to return
to `base`. After [guarded integer round trips](guarded-integer-roundtrips.md),
LLVM ScalarEvolution represents the restored pointer as exactly its original
pointer argument. The stock verifier still loses the cursor/count correlation
if code generation retains these operations separately. Raw control:
`results/p-asm-memory-roundtrips-20261007/bpf-verifier.log`.

The C++ `ebpfos-pointer-identities` function pass replaces a GEP only when its
complete ScalarEvolution expression is an existing pointer value. That value
must have the same type and dominate the GEP. The GEP/PHI/select origin graph
must be rooted entirely in that same value; it cannot acquire a different
pointer origin or an integer-to-pointer seed. Integral pointer and GEP-index
widths must agree. Analysis completes before edits, and tracked source values
follow earlier replacements.

ScalarEvolution's exact equality establishes the same address on every defined
execution. The origin graph preserves its pointer capability, and dominance
allows the existing value to replace each use. No new pointer, bounds, alignment,
assumption, guard or memory access is introduced. Unknown offsets, different
origins and unsupported address spaces stay unchanged. Loop bodies and their
memory effects retain their original order; only a proved redundant address
calculation disappears. The rule has no function or source-opcode cases.

Host tests compare 1,024 coupled backward-cursor executions, return pointers,
stores and guard bytes, including the empty case. They also check the excluded
forms. These are bounded compiler diagnostics; real stock admission and native
Linux versus lifted eBPF execution are recorded in the assembly workstream.
