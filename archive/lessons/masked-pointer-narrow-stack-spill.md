# Masked pointer words retained a pointer kind before narrow spills

Masking address bits can produce a source integer without making the verifier forget the register's pointer kind. A later byte, halfword or word stack store can then be rejected as a partial pointer spill, even though the source wanted only those low bits. Source representation and the stock abstract kind must agree at that store. [September 27 record](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## What happened

On 2026-09-27 [d9da97ad](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c) reported `invalid size of register spill`: its earlier address-space cast made a mask operand `PTR_TO_ARENA`, and the studied verifier retained that kind through the arithmetic. The retired Python packer appended a 32-bit self-move after selected masks to obtain a scalar before a narrow frame store. Its committed fixtures covered a positive word store, retained pointer dereference, intervening branch, full-width spill and a scalarization request outside the cast set. These are source/host controls; this commit names no matching KVM raw directory or new passing guest result. The verifier behavior is attributed to its recorded analysis, not a rerun here.

The patch claimed an instruction-stream proof of exactly one narrow store and a dead value afterward. The [whole historical scanner](https://github.com/eunomia-bpf/ebpfos/blob/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c/tools/component-gen/target_upstream_jit_request.py) uses a Boolean `stored` and sets it again for later narrow stores; it does not implement the stated second-store rejection. It explicitly handles ALU32 but not every ALU64 or load destination, and skips LDDW pairs without their destination effects. Inference: its stated complete liveness proof is stronger than the implemented scan. No bad guest result is claimed from these omissions; they remain unexecuted negative-control opportunities and do not authorize a current bytecode repair.

The preceding [6a5d096f change](https://github.com/eunomia-bpf/ebpfos/commit/6a5d096f618a7dd5a6d9f8cdd792e0b75beb3d03), recorded at 04:50:52 UTC that day, selected AND/OR/XOR destinations in both the ordinary and contextual scans. Its five added controls distinguish a map-value destination, loaded scalar, overwritten plain scalar, scalar source register and already-arena value. The 12:45:56 UTC spill repair adds five further controls. All ten additions use AND with 4095; the register-source case also supplies 4095. They do not compare full-width OR/XOR results. The positive spill control uses STX_W to R10−64, followed by a helper call, and asserts the original mask and appended MOV32 bytes before kernel fixups. There is no added byte/halfword scalarization control, executed returned value or original Linux store comparison. These limits come from the [whole 504-line fixture](https://github.com/eunomia-bpf/ebpfos/blob/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c/tests/target-upstream-jit-request/test_arena_address_space_cast.py), not a passing invocation by this workstream.

The actual pin is [kernel a673b1cc7](https://github.com/eunomia-bpf/ebpfos-linux/commit/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e), which also contains the retired private loop-widening arm; this source comparison is not an unchanged-stock load verdict. Its complete check_alu_op first calls is_pointer_value for an ALU32 register move. The underlying __is_pointer_value returns false for every register only when allow_ptr_leaks is true; otherwise any non-scalar, including PTR_TO_ARENA, takes the `partial copy of pointer` rejection. With pointer leaks allowed, the non-scalar source instead reaches mark_reg_unknown followed by zero extension. The initialization derives that permission from bpf_allow_ptr_leaks(token), whose [definition checks CAP_PERFMON](https://github.com/eunomia-bpf/ebpfos-linux/blob/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e/include/linux/bpf.h). Thus the commit's claim that an arena-source MOV32 is unconditionally scalar is too broad. This is an inspected branch condition, not an observed unprivileged load or an instruction to relax the permission. [Complete verifier functions](https://github.com/eunomia-bpf/ebpfos-linux/blob/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e/kernel/bpf/verifier.c).

Two additional source limits qualify the scanner's claimed proof. It considers STX's source but ignores whether the masked register is the store's address base, and its default path advances past every LDX and ALU64 without checking their register reads. A narrow store followed by such a use and then a call affecting R1–R5 can therefore satisfy the Boolean stored predicate without proving that the value was dead. The pointer-load negative fixture has no preceding narrow store, so stored remains false irrespective of whether that read is modeled; its empty result does not isolate dereference recognition. These are inferences from the [complete helper and control patch](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c), not a demonstrated accepted-program miscompilation. In particular, the AND-4095 fixture already produces low bits; these observations alone establish no changed numeric result or bad memory access.

The insertion interface also checks only instruction identity. It converts word_scalarizations into an index→register dictionary, then tests that its keys are contained in the cast indices. A request naming another register at a known cast index is not rejected by that condition; multiple pairs with the same index collapse in the dictionary. The only added malformed-request control changes the index from 2 to 3 and therefore does not cover either case. The ordinary producer derives matching pairs itself, so no real mismatched request, nondeterministic output or guest failure is claimed. This is an inferred interface limit under the same scalarization problem, not a second admission mechanism. [Actual membership check and fixture](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## Root cause

The earlier cast changed the register kind, while the source's masked numeric observation and narrow storage remained. The packer then attempted to recover scalar form from an incomplete bytecode-use model. The first is the reported stock rejection; the second is an inferred proof gap in the retained source, kept separate from an observed execution bug. [Commit and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

## Options and trade-offs

Widening the store would retain pointer spill form but overwrite bytes the Linux source did not write. Removing the earlier cast may restore an integer kind while making the earlier pointer operation inadmissible. A true source integer extraction can preserve the exact low bits and storage width, provided all later observations and real pointer uses stay intact; generic LLVM value/use analysis costs compiler effort. The historical 32-bit move adds an instruction and truncates upper bits, so its safety depends on the claimed use scope, with no measured runtime benefit. A post-codegen scanner is cheaper than full IR reasoning but its declared proof must not exceed the operations it models. Today [design P2–P4](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require C++ source-faithful lowering and unchanged stock semantics; they exclude the retired arena tier and structure-hiding bytecode repairs. [Historical alternative](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

Keeping the exact load permission and every source read/write in the analysis costs more compiler work than classifying a few instruction families, but preserves the true admission and value-use conditions. Treating a bytecode index as the whole operation is cheaper and loses its register operand; preserving the exact value/operand pair prevents scalarizing unrelated live storage. These are source-analysis requirements for today's [C++ Compilation and P3/P4](../../docs/design.md), not new signatures, permissions or product checks. The historical interface supplied no performance comparison or complete stock result. For full-width arithmetic, the separate [address-representation lesson](address-representation-substitution.md) owns the kernel fixup's width change; fixing spill kind cannot establish that arithmetic argument.

## Decision and rule location

The old packer added the self-move for its recognized cases. The arena route is retired; [design Compilation/Verification](../../docs/design.md) own current representation and admission. The narrow-spill constraint remains a compiler fact, and the historical scan's unproved scope remains open rather than being promoted to a general Linux rule. [Arena confinement lesson](../history/lessons/arena-confinement.md) explains the separate absence of object authority.

## Notice it early

Inspect both the emitted store width and the register kind immediately before it. Preserve high-bit numeric observations and genuine later dereferences when testing a scalar extraction. Two stores, a load or LDDW overwriting the register, and ALU64 operations are available unexecuted controls for the historical scan; an existing positive store fixture cannot establish their liveness behavior. [Whole scanner and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c).

For this scanner, compare two shapes with the same first narrow store: one genuinely dead value and one later address/arithmetic use before the same call. Vary the register while keeping the cast index fixed, and distinguish one pair from colliding pairs. Report the actual pointer-leak permission before claiming ALU32 admission; never obtain a pass by changing it. These are unexecuted controls inferred from the [retained fixture and helper](https://github.com/eunomia-bpf/ebpfos/blob/d9da97ad80ee1657cde9dde202a7df7e07d1ab9c/tests/target-upstream-jit-request/test_arena_address_space_cast.py) and [verifier source](https://github.com/eunomia-bpf/ebpfos-linux/blob/a673b1cc7c1cb9292a478e98c36ddd2fafc8112e/kernel/bpf/verifier.c). A fixture that rejects because no narrow store exists cannot establish rejection of its later pointer use.

## Alignment mask recurrence, 2026-10-11

The [register-equation control and CSV](../../experiments/p-asm-files/register-alignment-20261011.md)
fails in real KVM at `R1 bitwise operator &= on pointer prohibited`. Proving
that an aligned address plus remaining count preserves the input equation does
not authorize a pointer mask. The successful arithmetic representative supplies
the buffer's byte offset as a scalar and leaves the original pointer-mask
refusal explicit. Raw `results/p-register-alignment-20261011.tar.gz` retains
both controls; no pointer-kind conversion or bytecode repair was introduced.

## Nullable select recurrence, 2026-10-11

In the [nonnull-call control/CSV](../../experiments/v-verifier/NONNULL-CALL-PROOF-20261011.md),
LLVM 18 lowers a pointer/NULL choice to pointer AND. Real KVM rejects
`NULLABLE_SLOT` at that mask before reaching the call; this cannot establish
nullable-call checking. Volatile branch-specific reloads and a genuinely
nullable global prototype instead reach the call and reject at its nonnull
argument check. Raw `results/v-nonnull-call-proof-20261011/` retains all three
controls. No pointer-mask repair or changed verifier policy is introduced.

[Migration nested access](../../experiments/proto/archive/runtime/migration-nested-access/README.md)
recurs at the same pointer/NULL selection boundary. The first native KVM run
completes, but the compiled fixture rejects with `R5 bitwise operator &= on
pointer prohibited`, EACCES=-13, after 314 processed instructions at the
unchanged 1,000,000 work limit. LLVM 18's mask/negation/AND sequence precedes
the helper, so that load establishes no nested-access execution. Separate
non-inlined acquiring and outer-access helper entries avoid the nullable
pointer choice in this prototype. All 64 final loads admit, and the final
native/JIT pair matches 128 trials; the first complete native observations
also match the repeated native run. Both source forms, disassembly, complete
119,270-byte failed log and final loaded bytes remain in compressed
`results/proto-migration-nested-access-20261011-01/` and `-02/` evidence.
This is a fixture expression change, not a product compiler repair, pointer
scalarization, bytecode rewrite or changed verifier policy.
