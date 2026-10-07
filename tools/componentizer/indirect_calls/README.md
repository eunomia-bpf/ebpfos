# Calls through source fields

The C++ analysis in `../static_calls/indirect_calls.h` shares the source BTF,
prototype and value-flow support of the static-call plugin. Build it with
`sh tools/componentizer/static_calls/build.sh OUTPUT.so`.

`ebpfos-indirect-discovery` records every non-assembly indirect LLVM call in
`EBPFOS_INDIRECT_OUT`, using `EBPFOS_STATIC_CALL_BTF` for source BTF. Fields
are nominal record/member pairs, including nested initializer leaves. Stores,
atomic assignments and direct callback arguments retain their source values.
The report checks each candidate's BTF prototype and call ABI separately from
body availability and completeness. Discovery preserves the module.

Unmapped pointer writes and memory intrinsics may change callback storage;
until their alias/span effects are resolved, nominal field sets remain open.
Unknown parameters, encoded addresses and incomplete registration effects
also remain open. No set becomes closed merely because its observed members
are finite. These obligations apply to tracepoint probe storage as well.

Compiler controls:

```sh
python3 tools/componentizer/indirect_calls/test.py --plugin OUTPUT.so \
  --out results/sc-indirect-controls
```

The synthetic fixture has two compatible ops methods, a singleton field,
NULL storage with a source guard, an unrelated field with the same prototype,
and a field written from an unresolved parameter. A separate erased-store
fixture checks that unknown writes do not create false closed sets.

[Canonical discovery](../../../experiments/sc-static-calls/INDIRECT.md).
