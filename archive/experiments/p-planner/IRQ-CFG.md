# MC-bound IRQ regions with conditional work

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ lifter now handles multiple mutually exclusive restore guards and
IF-enabled arms containing work before STI. It parses PUSHF64/POP64r,
CLI and STI with LLVM MC. The flags may be observed only through their IF
bit; exported flags, incomplete regions and section forms remain unsupported.
Every completion path crosses one restore, and a consumed token cannot reach
another restore before a fresh save. Enabled arms have one STI, no outside
entry, and no path completing without it. Original calls, loads, stores and
PHI choices in an effectful arm remain conditional. The bypass consumes the
same stock IRQ token with IF disabled. An image-bound PUSHF64 KOperation
preserves the IF test; its absence leaves the effectful region unchanged.
There is no flags-slot read, assumed initial IF, synthetic return, verifier
change, source/IR regex or per-template KOperation.

Frozen recipe5d58047e, nativee8e943776, 1,020 roots. Only the IRQ-region
function and its BTF-ID plumbing were replaced in the frozen C++ lifter;
other plugins, native image, source IR and feature vector remained fixed.
The two affected roots were extracted/rebuilt with that recipe; 1,018 root
outcomes and the unchanged emitted objects were reused verbatim. Both control
rebuilds reproduce their recorded first compiler failure.

| Root | Control | Candidate |
| --- | --- | --- |
| call_rcu | CLI/STI codegen stop | Built; KOperation33211 not registered at load |
| sched_balance_rq | Dynamic stack allocation | Same failure; additional region lifted |

| Metric | Recorded control | Fresh candidate | Change |
| --- | ---: | ---: | ---: |
| Compiled | 825 | 826 | +1 |
| Stock admitted | 24 | 24 | 0 |
| Bound together | 24 | 24 | 0 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/p-irq-cfg-20261006.tar.gz](../../results/p-irq-cfg-20261006.tar.gz), [results/m2-unified-e8e-5d580-20261006.tar.gz](../../results/m2-unified-e8e-5d580-20261006.tar.gz).

[Full technical record and rounds](../../history/2026-10-10-p-planner-rounds.md#irq-cfg).
