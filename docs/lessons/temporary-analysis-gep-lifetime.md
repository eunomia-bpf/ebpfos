# A temporary analysis GEP died before its consumer

The loaded per-CPU operand change returned a footprint containing an owned,
unparented GEP. `field_write_table.cpp` copied its raw address out of an
`else if` initializer, then destroyed the footprint before inspecting that
address. The canonical SRCU body crashed in `getUnderlyingObject`.

The [focused analysis and CSVs](../../experiments/u-imports/percpu-operands-20261011.md)
cite `results/u-cpu-bindings-20261011/field-debug.log.gz`: AddressSanitizer
identifies the later consumer at `field_write_table.cpp:549`. Retaining the
owned GEP for the complete analysis iteration fixes the crash; the final
extract reports both original writes conservatively unresolved, without
adding field authority. The GEP never enters executable IR.

Returning only a raw pointer requires some longer-lived owner. An owned
footprint supports cached consumers too, but consumers that extract its raw
members must retain that ownership. This is host analysis evidence, not a
verifier admission or a pointer-lifetime proof for kernel objects.
