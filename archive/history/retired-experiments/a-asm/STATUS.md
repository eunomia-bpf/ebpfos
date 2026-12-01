# Workstream A — layer-4 assembly inventory (`archive/history/retired-experiments/a-asm`)

Outcome: a reproducible inventory of the x86 assembly surface that layer 4
(machine primitives from `docs/design.md`) has to cover, split by source form
and — beyond the boot-time arch tree — by source tree.

Four scans, each deterministic and self-reconciling:

| deliverable | script | surface |
|---|---|---|
| `s-files.tsv`, `s-directives.tsv`, `SUMMARY-S.md` | `scan-asm-files.py` | `.S/.s/.asm` files under `kernel/arch/x86` (148 files, 1809 distinct forms, 23279 form occurrences) |
| `inline-asm.tsv`, `inline-asm-summary.tsv`, `SUMMARY-C.md` | `scan-inline-asm.py` | inline asm in `.c/.h` under `kernel/arch/x86` (162 files, 936 distinct forms, 1440 instruction sites) |
| `nonarch-s-files.tsv`, `nonarch-s-directives.tsv`, `SUMMARY-nonarch.md` | `scan-asm-files.py --whole-tree` | `.S/.s/.asm` under `kernel/` outside `arch/x86` (52 files, 1156 distinct forms, 12008 occurrences; ISA split x86 7051 / foreign 1438 / gpu 3519) |
| `nonarch-inline-asm.tsv`, `nonarch-inline-asm-summary.tsv`, `SUMMARY-nonarch-C.md` | `scan-inline-asm.py --whole-tree` | inline asm in kernel-image `.c/.h` outside `arch/x86` (132 files, 2035 distinct forms, 4756 sites; ISA split x86 2834 / foreign 1902 / gpu 20) |

## Layer-4 primitive classes (all four scans)

Totals per class across the whole x86 assembly surface: `.S` occurrences for
arch and non-arch, inline sites for arch and non-arch, then the sum.

| class | .S arch | .S non-arch | inline arch | inline non-arch | total |
|---|---:|---:|---:|---:|---:|
| entry | 1109 | 90 | 58 | 12 | 1269 |
| interrupt | 129 | 0 | 32 | 14 | 175 |
| context_switch | 110 | 53 | 19 | 22 | 204 |
| page_table | 12 | 0 | 4 | 3 | 19 |
| msr | 57 | 0 | 22 | 1 | 80 |
| atomics | 49 | 2 | 59 | 2 | 112 |
| barriers | 113 | 0 | 68 | 90 | 271 |
| percpu | 1 | 0 | 12 | 0 | 13 |
| fpu_simd | 5229 | 2505 | 121 | 1607 | 9462 |
| io_port | 4 | 0 | 7 | 9 | 20 |
| string_ops | 42 | 11 | 64 | 0 | 117 |
| syscall | 24 | 0 | 14 | 0 | 38 |
| time | 26 | 0 | 2 | 1 | 29 |
| crypto | 459 | 44 | 0 | 0 | 503 |
| alu | 2476 | 1351 | 273 | 580 | 4680 |
| **primitive subtotal** | **9840** | **4056** | **755** | **2341** | **16992** |
| stack | 1303 | 104 | 92 | 43 | 1542 |
| data_mov | 3113 | 563 | 321 | 398 | 4395 |
| branch | 805 | 198 | 61 | 35 | 1099 |
| directive | 3041 | 1561 | 108 | 339 | 5049 |
| metadata | 1467 | 105 | — | — | 1572 |
| misc | 3710 | 5421 | 103 | 1600 | 10834 |
| **grand total** | **23279** | **12008** | **1440** | **4756** | **41483** |

The `primitive subtotal` is the layer-4 CPU number, not the grand total; the
four scans, the cross-surface check and `check.sh` all reconcile per class.

## State and open limits

- **Primitive subtotal**: `.S` arch 9840 + inline arch 755 + `.S` non-arch x86
  7051 + inline non-arch x86 2834 → the x86 layer-4 surface. Every scan asserts
  `sum(per-class) == sum(per-file) == grand total`.
- `cross-surface.tsv`: **0 unclassified** mnemonics, 14 enumerated legitimate
  differences (foreign 3, s_gap 4, inline_refine 7). `check.sh` prints
  `A_ASM_CHECK_PASS`; a concurrent uncommitted kernel edit fails it as
  `FAIL drift:` — regenerate the deliverables in the same step as any kernel
  gitlink bump.
- Residual macro-bodied/register-allocation asm yields no site rather than a
  `misc` site: ~6-8 real instructions, negligible against the 10 595-site x86
  subtotal. The scan is textual (no C preprocessor; `#ifdef`-guarded other-ISA
  asm in generic files stays `misc`).
- Relation to P's planner table (`archive/experiments/p-planner/x86-asm-table.tsv`): of
  481 distinct inline mnemonics, **37 (993 of 4636 sites)** are named by a
  table form and 444 are not; 8 of the table's 45 mnemonics lead no inline
  site. Inline sites are the apples-to-apples coordinate — a whole `.S` routine
  is not a KOperation form.

## Notes and limits

Method, every per-class rule-table decision, the cross-surface legitimate
cases and the timer/foreign-directory accounting are in the linked history
file. reproduce with
`python3 archive/history/retired-experiments/a-asm/scan-asm-files.py [--whole-tree]`,
`python3 archive/history/retired-experiments/a-asm/scan-inline-asm.py [--whole-tree]`, and
`archive/history/retired-experiments/a-asm/check.sh`.

- [Full method, class rules and limits](../../2026-10-11-workstream-a-layer4-assembly-catalog.md)
- `SUMMARY-S.md`, `SUMMARY-C.md`, `SUMMARY-nonarch.md`, `SUMMARY-nonarch-C.md`
- `SUMMARY-cross-surface.md`, `SUMMARY-form-coverage.md`
