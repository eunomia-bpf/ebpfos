# Safe MSR recovery returns zero and -EIO, with substantial VM cost

A native KVM test compared the safe RDMSR instruction/exception sequence with
Linux's helper on four CPUs. All eight comparisons matched: GS_BASE succeeded;
invalid index `0xffffffff` returned zero and `-EIO`. Single-batch valid reads
cost 55.66–64.99 ns, while invalid reads/recovery cost 33.17–77.66 microseconds
in this VM. This is not a bare-metal cost or BPF admission result.

The explicit error is part of source semantics, and this handler differs from
type-3 MOV register retention. The configured header exposes `rdmsrq_safe`,
not the remembered `rdmsrl_safe` spelling. Existing exception semantics remain
in `docs/design.md` P4 and the assembly architecture.
Evidence: `experiments/proto/msr-fault-status/README.md`, compressed raw output
in `results/px3-msr-fault-status-20261010-02/`; build failure in `-01/`.
