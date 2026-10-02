# Matching-image BusyBox machine imports (2026-10-02)

The four-vCPU BusyBox trace from kernel 7.1.8 at `a9cc95f5b` has 998
ftrace-visible functions; all 998 join uniquely to the same image's linked
Clang 18.1.3 LTO IR. Image SHA-256:
`0fbfe5c72c66dfd7e7cf96691c3c85acb1c66948b961565fbcbb16c2675fad64`.
The trace recorded 106,778 entries with zero lost events on all four CPUs.

The generic machine-import pass lowers ordered/raw x86 TSC reads and an x86
alternatives register move selected by a boot CPU feature. The two L1 kfuncs
read the TSC using the same kernel primitive and query `boot_cpu_has`;
generated extern declarations carry BTF prototypes. No verifier rule or
budget changed. The compiler runner also builds its splitter from the pinned
pass revision, after a concurrent uncommitted splitter edit broke a rerun.

| Same IR and guest image | BPF compiled | Stock-verifier admitted | Unmapped x86 preflight |
| --- | ---: | ---: | ---: |
| Control | 100 / 998 | 14 / 998 | 875 |
| Machine imports | 103 / 998 | 16 / 998 | 867 |

The three new BPF objects are `fault_in_kernel_space`,
`copy_from_kernel_nofault_allowed`, and `__tlb_gather_mmu`. The first two
passed stock-verifier loading; the third stopped at unrelated `init_stack`
BTF resolution. No earlier admission was lost. Five timekeeping functions
advanced past ordered TSC assembly but then stopped on LLVM 18's unsupported
128-bit multiply/shift in `delta_to_ns_safe`, so TSC lowering contributed
zero BPF objects in this round. These are synthetic-entry load results, not
component execution or takeover. Runtime `D_L` is unchanged; arena compat
provides isolation, not verification.

Raw trace, exact joins, compiler rows, paired guest logs and input identities:
`results/u-busybox-main-20261002/`. Control and candidate source snapshots
are `d071be515afa6cc963bbc02dc9cded65837eb41a` and
`018205a929a0d0d2413f8ee9538f095b81454e91`; the latter changes only
the machine pass's BTF declaration metadata from the former, and the control
does not enable that pass. The final committed pass sources match these
snapshots. Both guest arms report four CPUs and `F_GUEST_END`.
