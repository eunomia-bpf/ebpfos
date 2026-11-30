# Foreign object handles

`foreign_handle_pass.cpp` is the shared IR lowering step for a component's
non-owned object boundary. It accepts an explicit tab-separated contract in
`EBPFOS_FOREIGN_CONTRACT` and runs as `ebpfos-foreign-handles` in `opt`.
The ownership planner supplies root arguments; the contract binds each
foreign field, indexed object, and imported call to a typed L1 effect symbol.
The pass propagates handle origin through local aliases and direct helper
calls. It reports every unmapped crossing kind before changing IR.

Rows are `root function argument_index class`, `field class field_name
read|write|subobject effect [foreign]`, `index class effect`, and `call
imported_symbol effect [foreign]`. A foreign pointer is represented as an
opaque 64-bit handle. `subobject` returns a handle for an embedded record;
`index` returns a handle for one array element. `foreign` on a call means
its pointer return is another foreign object. Field names come from DWARF,
and LLVM struct layout supplies the matching field index. The effect
implementation must validate scope, lifetime, and access for its kind.

This pass is intentionally strict about unknown fields, indices, calls,
aggregates, and intrinsics. It does not infer a safe effect from a C cast or
turn a native address into an arena pointer. Run it before general
optimization, while source record types and imports remain visible. The
current scalar field ABI is `u64 effect(u64 handle)` for reads and
`u64 effect(u64 handle, u64 value)` for writes. Calls retain scalar and local
pointer arguments; foreign pointer arguments become `u64` handles.
An effect contract must agree with its kernel BTF signature before loading.

`sh tools/componentizer/tests/run-foreign-handles.sh results/<run>` checks
pointer chains, embedded records, indexed objects, call effects, and
fail-closed rejection when a field rule is absent. The brd boundary audit
in `results/m1-20261001/brd-foreign-audit2.log` lists the unresolved kinds
from the unchanged `brd.c` IR. This is a lowering rule, not a verifier bypass:
compat components still require stock verifier admission, and their arena
provides isolation rather than verification.

The unchanged `veth_xmit` plain path also compiles through this pass and M2's
typed network effects (`archive/history/retired-experiments/modules/net/build-veth-source-provider.sh`;
M1 regression raw: `results/m1-20261001/veth-regression/`). Brd's initial
contract audit reports 30 unresolved kinds; no brd provider is admitted yet.
