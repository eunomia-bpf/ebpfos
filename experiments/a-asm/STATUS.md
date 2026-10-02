# Lane A — layer-4 assembly inventory (`experiments/a-asm`)

Outcome: a reproducible inventory of the x86 assembly surface that layer 4
(machine primitives from `docs/design.md`) has to cover, split by source form
and — beyond the boot-time arch tree — by source tree.

Four scans, each deterministic and self-reconciling:

| deliverable | script | surface |
|---|---|---|
| `s-files.tsv`, `s-directives.tsv`, `SUMMARY-S.md` | `scan-asm-files.py` | `.S/.s/.asm` files under `kernel/arch/x86` (148 files, 1809 distinct forms, 23279 form occurrences) |
| `inline-asm.tsv`, `inline-asm-summary.tsv`, `SUMMARY-C.md` | `scan-inline-asm.py` | inline asm in `.c/.h` under `kernel/arch/x86` (162 files, 936 distinct forms, 1440 instruction sites) |
| `nonarch-s-files.tsv`, `nonarch-s-directives.tsv`, `SUMMARY-nonarch.md` | `scan-asm-files.py --whole-tree` | `.S/.s/.asm` under `kernel/` outside `arch/x86` (52 files, 1156 distinct forms, 12008 occurrences; ISA split x86 7114 / foreign 1375 / gpu 3519) |
| `nonarch-inline-asm.tsv`, `nonarch-inline-asm-summary.tsv`, `SUMMARY-nonarch-C.md` | `scan-inline-asm.py --whole-tree` | inline asm in kernel-image `.c/.h` outside `arch/x86` (149 files, 2405 distinct forms, 5687 sites) |

Reproduce with `python3 experiments/a-asm/scan-asm-files.py [--whole-tree]`
and `python3 experiments/a-asm/scan-inline-asm.py [--whole-tree]`.  Every scan
asserts `sum(per-class) == sum(per-file) == grand total`; the `--whole-tree`
runs leave the four committed arch deliverables byte-identical.

Scope of the `--whole-tree` runs: kernel-image source under `kernel/`
excluding `arch/` (so `arch/x86` is not double-counted), non-x86 source trees
(`lib/*/<arch>`, `drivers/.../<arch>`) and, for `.c/.h`, `tools/`/`samples/`
(not built into the image).  Other-ISA firmware `.S` (`foreign`) and AMD/Intel
GPU shader `.S` (`gpu`) are inventoried but split out of the CPU total.  C/H
files are scanned textually, so `#ifdef`-guarded other-ISA asm inside generic
files stays in that total as `misc`; the byte-exact x86-arch counts are the
committed `SUMMARY-S.md` / `SUMMARY-C.md`.

## Layer-4 primitive classes (both surfaces)

Contract classes first (entry/interrupt/context_switch/page_table/msr …),
totals summed over the `.S` and inline-asm scans:

| class | .S occurrences | inline sites | total |
|---|---:|---:|---:|
| entry | 2261 | 0 | 2261 |
| interrupt | 129 | 26 | 155 |
| context_switch | 124 | 90 | 214 |
| page_table | 2 | 4 | 6 |
| msr | 57 | 11 | 68 |
| atomics | 49 | 53 | 102 |
| barriers | 10 | 68 | 78 |
| percpu | 0 | 12 | 12 |
| fpu_simd | 5229 | 106 | 5335 |
| io_port | 4 | 11 | 15 |
| string_ops | 42 | 64 | 106 |
| syscall | 24 | 14 | 38 |
| time | 26 | 2 | 28 |
| crypto | 459 | 0 | 459 |
| **primitive subtotal** | **8416** | **461** | **8877** |
| stack | 1567 | — | 1567 |
| data_mov | 3113 | — | 3113 |
| alu | 2476 | — | 2476 |
| branch | 805 | — | 805 |
| misc | 6902 | 979 | 7881 |
| **grand total** | **23279** | **1440** | **24719** |

`percpu` appears only in C inline asm (`kernel/arch/x86/boot/boot.h`, 12
sites); `entry`/`crypto` appear only in `.S` (no C inline sites).

The table above is the `kernel/arch/x86` surface.  The `--whole-tree` scans add
the x86 asm outside it: `.S` 7114 x86 machine-code occurrences in 34 files
(`lib/crypto/x86` 20, `lib/crc/x86` 4 templates + 4 variants, plus generic
`.S`), on top of 1375 foreign and 3519 GPU occurrences; inline 5687 sites in
149 files (`drivers`, `lib`, `include`, ...).  Every non-arch class is
`SUMMARY-nonarch.md` / `SUMMARY-nonarch-C.md`.

## Notes and limits

- Classification is mnemonic-driven with a per-class rule table in each
  script; `misc` is the residual and is dominated by generic moves and
  directives (`movl`, `mov`, `.pushsection`, …), so the primitive subtotal is
  the meaningful layer-4 number, not the grand total.
- Scope of the default scans is `kernel/arch/x86`; `include/generated` and
  other architectures are out of scope.  `--whole-tree` adds x86 asm outside
  `arch/x86` (still excluding other architectures and build output).
- Relation to P's planner table: `experiments/p-planner/x86-asm-table.tsv`
  holds the live KOperation inline-asm *forms* and their lowering.  This lane
  is the inventory those forms are drawn from, split by `.S` vs inline.
  `form-coverage.py` regenerates `form-coverage.tsv` /
  `SUMMARY-form-coverage.md`, the mnemonic-level cross-reference: of the 508
  distinct inline-asm mnemonics in the inventory, 37 (1040 of 5511 sites) are
  named by a table form and 471 are not; 8 of the table's 45 mnemonics appear
  only inside multi-instruction forms.  Inline sites are the apples-to-apples
  coordinate — a whole `.S` routine is not a KOperation form.
