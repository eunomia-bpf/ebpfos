# File assembly: first compilation batch

The census is complete for the original M2 missing-body set: **497 rows,
496 decoded extents, one zero-size symbol**. Source attribution is partial:
66 matching `.S` object candidates, 374 generated static-call assembly entries,
two explicit IR aliases and unresolved remaining origins. See [CENSUS.md](CENSUS.md).
The reverse graph reproduces all 13,767 image roots behind the unavailable-body
barrier. Native bytes come from the pinned boot image, not the replaced
persistent `vmlinux`.

The C++ function lifter now decodes real ELF symbols with LLVM MC, resolves
internal PC32/PLT32 branches, constructs a CFG and emits register/condition-flag
state as LLVM IR promoted to SSA. Implemented operations cover scalar moves,
integer arithmetic, comparisons, shifts, conditional/unconditional branches,
ordinary loads/stores, address calculations, local register saves and returns.
It uses an existing declaration's C ABI or fixed-register constraints observed
in the original callers. A complete single CALL binds directly; callers with
alternatives or additional instructions retain their assembly obligations.
It retains the object's DWARF source location and emits debug signatures for
the recovered ABI.
Output goes through ordinary LLVM optimization, the existing component
subprogram pass, BPF code generation and libbpf stock admission.

**Population-count batch: two original assembly bodies admitted in one
canonical KVM program; 1,024 separate native/eBPF paired cases, zero differences.**
The independently computed population counts also agree on every case.
`__sw_hweight32` and `__sw_hweight64` remain real subprograms in the loaded
function records. Native Linux runs separately and the oracle links the
original configured `.S` object, without a rewritten implementation.
LLVM/Clang are 18.1.3. The canonical admission guest reports Linux 7.1.8,
`#10 SMP PREEMPT Tue Oct 6 18:08:32 UTC 2026`, four CPUs; its original image
and config are the M2 pin. Stock admission processes 99 instructions with the
unchanged 1,000,000-instruction limit. The separate execution test bed reports
`7.1.8-00269-gb809cfaaf37b-dirty #63` and is retained as such in raw output.

Re-running the emitted C++ source graph and joining the current 72-body M2
admission ledger gives this **lane-local measurement**, with the two newly
compiled assembly definitions included:

| First structural barrier | Before | After |
| --- | ---: | ---: |
| No root IR body | 497 | 495 |
| Closure reaches unavailable body | 13,767 | 13,767 |
| Closure reaches unresolved indirect call | 1,271 | 1,271 |
| Closed direct graph, unverified | 5,855 | 5,855 |
| Confirmed closure-complete | 72 | **74** |

The resulting headline is **74/21,462 (0.3448%)** in these private fixtures.
**Zero existing callers leave the unavailable-body barrier.** Both new helpers
have inline-assembly callers, rather than ordinary direct callers, in the
original M2 graph: 10 and 72 respectively. Neither their compilation nor their
leaf admission establishes those callers' execution contexts or closures.
The shared M2 report has not been rewritten by this lane; the emitted graph
and proposed admission join are retained for its next measurement. Concurrent
commit `53718c61` adds [typed static-call bindings](../../tools/componentizer/static_calls/README.md).
The table above uses the original M2 graph plus the two assembly definitions;
it does not measure that separate lowering or infer its caller admissions.

**Memory batch: `memcpy_orig` and `memset_orig` lift and reach BPF code generation,
but are not admitted.** After the existing component pass makes their debug
linkage match their private IR linkage, the stock verifier rejects
`memset_orig`'s destination alignment calculation:

```
126: (57) r4 &= 7
R4 bitwise operator &= on pointer prohibited
```

The caller supplies real map buffers and lengths 0–96; no source branch or
loop is replaced. An earlier retained control rejected the incorrectly global
pointer-returning BTF signature. Native code generated from the lifted IR
matches the original `.S` oracle on 1,024 KVM cases, including complete source
and destination byte arrays. This is an instruction/CFG diagnostic, **not an
eBPF differential result**. The memory batch changes no admitted closure or
shared headline. Scalar projection of pointer alignment and low address bytes,
then loop/memory-bound admission, remain compiler obligations.

Host diagnostics additionally compare flags, branches, a loop and memory state
with assembled fixture instructions on 2,192 input pairs and 129 loop counts.
They check direct fixed-register binding and reject a middle-of-instruction
branch, inconsistent save-stack joins, unresolved external relocations,
unbound incoming registers, wider reads of narrow input aliases and live
architecturally undefined flags. These are diagnostics rather than KVM kernel
coverage. Unbound state is never initialized to an invented zero. No verifier
semantics or budgets changed; no KOperation without its instruction semantics
and proof was introduced.

Remaining work is substantial. The section reader records the kernel's packed
alternative, exception and jump-table layouts, but function lifting currently
rejects affected sites until their full semantics are implemented. The first
failures and requirements are:

| Function/family | Observed first failure / required work |
| --- | --- |
| `copy_mc_enhanced_fast_string` (8,643 original closures) | `__ex_table`; one-opcode REP MOVSB operation with source/destination bounds and machine-check recovery semantics. No admission or caller improvement. |
| `memcpy` / `memset` / `memmove` | Interpret configured alternatives, propagate ABI through assembly tail calls, compile scalar fallbacks and provide REP MOVS/STOS instruction KOperations. Their LLVM intrinsic callers remain separate obligations. |
| `__clear_pages_unrolled` | Caller's AX operand is narrow; its wider store read needs the caller's actual materialization facts. No invented high bits. |
| `copy_page_regs` | Register ABI from assembly callers; ordinary copy computation plus prefetch instruction semantics. |
| `rep_movs_alternative` / `rep_stos_alternative` | Register tuples, alternatives, exception recovery and REP instruction semantics. |
| `__switch_to_asm` | Alternatives; P7 task context, typed saved task stack/register state, GS per-CPU fields and architectural SP changes. |
| `asm_load_gs_index` | Exception table; GS/segment state and the applicable P7 execution context. |
| `clear_bhb_loop` | Assembly CALL needs linked register ABI; architectural stack and speculation-barrier semantics. |
| `write_ibpb` / `native_save_fl` | Per-opcode WRMSR / flag-state instruction proofs and typed execution context. |
| Syscall, exception, IRQ/NMI entry and return-to-user code | P7/P8 context records and single-instruction operations for entry/return, interrupt state, segment/control registers and stack transitions. Many are ELF code labels outside the STT_FUNC headline denominator. |
| Startup/PI code | Boot context, page-table/control-register operations and complete code-symbol/source attribution. |
| Generated static calls | Compile the kernel's mutable target/typed-export semantics; a boot-time direct jump alone is insufficient. |

These requirements do not add an entry mechanism, context-switch mechanism,
native binding or fallback outside the design. SIMD/crypto opcode semantics,
general assembly calls, symbolic data relocations, complete source attribution
and all-eBPF bootstrap also remain open.

Raw census/compiler/graph/controls: `results/p-asm-files-20261007/`.
Final successful batch: `results/p-asm-weights-final-20261007/`.
Memory diagnostic/rejection: `results/p-asm-memory-20261007/`.
The initial BTF failure, inlined control and global-BTF/mask controls remain in
their separately named `results/p-asm-*-20261007/` directories. All are
untracked. Reproduction commands and tools are in [README.md](README.md).
