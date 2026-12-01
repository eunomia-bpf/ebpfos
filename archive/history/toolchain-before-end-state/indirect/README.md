# Typed indirect dispatch

Repository rules and architecture: [CONTRIBUTING.md](../../../../CONTRIBUTING.md),
[design.md](../../../docs/design.md). This is an opt-in compiler experiment.

`ebpfos-indirect-candidates` runs on the whole native LTO module, before
extraction. It records address-taken functions with the call site's exact LLVM
function type and calling convention. Opaque-pointer parameter types are a
conservative ABI match, not a C pointee-type proof. A typed struct GEP narrows
targets to initializer functions and constant function stores in that member.
An unknown pointer store keeps the entire signature set. Debug-variable types
also recover a first member whose zero-offset GEP disappeared; ambiguous types
retain the signature set. Null fields do not add candidates.

Instrumenting the native runtime can renumber LTO-local symbols. The C++
`native-identity` tool resolves address-taken local LLVM definitions using
their source name, declaration file/line and compilation unit against the
live ELF's DWARF. A match must identify one ELF function entry; inline ranges,
missing origins and ambiguous origins supply no address. Header definitions
remain distinct by compilation unit. Relative source paths survive different
snapshot directories. Numeric suffixes and base names are never guessed.

`prepare_unified.py` freezes this tool with the compiler. Before extraction
or compilation, `unified_cohort.py` invokes it with `runtime_btf` (the live
vmlinux), or the canonical vmlinux when no separate runtime exists. Its output
supplies both the cut and dispatch address tables. Existing frozen recipes
can set `native_identity_tool` to the built executable. Standalone use:

```sh
sh tools/componentizer/indirect/build-native-identity.sh .build/i-indirect/native-identity
.build/i-indirect/native-identity LIVE-VMLINUX SOURCE.bc ADDRESSES.tsv RESOLVED.tsv
python3 tools/componentizer/indirect/test_native_identity.py --tool .build/i-indirect/native-identity
```

Static calls use the same dispatch. Whole-LTO discovery maps `__SCT__name` to
`__SCK__name`, collects its initial function and visible `__static_call_update`
targets or direct function-field stores, and follows constants, selects/PHIs,
typed table fields and direct caller arguments. An unresolved update retains
the matching-type universe. Calls read the key's current function rather than
copying its initial target. Direct `static_call_query()` function-field reads,
including comparisons and returned pointers, use the same live-key read.
When the read selects among resolvable keys, it reads the selected native
address and unions their installed target sets. An unresolved update to any
of those keys keeps the full matching-type set.
Call-instruction metadata preserves adapter inventories across extraction
without adding whole-LTO definitions or changing function numbering. Each site
carries the transitive adapter graph reachable from its candidates, avoiding
copies of unrelated catalogs and debug types. The
whole-module named inventory is supplementary; extraction need not preserve it.
When an ordinary callback candidate is itself a static trampoline, dispatch
generates a live-key adapter after extraction. Recursive candidate graphs remain
ordinary direct-call graphs and remain subject to stock verifier rejection.

Linux static-call keys need not be present as BTF variables. BPF dispatch reads
their first pointer-sized member with stock `bpf_probe_read_kernel` (helper 113),
using the supplied native key address. A read failure propagates the same fault
as a missed target. One eight-byte output slot per function is reused across
reads. Address references preserve native key identity, and unused key externs
are removed so they do not leave unresolved BTF imports. Host diagnostics use
an external volatile key load. Native target calls still use existing typed BTF
imports and the native-call counter; the key-read helper is not a target call.

Metadata stores symbol names and source debug prototypes, so dead-code pruning
cannot remove the whole-program candidate inventory. `ebpfos-indirect-dispatch`
runs before ABI packing by default (`--dispatch-stage pre-abi`), while source
signatures remain intact. Normal specialization and optimization run afterward.
`--dispatch-stage codegen` retains the separately measured earlier placement
after specialization and packing, with another packer run for the new fault ABI.
The before-ABI placement removes target-ABI mismatches. Its counter key uses one
stack slot per function, avoiding the artificial arena spill found in Step 3.
Each surviving site becomes an equality chain against native addresses,
ordinary direct calls, and a result PHI. It uses a matching definition already
in the unit first, an `EBPFOS_COMPONENT_EXPORTS` binding next, and a declaration
through existing BTF imports otherwise. `U_BOUND_PAIRS` selects existing
`bpf_ebpfos_import_*` bindings. Raw `indirect_target` records distinguish compiled,
component-export and native-import edges; native-import edges remain donor
calls. No callback body is copied merely because its address appears in a table.

A miss propagates `-EFAULT` separately from the source result. An affected
private function returns `{source result, status}`; every compiled caller checks
status before using the result or executing later effects. Existing ABI packing
lowers these private returns to caller frames. A compiler-marked native typed
entry preserves its original result type and calls the ordinary L1 kfunc
`void bpf_ebpfos_component_fault(s32 error)` before returning a zero placeholder
or void. L1 records the first fault separately in the active typed lease; its
exit reports failure independently of the native result, and the native bridge
takes counted fallback. The placeholder is never a successful result. The
implemented [native lease and fault interface](../../../runtime/README.md#native-typed-export-interface-i--s)
must be present in the matching runtime image; a missing service remains an
explicit BTF/import admission failure. Legacy integer-status BPF
entries still return the fault status directly. No made-up callback result
reaches the source continuation. ELF code sections such as `.init.text` are
private callees, not program entries. Native references, including copied initializer pointers
and address comparisons, preserve Linux pointer identity; direct call operands
retain the BPF function definition. Earlier effects are not rolled back.

Native-import branches increment the explicit private `i_native_calls` ARRAY
map with a 64-bit atomic add. Lookup reuses one four-byte key slot per function;
the synchronous helper consumes key zero before the next branch/site uses it. Compiled targets, bound component exports and
misses do not increment it. A failed counter lookup propagates the same fault.
Host diagnostics use an ordinary counter global.
The generated BPF counter descriptor is an exported loader map in the
specialization driver's public API list. `llvm.used` splits ELF `.maps`
sections, and `llvm.compiler.used` permits internalization; neither marker
implements this loader interface. ABI packing preserves each call's
calling convention and adds the argument-frame reads or result-frame writes
to the function's memory effects before subsequent optimization.
Assembly declarations without
source debug prototypes get scalar IR ABI metadata; pointer pointee types remain
unknown, and actual kernel BTF and the stock verifier still govern admission.
Aggregate native prototypes without debug metadata fail explicitly.

`EBPFOS_NATIVE_ADDRESSES` is a two-column `symbol HEX_ADDRESS` table supplied by
the linker/runtime, including both candidate functions and static-call key data
symbols. ELF symbol addresses are valid only when the running image
preserves its linked addresses (for example the canonical non-relocatable image).
A relocating deployment must supply its actual runtime addresses. A
missing target address is an explicit compiler failure. This experiment does
not implement a runtime resolver. Component exports use a two-column
`native_symbol export_symbol` table; their actual callable ABI must match.
An export is bound only when its provider definition is supplied in the IR
before dispatch (for example through the existing composition linker). An
unavailable provider retains the original candidate's counted native import;
a symbol mapping alone never becomes an uncounted kernel-symbol call.

Build and host diagnostic:

```sh
sh tools/componentizer/indirect/build.sh .build/i-indirect/indirect.so
python3 tools/componentizer/indirect/test.py --plugin .build/i-indirect/indirect.so \
  --abi-plugin .build/i-indirect/abi.so
```

`run.py` adapts a committed whole-kernel census driver. It annotates the original
LTO once and retains ordinary preflight and compiler stages. Its stage option
selects dispatch before packing or before the BPF backend. `--canonical` checks the original image/IR against
the canonical BusyBox set; arguments after `--` go to the existing driver.
In cut mode the adapter supplies its dispatcher to the cut driver, which lowers
discovered callbacks and one-target native imports together before ABI packing.
It avoids inserting a second dispatch pass into that stage.
The cut follows discovered callback and static-adapter target metadata when
an available target body has no native BTF contract. With the driver's
`--wide-abi-fallback`, it also retains available targets wider than five
arguments, including ordinary direct calls. Dispatch calls the retained body
as a compiled subprogram; the normal ABI passes pack its callers and callee
together. A declaration without a body still needs its real native provider.
These fallbacks retain the matching-type candidate universe and native address
comparisons. They do not remove unsupported candidates.

`--abi-debug-plugin PATH` runs `ebpfos-abi-debug` after packing and internalization. It names missing
defined-function parameters using their existing debug prototype and retains
those descriptions for LLVM's BTF emitter. This includes generated result
pointers. It preserves existing parameter names and never supplies a missing
type. Without valid names, the kernel rejects the function's BTF; libbpf can
discard that optional BTF even when the program itself loads.
It also makes defined-function BTF visibility agree with actual LLVM linkage:
internalized helpers are private and public entries remain global. Their bodies
and calls remain visible to the stock verifier.

```sh
clang++ -fPIC -shared tools/componentizer/abi_debug_pass.cpp \
  -o .build/i-indirect/abi-debug.so \
  $(llvm-config --cxxflags --ldflags --libs core passes transformutils) -Wl,-z,defs
python3 tools/componentizer/test_abi_debug.py \
  --plugin .build/i-indirect/abi-debug.so --abi-plugin .build/i-indirect/abi-fixed.so
python3 tools/componentizer/indirect/test_cut_callbacks.py \
  --splitter .build/i-indirect/split-current-next \
  --plugin .build/i-indirect/indirect-next.so --abi-plugin .build/i-indirect/abi-fixed.so
```

Function and map BTF linkage is emitted in LLVM. The retired Python BTF
post-processor is absent; frozen ELF objects are never repaired.
`archive/experiments/i-indirect/rerun.py` instead reuses a completed canonical control's
frozen compiler plugins, splitter and preflight exclusions. This avoids keeping
another complete LTO/build tree and permits a paired compiler-only comparison.
Its native addresses, KOperation IDs and bound-import pairs must match the image.
Both runners accept `--component-exports` for the same provider binding table.

`archive/experiments/i-indirect/fixture.c` checks a nested compiled caller, two compiled
callbacks, one actual native KOperation, native-call counting and missed-target
faults. `run-fixture-kvm.sh IMAGE OBJECT OUTPUT` loads and executes it in four-vCPU
KVM. Its two compiled callback identity constants (`0x1000`, `0x2000`) are
synthetic diagnostic values. The native KOperation comparison uses the supplied
image's real linker address; the guest boots with `nokaslr`. Compile it with
candidate discovery, change the module triple to BPF, then run dispatch and the
two ABI packing passes before `llc -mtriple=bpf -mcpu=v3`. A syscall-test-run
capable image is required for fixture execution.
Building the fixture with `-DI_STATIC_KEY` and running it with
`I_STATIC_KEY_RUN=1` also reads the real Linux `pv_steal_clock` key. Its current
native target is outside the diagnostic's three candidates, so this case must
fault without calling a target or writing its result. The diagnostic initializer
is removed by candidate discovery; it does not install a kernel target.
Add `-DI_STATIC_QUERY` to exercise the direct query path instead of `__SCT__`.
`-DI_STATIC_QUERY_ONLY` with `I_STATIC_QUERY_ONLY_RUN=1` checks the current key
pointer itself: the preserved KVM fixture image installs `kvm_steal_clock`,
and the runner checks that updated target rather than the native boot default.

`-DI_STATIC_KERNEL_TARGET` with `I_STATIC_KERNEL_TARGET_RUN=1` adds a callback
through the real address of `native_steal_clock`. Supply that body by compiling
the original scheduler C translation unit, extracting it with LLVM's generic
`llvm-extract --func=native_steal_clock --recursive`, and linking the resulting
provider through `tools/componentizer/compose`. The fixture must use the
provider's target/layout and module flags (`-fshort-wchar -funsigned-char
-fno-PIE` in the recorded diagnostic). The seventh case executes its compiled
BPF body with zero native target calls. The real key still selects the updated
KVM target outside this fixture's candidate set and takes the fault path. No
kernel source is edited and no kernel key is changed. This diagnostic is
separate from the canonical matching-image LTO census.

Host diagnostics do not establish verifier admission or live execution.
Canonical KVM results belong in `archive/experiments/i-indirect/STATUS.md`. Arena
compat provides isolation, not verification. Typed entries carry the first
fault through L1 independently of the native result; dispatch unwinds before
caller continuation effects. The agreed native entry and fault interface is
in [runtime/README.md](../../../runtime/README.md). Source effects before a
fault are not rolled back. The stock-verifier census and focused diagnostic
execution remain separate from full-cohort composed BusyBox measurements.

`module_asm.cpp` runs after whole-program candidate discovery and before the
native cut. LLVM MC assembles the module's assembly and decodes complete,
executable ELF function extents. A C `void(void)` declaration whose first
instruction is RET64 gets the corresponding LLVM return effect; only
unreachable INT3 padding may follow. Unsized symbols, relocations, other
instructions, other ABIs and static-call trampoline entries remain unchanged.
Trampolines continue reading their live keys. No candidate is removed and no
native body is hand-written. Run `test-module-asm.py --work <directory>` for
the LLVM AST and native host diagnostics; these do not claim KVM admission.

Emitted bodies get distinct definition debug metadata and their actual IR
`void(void)` prototype, so LLVM verification and BTF describe the real return.
The host suite includes a genuine Clang C declaration with debug information.
To load and execute that compiler-produced object using the stock verifier
and JIT on a syscall-test-run capable image:

```sh
sh tools/componentizer/indirect/test-module-asm-kvm.sh IMAGE WORK/return.o LIBBPF.a GUEST-WORK RAW-RESULTS
```

Fixture execution is diagnostic; the canonical BusyBox composition count is
measured separately with its matching image and exact accepted objects.

The BTF type pass runs again after dispatch. Dead-code elimination can remove
an unused native declaration even when candidate instruction metadata keeps
its original source prototype. Recreating that declaration restores the
original prototype, which may contain a forward-only pointee. Post-dispatch
`ebpfos-btf-types` completes it from the matching native FUNC before LLVM
emits BTF. A function-level `bpf_kfunc` registration marker does not change
the C signature; parameter/contract annotations and incompatible LLVM ABIs
still prevent unsupported recovery. This changes type descriptions only;
ordinary pointer operations and stock call checks remain visible.

The integration regression covers discovery, early BTF recovery, declaration
pruning, native dispatch reconstruction, late recovery and BPF emission:

```sh
python3 tools/componentizer/indirect/test_typed_imports.py \
  --indirect-plugin .build/i-indirect/indirect.so \
  --btf-plugin .build/i-indirect/btf-types.so
```

Plain and registered imports acquire the complete outer record. Unknown
contracts and wrong ABIs retain their original descriptions. Executable
sections and the native BTF input remain unchanged; repeated recovery is
idempotent. This host regression is not verifier or composition evidence.
