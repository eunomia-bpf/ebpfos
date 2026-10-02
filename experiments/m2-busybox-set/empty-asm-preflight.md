# Empty inline asm in the BusyBox preflight

The round-16 x86 preflight treated every unmapped inline-asm form as a
required x86 operation. Three executed functions had just an **empty** asm
template with operand constraints or a compiler memory clobber. This emits
no x86 instruction; LLVM's BPF backend can handle the constraints directly.
The preflight now lets only empty templates reach the compiler. It does not
change the IR, emitted BPF or stock verifier.

The same 977-name selection, pinned `08c459978` Clang LTO image, round-16
operation table, bound imports, KOperation IDs, and committed compiler passes
`cd0842b2` were rerun. Clang/LLVM was 18.1.3. All 76 emitted objects were
submitted to the stock verifier in a real four-vCPU KVM guest; the case loop
reached `F_GUEST_END`.

| Measure | Before | Corrected |
| --- | ---: | ---: |
| Selected names | 977 | 977 |
| Traced exact-name joins | 976 | 976 |
| Traced x86 preflight stops | 862 | 859 |
| BPF objects, all selected | 73 | 76 |
| BPF objects, traced | 72 | 75 |
| Stock verifier admissions, all selected | 11 | 11 |
| Stock verifier admissions, traced | 10 | 10 |

Only three rows changed their first failure: `chacha_block_generic` and
`set_normalized_timespec64` compiled then failed with verifier invalid
access; `update_vsyscall` compiled then failed with verifier pointer type.
The other 974 rows retained the same codegen, guest load, verification and
first-failure outcomes. A separate no-preflight 25-function run found these
same three compiler successes before the fix.

Raw compiler objects, complete guest log and coverage table:
`results/m2-busybox-empty-asm-20261002/`; diagnostic no-preflight run:
`results/m2-sole-forms-20261002/`. The latter points to
`/tmp/ebpfos-m2-sole-forms-20261002`. Verifier admission is not live
execution; arena compat isolation is not verification.
