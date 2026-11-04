# Static-call discovery

Canonical BusyBox `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3. The read-only C++ LLVM/BTF pass discovers source target candidates; current compiler outcomes are in [STATUS.md](STATUS.md).

| Discovery result | Count | Open problem |
|---|---:|---|
| Static-call keys / recovered prototypes | 374 / 374 | Zero bindings have no unresolved value-flow obligation |
| Tracepoint bindings / call sites / source updates | 310 / 602 / 104 | Two unassociated updates remain global uncertainty |
| Contextual registration effects / exact destinations | 533 / 525 | Exact destination does not establish a closed effect ledger |

Mutable memory, parameter/memory flows, cycles and dynamic registration remain open. Tracepoint iterator/probe ABI mismatches remain explicit. Initializers and observed candidates are not exhaustive permitted target sets. This census establishes zero compiler admissions or KVM executions.

Raw: [results/sc-registration-effects-20261007.tar.gz](../../results/sc-registration-effects-20261007.tar.gz), member `sc-registration-effects-20261007/discovery.json`; it retains every key, candidate, field, source position and registration/update flow. The full explanation and key table remain in history.

[Full technical record and rounds](../../archive/history/2026-10-10-sc-static-calls-rounds.md#discovery).
