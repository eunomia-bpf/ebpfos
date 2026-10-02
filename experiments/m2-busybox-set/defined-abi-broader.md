# Defined-function ABI packing: 24-function trial (2026-10-02)

This expands the five-function trial in `defined-abi-trial.md`. The cohort
comes from the original whole-kernel `bpf_call_abi` rows: 8 selected roots
with six parameters, 5 with seven, 5 with eight or more, 4 where the first
stack-argument error names a closure function, and 2 call-site-only cases.
Within each group, unique vmlinux names were ranked by SHA-256 of
`m2-defined-abi-20261002:<function ID>`; the prior five trial names were
excluded. The exact selection is in
`results/m2-defined-abi-20261002/broader-selection.tsv`.

Both arms used committed pass revision `d126c8ef`, identical saved vmlinux
Clang/LLVM 18.1.3 LTO IR, bound-import pairs, round-7 operation table and
matching kernel image (SHA-256
`e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`).
Only `--pack-defined-abi` differed. The control was compile-only because it
emitted zero objects; the packed arm loaded its objects into the stock
Linux 7.1.8 verifier in a real four-vCPU KVM guest.

| Group | Functions | Control BPF | Packed BPF | Packed admitted |
| --- | ---: | ---: | ---: | ---: |
| Selected root, 6 parameters | 8 | 0 | 3 | 3 |
| Selected root, 7 parameters | 5 | 0 | 4 | 3 |
| Selected root, 8+ parameters | 5 | 0 | 3 | 3 |
| First stack error in closure | 4 | 0 | 3 | 1 |
| Call-site-only error | 2 | 0 | 0 | 0 |
| **Total** | **24** | **0** | **13** | **10** |

Eight packed cases still hit an ABI codegen error. Two stop at unsupported
memory built-ins and one at another LLVM error. Of the 13 emitted objects,
two stop at unresolved external BTF and one at scalar invalid access; ten
pass the verifier. The guest log ends with `F_GUEST_END` and has ten
`PROGRAM f_probe_entry PASS` records. The per-function paired table is
`results/m2-defined-abi-20261002/broader-paired.tsv`; all compiler and guest
logs are in the adjacent `broader-control/` and `broader-packed/` directories.

This selected cohort establishes a compiler and load gain, not a revised
whole-kernel total. The published 50,585-function baseline remains 10,334
BPF objects and 3,181 admissions until the optional pass is measured across
the full set. Arena compat isolation is not verification; synthetic-entry
admission is not live component execution.
