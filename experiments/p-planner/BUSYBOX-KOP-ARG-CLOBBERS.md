# KOperation argument-register clobbers, 2026-10-03

An embedded BPF KOperation call overwrites `r1` through `r5`. The compiler
previously declared its argument registers as read-only inline-assembly
inputs, allowing LLVM to keep live values there across the call. The generic
lowering now ties each argument to an unused output and declares the remaining
argument registers clobbered. The KOperation encoding, source function bodies,
and stock verifier are unchanged. In the LLVM 18 backend fixture, the old
one-argument constraint uses live `r2` after the call; the new constraint
saves it in `r6` first (`results/p-kop-arg-clobber-20261003/fixture/`).

The complete paired set uses 993 BusyBox-executed functions from the matching
Clang/LLVM 18.1.3 image (SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`).
Both arms use the same linked IR, image, bindings, and other frozen passes;
only this compiler rule differs. The 724 identical unmapped-x86 preflight
stops were reused. All 225 BPF objects per arm were loaded in three real
four-vCPU KVM guests under Linux 7.1.8's stock verifier. Each guest reached
`F_GUEST_END` and QEMU exit 0.

| Paired arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Read-only argument constraints | 225/993 | 76/993 |
| Tied argument clobbers | 225/993 | 76/993 |
| Change | +0 | +0 |

There were no gained or lost objects or admissions. The pipe-write slice
remains 4/16 compiled and 3/16 admitted. This fixes the call's register
contract for emitted code, but does not advance synthetic-entry verifier
coverage or establish composed execution. Arena compatibility provides
isolation, not verification; `D_L` is unchanged.

Raw coverage, frozen sources, compiler logs, BPF objects, and guest output:
`results/p-kop-arg-clobber-20261003/full/`. Generated assembly, duplicate
initramfs files, and guest root files were removed after the run.
