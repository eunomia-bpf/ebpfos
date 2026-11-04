# Private tick-to-load-accounting closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `calc_global_load_tick` | 1 | 1 | 1 | 1 |
| `do_timer` | 1 | 1 | 1 | 0 |
| `calc_global_load` | 1 | 1 | 1 | 0 |

All three original Linux `2d3e88d9f` / LLVM18.1.3 bodies stay in the loaded
program's BTF. The timer's direct call to the averaging body remains a
compiled call. The tick body is a leaf in this configuration
(`CONFIG_NO_HZ_COMMON=n`); its folded accounting helper is already in its
original LTO body. It occurs in the historical BusyBox trace (20 events).
No undefined object symbols or external source implementations remain.
There is no native function binding, substitution or kernel change.

The [design](../../archive/history/2026-10-10-kernel-writes-before-typed-control.md#locked-global-counter-update-pilot-design)
preceded the pilot. The C++ LLVM MC lifter recognizes one naturally aligned
32/64-bit LOCK ADD/SUB/OR/INC/DEC with identical memory operands, matching
integer element types, unused flags and the source's full memory clobber.
It emits one sequentially consistent atomic RMW with compiler barriers on
both sides. Unknown alignment, differing addresses/types, missing clobbers,
segments and multiple instructions stay unresolved. Flags needing a result
stay outside this locked rule. No function name or kernel-wrapper case is
present. Only LOCK ADD64 has a real-function guest proof in this round;
the other accepted numeric forms have host controls.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-load-tick-closures-20261007.tar.gz (record)](../../archive/history/data/u-load-tick-closures-20261007.tar.gz.md), `results/u-load-tick-closures-20261007`.

[Full technical record and rounds](../../archive/history/2026-10-10-u-imports-rounds.md#load-tick-closures).
