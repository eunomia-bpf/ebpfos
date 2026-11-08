# MC symbol lifetime repair (2026-10-06)

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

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

Latest completed R unified round remains **824 compiled /25 stock admitted /
23 composed running**,1,006 roots/106,793 events on `6531fb1b5`, compiler
`625204a4`, native image `unified-db39f5fc`, Linux7.1.8/LLVM18.1.3.
Both completed R KVM guests exit0;25 bound together,7,090 compiled calls,
zero fallbacks, identical BusyBox output. Source:
[results/r-landed-6531-20261006.tar.gz](../../results/r-landed-6531-20261006.tar.gz), `runtime/NATIVE-COHORT.md`.
**No matching cohort rerun or compiled/admitted/running gain is claimed for
this repair.** The new1,020/e8e cohort is being measured by R/M2 separately.

LLVM lazy bitcode APIs scanned all1,006 source roots (zero missing functions),
under the shared memory lock. The corrected rule recognizes5 sites:

| Root | Sites | Recorded first failure in R's control |
|---|---:|---|
| `__x64_sys_rt_sigreturn` | 2 | Native BTF function missing at entry |
| `copy_fpstate_to_sigframe` | 2 | BPF stack limit at codegen |
| `fpu__restore_sig` | 1 | CX register constraint at codegen |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/r-landed-6531-20261006.tar.gz](../../results/r-landed-6531-20261006.tar.gz), [results/p-loop-frontier-20261006.tar.gz](../../results/p-loop-frontier-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#parser-lifetime).
