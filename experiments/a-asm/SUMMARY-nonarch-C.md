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
* classes with at least one site: 10

* ISA split: x86 5687, foreign 0, gpu 0

## Per-class totals

| class | sites | files | distinct forms | top mnemonics |
|---|---:|---:|---:|---|
| entry | 0 | 0 | 0 | — |
| interrupt | 2 | 2 | 2 | `hlt` (1), `cli` (1) |
| context_switch | 43 | 7 | 32 | `pushl` (16), `popl` (13), `push` (5), `pop` (3), `pushfl` (2) |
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
| alu | 381 | 2 | 113 | `adcx` (142), `mulxq` (94), `adox` (69), `adoxq` (24), `adcxq` (15) |
| misc | 3574 | 138 | 1543 | `ldq` (294), `xor` (270), `movq` (263), `.option` (129), `vle8` (103) |
| **total** | **5687** | **149** | **2405** | |

## Top files per class

### interrupt (2 sites, 2 files)

* `kernel/drivers/firmware/efi/libstub/x86-stub.c` — 1
* `kernel/drivers/pci/hotplug/cpqphp_nvram.c` — 1

### context_switch (43 sites, 7 files)

* `kernel/drivers/pnp/pnpbios/bioscalls.c` — 19
* `kernel/drivers/cpufreq/speedstep-smi.c` — 6
* `kernel/lib/zstd/common/cpu.h` — 6
* `kernel/drivers/char/toshiba.c` — 4
* `kernel/drivers/crypto/padlock-aes.c` — 4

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

### alu (381 sites, 2 files)

* `kernel/lib/crypto/x86/curve25519.h` — 369
* `kernel/lib/crypto/mpi/longlong.h` — 12

### misc (3574 sites, 138 files)

* `kernel/lib/raid/xor/alpha/xor.c` — 631
* `kernel/lib/raid6/rvv.c` — 386
* `kernel/lib/crypto/x86/curve25519.h` — 315
* `kernel/lib/crypto/mpi/longlong.h` — 244
* `kernel/drivers/video/fbdev/atafb_utils.h` — 218

## Reconciliation

Sum of per-class sites = 5687 = classified instruction sites printed by `scan-inline-asm.py` = 5687. Distinct forms = 2405.

Command: `python3 experiments/a-asm/scan-inline-asm.py --whole-tree`
