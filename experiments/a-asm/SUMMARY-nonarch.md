# Assembly surface: x86 asm outside `kernel/arch/x86` (.S/.s/.asm)

Scope is everything under `kernel/` that the x86 build compiles, excluding `arch/` and non-x86 source trees (`lib/*/<arch>`, `tools/`, `scripts/`).  The per-class table sums every inventoried file, so it includes another ISA's firmware/glue (`foreign`) and GPU shader programs (`gpu`) which the x86 build does not compile; the layer-4 CPU surface is the `isa x86` subtotal below.

- Files scanned: **52**
- Distinct forms: **1156**
- Total form occurrences: **12008**

`files` = files whose dominant class is that class; `files (any)` = files containing at least one form of that class; `occurrences` = total forms of that class.

## Per-class totals

| class | files | files (any) | occurrences |
|---|---:|---:|---:|
| entry | 0 | 25 | 90 |
| interrupt | 0 | 0 | 0 |
| context_switch | 0 | 2 | 53 |
| page_table | 0 | 0 | 0 |
| msr | 0 | 0 | 0 |
| atomics | 0 | 1 | 2 |
| barriers | 0 | 0 | 0 |
| percpu | 0 | 0 | 0 |
| fpu_simd | 8 | 23 | 2505 |
| io_port | 0 | 0 | 0 |
| string_ops | 0 | 3 | 11 |
| syscall | 0 | 0 | 0 |
| time | 0 | 0 | 0 |
| crypto | 0 | 7 | 44 |
| stack | 0 | 12 | 104 |
| data_mov | 2 | 24 | 563 |
| alu | 5 | 30 | 1351 |
| branch | 0 | 22 | 198 |
| directive | 11 | 35 | 1561 |
| metadata | 0 | 24 | 105 |
| misc | 26 | 47 | 5421 |
| **total** | **52** | **52** | **12008** |

Reconciliation: sum of per-class occurrences (12008) == sum of per-file occurrences (12008) == grand total (12008).

ISA split: `x86` 7114 = layer-4 CPU surface; `foreign` 1375 + `gpu` 3519 = other-ISA/GPU inventoried but not built by the x86 kernel.

## Top files per class

### entry

| file | occurrences |
|---|---:|
| kernel/drivers/char/hw_random/n2-asm.S | 16 |
| kernel/drivers/memory/ti-emif-sram-pm.S | 9 |
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 8 |
| kernel/lib/crypto/x86/sha256-ni-asm.S | 7 |
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 6 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 6 |
| kernel/lib/crypto/x86/ghash-pclmul.S | 5 |
| kernel/lib/crc/x86/crc-pclmul-template.S | 4 |
| kernel/lib/crypto/x86/blake2s-core.S | 4 |
| kernel/lib/crypto/x86/aes-aesni.S | 3 |

### interrupt

_(none)_

### context_switch

| file | occurrences |
|---|---:|
| kernel/drivers/memory/ti-emif-sram-pm.S | 52 |
| kernel/drivers/scsi/arm/acornscsi-io.S | 1 |

### page_table

_(none)_

### msr

_(none)_

### atomics

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/sha1-avx2-asm.S | 2 |

### barriers

_(none)_

### percpu

_(none)_

### fpu_simd

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 575 |
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 458 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 448 |
| kernel/lib/crypto/x86/sha256-ni-asm.S | 163 |
| kernel/lib/crypto/x86/blake2s-core.S | 153 |
| kernel/lib/crypto/x86/sha1-ssse3-and-avx.S | 66 |
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 62 |
| kernel/lib/crypto/x86/sha256-ssse3-asm.S | 59 |
| kernel/lib/crypto/x86/sm3-avx-asm_64.S | 59 |
| kernel/lib/crypto/x86/nh-avx2.S | 55 |

### io_port

_(none)_

### string_ops

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 6 |
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 4 |
| kernel/lib/crypto/x86/sha1-ssse3-and-avx.S | 1 |

### syscall

_(none)_

### time

_(none)_

### crypto

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/polyval-pclmul-avx.S | 12 |
| kernel/lib/crypto/x86/sha256-ni-asm.S | 12 |
| kernel/lib/crypto/x86/aes-aesni.S | 7 |
| kernel/lib/crypto/x86/sha1-ni-asm.S | 5 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 3 |
| kernel/lib/crypto/x86/ghash-pclmul.S | 3 |
| kernel/lib/crc/x86/crc32c-3way.S | 2 |

### stack

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/sha1-avx2-asm.S | 12 |
| kernel/lib/crypto/x86/sha256-avx-asm.S | 12 |
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 12 |
| kernel/lib/crypto/x86/sha256-ssse3-asm.S | 12 |
| kernel/lib/crypto/x86/sha512-avx-asm.S | 12 |
| kernel/lib/crypto/x86/sha512-avx2-asm.S | 12 |
| kernel/lib/crypto/x86/sha512-ssse3-asm.S | 12 |
| kernel/lib/crypto/x86/aes-aesni.S | 6 |
| kernel/lib/crypto/x86/sha1-ssse3-and-avx.S | 6 |
| kernel/lib/crypto/x86/sha256-ni-asm.S | 4 |

### data_mov

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 58 |
| kernel/lib/crypto/x86/sha512-avx2-asm.S | 43 |
| kernel/lib/crypto/x86/sha256-avx-asm.S | 42 |
| kernel/lib/crypto/x86/sha256-ssse3-asm.S | 42 |
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 39 |
| kernel/lib/crypto/x86/sm3-avx-asm_64.S | 38 |
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 33 |
| kernel/lib/crypto/x86/sha1-avx2-asm.S | 29 |
| kernel/lib/crypto/x86/sha512-avx-asm.S | 28 |
| kernel/lib/crypto/x86/sha512-ssse3-asm.S | 28 |

### alu

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 209 |
| kernel/lib/crypto/x86/sha512-avx2-asm.S | 203 |
| kernel/lib/crypto/x86/sha256-ssse3-asm.S | 126 |
| kernel/drivers/net/wan/wanxlfw.S | 111 |
| kernel/lib/crypto/x86/sha256-avx-asm.S | 97 |
| kernel/lib/crypto/x86/sha512-avx-asm.S | 79 |
| kernel/lib/crypto/x86/sha512-ssse3-asm.S | 78 |
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 55 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 55 |
| kernel/lib/crypto/x86/sha1-avx2-asm.S | 33 |

### branch

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 46 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 46 |
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 24 |
| kernel/lib/crc/x86/crc32c-3way.S | 16 |
| kernel/lib/crc/x86/crc-pclmul-template.S | 9 |
| kernel/lib/crypto/x86/polyval-pclmul-avx.S | 7 |
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 7 |
| kernel/lib/crypto/x86/sha256-ni-asm.S | 7 |
| kernel/lib/crypto/x86/aes-aesni.S | 5 |
| kernel/lib/crypto/x86/nh-avx2.S | 5 |

### directive

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/sha1-avx2-asm.S | 203 |
| kernel/lib/crc/x86/crc-pclmul-template.S | 167 |
| kernel/lib/crypto/x86/sha1-ssse3-and-avx.S | 155 |
| kernel/lib/crc/x86/crc32c-3way.S | 147 |
| kernel/drivers/firmware/efi/libstub/zboot-header.S | 121 |
| kernel/lib/crypto/x86/sha512-avx2-asm.S | 69 |
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 64 |
| kernel/lib/crypto/x86/sha512-avx-asm.S | 62 |
| kernel/lib/crypto/x86/sha512-ssse3-asm.S | 60 |
| kernel/lib/crypto/x86/aes-aesni.S | 56 |

### metadata

| file | occurrences |
|---|---:|
| kernel/lib/crypto/x86/chacha-ssse3-x86_64.S | 12 |
| kernel/lib/crypto/x86/ghash-pclmul.S | 10 |
| kernel/drivers/char/hw_random/n2-asm.S | 8 |
| kernel/lib/crypto/x86/aes-aesni.S | 8 |
| kernel/lib/crypto/x86/polyval-pclmul-avx.S | 8 |
| kernel/lib/crc/x86/crc-pclmul-template.S | 7 |
| kernel/drivers/memory/ti-emif-sram-pm.S | 6 |
| kernel/lib/crypto/x86/chacha-avx2-x86_64.S | 6 |
| kernel/lib/crypto/x86/chacha-avx512vl-x86_64.S | 6 |
| kernel/lib/crypto/x86/blake2s-core.S | 4 |

### misc

| file | occurrences |
|---|---:|
| kernel/drivers/gpu/drm/amd/amdkfd/cwsr_trap_handler_gfx12.asm | 1004 |
| kernel/drivers/gpu/drm/amd/amdkfd/cwsr_trap_handler_gfx10.asm | 939 |
| kernel/drivers/gpu/drm/amd/amdkfd/cwsr_trap_handler_gfx9.asm | 677 |
| kernel/drivers/net/wan/wanxlfw.S | 501 |
| kernel/drivers/gpu/drm/amd/amdkfd/cwsr_trap_handler_gfx8.asm | 468 |
| kernel/drivers/block/swim_asm.S | 126 |
| kernel/lib/crypto/x86/sha256-avx-asm.S | 119 |
| kernel/lib/crypto/x86/sha256-avx2-asm.S | 114 |
| kernel/drivers/memory/ti-emif-sram-pm.S | 99 |
| kernel/drivers/soc/bcm/brcmstb/pm/s2-mips.S | 98 |

