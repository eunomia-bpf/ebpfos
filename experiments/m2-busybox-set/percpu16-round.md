# Typed 16-bit per-CPU read, 2026-10-02

The machine import now recognizes the pure `movw %gs:$1, $0` form with
`=r,*m` constraints and `i16 (ptr)` signature. When the operand names a
linked-IR global in `.data..percpu`, it uses the existing BTF-typed per-CPU
helper 154 and loads 16 bits from the returned pointer. The stock verifier
checks the per-CPU BTF symbol; the compiler does not place a raw kernel
address in the component. Other forms remain unmapped.

The saved matching-image BusyBox set contains 1,021 exact joins. A paired
full-set run used the same Clang/LLVM 18.1.3 IR, image, F/P/U/arena pass
snapshot `f0f03ab5`, machine-import compiler binary, KOperation IDs, and
four-vCPU KVM loader. Only the form-table entry for this 16-bit operation
differed. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.

| Same-image 1,021-function set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Machine imports without 16-bit form | 121 | 16 |
| Machine imports with 16-bit form | 122 | 17 |

`ksoftirqd_should_run` alone moved from `unmapped_x86_operation` to a BPF
ELF admitted by the stock verifier: **+1 compiled, +1 admitted**. No compiled
or admitted function was lost. One already rejected function changed its
libbpf failure label without changing either count. Both arms' two guest
batches reached `F_GUEST_END`. Raw coverage, compiler logs, and guest logs:
`results/m2-busybox-percpu16-20261002/full-control/` and
`results/m2-busybox-percpu16-20261002/full-local/`.

The preceding complete run without these machine imports was **115/1,021
compiled and 15/1,021 admitted**
(`results/m2-busybox-constant-callbacks-20261002/full-final/`). The new
**122/17** total also includes other machine-import work, so only the paired
**+1/+1** is attributed to this rule. These are synthetic-entry load
admissions, not live execution; arena isolation is not verification.
