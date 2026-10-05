# Typed function entries

`route_entry.cpp` replaces the Python frame/stub generator with an LLVM module
pass. It emits the entry in the same module as its source definition, forwards
arguments directly, calls the original calling convention and returns the
original result. L1 supplies the bound slot and epoch lifetime; publication
must still use the stock verifier's typed function contract. Entry emission
and native ABI checks alone are not verifier admission or execution evidence.

The C-facing entry uses the real lowered native ABI. `route_native_abi.cpp`
reads binary BTF with libbpf and emits native **declarations only**, including
records, unions, bitfields, callbacks and qualifiers. The normal Clang frontend
lowers these into an ABI dictionary. No Linux function body is generated.
`route_entry.cpp` checks that dictionary against the actual source LLVM type.
It preserves native sign/zero extension on the entry and the source's ABI on
the internal call. IPO-changed argument counts, parameter types or results
are explicit failures, not guessed conversions. Run this pass before IPO in
Kbuild to preserve the original interface; the pinned post-LTO cohort also
reports functions whose original interface was already lost.

Build and invocation (LLVM 18 and matching libbpf):

```sh
tools/componentizer/function_route/build-compiler.sh .build/route-compiler
export EBPFOS_ROUTE_BTF=/path/to/matching/vmlinux
export EBPFOS_ROUTE_COHORT=/path/to/function-names.txt
export EBPFOS_ROUTE_NATIVE_DECLARATIONS=.build/route-compiler/native.c
opt -load-pass-plugin=.build/route-compiler/route_native_abi.so \
  -passes=ebpfos-route-native-abi -disable-output source.bc > declarations.json
clang -O2 -g -mno-sse -mno-sse2 -mno-mmx -mno-red-zone -fno-pic -fno-pie \
  -mcmodel=kernel -ffreestanding -fno-builtin -emit-llvm -c \
  .build/route-compiler/native.c -o .build/route-compiler/native.bc
export EBPFOS_ROUTE_NATIVE_ABI=.build/route-compiler/native.bc
export EBPFOS_ROUTE_SYMBOL=selected_source_function
unset EBPFOS_ROUTE_COHORT
opt -load-pass-plugin=.build/route-compiler/route_entry.so \
  -passes=ebpfos-route-entry,verify source.bc -o entry.bc > entry.json
```

A selected unit exports `ebpfos_function_entry`. A cohort invocation exports
`ebpfos_entry_<symbol SHA256 first 12 hex digits>` for each admitted compiler
ABI. `!ebpfos.route.entries` and the function's `!ebpfos.route.entry` record
version 1, entry/source symbols, native BTF FUNC/FUNC_PROTO IDs, source calling
convention, actual LLVM result/argument types and the source BTF name. The
entry's debug prototype and named parameters preserve its typed BTF contract.
Normal LLVM BPF lowering can still reject unsupported arguments or results. Private-call ABI packing preserves compiler-marked
native entries; it only changes private callee signatures. Run
`ebpfos-route-validate-entry` with this plugin after ABI lowering and before
codegen to check the surviving exports against the same native declaration
dictionary. This catches the observed aggregate-return and wide-argument
entry rewriting, including transformations that drop function metadata.
An unsupported native entry stays an explicit compiler/backend failure.


`route_contracts.cpp` is a **comparison diagnostic** for the deleted contract
recognizers. It reads LLVM use-def edges, instructions, attributes and CFG
and binary BTF. It does not alter the program. Legacy copy-in/field-writeback
policies are retired by the direct-entry architecture, not reintroduced by
this port. Python is used only to launch compilers, exercise tests and report
results. The host test checks real native calls, pointers, direct writes,
scalar extensions, pair returns and seven-argument signatures; it is not a
KVM or verifier test.

For emission during normal Kbuild compilation, supply the same BTF/ABI inputs,
set `EBPFOS_ROUTE_EMIT=1` and select symbols with `EBPFOS_ROUTE_COHORT`, then
add `-fpass-plugin=/absolute/path/route_entry.so` to Clang. The pass runs at the
start of the optimizer pipeline, before IPO can discard native parameters.
Unselected translation units are unchanged. The host test exercises this
normal Clang path as well as the explicit opt invocation.

`route_slot.cpp` connects scalar native entries to S's current
`ebpfos_component_call_slot(slot, role, context, u32_result)` API. It reads the
argument-frame layout from binary BTF and supports integer arguments up to
64 bits and integer results up to 32 bits, or void. Pointer arguments and
wider results are explicit unsupported cases; this API cannot transport their
authority or full result. The general native entry emitter still preserves
those interfaces for a future wider L1 entry.

`ebpfos-route-slot-program` consumes the native entry and emits a
`raw_tracepoint` context entry with the same export name. It decodes scalar
arguments, calls the unchanged source definition with its original calling
convention and returns its result bits. This is the actual published program
entry, rather than an attach-only probe. Keep `ebpfos_slot_license` in the
internalization public API list. Context-entry metadata retains the original
native contract; indirect dispatch recognizes it and reports faults separately
from successful negative function results. The separate fault service still
requires L1 integration for programs containing a possible dispatch miss.

`ebpfos-route-slot-native` emits the corresponding native bridge. It keeps the
logical function symbol at the bridge, rewrites direct and address-taken uses,
and retains the original Linux body as its fallback. The bridge loads its
stable slot, calls L1, returns the scalar result on success, or increments a
fallback counter and calls the original body on error. Publication and epoch
lifetime remain L1 responsibilities. Its JSON report names the binding and
compiled/fallback counters and supplies the role and context size. Nothing
caches a JIT address. Normal Kbuild emission uses both plugins, in this order:

```sh
export EBPFOS_ROUTE_EMIT=1 EBPFOS_ROUTE_SLOT_NATIVE=1
# Supply the same matching BTF, native ABI dictionary and selected cohort.
clang -fpass-plugin=/absolute/path/route_entry.so \
      -fpass-plugin=/absolute/path/route_slot.so ...
```

For differential tests only, `EBPFOS_ROUTE_SLOT_ORACLE=1` additionally emits
fixed `u32(const void *words)` probe/oracle functions from the actual LLVM
signature. The probe calls the native bridge and the oracle calls the original
body. These test adapters are compiler output, not handwritten per-shape
kernel stubs. `test_route_slot.py` exercises direct calls, address-taken calls,
normal Clang emission, scalar extension, fallback counting and dispatch faults
on the host; these diagnostics do not establish verifier admission or KVM
execution.

Emitted debug subprograms explicitly finalize their retained parameters in
the existing compile unit. LLVM's BTF backend reads that list for function
argument names; omitting it produced a real kernel `Invalid arg#1` BTF load
failure. The slot test reads the actual BPF object's BTF through libbpf to
check the generated context parameter, rather than inspecting IR text.
