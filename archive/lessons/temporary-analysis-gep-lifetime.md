# A temporary analysis GEP died before its consumer

The loaded per-CPU operand change returned a footprint containing an owned,
unparented GEP. `field_write_table.cpp` copied its raw address out of an
`else if` initializer, then destroyed the footprint before inspecting that
address. The canonical SRCU body crashed in `getUnderlyingObject`.

The [focused analysis and CSVs](../archive/experiments/u-imports/percpu-operands-20261011.md)
cite `results/u-cpu-bindings-20261011/field-debug.log.gz`: AddressSanitizer
identifies the later consumer at `field_write_table.cpp:549`. Retaining the
owned GEP for the complete analysis iteration fixes the crash; the final
extract reports both original writes conservatively unresolved, without
adding field authority. The GEP never enters executable IR.

Returning only a raw pointer requires some longer-lived owner. An owned
footprint supports cached consumers too, but consumers that extract its raw
members must retain that ownership. This is host analysis evidence, not a
verifier admission or a pointer-lifetime proof for kernel objects.

## Verification while scratch addresses are alive, 2026-10-15

The [SC writer-domain check/CSV](../archive/experiments/sc-static-calls/WRITER-DOMAINS-20261015.md)
activates these footprints with WK's matching descriptor BTF. Verifying while
`IndirectAnalysis` owns detached GEPs reports two references outside a basic
block in the SRCU readers. Destruction removes those scratch users; all 464
bodies then verify with their original operands. This is a diagnostic lifetime
error, not a product compiler or stock-verifier rejection. The earlier query
without the descriptor also overcounts unknown stores: existing rules resolve
64 to data and one to a scoped unknown, leaving627. Keep source BTF and the
actual descriptor as distinct inputs, and verify after scratch ownership ends.
Raw failed/corrected queries and compressed-cache replay are retained in
`results/sc-writer-origins-20261015/evidence.tar.gz`; no new admission/execution.
