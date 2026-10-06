# MC-bound IRQ regions with conditional work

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

## Matching cohort result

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
| Exercised and clean running | 23 | 22 | -1 observed |

All826 emitted objects were freshly stock-loaded. All24 admissions remained;
their object bytes match the control archive. Both four-vCPU/2GiB locked KVMs
exit0/F_GUEST_END, no console recovery. Composition:7,550 compiled calls,
zero fallbacks, BusyBox output equal, divergence-1. `kernfs_active` and
`tracefs_d_revalidate` were unexercised; the latter was also unexercised in
control. No runtime loss or gain is attributed to a changed admitted object.
Stock Linux7.1.8/LLVM18.1.3; arena compat provides isolation, not verification.

Eight fixtures compile the original privileged templates natively and the
lifted IR to BPF. 800,000 host IF-state comparisons cover both initial IF
values, multiple exits, shared tests and effectful CFG arms; twelve unsupported
cases remain unlowered. Host mocks are diagnostics, not execution of CLI/STI.
The new call_rcu body has not executed because its load fails. Current L1
registers PUSHF64's descriptor for SYSCALL, not component TRACING; registration
through the existing proof/service pair is the next admission blocker.

## Printed residue

| Opcode | Printed sites | Affected codegen roots |
| --- | ---: | ---: |
| CLI | 28 | 24 |
| STI | 25 | 17 |
| STAC | 1 | 1 |
| LFENCE | 1 | 1 |
| FNINIT | 1 | 1 |

These are retained LLVM diagnostics, with overlap and earlier failures;
they are not a complete opcode census. Caller-held IRQ scopes remain Q/L1's.
The matching guest still has zero missing-EXIT diagnostics; three actual
infinite tree loops require retained writable pointer authority for steps.

Raw `results/p-irq-cfg-20261006.tar.gz`: all826 exact ELF objects in
`objects.tar.gz`, full build/load/composed tables, guest transcripts, compiler
config/source, fixtures and source-body inventory. No image or large IR copied.
Control: `results/m2-unified-e8e-5d580-20261006.tar.gz` and its retained objects.
