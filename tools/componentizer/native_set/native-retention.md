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
