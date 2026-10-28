# Native C entries

A BTF function prototype does not by itself retain the native machine entry's
original C argument slots. LLVM can remove unused arguments from private
functions. Keep the selected whole-function native definitions callable with
their C ABI when compiling their original source.

Build the native frontend pass and inventory reader with:

```
python3 tools/compiler.py native-set build-native-contexts BUILD
```

`BUILD/native-abi-inventory POST_LTO.bc NATIVE_SET.def [IMAGE_BTF]` writes a JSON
inventory. Use the actual native image's post-LTO IR: Linux's LTO link can retain
it with `--save-temps=precodegen`. The inventory reports physical types, calling
conventions, source definitions and, optionally, BTF argument counts. Its
`source_register_layout` field is a limited scalar-register observation, not a
proof for aggregates, variadic functions or other native ABI forms.

Compile the native source with `-fpass-plugin=BUILD/native-retention.so` and:

```
export EBPFOS_NATIVE_SET=NATIVE_SET.def
export EBPFOS_NATIVE_OWNERS=INVENTORY.json
```

When the source tree moved, also set `EBPFOS_NATIVE_SOURCE_TREE` to its current
absolute root and `EBPFOS_NATIVE_REFERENCE_TREE` to the inventory's source root.
The pass compares each definition's file, line, name and compilation unit.
Header-local functions can have the same spelling in several C units; retaining
all of them would introduce ambiguous BTF function records.

The existing retained-address rule gives each selected original definition an
initialized, retained address. Native optimization consequently preserves its
C call interface. Source calls and definitions remain subject to ordinary
optimization. This emits no body adapter, per-assembly call, dispatcher or
executed check. Generated registration still uses the actual image's BTF and
live code; source retention grants no call permission or argument contract.

Metadata-only storage capture discards native frontend plugins and their
selection environment, then runs its declaration capture passes. It does not
compile native callable bodies.

The BPF compiler's strict native import and the kernel's argument and return
checks still apply. Record assembly failures as whole-function native
exceptions, and measure caller compilation and verifier admission separately.

Small C record results already occupy RAX when their fields have the x86
INTEGER class. The native import recognizes naturally aligned integer-only
records of one, two, four or eight bytes, including nested records and arrays.
It retains the logical BTF record and the frontend's existing integer result;
it creates no wrapper or argument conversion. Pointer fields, floating fields,
unaligned layouts, bitfields and additional type/field contracts remain outside
this compiler class. Record arguments and larger results need their own ABI
support.
Compiled BPF functions keep their existing scalar result descriptions; the
record recognition applies at native interfaces.

The verifier recognizes single-register INTEGER record results of kfuncs and
field-typed indirect calls on x86-64. R0 remains an unknown scalar: the record
does not grant pointer authority, boolean ranges or valid padding bits. The
existing LLVM integer result and x86 JIT call already implement this register
transfer. Compile coverage and verifier admission are separate measurements.
`python3 -m tools.eval scope-integer-record` runs the paired KVM fixture from a
config; `scope-integer-record-report` extracts compiler, frozen-list and tier
CSVs from the retained run.
