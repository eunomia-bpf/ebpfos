# Lane A — layer-4 assembly inventory (`experiments/a-asm`)

Outcome: a reproducible inventory of the x86 assembly surface that layer 4
(machine primitives from `docs/design.md`) has to cover, split by source form
and — beyond the boot-time arch tree — by source tree.

Four scans, each deterministic and self-reconciling:

| deliverable | script | surface |
|---|---|---|
| `s-files.tsv`, `s-directives.tsv`, `SUMMARY-S.md` | `scan-asm-files.py` | `.S/.s/.asm` files under `kernel/arch/x86` (148 files, 1809 distinct forms, 23279 form occurrences) |
| `inline-asm.tsv`, `inline-asm-summary.tsv`, `SUMMARY-C.md` | `scan-inline-asm.py` | inline asm in `.c/.h` under `kernel/arch/x86` (162 files, 936 distinct forms, 1440 instruction sites) |
| `nonarch-s-files.tsv`, `nonarch-s-directives.tsv`, `SUMMARY-nonarch.md` | `scan-asm-files.py --whole-tree` | `.S/.s/.asm` under `kernel/` outside `arch/x86` (52 files, 1156 distinct forms, 12008 occurrences; ISA split x86 7051 / foreign 1438 / gpu 3519) |
| `nonarch-inline-asm.tsv`, `nonarch-inline-asm-summary.tsv`, `SUMMARY-nonarch-C.md` | `scan-inline-asm.py --whole-tree` | inline asm in kernel-image `.c/.h` outside `arch/x86` (133 files, 2030 distinct forms, 4751 sites; ISA split x86 2829 / foreign 1902 / gpu 20) |

Reproduce with `python3 experiments/a-asm/scan-asm-files.py [--whole-tree]`
and `python3 experiments/a-asm/scan-inline-asm.py [--whole-tree]`.  Every scan
asserts `sum(per-class) == sum(per-file) == grand total`; the `--whole-tree`
runs leave the four committed arch deliverables byte-identical.
`form-coverage.py` and `cross-surface-check.py` regenerate their tables from
the four scans; the latter exits non-zero if the two rule tables disagree on
any mnemonic beyond the enumerated legitimate cases.
`check.sh` runs all four scans (arch and `--whole-tree`) plus both analyses
and asserts the inventory properties below; it prints `A_ASM_CHECK_PASS`:

- every scan reconciles (`sum(per-class) == sum(per-file) == grand total`);
- all sixteen committed deliverables — the twelve scan outputs
  (`s-directives.tsv`, `s-files.tsv`, `SUMMARY-S.md`,
  `nonarch-s-directives.tsv`, `nonarch-s-files.tsv`, `SUMMARY-nonarch.md`,
  `inline-asm.tsv`, `inline-asm-summary.tsv`, `SUMMARY-C.md`,
  `nonarch-inline-asm.tsv`, `nonarch-inline-asm-summary.tsv`,
  `SUMMARY-nonarch-C.md`) plus the four analysis reports
  (`cross-surface.tsv`, `SUMMARY-cross-surface.md`, `form-coverage.tsv`,
  `SUMMARY-form-coverage.md`) — are byte-identical to HEAD after regeneration
  (the scans and analyses run before the diff, so their outputs are the ones
  checked; the comparison is against HEAD, not the index, so a staged
  deliverable cannot hide a committed drift);
- `cross-surface.tsv` has no `mismatch` rows, only the enumerated legitimate
  cross-surface cases;
- the four-scan table below equals the scans: every per-class cell matches its
  scan, each row's `total` column is the row sum, and the `primitive subtotal`
  and `grand total` rows match the scans column by column.

Scope of the `--whole-tree` runs: kernel-image source under `kernel/`
excluding `arch/` (so `arch/x86` is not double-counted), non-x86 source trees
(`lib/*/<arch>`, `drivers/.../<arch>`) and, for `.c/.h`, `tools/`/`samples/`
(not built into the image).  Other-ISA firmware `.S` (`foreign`) and AMD/Intel
GPU shader `.S` (`gpu`) stay in the per-class table (the cross-surface check
needs their mnemonics) but are not built by the x86 kernel, so the layer-4 CPU
surface is the `isa x86` subtotal; each `--whole-tree` summary prints that
split.  C/H files are scanned textually, so `#ifdef`-guarded other-ISA asm
inside generic files stays in that total as `misc`; the byte-exact x86-arch
counts are the committed `SUMMARY-S.md` / `SUMMARY-C.md`.

## Layer-4 primitive classes (all four scans)

Totals per class across the whole x86 assembly surface: `.S` occurrences for
arch and non-arch, inline sites for arch and non-arch, then the sum.  Contract
classes first (entry/interrupt/context_switch/page_table/msr …):

| class | .S arch | .S non-arch | inline arch | inline non-arch | total |
|---|---:|---:|---:|---:|---:|
| entry | 1109 | 90 | 58 | 12 | 1269 |
| interrupt | 129 | 0 | 32 | 14 | 175 |
| context_switch | 110 | 53 | 19 | 22 | 204 |
| page_table | 12 | 0 | 4 | 1 | 17 |
| msr | 57 | 0 | 22 | 1 | 80 |
| atomics | 49 | 2 | 59 | 2 | 112 |
| barriers | 113 | 0 | 68 | 90 | 271 |
| percpu | 1 | 0 | 12 | 0 | 13 |
| fpu_simd | 5229 | 2505 | 121 | 1608 | 9463 |
| io_port | 4 | 0 | 7 | 9 | 20 |
| string_ops | 42 | 11 | 64 | 0 | 117 |
| syscall | 24 | 0 | 14 | 0 | 38 |
| time | 26 | 0 | 2 | 1 | 29 |
| crypto | 459 | 44 | 0 | 0 | 503 |
| alu | 2476 | 1351 | 273 | 579 | 4679 |
| **primitive subtotal** | **9840** | **4056** | **755** | **2339** | **16990** |
| stack | 1303 | 104 | 92 | 43 | 1542 |
| data_mov | 3113 | 563 | 321 | 398 | 4395 |
| branch | 805 | 198 | 61 | 34 | 1098 |
| directive | 3041 | 1561 | 108 | 339 | 5049 |
| metadata | 1467 | 105 | — | — | 1572 |
| misc | 3710 | 5421 | 103 | 1598 | 10832 |
| **grand total** | **23279** | **12008** | **1440** | **4751** | **41478** |

`percpu` is one `.S` form (`PER_CPU_VAR`, the `%gs:`/`%fs:`-relative macro)
plus the C inline `%gs:`/`%fs:` segment-override operands
(`kernel/arch/x86/boot/boot.h`, 12 sites).  `crypto` is the `.S` rule set
only (arch 459 + non-arch 44); inline `crc32*` is `misc` in both surfaces,
matching the `.S` table.
`entry` is `.S` uppercase macros (`ENTRY`/`RET`/`THUNK`/`CALL*`) plus the
literal inline `call*`/`jmp*`/`ret*` control transfers the C front end emits.

`alu` covers integer arithmetic in both surfaces: `.S` `add`/`sub`/`mul`/
`shift`/bit-scan families plus the ADX/BMI/`rdrand`/`rdseed`/`rdfsbase`
extensions, and C inline `adc`/`sbb`/`mulx`/`adcx`/`adox`/`andn`/`pext`/
`rorx`/`shlx`/`tzcnt`/… .  Plain (non-locked) inline `addl`/`orl`/`cmpl`/
`testq`/`incl`/… are ordinary arithmetic and are `alu` too, so a mnemonic
keeps one class across surfaces.  Byte/bit-shuffle SIMD (`pshufb`,
`palignr`) is counted under `fpu_simd`.

`data_mov` and `branch` likewise span both surfaces: `data_mov` is data
movement (`mov`/`movz*`/`movs*`/`lea`/`bswap`/`cmov*`), `branch` is control
transfer and conditional-set (`j*`, `loop*`, `set*`).  Both were `.S`-only
until the inline scanner adopted the same base-mnemonic sets (inline arch
`data_mov` 321 / `branch` 61, non-arch 398 / 34); the inline residual `misc`
drops accordingly and the grand total is unchanged.

`entry`, `interrupt` and `msr` also keep one class across surfaces.  The
inline scanner now routes literal control transfers (`call*`, `jmp*`,
`lret*`, `ret*`) to `entry`, `cpuid`/`wbinvd` to `interrupt`, and the
base-register and hypervisor calls (`rdgsbase`/`wrgsbase`, `enclu`,
`tdcall`, `seamcall`, `vmcall`, `vmlaunch`, `vmresume`, `vmmcall`) to
`msr`, matching the `.S` rule table.  `atomics` likewise owns the bit-test
ops (`bt`/`bts`/`btr`/`btc` + operand sizes) and a bare `lock` in both
surfaces, so `btl`/`btsl`/`btrl` no longer fall into `misc`.

`fpu_simd` carries every explicit SIMD/FPU mnemonic in both surfaces, so the
inline scanner gained `movntdqa`, `movdqa64`/`movdqu64`/`movdqu8`,
`vzeroall`/`vzeroupper`, `femms`, plus the `.S` `vbroa*` prefix rule
(`vbroadcasti128`/`vbroadcasti64x2`).  `fwait`/`emms`/`fxsave*`/`xsave*`
stay here; bare `wait` is `misc`, matching `.S`.  `io_port` holds the
sized port ops (`inb`/`outb`/`insb`/`outsb`/…); bare `in`/`out` are `misc`
in both surfaces, so the portable `in`/`out` inline idioms agree with `.S`.

Sized x87 and MMX store-forms that `.S` classifies by prefix (`fldl`, `fildl`,
`fistpl`, `fnstsw`, `fnclex`, `fdivl`, `fmull`, `fsubp`, `movntiq`,
`movntil`, …) are also `fpu_simd` inline.  `clflush`/`clflushopt`/`clwb` are
`misc` in both surfaces (the `.S` barriers rule lists only the fences plus
`verw`); `verw` is `barriers`, matching `.S`.

`stack` and `context_switch` mean the same thing in both surfaces:
`push`/`pop`/`pushf`/`leave`/`enter` are `stack` frame ops, while
`context_switch` is segment/control-register switching (`lgdt`, `lidt`,
`ltr`, `str`, `lldt`, `lmsw`, `sgdt`, `sidt`, `sldt`, plus the `.S`
`SWITCH_TO_*`/CR3 macros and Xen entry stubs).  The inline scanner counts
push/pop as `stack` too, so a mnemonic keeps one class across surfaces.

`directive` counts assembler/layout directives (`.pushsection`, `.set`,
`.macro`, `.byte`, `.align`, …) and mode directives (`.code16/32/64`,
`.pgtable`); they are source-level tokens, not machine operations, so they
are split out of `misc`/`context_switch`/`page_table` rather than inflating
the instruction classes.  The directive share is largest in `.S` (3041 arch,
1561 non-arch) because `.S` files are macro-heavy.

`metadata` holds the kernel asm symbol/frame/CFI macros — function and code
symbol boundaries (`SYM_FUNC_START`/`_END`, `SYM_CODE_START`/`_END`,
`SYM_INNER_LABEL`, `ENDP`, `EXPORT_SYMBOL*`), unwind/CFI directives
(`FRAME_BEGIN`/`END`, `UNWIND_HINT_*`, `CFI_*`, `STACK_FRAME_NON_STANDARD`)
and code annotations (`ANNOTATE_*`).  They are source-level tokens, not
machine operations, so they are split out of `entry`/`stack` (arch `entry`
2261→1109, `stack` 1567→1303; 1467 metadata occurrences) rather than
inflating those classes.  Executable uppercase entry helpers (`ENTRY`,
`RET`, `THUNK`, `CALL_NOSPEC`, `ALTERNATIVE`, `JMP_NOSPEC`) stay `entry`
because they are real operations.

The non-arch columns are the `--whole-tree` scans: `.S` 7051 x86
machine-code occurrences in 33 files (`lib/crypto/x86` 20, `lib/crc/x86` 1
template + 4 variants, plus generic `.S`), on top of 1438 foreign and 3519
GPU occurrences; inline 4745 sites in 132 files (2823 x86 + 1902 foreign +
20 in the `drivers/gpu/drm/{amd,i915,xe}` dirs), so the layer-4 CPU surface
is each scan's x86 subtotal.  Per-class details are in `SUMMARY-nonarch.md` /
`SUMMARY-nonarch-C.md`.

## Notes and limits

- Classification is mnemonic-driven with a per-class rule table in each
  script.  Directives are their own `directive` class and asm symbol/frame/
  CFI macros their own `metadata` class, so `misc` is the genuine residual:
  unmodelled instructions, macro names in `.S` the classifier does not
  recognise, and inline mnemonics the arch table does not cover.  The
  primitive subtotal is the meaningful layer-4 number, not the grand total.

  The `.S` rule table lists both the lowercase mnemonic and the uppercase
  executable macro that expands to it (`call`/`CALL`, `lock`/`LOCK_PREFIX`,
  `lgdt`/`SWITCH_TO_USER_CR3`, `pop`/`POP_REGS`/`SAVE_ALL`, `mov`/`PMDS`/
  `KERNEL_PAGES`, the SMAP toggles `clac`/`stac`, …).  Matching is
  case-insensitive so those alternatives are reachable; matching only the
  lowercased token (the previous frozen scan) left every uppercase-only
  alternative dead, silently landing ~196 `.S` sites in `misc` and
  undercounting `barriers`/`context_switch`/`page_table`/`stack`/`percpu`.
  When the `.S` table gained `clac`/`stac` (via the `CLAC`/`STAC`
  alternatives) the cross-surface check surfaced the lone inline `clac`
  (`kernel/arch/x86/include/asm/smap.h`) as an unclassified disagreement, so
  the inline `BARRIERS` set gained the lowercase forms to keep the mnemonic in
  one class across surfaces.
- Cross-surface check (`cross-surface-check.py`, regenerates
  `cross-surface.tsv` / `SUMMARY-cross-surface.md`, exits non-zero on an
  unclassified disagreement).  It compares the two corpora mnemonic by
  mnemonic (prefix-aware, so `lock`-prefixed arithmetic that both surfaces
  route to `atomics` is not a mismatch) and calls both rule tables on each
  bare mnemonic so `.S` rule members never written in a `.S` file are still
  compared.  Result: 0 unclassified; 14 legitimate differences (foreign=3,
  s_gap=4, inline_refine=7), each filed as `foreign` (non-x86 asm — `jbeq`,
  `jeq`, `msr`), `s_gap` (the frozen `.S` regex omits a size suffix the inline
  `_base_form` adds — `bswapl`, `cmovzl`, `movs`, `xchgb`) or `inline_refine`
  (inline is deliberately finer than `.S` — `rdtsc`/`rdtscp`/`rdpmc` -> `time`,
  `invlpg`/`invpcid` -> `page_table`, `xgetbv`/`xsetbv` -> `fpu_simd`).
  Operand-driven refinements the inline scanner applies and `.S` does not
  (`int $0x80` -> `syscall`, `mov` on `%cr3` -> `page_table`, on
  `%fs:`/`%gs:` -> `percpu`) are likewise not defects.
- Scope of the default scans is `kernel/arch/x86`; `include/generated` and
  other architectures are out of scope.  `--whole-tree` adds x86 asm outside
  `arch/x86` (still excluding other architectures and build output).
- The `--whole-tree` inline scan excludes other-ISA source dirs by testing
  every path component (the arch-name allowlist in `FOREIGN_DIRS`).  A
  component drop (`parts[:-1]`) let a foreign directory's own direct `.c/.h`
  files through while still pruning nested ones, inflating the x86 inline
  total by ~940 sites (`lib/raid/xor/alpha`, `lib/raid/xor/sparc`,
  `lib/raid/xor/s390`, `lib/raid6/loongarch`, ...); the `.S` scan's
  directory prune compared the child path directly and was unaffected.
  Other-ISA `.c/.h` files that live under *generic* directories — selected by
  `CONFIG_<other arch>` in the Makefiles (`lib/raid6/rvv.c` under
  CONFIG_RISCV_ISA_V, `loongarch_simd.c`, `drivers/perf/arm_v7_pmu.c`,
  `drivers/bus/arm-cci.c`, `drivers/clk/pxa/*`, `include/linux/arm-smccc.h`,
  `vmwgfx_msg_arm64.h`, sparc/pxa/xtensa drivers, ...) — escaped both prunes;
  later, whole-file other-ISA drivers whose *path* has no arch token
  (`atafb_utils.h` m68k/Atari, `mac_scsi.c`/`mac_esp.c` m68k/Mac,
  `ps3-lpm.c`, `net/iucv/iucv.c` s390, the `at91-*` resets, ...) were found
  still counted x86 by enumerating each such file's Kconfig `depends on`.
  All are tagged `foreign` per file (`NON_X86_FILES` + the libstub `<arch>`
  suffix list), the same split the `.S` scanner makes, so the layer-4 CPU
  surface is the `isa x86` subtotal.  Inline asm inside an x86-compiled
  *shared* file under `#ifdef CONFIG_<other arch>` is still x86: the scan is
  textual and does not evaluate `#ifdef`, as `SUMMARY-C.md` states.
  **Macro-bodied or register-allocation asm.**  The template is read *before*
  preprocessing, so an asm body whose whole template is a bare C macro that
  expands to an instruction string, or a `register … asm("…")` allocation,
  contributes nothing to the instruction stream.  The 35 arch/x86 `asm`
  statements whose template has no string literal split into: register
  bindings (`asm(__sys_reg1)` in `vdso/sys_call.h`, `_ASM_SP` in `asm.h`,
  `_ASM_BX` in `cpu/resctrl/pseudo_lock.c`), empty barriers
  (`hyperv/hv_crash.c`, `irq_stack.h`, `smap.h`, `xen/p2m.c`), and macro-only
  handles (`mshyperv.h` -> `CALL_NOSPEC`, `xen/hypercall.h` -> `__HYPERCALL`,
  `bug.h` -> `ins`).  Only ~6-8 `__HYPERCALL`/`CALL_NOSPEC` sites are residual
  real instructions (`ins` and the bindings are not instructions); each yields
  no site rather than a `misc` one.  Negligible against the 10 595-primitive
  x86 subtotal, but not a zero.
- The `--whole-tree` per-class tables are **not** x86-only: the `.S` table
  sums `foreign` (other-ISA firmware `.S`) + `gpu` (AMD/Intel `.S`), and the
  inline table sums `foreign` (other-ISA `.c/.h`) + `gpu` sites in
  `drivers/gpu/drm/{amd,i915,xe}`.  They stay in the table because
  `cross-surface-check.py` needs their mnemonics, and the x86 layer-4 surface
  is read off as the `isa x86` subtotal (the `.S` files table's `isa` column
  + `occurrences` column, and the inline ISA split line).
  The inline `NON_X86_DIRS` allowlist was unprefixed (`drivers/...`) while
  `isa_class` receives repo-relative paths, so it never matched: the split
  reported `gpu 0` and 20 `i915_memcpy.c` sites were counted x86.  Now
  prefixed, and with the per-file `foreign` tag above, the split is
  `x86 2823 / foreign 1902 / gpu 20`; `check.sh` re-imports the scanner's
  `isa_class` and asserts the file split equals these subtotals, so the split
  cannot silently drift.
- The scans read the **kernel working tree**: a concurrent uncommitted edit
  under `kernel/**/*.{c,h,S}` changes a deliverable with no a-asm change
  being due, so `check.sh` names that cause in its `FAIL drift:` line.  The
  committed deliverables track the committed `kernel` gitlink; committing a
  kernel source change requires regenerating them in the same step.
- The `.S` scan takes the mnemonic from the line's literal first token, so
  five lines whose instruction begins a cpp token-paste (`\ins\()l`,
  `\insc\()l` in `arch/x86/lib/atomic64_cx8_32.S`, `\call_insn` in
  `arch/x86/entry/entry.S`) are not counted.  Their pre-paste tokens
  (`ins`/`insc`/`call_insn`) are `misc`, and the post-paste forms would be
  too, so counting them changes no class total by more than a `misc` site.
  The scan is textual and does not run the C preprocessor.
- Relation to P's planner table: `experiments/p-planner/x86-asm-table.tsv`
  holds the live KOperation inline-asm *forms* and their lowering.  This lane
  is the inventory those forms are drawn from, split by `.S` vs inline.
  `form-coverage.py` regenerates `form-coverage.tsv` /
  `SUMMARY-form-coverage.md`, the mnemonic-level cross-reference: of the 481
  distinct inline-asm mnemonics in the inventory, 37 (993 of 4636 sites) are
  named by a table form and 444 are not; 8 of the table's 45 mnemonics lead
  no inline site (2 on the `.S` surface — `btsq`, `ud2` — and 6 on neither).
  Inline sites are the apples-to-apples
  coordinate — a whole `.S` routine is not a KOperation form.
