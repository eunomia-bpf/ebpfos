# Untied 64-bit BSR lowering on the matching BusyBox set

The exact non-side-effecting `bsr $1,$0` form with `i64 (i64)` signature
now selects the planner's generic `ir_bsr64_simple` rule. The rule computes
the high set-bit index with shifts and selects; for zero, where x86 BSR
leaves its destination undefined, it chooses zero. It adds no service or
verifier change. The runner's declarative form rule reproduces the tested
table byte for byte; only this row differs from the fatal-`ud2` baseline.

The full 1,021-function comparison used the matching Clang/LLVM 18.1.3 LTO
IR, Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
and stock verifier in two real four-vCPU KVM guest batches. Pass revision
`04fe5fdc` supplied frozen F, U, machine, ABI, splitter, and driver code;
the P source differs from the baseline only in its `ir_bsr64_simple` arm.
Both guest logs reached `F_GUEST_END` with QEMU exit zero, and no case is
incomplete.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Fatal-`ud2` baseline | 138 | 20 |
| Untied BSR rule | 141 | 21 |
| Change | +3 | +1 |

`pcpu_alloc_area`, `pcpu_free_area`, and `sane_fdtable_size` are the three
new BPF objects. The first two stop at function-info checks.
`sane_fdtable_size` passes the stock verifier. All 20 prior admissions
remain. A synthetic-entry admission is not live component execution;
arena isolation is not verification.

Raw baseline: `results/m2-busybox-fatal-bug-20261003/candidate/`.
Raw candidate: `results/m2-busybox-bsr64-20261003/candidate/`.
