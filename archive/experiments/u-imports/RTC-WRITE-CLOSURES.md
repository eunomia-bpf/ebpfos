# Private RTC constructor/consumer closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Three original canonical Linux `2d3e88d9f` / LLVM18.1.3 bodies compile,
pass the stock verifier and run together in a compiled private caller:

| Original body | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `rtc_time64_to_tm` | 1 | 1 | 1 |
| `rtc_tm_to_time64` | 1 | 1 | 1 |
| `rtc_valid_tm` | 1 | 1 | 1 |

The source graph has three definitions and no remaining callee, indirect or
assembly dependencies. LTO-inlined calendar helpers remain inside the bodies.
The existing C++ component linker follows their IR operands to retain the
original twelve-byte `rtc_days_in_month` initializer. The read-only C++ body
report now lists retained data definitions; ordinary LLVM extraction selects
those initializers and bodies. Python reads only these reports and orchestrates
the C++/LLVM tools. It produces no source, IR or object repair.

The write analysis records all nine complete four-byte `rtc_time` fields.
The existing arithmetic lifter reports `changed=4 unmapped=0`. Original
stores, validator branches, table accesses and signatures remain; no
per-function lowering or native effect service is introduced. The exact
source BTF declaration is 36 bytes. The caller owns that unpublished object,
constructs it through the original conversion export, then invokes the
original inverse conversion and validator on the same allocation.

Separate **four-vCPU native and eBPF KVM guests match 1,024 paired cases,
zero differences**. Cases exercise all twelve months, epoch zero/-1,
2000's leap-day boundary, the non-leap centuries 1900/2100, and the final
second of year 9999. Round trips and validation are checked, including eight
deliberately invalid field cases. Every calendar byte, guard, surrounding
padding and answer sentinel tail is retained in the comparison. The source
validator's table-index check remains in the admitted code.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-rtc-write-closures-20261007.tar.gz](../../results/u-rtc-write-closures-20261007.tar.gz), `results/u-rtc-write-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#rtc-write-closures).
