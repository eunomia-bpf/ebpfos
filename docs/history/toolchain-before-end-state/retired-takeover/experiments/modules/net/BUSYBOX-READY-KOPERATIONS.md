# BusyBox ready KOperation table refresh, 2026-10-03

The matching 993-function set uses image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`
and Clang/LLVM 18.1.3. The previous complete same-image result was
220 BPF objects and 74 stock-verifier admissions:
`results/p-conditional-root-20261003/full/candidate-shared/coverage.tsv`.

The measured x86 table retained seven `unmapped` forms for which the current
KOperation classifier already had `ready` semantics: unsigned pointer clamp,
four scalar no-fault loads, FPU wait, and 32-bit wide multiply. The generator
now fills only unmapped rows, preserving 951 other form mappings, including
machine imports. `run-current.sh` refreshes that table before compilation.
No Linux C, verifier, budget, or bytecode-hiding change is involved.

All six selected roots whose direct-call closures lost every preflight asm
stop were rerun on the matching image. They moved from 0 BPF / 0 admitted
to 2 BPF / 1 admitted:

| Function | BPF | Stock guest | Next blocker |
| --- | --- | --- | --- |
| `copy_from_kernel_nofault` | yes | admitted | — |
| `fpu__drop` | yes | rejected | missing `__SCT__tp_func_x86_fpu_dropped` BTF |
| `prepend_name`, `prepend`, `d_path`, `prepend_path` | no | not run | dynamic `memcpy` codegen |

Raw coverage, compiler logs, and complete 4-vCPU KVM verifier logs are under
`results/m2-bit64-carry-20261003/candidate-fpu/`. Both guests reached
`F_GUEST_END` and QEMU exit 0. These are synthetic-entry load admissions,
not live replacement of BusyBox calls; `D_L` is unchanged. Arena compat
isolates state but does not verify it.

The complete 993-function rerun at compiler revision `9904142a` measured
**237 BPF objects and 75 stock-verifier admissions**. Its preflight blocked
714 closures. All three four-vCPU guests reached `F_GUEST_END` and exited 0.
The six roots above have the same outcomes in this complete run. The movement
from the previous 220/74 full census includes other compiler commits; the
ready-table refresh's directly measured six-root delta is +2 compiled and +1
admitted. Raw full-set coverage, input manifest, objects and verifier logs:
`results/m2-bit64-carry-20261003/full/`. Generated assembly and duplicate
initramfs copies were removed after the run to save shared disk space.
