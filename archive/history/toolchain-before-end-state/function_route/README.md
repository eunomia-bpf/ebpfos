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

The older diagnostic `route_slot.cpp` connects scalar native entries to
`ebpfos_component_call_slot(slot, role, context, u32_result)` API. It reads the
argument-frame layout from binary BTF and supports integer arguments up to
64 bits and integer results up to 32 bits, or void. Pointer arguments and
wider results are explicit unsupported cases; this API cannot transport their
authority or full result. Product native bindings use `route_binding.cpp`
and S's full native typed lease described below.

`ebpfos-route-slot-program` consumes the native entry and emits a
`raw_tracepoint` context entry with the same export name. It decodes scalar
arguments, calls the unchanged source definition with its original calling
convention and returns its result bits. Keep `ebpfos_slot_license` in the
internalization public API list. Context-entry metadata retains the original
native contract; indirect dispatch recognizes it and reports faults separately
from successful negative function results. This legacy scalar diagnostic does
not establish the product's typed-lease fault integration. Product entries use
`route_publish.cpp` and the native lease interface below.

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


`route_publish.cpp` / `ebpfos-route-publish-entry` retain the native typed
export and add a separate stock fentry admission root, `ebpfos_program`.
The pass reads binary BTF with libbpf, verifies the logical argument word
layout against the actual LLVM ABI, decodes scalar, pointer and by-value
arguments, and directly calls the unchanged native export. Unsupported memory
ABIs and variadic layouts fail explicitly. The direct-global load entry returns
zero and discards the native result. Preserve `ebpfos_function_entry`,
`ebpfos_program` and `ebpfos_entry_license` during internalization. JSON
reports both the load entry and `typed_entry`; the latter is what the native
slot must call. The integration contract is in
[the runtime README](../../../runtime/README.md#native-typed-export-interface-i--s).

The admission root uses standard `fentry/<native symbol>` placement and its
typed export uses `.text`, where libbpf links BPF subprogram calls. No custom
section registration or object repair is needed. The export retains its
actual native argument and result types.

`test_route_publish.py` executes the emitted entries as host diagnostics and
reads the actual BPF object's binary BTF. Its tests cover a wide result,
void and pointer results, a by-value pair, native argument extension, and
retained BTF argument names. Host checks do not claim stock admission or KVM
execution.

`route_globals.cpp` / `ebpfos-native-globals` imports live native globals
through standard `.ksyms` declarations. Run it after machine/indirect lowering
and before constant-table lowering, internalization and final codegen, followed
by `globaldce`. Supply the instrumented runtime image with
`EBPFOS_ROUTE_RUNTIME_BTF`; without it the pass uses `EBPFOS_ROUTE_BTF`, then
`EBPFOS_TYPE_BTF`. Supply that image's symbol/address table with
`EBPFOS_NATIVE_ADDRESSES`. Actual storage uses typed `.ksyms` imports;
non-object ELF address symbols use the scalar binding described below. The
pass uses symbol membership to distinguish native storage from compiler-owned
maps, counters and constants. It discards copied native initializers and native
data section names, retains source debug types, emits extern debug records and
removes their stale definition records. Assembler/linker storage lacking
debug information is described from its LLVM storage type. An opaque pointer
without a source type fails explicitly. Available native BTF VAR storage
sizes are checked against LLVM. This repairs object opening; actual kernel
BTF resolution, authority and verification are still loader/verifier work.

Canonical and instrumented native image builds use
`scripts/pahole-globals.sh` to add upstream pahole's `global_var` feature to
normal Kbuild BTF flags. This supplies the VAR records needed by live typed
imports; an import without a matching VAR still fails normal resolution.
[Encoder and matching-image evidence](../../../experiments/i-indirect/GLOBAL-VAR-BTF.md)
records the metadata recovery and remaining verifier barriers.

Immutable integer scalars/arrays are retained as ordinary `.rodata` when
their addresses are used exclusively for nonvolatile, nonatomic integer
loads through GEP/bitcast operations. This uses LLVM use-def information:
there is no native storage or address identity to preserve on those uses.
Mutable storage, externally initialized data, escaping addresses and pointer
tables still become live imports. This fixes PELT's readonly table, which has
no BTF VAR in the kernel image, without copying mutable Linux state.

`test_route_globals.py` reproduces a missing-extern-BTF open failure and
checks that the corrected object opens with libbpf. It reads the emitted
binary BTF separately to check native globals retain their actual sizes and
extern linkage, including a source record containing a typed pointer.


`route_binding.cpp` / `ebpfos-route-native-binding` emits the native binding
inside normal Clang compilation (`EBPFOS_ROUTE_TYPED_NATIVE=1`, after the
entry plugin). It replaces direct and address-taken references with an
entry of the same actual native type, preserves the original body for counted
fallback, and calls a published typed export between L1 enter/exit services.
It carries no argument or result tuple. The opaque call size and service
prototypes come from binary BTF; the final native function ID uses normal
kernel `.BTF_ids` resolution. An exit requesting a bounded step repeats the
same typed call with the same lease. The five host tests exercise direct and
address-taken calls, wide/void/pointer/aggregate results, re-entry, separate
fault status and ordinary Clang plugin emission. The L1 lease API and the
compiler-produced entries have focused KVM evidence in the runtime README.

For diagnostics only, `EBPFOS_ROUTE_TYPED_ORACLE=1` emits a native oracle alias
for the untouched original body, including static functions. This is not a
rewritten implementation or a product entry. The four-vCPU PELT native-entry
differential is recorded in `archive/experiments/i-indirect/typed-entry/README.md`.

`EBPFOS_ROUTE_RUNTIME_BTF` optionally selects the bootstrap runtime image for
the opaque lease layout and service prototypes. `EBPFOS_ROUTE_BTF` continues
to supply source contracts; the published JSON `role` stays the source's BTF
FUNC identity in both native binding and admission compilation. The final
live native FUNC ID is resolved separately in `.BTF_ids`. When runtime BTF
provides `ebpfos_component_typed_enter_args`, the bridge passes a NULL-argument
mask and L1 checks it against the selected checked export's stock nullable
contract. Unsupported NULL arguments take counted pre-entry fallback. Older
runtime BTF retains the conservative non-null guard; prototype matching alone
does not grant NULL permission. See the runtime README for the lease's argument
and fault contracts.

Borrowed struct-pointer returns now select `typed-pointer-context` in
`ebpfos-route-publish-entry`. The native bridge keeps the original C prototype;
L1's checked root backend (`4a73cdb32`) marshals it under the same native lease.
The pass keeps the actual typed helper private as `ebpfos_typed_body`, emits a
one-entry PERCPU_ARRAY with a `kptr_untrusted` field of the complete native BTF
STRUCT type, stores the typed pointer/NULL and calls
`bpf_ebpfos_component_pointer_result(map, NULL)`. No pointer bits pass through
a scalar result service. Missing map storage faults before the body executes.
Non-struct pointer results remain an explicit publisher exclusion.

`route_result_types.h` reads binary BTF through libbpf to emit recursive type
graphs and annotations. The standard LLVM BPF local type-ID operand retains
the complete result STRUCT; ordinary pointer debug references can emit only
a FWD. Run `ebpfos-route-finalize-maps,verify` after the last internalization
and before BPF codegen. It exports initialized `.maps` definitions and moves
their retention from `llvm.used` to `llvm.compiler.used`: GNU-retained globals
otherwise receive separate same-name ELF sections that libbpf cannot relocate.
This is LLVM IR emission; no ELF or bytecode is repaired. Keep the module's
compile units when remapping local pointer helpers; cloning a CU through a
function-local typedef leaves it unlisted and LLVM drops the BTF.
The binary-BTF regression checks recursive identity, the type tag,
private helper linkage and extern service types, and opens the actual object
with libbpf. This host check is not verifier admission or execution evidence.

The unified recipe's final lowering step is:

```json
{"stage":"lower","plugins":["BUILD/route_publish.so"],
 "passes":"ebpfos-route-finalize-maps,verify"}
```

Native interfaces with more than five lowered arguments, or a `byval` record,
select `typed-native-context`. The native bridge still calls S's returned
entry with the real C prototype. Inside that lease, L1's stock BTF argument
marshaller executes the checked FENTRY root. The compiler folds the forwarding
wrapper with LLVM's inliner; its original body is a private callee eligible
for ordinary BPF argument packing. For native `byval`, the root copies the
actual argument bytes, including padding, from the native context into stack
storage and folds the original definition with the same LLVM inliner. No
native memory-passing call or packed helper is exported to L1.

Scalar results use `bpf_ebpfos_component_result(u64, NULL)`; pointer results
retain the checked kptr channel. The root returns zero; native results and
first-fault status remain separate. JSON uses an empty `typed_entry` in this
mode because publication selects the checked-root backend, not a private
helper. The shared `ebpfos.route.context.entries` table retains the original native
contract; the final validator checks that the executable root survives with
its context ABI. It does not require private packed calls to retain native
signatures. The native ABI was checked before emission and stays unchanged
in the separately compiled native binding.

`ebpfos-native-globals` distinguishes object imports from ELF address symbols.
An external unsized LLVM array backed by a global, zero-sized `STT_NOTYPE`
symbol in an allocated section of the matching executable image, with no BTF
VAR, binds to its exact scalar address. This requires an executable ELF input,
not detached BTF alone. The address table must agree with ELF.
Real objects, undefined symbols and mismatched images retain typed imports.
Loads and stores remain ordinary instructions: a scalar address grants no
BTF pointer authority. The stock verifier rejects a raw dereference.

`test_address_symbols.py --plugin PASS.so --work WORK` checks ELF distinctions
and LLVM operands. `test_address_symbols_kvm.py` accepts `--plugin`, `--checker`
(the host test's checker), matching `--image` / `--elf`, `--libbpf`, `--work`
and `--out`; it executes a bound address comparison and requires stock
rejection of a raw load. The diagnostic uses the shared KVM lock and 2 GiB.
