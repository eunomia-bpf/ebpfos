# Lane A — layer-4 assembly inventory (`experiments/a-asm`)

Outcome: a reproducible inventory of the x86 assembly surface that layer 4
(machine primitives from `docs/design.md`) has to cover, split by source form.

Two scans, both deterministic and self-reconciling:

| deliverable | script | surface |
|---|---|---|
| `s-files.tsv`, `s-directives.tsv`, `SUMMARY-S.md` | `scan-asm-files.py` | `.S/.s/.asm` files under `kernel/arch/x86` (148 files, 1809 distinct forms, 23279 form occurrences) |
| `inline-asm.tsv`, `inline-asm-summary.tsv`, `SUMMARY-C.md` | `scan-inline-asm.py` | inline asm in `.c/.h` under `kernel/arch/x86` (162 files, 936 distinct forms, 1440 instruction sites) |

Reproduce with `python3 experiments/a-asm/scan-asm-files.py` and
`python3 experiments/a-asm/scan-inline-asm.py`. Both assert
`sum(per-class) == sum(per-file) == grand total`; reruns are byte-identical.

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

## Notes and limits

- Classification is mnemonic-driven with a per-class rule table in each
  script; `misc` is the residual and is dominated by generic moves and
  directives (`movl`, `mov`, `.pushsection`, …), so the primitive subtotal is
  the meaningful layer-4 number, not the grand total.
- Scope is `kernel/arch/x86` only; other architectures and `include/generated`
  are out of scope.
- Relation to P's planner table: `experiments/p-planner/x86-asm-table.tsv`
  lists 302 distinct asm *forms* (223 mapped) for codegen; this lane is the
  full inventory those forms are drawn from, split by `.S` vs inline.
