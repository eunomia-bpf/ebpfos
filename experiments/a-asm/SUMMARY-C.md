# Inline assembly inventory — kernel/arch/x86 C/H sources

Layer-4 (machine primitives) inline-asm surface, C sources only.
Assembly `.S` surface is inventoried separately in `s-files.tsv` / `s-directives.tsv` (AsmFiles).

## Method

* Scan root: `kernel/arch/x86`, extensions `.c` and `.h`, excluding `include/generated` and build output.
* `asm` / `__asm__` / `asm_inline` / `asm goto` statements are tokenized (comments stripped); the template is taken before the first top-level `:` so C operand constraints are removed.
* The template is split on `;`/newline; assembler prefixes (`lock`, `rep`, `rep*`, segment overrides, ...) are stripped and the leading mnemonic of each instruction is classified.
* One **site** = one classified instruction. `form_b64` is the base64 of the normalized instruction text (whitespace collapsed, trailing `;`/labels stripped), so an instruction spread over several C string literals is one key. `occurrences_of_form` counts sites sharing that form.

## Totals

* classified instruction sites: **1440**
* distinct instruction forms: **936**
* classes with at least one site: 19

## Per-class totals

| class | sites | files | distinct forms | top mnemonics |
|---|---:|---:|---:|---|
| entry | 58 | 32 | 38 | `call` (29), `jmp` (13), `lcall` (8), `ret` (4), `lretq` (1) |
| interrupt | 32 | 24 | 11 | `int3` (8), `hlt` (7), `cpuid` (5), `int` (4), `sti` (3) |
| context_switch | 19 | 5 | 12 | `lldt` (4), `lidt` (3), `ltr` (3), `lgdt` (2), `sldt` (2) |
| page_table | 4 | 3 | 4 | `mov` (2), `invpcid` (1), `invlpg` (1) |
| msr | 22 | 12 | 7 | `wrmsr` (6), `vmmcall` (5), `rdmsr` (5), `vmcall` (4), `rdgsbase` (1) |
| atomics | 59 | 18 | 50 | `addl` (6), `cmpxchgl` (4), `cmpxchg8b` (4), `cmpxchg` (4), `xchgl` (4) |
| barriers | 68 | 34 | 35 | `` (53), `mfence` (4), `pause` (3), `lfence` (3), `sfence` (3) |
| percpu | 12 | 1 | 12 | `movb` (4), `movw` (4), `movl` (4) |
| fpu_simd | 106 | 10 | 96 | `vmovdqa` (32), `movdqa` (32), `movnti` (22), `fninit` (7), `fnstcw` (3) |
| io_port | 11 | 6 | 11 | `outb` (4), `outs` (1), `ins` (1), `outsb` (1), `insb` (1) |
| string_ops | 64 | 12 | 20 | `movsl` (12), `movsb` (11), `stosb` (9), `scasb` (8), `lodsb` (7) |
| syscall | 14 | 5 | 3 | `int` (7), `syscall` (6), `swapgs` (1) |
| time | 2 | 2 | 2 | `rdpmc` (1), `rdtsc` (1) |
| crypto | 0 | 0 | 0 | — |
| alu | 273 | 48 | 161 | `adcl` (54), `addl` (27), `adcq` (19), `xor` (13), `decl` (12) |
| data_mov | 321 | 65 | 248 | `movl` (148), `mov` (78), `movq` (45), `movw` (21), `lea` (10) |
| branch | 61 | 22 | 31 | `jne` (19), `jnz` (7), `jbe` (6), `je` (6), `jc` (5) |
| stack | 92 | 18 | 48 | `pop` (17), `push` (15), `pushl` (13), `pushq` (11), `pushfl` (9) |
| directive | 108 | 23 | 64 | `.popsection` (17), `.pushsection` (16), `.global` (16), `.byte` (13), `.align` (11) |
| misc | 114 | 40 | 83 | `cld` (9), `nop` (5), `insn` (5), `fnstsw` (3), `r8` (3) |
| **total** | **1440** | **162** | **936** | |

## Top files per class

### entry (58 sites, 32 files)

* `kernel/arch/x86/pci/pcbios.c` — 6
* `kernel/arch/x86/include/asm/percpu.h` — 4
* `kernel/arch/x86/include/asm/preempt.h` — 4
* `kernel/arch/x86/lib/string_32.c` — 3
* `kernel/arch/x86/include/asm/alternative.h` — 2

### interrupt (32 sites, 24 files)

* `kernel/arch/x86/include/asm/irqflags.h` — 5
* `kernel/arch/x86/kernel/cpu/mce/inject.c` — 3
* `kernel/arch/x86/include/asm/sync_core.h` — 2
* `kernel/arch/x86/kernel/uprobes.c` — 2
* `kernel/arch/x86/boot/compressed/error.c` — 1

### context_switch (19 sites, 5 files)

* `kernel/arch/x86/include/asm/desc.h` — 12
* `kernel/arch/x86/boot/pm.c` — 2
* `kernel/arch/x86/hyperv/hv_crash.c` — 2
* `kernel/arch/x86/include/asm/kvm_host.h` — 2
* `kernel/arch/x86/boot/compressed/idt_64.c` — 1

### page_table (4 sites, 3 files)

* `kernel/arch/x86/include/asm/special_insns.h` — 2
* `kernel/arch/x86/include/asm/invpcid.h` — 1
* `kernel/arch/x86/include/asm/tlb.h` — 1

### msr (22 sites, 12 files)

* `kernel/arch/x86/include/asm/msr.h` — 4
* `kernel/arch/x86/include/asm/acrn.h` — 3
* `kernel/arch/x86/boot/startup/sev-shared.c` — 2
* `kernel/arch/x86/include/asm/fsgsbase.h` — 2
* `kernel/arch/x86/include/asm/shared/msr.h` — 2

### atomics (59 sites, 18 files)

* `kernel/arch/x86/include/asm/cmpxchg.h` — 8
* `kernel/arch/x86/include/asm/atomic.h` — 7
* `kernel/arch/x86/include/asm/atomic64_64.h` — 7
* `kernel/arch/x86/include/asm/barrier.h` — 4
* `kernel/arch/x86/include/asm/bitops.h` — 4

### barriers (68 sites, 34 files)

* `kernel/arch/x86/include/asm/bitops.h` — 10
* `kernel/arch/x86/include/asm/local.h` — 5
* `kernel/arch/x86/kernel/uprobes.c` — 4
* `kernel/arch/x86/include/asm/barrier.h` — 3
* `kernel/arch/x86/include/asm/jump_label.h` — 3

### percpu (12 sites, 1 files)

* `kernel/arch/x86/boot/boot.h` — 12

### fpu_simd (106 sites, 10 files)

* `kernel/arch/x86/kvm/fpu.h` — 64
* `kernel/arch/x86/lib/usercopy_32.c` — 16
* `kernel/arch/x86/lib/usercopy_64.c` — 6
* `kernel/arch/x86/kernel/fpu/core.c` — 5
* `kernel/arch/x86/kernel/fpu/init.c` — 4

### io_port (11 sites, 6 files)

* `kernel/arch/x86/include/asm/io.h` — 2
* `kernel/arch/x86/include/asm/shared/io.h` — 2
* `kernel/arch/x86/include/asm/vmware.h` — 2
* `kernel/arch/x86/kernel/io_delay.c` — 2
* `kernel/arch/x86/platform/olpc/olpc-xo1-pm.c` — 2

### string_ops (64 sites, 12 files)

* `kernel/arch/x86/lib/string_32.c` — 20
* `kernel/arch/x86/include/asm/string_32.h` — 14
* `kernel/arch/x86/lib/usercopy_32.c` — 9
* `kernel/arch/x86/boot/compressed/string.c` — 4
* `kernel/arch/x86/lib/iomem.c` — 4

### syscall (14 sites, 5 files)

* `kernel/arch/x86/um/shared/sysdep/stub_32.h` — 7
* `kernel/arch/x86/um/vdso/um_vdso.c` — 3
* `kernel/arch/x86/kernel/uprobes.c` — 2
* `kernel/arch/x86/include/asm/processor.h` — 1
* `kernel/arch/x86/include/asm/vdso/getrandom.h` — 1

### time (2 sites, 2 files)

* `kernel/arch/x86/include/asm/msr.h` — 1
* `kernel/arch/x86/include/asm/tsc.h` — 1

### alu (273 sites, 48 files)

* `kernel/arch/x86/include/asm/checksum_32.h` — 28
* `kernel/arch/x86/lib/string_32.c` — 28
* `kernel/arch/x86/include/asm/checksum_64.h` — 24
* `kernel/arch/x86/lib/csum-partial_64.c` — 20
* `kernel/arch/x86/lib/usercopy_32.c` — 20

### data_mov (321 sites, 65 files)

* `kernel/arch/x86/lib/usercopy_32.c` — 60
* `kernel/arch/x86/include/asm/kexec.h` — 20
* `kernel/arch/x86/math-emu/poly.h` — 20
* `kernel/arch/x86/hyperv/hv_crash.c` — 18
* `kernel/arch/x86/kvm/fpu.h` — 16

### branch (61 sites, 22 files)

* `kernel/arch/x86/lib/string_32.c` — 17
* `kernel/arch/x86/lib/usercopy_32.c` — 5
* `kernel/arch/x86/pci/pcbios.c` — 5
* `kernel/arch/x86/kvm/vmx/vmx_ops.h` — 4
* `kernel/arch/x86/kernel/alternative.c` — 3

### stack (92 sites, 18 files)

* `kernel/arch/x86/kernel/uprobes.c` — 11
* `kernel/arch/x86/kernel/rethook.c` — 10
* `kernel/arch/x86/boot/cpuflags.c` — 8
* `kernel/arch/x86/include/asm/apm.h` — 8
* `kernel/arch/x86/include/asm/sync_core.h` — 8

### directive (108 sites, 23 files)

* `kernel/arch/x86/kernel/alternative.c` — 16
* `kernel/arch/x86/include/asm/static_call.h` — 11
* `kernel/arch/x86/kernel/kprobes/opt.c` — 10
* `kernel/arch/x86/kernel/uprobes.c` — 9
* `kernel/arch/x86/include/asm/runtime-const.h` — 6

### misc (114 sites, 40 files)

* `kernel/arch/x86/kernel/alternative.c` — 20
* `kernel/arch/x86/kernel/kprobes/opt.c` — 8
* `kernel/arch/x86/kernel/fpu/bugs.c` — 6
* `kernel/arch/x86/kernel/uprobes.c` — 6
* `kernel/arch/x86/pci/pcbios.c` — 6

## Reconciliation

Sum of per-class sites = 1440 = classified instruction sites printed by `scan-inline-asm.py` = 1440. Distinct forms = 936.

Command: `python3 experiments/a-asm/scan-inline-asm.py`
