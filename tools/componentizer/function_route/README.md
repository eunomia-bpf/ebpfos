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
