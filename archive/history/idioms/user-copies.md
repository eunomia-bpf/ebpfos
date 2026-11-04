# User copies with fault results

The [October19 continuation](../../../experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY-20261019.md)
repairs source storage selection for MC-discovered runtime-constant sections.
Both original user-memory functions now retain `USER_PTR_MAX`; its mutable
zero initializer still cannot replace the original boot capture. The smaller
reader refuses that unbound value, while the copy closure also lacks its
assembly callee. No new admission or paired user-memory execution is claimed.

## Verifier-native form

User addresses retain their user-memory kind (`MEM_USER` where supported),
never ordinary kernel-object authority after a cast. Destinations have
verifier-visible extents and write ownership. Stock `bpf_probe_read_user`
and sleepable `bpf_copy_from_user` provide bounded contracts whose semantics
must match the source before conversion.

The pinned `bpf_copy_from_user` prototype accepts the user address as
`ARG_ANYTHING`, not `ARG_PTR_TO_BTF_ID | MEM_USER`. A scalar address is legal
for this operation; it still conveys no ordinary dereference authority.
Conversely, a BTF-derived `MEM_USER` pointer cannot be directly dereferenced
as kernel memory. Its tag must survive until an appropriate faulting access
contract consumes it. The source BTF has 151 `user` TYPE_TAG records.

These helpers return success or `-EFAULT` and zero the entire destination
on partial failure. Linux `copy_from_user` returns an uncopied-byte count
and can retain a copied prefix. Conversion requires proving that the source
ignores that prefix and only observes success/failure. A name match is
insufficient. Strings additionally differ in NUL, truncation and length.

For `copy_from_user(dst, src, N)`, let `c` be the number of bytes copied.
Its result is `N-c`, and on the normal short-copy path it retains the first
`c` source bytes and zeros the uncopied tail. The raw-copy primitive does
not supply that tail zeroing. In contrast, the stock helper's wrapper
zeros all `N` destination bytes after any nonzero copy result and returns
`-EFAULT`. Even a caller that converts the return to a Boolean may still
observe the copied prefix or other state; prove all such uses before using
the narrower contract. Zero-length and access-check failures retain their
source-specific paths.

General partial copies require bytes-copied/uncopied and fault results with
source-equal prefix and zero fill. The copy loop is compiled code; each
faulting machine access uses its single-instruction KOperation/proof
contract and exception-table fixup. There is no external machine-code copy
service. Destination size and sleepable/atomic context remain visible to
the stock verifier. Nofault writes do not establish general copy-to-user
semantics.

## Compiler and runtime responsibilities

C++ passes preserve address spaces, widths, bounds, success/partial/fault
CFG edges, errors, zero fill and cleanup. LLVM MC interprets exception-table
sections structurally. Fault results cannot become substitute success.

The address-space and fault facts must follow the actual instruction, its
exception-table entry and the fixup CFG. The compiler must also account for
SMAP access-state transitions and alternative instruction sequences. A call
inside inline assembly is part of the callee closure even when the LLVM
direct-call graph contains no edge for it.

The compiled runtime supplies context and genuine sleeping rules.
Allocation/cleanup are compiled owner exports under U's ownership contract.
Fault delivery uses KOperations and compiled exception handling. No
whole-object copy is introduced for component calls; user pointer bytes
never manufacture kernel-pointer authority.

## Shared exception interface (P/V, 2026-10-11)

Retain the substrate's `bpf_kop_exception(insn_offset, fixup_offset, data)`
record and the exact Linux handler type. A faulting MOV returns scalar
value/status; compiled recovery selects the incoming register on failure.
REP returns scalar remaining elements and fault status. Reconstruct pointer
progress from the original qualified endpoints; the original fixup converts
remaining qwords to bytes and retries bytes. The configured CPU selects the
actual alternative (currently neither FSRM nor ERMS), including the real
`rep_movs_alternative` call and its exception edge.

Protected direct CALLs keep an ordinary relocated BPF call to the compiled
callee. The `fault_call` annotation exposes both outcomes through stock
MAY_GOTO; native emission attaches exact type 3 to the CALL. Ordinary BPF
jumps carry the recovery continuation, including shared recovery blocks.
The annotation supplies no memory authority. Its branch must be outside
cycles in the stock SCC result: zero-byte native emission cannot replace
MAY_GOTO's timed-loop escape. Private-stack, tail-call-reachable and call-thunk
modes remain refused. [CALL family and controls](../../../experiments/p-asm-files/protected-call-20261012.md).

STAC/CLAC's empty acquired reference means only “CLAC is owed”; it supplies
no address authority, saved flags, nesting guarantee or ambient AC proof.
Kernel-nofault and user-copy operands retain distinct memory contracts.
A formal `__user` annotation alone does not let the current kfunc checker
consume `MEM_USER`; scalar user addresses plus an unchecked native MOV can
read kernel memory. The existing bounded kernel-MOV/REP proofs therefore
remain insufficient for `_copy_from_user`'s source. No direct user-pointer
dereference or prefix-losing helper substitution is admitted.

## Soundness and limits

Compare bytes, prefix, tail, returns and resource state on success and
faults. Preserve access checks and restart/signal behavior. Mapping checks
cannot ensure pages stay mapped; independent loads can fault independently.
Atomic and sleeping copies cannot exchange their contexts.

Unbounded buffers, partial-prefix use, missing fault contracts, strings,
user writes and destination ownership remain unproven. No universal copy
lowering is implemented by this design.

## Closure pilots

`memdup_user` and `strndup_user` need complete allocation/copy/free closures.
Test valid buffers, NUL boundaries, inaccessible pages and cross-page faults.
The eBPF driver obtains owned destinations through closure exports; the
separate native oracle uses the same input bytes and page protections.
A helper-only test proves neither function. Neither complete closure has
passed. [Status](../../../experiments/v-verifier/STATUS.md).

The [pinned-source audit](../../../experiments/v-verifier/TYPE-CONTRACT-AUDIT.md)
also selects `check_zeroed_user` and `_copy_from_user`, each with one IR body
and no referenced global storage. Their seven and five inline-assembly sites
still stop MC lowering. The original assembly, including fault/alternative
sections and the `_copy_from_user` alternative's `rep_movs_alternative`
call, is retained in the audit; these are not
complete machine-code closures and have no new stock admission or KVM result.

The [smaller source compilation attempt](../../../experiments/v-verifier/TYPE-CLOSURE-USER-MEMORY.md)
reports all twelve unsupported sites of `_copy_from_user` and
`check_zeroed_user`. Original native emission confirms the runtime limit,
alternative/fault sections and `rep_movs_alternative` relocation. The existing
generic dynamic-memset loop removes the generated zero-fill libcall while
retaining all source assembly and constraints. User/fault contracts still
stop BPF lowering; no stock admission or KVM result is claimed.

The retry lifts the source's unsigned pointer clipping with the generic
C++ `ebpfos-user-pointer-clamp` pass. MC decodes `cmp`/`cmova`; LLVM retains
the same unsigned comparison, equality behavior and selected address bits.
The select and pointer-bit conversions grant no ordinary dereference
permission or user-memory capability. Eleven source assembly sites still
block the original two-body group, including all faulting accesses and
their fixups. The 263,588 host comparisons are compiler diagnostics only;
no user-memory closure is admitted or executed.

The [closure selection repair](../../../experiments/v-verifier/TYPE-CLOSURE-ASSEMBLY-DEPS.md)
discovers machine callees in original IR before function extraction. It now
reports `_copy_from_user -> rep_movs_alternative` as a missing source body.
The separate diagnostic projection retains all eleven remaining unsupported
assembly sites. No faulting copy, access-state transition or callee is removed
to obtain an admitted object; the user-transfer pilot remains incomplete.
