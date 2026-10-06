# MC symbol lifetime repair (2026-10-06)

## Compiler defect and correction

AddressSanitizer reproduces a **heap-use-after-free** in `liftUserRead`:
`parse` destroys its `MCContext`, then the lifter calls `MCExpr::getKind()`
on a freed `MCSymbolRefExpr`. Release-mode differential success did not make
this memory access valid. The separate stack-CALL and GS consumers already
copy symbolic information in the live parser observer.

The user-read CALL lifter now copies its target in that observer and inspects
only the returned instruction count afterwards. The constraint-bound ABI,
width check and native-helper semantics remain. Section/data directives stay
unsupported; U must handle them first. No exact-text form, verifier rule,
limit, kernel code or ELF instruction is changed.

The existing user-read test now runs a C++ ASan fixture:8 accepted CALL/CALLQ
forms across8/16/32/64-bit reads,20 unrelated/addend/multiple-instruction/
section/data forms retained. The original reproducer fails ASan; the fixed
one exits0. Native comparisons pass100,000 inputs per width (**400,000**),
including null/fault status, with MC preflight and LLVM/BPF codegen checks.
These are host diagnostics, not KVM execution claims.

## Main metric and affected roots

Latest completed R unified round remains **824 compiled /25 stock admitted /
23 composed running**,1,006 roots/106,793 events on `6531fb1b5`, compiler
`625204a4`, native image `unified-db39f5fc`, Linux7.1.8/LLVM18.1.3.
Both completed R KVM guests exit0;25 bound together,7,090 compiled calls,
zero fallbacks, identical BusyBox output. Source:
`results/r-landed-6531-20261006.tar.gz`, `runtime/NATIVE-COHORT.md`.
**No matching cohort rerun or compiled/admitted/running gain is claimed for
this repair.** The new1,020/e8e cohort is being measured by R/M2 separately.

LLVM lazy bitcode APIs scanned all1,006 source roots (zero missing functions),
under the shared memory lock. The corrected rule recognizes5 sites:

| Root | Sites | Recorded first failure in R's control |
|---|---:|---|
| `__x64_sys_rt_sigreturn` | 2 | Native BTF function missing at entry |
| `copy_fpstate_to_sigframe` | 2 | BPF stack limit at codegen |
| `fpu__restore_sig` | 1 | CX register constraint at codegen |

This is an own-body inventory, not a callee-closure coverage proof. None of
these three roots reached stock load in that completed control. Correcting
compiler memory safety does not establish that those barriers are removed.
The repair removes an observed correctness defect; metric credit is zero.

## Assigned terminal and loop frontier

R's complete stock log again has **zero `last insn is not an exit`** messages.
The store/atomic endpoint labels are not terminal program instructions. An
artificial return would not establish writable-field authority.

Of13 `bounds_or_loop` roots,3 explicitly reject an infinite loop:
`__dequeue_entity`, `anon_vma_interval_tree_remove`, `vma_interval_tree_remove`.
All three traverse/mutate trees. Their saved pointer state requires persistent
writable authority; the readonly cast in the current continuation pass cannot
supply it. The remaining10 diagnoses concern pointer bounds, not loop counts.
The bounded-step compiler must retain a real typed pointer/ownership contract
through L1 re-entry before these tree programs can be admitted.

| Unlifted opcode in R's codegen diagnostics | Printed sites | Roots |
|---|---:|---:|
| CLI | 24 | 23 |
| STI | 22 | 15 |
| STAC | 1 | 1 |
| LFENCE | 1 | 1 |
| FNINIT | 1 | 1 |

These counts come from printed diagnostic lines, not a whole-tree opcode
census; roots overlap and an earlier failure may hide later sites. Caller-held
IRQ scopes need Q/L1's state contract; fault/alternative sections need U. No
standalone CLI/STI is treated as a scalar operation or silently discarded.

Raw host results, original ASan trace, selected source inventory, and copied
R control diagnostics: **`results/p-loop-frontier-20261006.tar.gz`**.
Large IR/images remain in canonical storage. P retains one active build tree.
