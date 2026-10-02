# Inline assembly inventory — x86 C/H outside `kernel/arch/x86`

Layer-4 inline-asm surface in the kernel-image source under `kernel/` excluding `arch/x86` and non-x86 source trees (`drivers/.../<arch>`, `lib/*/<arch>`).  AMD/Intel GPU directories are split as `gpu`.  Files are scanned textually, so `#ifdef`-guarded other-ISA or GPU asm inside generic `.c/.h` remains in the total as `misc`; the arch-x86-specific byte counts are in the committed `SUMMARY-S.md` / `SUMMARY-C.md`.

## Method

* Scan root: `kernel/` (non-arch), extensions `.c` and `.h`, excluding `include/generated` and build output.
* `asm` / `__asm__` / `asm_inline` / `asm goto` statements are tokenized (comments stripped); the template is taken before the first top-level `:` so C operand constraints are removed.
* The template is split on `;`/newline; assembler prefixes (`lock`, `rep`, `rep*`, segment overrides, ...) are stripped and the leading mnemonic of each instruction is classified.
* One **site** = one classified instruction. `form_b64` is the base64 of the normalized instruction text (whitespace collapsed, trailing `;`/labels stripped), so an instruction spread over several C string literals is one key. `occurrences_of_form` counts sites sharing that form.

## Totals

* classified instruction sites: **5687**
* distinct instruction forms: **2405**
* classes with at least one site: 15

* ISA split: x86 5687, foreign 0, gpu 0

## Per-class totals

| class | sites | files | distinct forms | top mnemonics |
|---|---:|---:|---:|---|
| entry | 20 | 9 | 8 | `ret` (8), `call` (7), `jmpl` (2), `jmp` (1), `lret` (1) |
| interrupt | 13 | 6 | 4 | `cpuid` (7), `wbinvd` (4), `hlt` (1), `cli` (1) |
| context_switch | 22 | 8 | 17 | `str` (22) |
| page_table | 0 | 0 | 0 | — |
| msr | 1 | 1 | 1 | `msr` (1) |
| atomics | 2 | 2 | 2 | `xchgl` (2) |
| barriers | 92 | 23 | 46 | `` (70), `sfence` (21), `clflush` (1) |
| percpu | 0 | 0 | 0 | — |
| fpu_simd | 1575 | 18 | 654 | `pxor` (256), `vxor` (216), `vpxor` (129), `vpxorq` (128), `movdqa` (106) |
| io_port | 14 | 7 | 9 | `out` (5), `outb` (5), `inb` (2), `inl` (1), `outsl` (1) |
| string_ops | 0 | 0 | 0 | — |
| syscall | 0 | 0 | 0 | — |
| time | 0 | 0 | 0 | — |
| crypto | 3 | 1 | 3 | `crc32l` (1), `crc32w` (1), `crc32b` (1) |
| alu | 856 | 17 | 285 | `xor` (270), `adcx` (142), `mulxq` (94), `adox` (69), `add` (63) |
| data_mov | 405 | 20 | 187 | `movq` (263), `mov` (90), `cmovc` (27), `movl` (16), `bswapl` (3) |
| branch | 38 | 9 | 13 | `jnz` (16), `jeq` (11), `jz` (4), `jbeq` (3), `je` (1) |
| stack | 43 | 7 | 32 | `pushl` (16), `popl` (13), `push` (5), `pop` (3), `pushfl` (2) |
| directive | 397 | 43 | 142 | `.option` (129), `.long` (48), `.align` (44), `.previous` (19), `.p2align` (18) |
| misc | 2206 | 104 | 1002 | `ldq` (294), `vle8` (103), `stq` (64), `vld` (64), `vse8` (64) |
| **total** | **5687** | **149** | **2405** | |

## Top files per class

### entry (20 sites, 9 files)

* `kernel/lib/raid/xor/alpha/xor.c` — 8
* `kernel/drivers/char/adi.c` — 2
* `kernel/drivers/pnp/pnpbios/bioscalls.c` — 2
* `kernel/drivers/video/fbdev/uvesafb.c` — 2
* `kernel/drivers/video/fbdev/vesafb.c` — 2

### interrupt (13 sites, 6 files)

* `kernel/lib/zstd/common/cpu.h` — 6
* `kernel/drivers/mtd/maps/nettel.c` — 3
* `kernel/drivers/firmware/efi/libstub/x86-stub.c` — 1
* `kernel/drivers/pci/hotplug/cpqphp_nvram.c` — 1
* `kernel/drivers/video/fbdev/i810/i810_main.h` — 1

### context_switch (22 sites, 8 files)

* `kernel/drivers/cpufreq/sa1110-cpufreq.c` — 6
* `kernel/drivers/net/ethernet/i825xx/ether1.c` — 4
* `kernel/drivers/power/reset/at91-reset.c` — 3
* `kernel/drivers/power/reset/at91-sama5d2_shdwc.c` — 3
* `kernel/drivers/clk/pxa/clk-pxa.c` — 2

### msr (1 sites, 1 files)

* `kernel/drivers/cpufreq/tegra194-cpufreq.c` — 1

### atomics (2 sites, 2 files)

* `kernel/drivers/char/toshiba.c` — 1
* `kernel/usr/include/asm/swab.h` — 1

### barriers (92 sites, 23 files)

* `kernel/lib/crypto/mpi/longlong.h` — 26
* `kernel/include/linux/btf_ids.h` — 7
* `kernel/lib/raid6/avx2.c` — 6
* `kernel/lib/raid6/avx512.c` — 6
* `kernel/lib/raid6/sse2.c` — 6

### fpu_simd (1575 sites, 18 files)

* `kernel/lib/raid6/avx512.c` — 258
* `kernel/lib/raid6/sse2.c` — 248
* `kernel/lib/raid6/avx2.c` — 236
* `kernel/lib/raid6/rvv.c` — 180
* `kernel/lib/raid6/recov_ssse3.c` — 131

### io_port (14 sites, 7 files)

* `kernel/drivers/firmware/google/gsmi.c` — 4
* `kernel/drivers/cpufreq/speedstep-smi.c` — 3
* `kernel/drivers/hwmon/dell-smm-hwmon.c` — 2
* `kernel/drivers/platform/x86/dell/dcdbas.c` — 2
* `kernel/drivers/char/toshiba.c` — 1

### crypto (3 sites, 1 files)

* `kernel/lib/crc/x86/crc32.h` — 3

### alu (856 sites, 17 files)

* `kernel/lib/crypto/x86/curve25519.h` — 425
* `kernel/lib/raid/xor/alpha/xor.c` — 196
* `kernel/lib/raid/xor/sparc/xor-sparc32.c` — 80
* `kernel/lib/crypto/mpi/longlong.h` — 42
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 36

### data_mov (405 sites, 20 files)

* `kernel/lib/crypto/x86/curve25519.h` — 258
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 64
* `kernel/lib/raid6/mmx.c` — 17
* `kernel/drivers/char/toshiba.c` — 12
* `kernel/lib/raid6/sse1.c` — 12

### branch (38 sites, 9 files)

* `kernel/drivers/video/fbdev/atafb_utils.h` — 9
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 8
* `kernel/lib/raid/xor/x86/xor-sse.c` — 8
* `kernel/lib/raid/xor/s390/xor.c` — 4
* `kernel/drivers/scsi/mac_esp.c` — 3

### stack (43 sites, 7 files)

* `kernel/drivers/pnp/pnpbios/bioscalls.c` — 19
* `kernel/drivers/cpufreq/speedstep-smi.c` — 6
* `kernel/lib/zstd/common/cpu.h` — 6
* `kernel/drivers/char/toshiba.c` — 4
* `kernel/drivers/crypto/padlock-aes.c` — 4

### directive (397 sites, 43 files)

* `kernel/lib/raid6/rvv.c` — 108
* `kernel/lib/raid/xor/alpha/xor.c` — 41
* `kernel/drivers/scsi/mac_scsi.c` — 39
* `kernel/include/linux/btf_ids.h` — 24
* `kernel/drivers/scsi/mac_esp.c` — 22

### misc (2206 sites, 104 files)

* `kernel/lib/raid/xor/alpha/xor.c` — 386
* `kernel/lib/raid6/rvv.c` — 278
* `kernel/lib/crypto/mpi/longlong.h` — 209
* `kernel/drivers/video/fbdev/atafb_utils.h` — 192
* `kernel/lib/raid6/recov_loongarch_simd.c` — 138

## Reconciliation

Sum of per-class sites = 5687 = classified instruction sites printed by `scan-inline-asm.py` = 5687. Distinct forms = 2405.

Command: `python3 experiments/a-asm/scan-inline-asm.py --whole-tree`
