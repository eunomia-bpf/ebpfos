# Typed indirect dispatch

Repository rules and architecture: [AGENTS.md](../../../AGENTS.md),
[design.md](../../../docs/design.md). This is an opt-in compiler experiment.

`ebpfos-indirect-candidates` runs on the whole native LTO module, before
extraction. It records address-taken functions with the call site's exact LLVM
function type and calling convention. Opaque-pointer parameter types are a
conservative ABI match, not a C pointee-type proof. A typed struct GEP narrows
targets to initializer functions and constant function stores in that member.
An unknown pointer store keeps the entire signature set. Debug-variable types
also recover a first member whose zero-offset GEP disappeared; ambiguous types
retain the signature set. Null fields do not add candidates.

Metadata stores symbol names and source debug prototypes, so dead-code pruning
cannot remove the whole-program candidate inventory. `ebpfos-indirect-dispatch`
runs after callback specialization and ABI lowering, before the BPF backend.
Each surviving site becomes an equality chain against native addresses,
ordinary direct calls, and a result PHI. It uses a matching definition already
in the unit first, an `EBPFOS_COMPONENT_EXPORTS` binding next, and a declaration
through existing BTF imports otherwise. `U_BOUND_PAIRS` selects existing
`bpf_ebpfos_import_*` bindings. Raw `indirect_target` records distinguish compiled,
component-export and native-import edges; native-import edges remain donor
calls. No callback body is copied merely because its address appears in a table.

A miss calls stock `bpf_throw(-EFAULT)`, rather than returning a fabricated
callback value or emitting `callx`. Native function references, including
copied initializer pointers and address comparisons, preserve native identity;
direct call operands retain the BPF function definition.

`EBPFOS_NATIVE_ADDRESSES` is a two-column `symbol HEX_ADDRESS` table supplied by
the linker/runtime. ELF symbol addresses are valid only for a non-relocatable
image. A relocating deployment must supply its actual runtime addresses. A
missing target address is an explicit compiler failure. This experiment does
not implement a runtime resolver. Component exports use a two-column
`native_symbol export_symbol` table; their actual callable ABI must match.

Build and host diagnostic:

```sh
sh tools/componentizer/indirect/build.sh .build/i-indirect/indirect.so
python3 tools/componentizer/indirect/test.py --plugin .build/i-indirect/indirect.so
```

`run.py` adapts a committed whole-kernel census driver. It annotates the original
LTO once, retains ordinary preflight and compiler stages, and lowers each IR
codegen input before `llc`. `--canonical` checks the original image/IR against
the canonical BusyBox set; arguments after `--` go to the existing driver.
The adapter is experimental orchestration, not a new verifier or interpreter.

Host diagnostics do not establish verifier admission or live execution.
Canonical KVM results belong in `experiments/i-indirect/STATUS.md`. Arena
compat provides isolation, not verification. The current composed function
route does not turn a `bpf_throw` status into native fallback, and raw-tracepoint
providers do not currently have stock `bpf_throw` registered. Therefore this
pass cannot yet claim composed indirect-call takeover or fault rollback on
that route. Syscall load admission remains an independent measurement.
