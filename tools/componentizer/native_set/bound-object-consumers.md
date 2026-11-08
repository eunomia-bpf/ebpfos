# Bound native objects at checked consumers

Normal BTF type recovery applies `forwardBoundObjectConsumers` to every
module. The same rule can be replayed on retained lowered input:

```sh
EBPFOS_TYPE_BTF=/path/to/matching/vmlinux opt-18 \
  -load-pass-plugin=types.so \
  -passes=ebpfos-btf-bound-object-consumers,verify input.bc -o output.bc
```

A native `.ksyms` global must describe its real mutable permanent allocation,
complete source/native layout and exact extent. A CPU address must come from
stock helper153/154 applied to the matching original whole-area template.
Constant member offsets must name the native consumer's exact embedded record.
Loaded pointers, scalar addresses, dynamic offsets, temporary allocations,
qualified or incompatible pointees and unsupported contracts stay unresolved.
The existing CPU NULL checks remain; no producer gains a non-null tag.

The existing native-member forwarder adds a compiled global-function boundary
with a checked nominal object argument. Every caller must satisfy that
contract, and the native call inside it retains its original prototype and
metadata. Function-level synchronization annotations keep their exact text,
formal names, types and positions; registration markers are not copied onto
compiled functions. Unknown annotations and argument projection refuse.
Identical generated consumers use ordinary ODR linkage, so separately compiled
units share their definitions when linked. Native calls remain native; the
compiler creates no kernel registration or
new operation. Source write declarations and loaded-pointer lifetimes stay
separate obligations.

The [scheduler class check](../../../archive/experiments/u-imports/bound-object-consumers-20261015/analysis.md)
records all15 members, five advances, two admissions and zero losses. Nine
forwarders add two BPF instruction slots each across the separate candidate
objects. Per-call timing and execution through existing callers are unmeasured.
