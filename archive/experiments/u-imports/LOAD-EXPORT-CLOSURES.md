# Private load-accounting exports — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_load_fold_active` | 1 | 1 | 1 | 1 |
| `get_avenrun` | 1 | 1 | 1 | 1 |
| `calc_load_n` | 1 | 1 | 1 | 1 |
| `calc_global_load_tick` | 1 | 1 | 1 | 0 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

The original Linux `2d3e88d9f` / LLVM18.1.3 bodies are linked together with
their complete source callee closure and original source data definitions.
The timer's direct call to averaging remains compiled. Folding, load export
and repetition-based averaging are leaf bodies in this LTO input; the power
helper is already inlined in the original `calc_load_n`. All six source
bodies occur in the actual loaded program's BTF, alongside the fixture.
Zero undefined object symbols or external source implementations remain.
The three new bodies have saved matching-image function addresses but do
not occur in the historical 1,012-function BusyBox trace. Their credit is
configured-image closure credit, not newly executed BusyBox code.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-load-export-closures-20261007.tar.gz (record)](../../history/data/u-load-export-closures-20261007.tar.gz.md), `results/u-load-export-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#load-export-closures).
