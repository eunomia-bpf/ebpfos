# Exact PKRU-read lowering on the matching BusyBox set

The runner now maps the side-effecting `rdpkru` form with its exact
constraints and `{ i32, i32 } (i32)` signature to the pinned P pass's
typed PKRU-read L1 effect. The pass requires a constant zero input and
returns the hardware value with a zero second result element. The rule
reproduces the tested form table byte for byte; only this row differs
from the preceding BSR round. No kernel or verifier code changed.

The full 1,021-function comparison used the same matching Clang/LLVM 18.1.3
LTO IR, Linux 7.1.8 image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`),
stock verifier, and frozen pass revision `04fe5fdc` with the prior BSR P
arm. F, P, U, machine, ABI, splitter, and driver sources are byte-identical
across arms. Both candidate batches ran in real four-vCPU KVM, reached
`F_GUEST_END`, and exited QEMU with zero status.

| Arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| BSR baseline | 141 | 21 |
| PKRU-read rule | 142 | 21 |
| Change | +1 | 0 |

`check_vma_flags` is the new BPF object. Its guest load stops before the
verifier because this image lacks BTF for the native `init_top_pgt` import.
All 21 prior admissions remain. Synthetic-entry admission is not live
component execution; arena isolation is not verification.

Raw baseline: `results/m2-busybox-bsr64-20261003/candidate/`.
Raw candidate: `results/m2-busybox-pkru-20261003/candidate/`.
