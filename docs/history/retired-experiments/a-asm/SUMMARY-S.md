# Assembly surface: `kernel/arch/x86` (.S/.s/.asm)

- Files scanned: **148**
- Distinct forms: **1809**
- Total form occurrences: **23279**

`files` = files whose dominant class is that class; `files (any)` = files containing at least one form of that class; `occurrences` = total forms of that class.

## Per-class totals

| class | files | files (any) | occurrences |
|---|---:|---:|---:|
| entry | 1 | 122 | 1109 |
| interrupt | 0 | 37 | 129 |
| context_switch | 0 | 25 | 110 |
| page_table | 0 | 5 | 12 |
| msr | 0 | 20 | 57 |
| atomics | 0 | 16 | 49 |
| barriers | 0 | 14 | 113 |
| percpu | 0 | 1 | 1 |
| fpu_simd | 15 | 25 | 5229 |
| io_port | 0 | 2 | 4 |
| string_ops | 0 | 21 | 42 |
| syscall | 0 | 5 | 24 |
| time | 0 | 6 | 26 |
| crypto | 0 | 14 | 459 |
| stack | 9 | 78 | 1303 |
| data_mov | 47 | 114 | 3113 |
| alu | 20 | 105 | 2476 |
| branch | 0 | 84 | 805 |
| directive | 18 | 131 | 3041 |
| metadata | 15 | 116 | 1467 |
| misc | 23 | 122 | 3710 |
| **total** | **148** | **148** | **23279** |

Reconciliation: sum of per-class occurrences (23279) == sum of per-file occurrences (23279) == grand total (23279).

## Top files per class

### entry

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/aesni-intel_asm.S | 83 |
| kernel/arch/x86/entry/entry_64.S | 62 |
| kernel/arch/x86/math-emu/reg_round.S | 50 |
| kernel/arch/x86/entry/entry_32.S | 30 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 28 |
| kernel/arch/x86/crypto/aegis128-aesni-asm.S | 26 |
| kernel/arch/x86/kernel/ftrace_64.S | 26 |
| kernel/arch/x86/xen/xen-asm.S | 26 |
| kernel/arch/x86/kernel/head_64.S | 24 |
| kernel/arch/x86/lib/retpoline.S | 24 |

### interrupt

| file | occurrences |
|---|---:|
| kernel/arch/x86/lib/retpoline.S | 18 |
| kernel/arch/x86/lib/bhi.S | 10 |
| kernel/arch/x86/kernel/head_32.S | 9 |
| kernel/arch/x86/entry/entry_64.S | 8 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 7 |
| kernel/arch/x86/entry/entry_32.S | 6 |
| kernel/arch/x86/kernel/verify_cpu.S | 6 |
| kernel/arch/x86/boot/compressed/mem_encrypt.S | 5 |
| kernel/arch/x86/kernel/head_64.S | 5 |
| kernel/arch/x86/kernel/relocate_kernel_32.S | 5 |

### context_switch

| file | occurrences |
|---|---:|
| kernel/arch/x86/xen/xen-asm.S | 26 |
| kernel/arch/x86/entry/entry_64.S | 17 |
| kernel/arch/x86/entry/entry_32.S | 11 |
| kernel/arch/x86/platform/olpc/xo1-wakeup.S | 6 |
| kernel/arch/x86/boot/compressed/head_64.S | 5 |
| kernel/arch/x86/kernel/acpi/wakeup_32.S | 5 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 5 |
| kernel/arch/x86/realmode/rm/trampoline_64.S | 4 |
| kernel/arch/x86/entry/entry_64_compat.S | 3 |
| kernel/arch/x86/kernel/head_32.S | 3 |

### page_table

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/entry_32.S | 7 |
| kernel/arch/x86/platform/pvh/head.S | 2 |
| kernel/arch/x86/boot/compressed/vmlinux.lds.S | 1 |
| kernel/arch/x86/kernel/head_32.S | 1 |
| kernel/arch/x86/kernel/head_64.S | 1 |

### msr

| file | occurrences |
|---|---:|
| kernel/arch/x86/kernel/head_64.S | 7 |
| kernel/arch/x86/boot/compressed/mem_encrypt.S | 4 |
| kernel/arch/x86/boot/startup/efi-mixed.S | 4 |
| kernel/arch/x86/kernel/verify_cpu.S | 4 |
| kernel/arch/x86/mm/mem_encrypt_boot.S | 4 |
| kernel/arch/x86/realmode/rm/trampoline_64.S | 4 |
| kernel/arch/x86/entry/entry_64.S | 3 |
| kernel/arch/x86/kvm/svm/vmenter.S | 3 |
| kernel/arch/x86/kvm/vmx/vmenter.S | 3 |
| kernel/arch/x86/platform/pvh/head.S | 3 |

### atomics

| file | occurrences |
|---|---:|
| kernel/arch/x86/lib/atomic64_cx8_32.S | 8 |
| kernel/arch/x86/boot/startup/efi-mixed.S | 7 |
| kernel/arch/x86/kernel/head_64.S | 6 |
| kernel/arch/x86/realmode/rm/trampoline_64.S | 5 |
| kernel/arch/x86/boot/startup/la57toggle.S | 4 |
| kernel/arch/x86/boot/compressed/mem_encrypt.S | 3 |
| kernel/arch/x86/realmode/rm/wakeup_asm.S | 3 |
| kernel/arch/x86/boot/compressed/head_64.S | 2 |
| kernel/arch/x86/kernel/head_32.S | 2 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 2 |

### barriers

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/entry_64.S | 26 |
| kernel/arch/x86/lib/getuser.S | 21 |
| kernel/arch/x86/lib/putuser.S | 17 |
| kernel/arch/x86/kvm/svm/vmenter.S | 10 |
| kernel/arch/x86/entry/entry_32.S | 9 |
| kernel/arch/x86/entry/entry_64_compat.S | 9 |
| kernel/arch/x86/lib/atomic64_cx8_32.S | 7 |
| kernel/arch/x86/lib/retpoline.S | 4 |
| kernel/arch/x86/kvm/vmx/vmenter.S | 3 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 2 |

### percpu

| file | occurrences |
|---|---:|
| kernel/arch/x86/kernel/vmlinux.lds.S | 1 |

### fpu_simd

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/serpent-sse2-x86_64-asm_64.S | 489 |
| kernel/arch/x86/crypto/serpent-avx2-asm_64.S | 421 |
| kernel/arch/x86/crypto/serpent-avx-x86_64-asm_64.S | 415 |
| kernel/arch/x86/crypto/serpent-sse2-i586-asm_32.S | 401 |
| kernel/arch/x86/crypto/aria-aesni-avx2-asm_64.S | 360 |
| kernel/arch/x86/crypto/camellia-aesni-avx2-asm_64.S | 356 |
| kernel/arch/x86/crypto/camellia-aesni-avx-asm_64.S | 330 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 303 |
| kernel/arch/x86/crypto/aria-aesni-avx-asm_64.S | 301 |
| kernel/arch/x86/crypto/aria-gfni-avx512-asm_64.S | 278 |

### io_port

| file | occurrences |
|---|---:|
| kernel/arch/x86/kernel/relocate_kernel_64.S | 2 |
| kernel/arch/x86/platform/olpc/xo1-wakeup.S | 2 |

### string_ops

| file | occurrences |
|---|---:|
| kernel/arch/x86/boot/copy.S | 4 |
| kernel/arch/x86/boot/compressed/head_64.S | 3 |
| kernel/arch/x86/entry/entry_32.S | 3 |
| kernel/arch/x86/kernel/head_32.S | 3 |
| kernel/arch/x86/kernel/relocate_kernel_32.S | 3 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 3 |
| kernel/arch/x86/mm/mem_encrypt_boot.S | 3 |
| kernel/arch/x86/boot/bioscall.S | 2 |
| kernel/arch/x86/boot/compressed/head_32.S | 2 |
| kernel/arch/x86/boot/compressed/mem_encrypt.S | 2 |

### syscall

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/entry_64.S | 15 |
| kernel/arch/x86/entry/entry_64_compat.S | 3 |
| kernel/arch/x86/entry/vsyscall/vsyscall_emu_64.S | 3 |
| kernel/arch/x86/xen/xen-asm.S | 2 |
| kernel/arch/x86/entry/entry_32.S | 1 |

### time

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/vdso/vdso64/vdso64.lds.S | 7 |
| kernel/arch/x86/entry/vdso/vdso32/vdso32.lds.S | 6 |
| kernel/arch/x86/um/vdso/vdso.lds.S | 5 |
| kernel/arch/x86/entry/vdso/vdso64/vdsox32.lds.S | 4 |
| kernel/arch/x86/entry/vdso/common/vdso-layout.lds.S | 3 |
| kernel/arch/x86/kernel/vmlinux.lds.S | 1 |

### crypto

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/aesni-intel_asm.S | 172 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx512.S | 57 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx2.S | 43 |
| kernel/arch/x86/crypto/aria-gfni-avx512-asm_64.S | 37 |
| kernel/arch/x86/crypto/aes-gcm-aesni-x86_64.S | 32 |
| kernel/arch/x86/crypto/aria-aesni-avx2-asm_64.S | 28 |
| kernel/arch/x86/crypto/aes-xts-avx-x86_64.S | 23 |
| kernel/arch/x86/crypto/aria-aesni-avx-asm_64.S | 20 |
| kernel/arch/x86/crypto/camellia-aesni-avx2-asm_64.S | 16 |
| kernel/arch/x86/crypto/aes-ctr-avx-x86_64.S | 11 |

### stack

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/entry_32.S | 100 |
| kernel/arch/x86/entry/entry_64.S | 76 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 58 |
| kernel/arch/x86/math-emu/reg_round.S | 53 |
| kernel/arch/x86/kernel/ftrace_32.S | 44 |
| kernel/arch/x86/kernel/head_32.S | 44 |
| kernel/arch/x86/kvm/vmx/vmenter.S | 44 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 40 |
| kernel/arch/x86/xen/xen-asm.S | 37 |
| kernel/arch/x86/boot/compressed/idt_handlers_64.S | 31 |

### data_mov

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/camellia-x86_64-asm_64.S | 96 |
| kernel/arch/x86/entry/entry_32.S | 90 |
| kernel/arch/x86/entry/entry_64.S | 79 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 76 |
| kernel/arch/x86/kernel/ftrace_64.S | 74 |
| kernel/arch/x86/kernel/head_32.S | 73 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 72 |
| kernel/arch/x86/kernel/relocate_kernel_32.S | 70 |
| kernel/arch/x86/boot/compressed/head_64.S | 66 |
| kernel/arch/x86/crypto/twofish-i586-asm_32.S | 64 |

### alu

| file | occurrences |
|---|---:|
| kernel/arch/x86/lib/checksum_32.S | 139 |
| kernel/arch/x86/math-emu/reg_round.S | 117 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 112 |
| kernel/arch/x86/math-emu/wm_sqrt.S | 106 |
| kernel/arch/x86/crypto/camellia-x86_64-asm_64.S | 92 |
| kernel/arch/x86/crypto/twofish-x86_64-asm_64.S | 80 |
| kernel/arch/x86/math-emu/reg_u_div.S | 73 |
| kernel/arch/x86/crypto/twofish-i586-asm_32.S | 70 |
| kernel/arch/x86/entry/entry_32.S | 70 |
| kernel/arch/x86/crypto/aes-gcm-aesni-x86_64.S | 59 |

### branch

| file | occurrences |
|---|---:|
| kernel/arch/x86/math-emu/reg_round.S | 65 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 44 |
| kernel/arch/x86/lib/checksum_32.S | 36 |
| kernel/arch/x86/math-emu/reg_u_div.S | 36 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx2.S | 31 |
| kernel/arch/x86/crypto/aes-gcm-aesni-x86_64.S | 29 |
| kernel/arch/x86/entry/entry_64.S | 28 |
| kernel/arch/x86/crypto/aes-ctr-avx-x86_64.S | 24 |
| kernel/arch/x86/entry/entry_32.S | 22 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx512.S | 21 |

### directive

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/aes-xts-avx-x86_64.S | 256 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx2.S | 240 |
| kernel/arch/x86/crypto/aes-gcm-aesni-x86_64.S | 215 |
| kernel/arch/x86/crypto/aes-gcm-vaes-avx512.S | 200 |
| kernel/arch/x86/crypto/aes-ctr-avx-x86_64.S | 161 |
| kernel/arch/x86/boot/header.S | 147 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 93 |
| kernel/arch/x86/entry/entry_32.S | 83 |
| kernel/arch/x86/crypto/aegis128-aesni-asm.S | 82 |
| kernel/arch/x86/entry/entry_64.S | 68 |

### metadata

| file | occurrences |
|---|---:|
| kernel/arch/x86/entry/entry_64.S | 112 |
| kernel/arch/x86/lib/retpoline.S | 83 |
| kernel/arch/x86/crypto/aesni-intel_asm.S | 64 |
| kernel/arch/x86/xen/xen-asm.S | 52 |
| kernel/arch/x86/kernel/relocate_kernel_64.S | 51 |
| kernel/arch/x86/kernel/head_64.S | 48 |
| kernel/arch/x86/kernel/ftrace_64.S | 46 |
| kernel/arch/x86/lib/bhi.S | 40 |
| kernel/arch/x86/crypto/aria-aesni-avx-asm_64.S | 36 |
| kernel/arch/x86/crypto/aria-aesni-avx2-asm_64.S | 36 |

### misc

| file | occurrences |
|---|---:|
| kernel/arch/x86/crypto/aria-aesni-avx-asm_64.S | 415 |
| kernel/arch/x86/crypto/aria-aesni-avx2-asm_64.S | 395 |
| kernel/arch/x86/crypto/aria-gfni-avx512-asm_64.S | 212 |
| kernel/arch/x86/kernel/vmlinux.lds.S | 110 |
| kernel/arch/x86/crypto/serpent-avx2-asm_64.S | 103 |
| kernel/arch/x86/crypto/serpent-avx-x86_64-asm_64.S | 102 |
| kernel/arch/x86/crypto/serpent-sse2-x86_64-asm_64.S | 99 |
| kernel/arch/x86/crypto/camellia-x86_64-asm_64.S | 84 |
| kernel/arch/x86/crypto/serpent-sse2-i586-asm_32.S | 83 |
| kernel/arch/x86/crypto/aes-xts-avx-x86_64.S | 81 |

