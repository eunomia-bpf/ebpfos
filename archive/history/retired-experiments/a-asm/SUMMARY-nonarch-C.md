# Inline assembly inventory — x86 C/H outside `kernel/arch/x86`

Layer-4 inline-asm surface in the kernel-image source under `kernel/` excluding `arch/x86` and non-x86 source trees (`drivers/.../<arch>`, `lib/*/<arch>`).  The per-class table also sums other-ISA file sites (`foreign`) and sites in AMD/Intel GPU directories (`gpu`); the layer-4 CPU surface is the `ISA split` x86 subtotal.  The arch-x86-only byte counts are in the committed `SUMMARY-S.md` / `SUMMARY-C.md`.

## Method

* Scan root: `kernel/` (non-arch), extensions `.c` and `.h`, excluding `include/generated` and build output.
* `asm` / `__asm__` / `asm_inline` / `asm goto` statements are tokenized (comments stripped); the template is taken before the first top-level `:` so C operand constraints are removed.
* The template is split on `;`/newline; assembler prefixes (`lock`, `rep`, `rep*`, segment overrides, ...) are stripped and the leading mnemonic of each instruction is classified.
* One **site** = one classified instruction. `form_b64` is the base64 of the normalized instruction text (whitespace collapsed, trailing `;`/labels stripped), so an instruction spread over several C string literals is one key. `occurrences_of_form` counts sites sharing that form.

## Totals

* classified instruction sites: **4756**
* distinct instruction forms: **2035**
* classes with at least one site: 16

* ISA split: x86 2834, foreign 1902, gpu 20

## Per-class totals

| class | sites | files | distinct forms | top mnemonics |
|---|---:|---:|---:|---|
| entry | 12 | 8 | 7 | `call` (7), `jmpl` (2), `jmp` (1), `lret` (1), `lcall` (1) |
| interrupt | 14 | 7 | 4 | `cpuid` (8), `wbinvd` (4), `hlt` (1), `cli` (1) |
| context_switch | 22 | 8 | 17 | `str` (22) |
| page_table | 3 | 1 | 3 | `mov` (2), `invlpg` (1) |
| msr | 1 | 1 | 1 | `msr` (1) |
| atomics | 2 | 2 | 2 | `xchgl` (2) |
| barriers | 90 | 21 | 44 | `` (69), `sfence` (21) |
| percpu | 0 | 0 | 0 | — |
| fpu_simd | 1607 | 17 | 661 | `pxor` (256), `vxor` (216), `vpxor` (129), `vpxorq` (128), `movdqa` (106) |
| io_port | 9 | 5 | 6 | `outb` (5), `inb` (2), `inl` (1), `outsl` (1) |
| string_ops | 0 | 0 | 0 | — |
| syscall | 0 | 0 | 0 | — |
| time | 1 | 1 | 1 | `rdtscp` (1) |
| crypto | 0 | 0 | 0 | — |
| alu | 580 | 15 | 203 | `adcx` (142), `mulxq` (94), `adox` (69), `add` (62), `addl` (31) |
| data_mov | 398 | 19 | 180 | `movq` (263), `mov` (83), `cmovc` (27), `movl` (16), `bswapl` (3) |
| branch | 35 | 9 | 13 | `jnz` (16), `jeq` (11), `jbeq` (3), `setc` (2), `je` (1) |
| stack | 43 | 7 | 32 | `pushl` (16), `popl` (13), `push` (5), `pop` (3), `pushfl` (2) |
| directive | 339 | 36 | 115 | `.option` (120), `.long` (48), `.align` (28), `.previous` (19), `.p2align` (18) |
| misc | 1600 | 90 | 746 | `vle8` (103), `vld` (64), `vse8` (64), `move` (63), `nop` (52) |
| **total** | **4756** | **132** | **2035** | |

## Top files per class

### entry (12 sites, 8 files)

* `kernel/drivers/char/adi.c` — 2
* `kernel/drivers/pnp/pnpbios/bioscalls.c` — 2
* `kernel/drivers/video/fbdev/uvesafb.c` — 2
* `kernel/drivers/video/fbdev/vesafb.c` — 2
* `kernel/drivers/firmware/efi/libstub/x86-stub.c` — 1

### interrupt (14 sites, 7 files)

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

### page_table (3 sites, 1 files)

* `kernel/kernel/ebpfos/koperation.c` — 3

### msr (1 sites, 1 files)

* `kernel/drivers/cpufreq/tegra194-cpufreq.c` — 1

### atomics (2 sites, 2 files)

* `kernel/drivers/char/toshiba.c` — 1
* `kernel/usr/include/asm/swab.h` — 1

### barriers (90 sites, 21 files)

* `kernel/lib/crypto/mpi/longlong.h` — 26
* `kernel/include/linux/btf_ids.h` — 7
* `kernel/lib/raid6/avx2.c` — 6
* `kernel/lib/raid6/avx512.c` — 6
* `kernel/lib/raid6/sse2.c` — 6

### fpu_simd (1607 sites, 17 files)

* `kernel/lib/raid6/avx512.c` — 258
* `kernel/lib/raid6/sse2.c` — 248
* `kernel/lib/raid6/avx2.c` — 236
* `kernel/lib/raid6/rvv.c` — 180
* `kernel/lib/raid6/recov_ssse3.c` — 131

### io_port (9 sites, 5 files)

* `kernel/drivers/firmware/google/gsmi.c` — 4
* `kernel/drivers/platform/x86/dell/dcdbas.c` — 2
* `kernel/drivers/char/toshiba.c` — 1
* `kernel/drivers/misc/vmw_balloon.c` — 1
* `kernel/include/linux/scx200_gpio.h` — 1

### time (1 sites, 1 files)

* `kernel/kernel/ebpfos/koperation.c` — 1

### alu (580 sites, 15 files)

* `kernel/lib/crypto/x86/curve25519.h` — 425
* `kernel/lib/crypto/mpi/longlong.h` — 42
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 36
* `kernel/lib/raid/xor/x86/xor-sse.c` — 36
* `kernel/drivers/video/fbdev/atafb_utils.h` — 17

### data_mov (398 sites, 19 files)

* `kernel/lib/crypto/x86/curve25519.h` — 258
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 64
* `kernel/lib/raid6/mmx.c` — 17
* `kernel/drivers/char/toshiba.c` — 12
* `kernel/lib/raid6/sse1.c` — 12

### branch (35 sites, 9 files)

* `kernel/drivers/video/fbdev/atafb_utils.h` — 9
* `kernel/lib/raid/xor/x86/xor-mmx.c` — 8
* `kernel/lib/raid/xor/x86/xor-sse.c` — 8
* `kernel/drivers/scsi/mac_esp.c` — 3
* `kernel/drivers/firmware/google/gsmi.c` — 2

### stack (43 sites, 7 files)

* `kernel/drivers/pnp/pnpbios/bioscalls.c` — 19
* `kernel/drivers/cpufreq/speedstep-smi.c` — 6
* `kernel/lib/zstd/common/cpu.h` — 6
* `kernel/drivers/char/toshiba.c` — 4
* `kernel/drivers/crypto/padlock-aes.c` — 4

### directive (339 sites, 36 files)

* `kernel/lib/raid6/rvv.c` — 108
* `kernel/drivers/scsi/mac_scsi.c` — 39
* `kernel/include/linux/btf_ids.h` — 24
* `kernel/drivers/scsi/mac_esp.c` — 22
* `kernel/lib/zstd/decompress/zstd_decompress_block.c` — 15

### misc (1600 sites, 90 files)

* `kernel/lib/raid6/rvv.c` — 278
* `kernel/lib/crypto/mpi/longlong.h` — 209
* `kernel/drivers/video/fbdev/atafb_utils.h` — 192
* `kernel/lib/raid6/recov_loongarch_simd.c` — 138
* `kernel/lib/raid6/loongarch_simd.c` — 124

## Reconciliation

Sum of per-class sites = 4756 = classified instruction sites printed by `scan-inline-asm.py` = 4756. Distinct forms = 2035.

Command: `python3 archive/history/retired-experiments/a-asm/scan-inline-asm.py --whole-tree`
