# Code map

This page describes code structure. Work assignments are in [implementation.md](implementation.md); the architecture is in [design/README.md](design/README.md).

The compiler exposes one driver; evaluation exposes one command with subcommands; the linker exposes one library and command on libbpf; experiments call those libraries.

The data flow is: configured Linux source → compiler driver and LLVM passes → component objects → libbpf load and upstream verifier/JIT → live entry link or AOT image. Evaluation calls these same modules, boots through the guest package and compares workload outputs.

The standing TEST agent selects affected checks from this mapping. Exact test
names and the shared `function_check` marker are in [testing.md](testing.md).

| Needed function | Modules whose changes affect its function check |
|---|---|
| Compile per rung | `tools/compiler.py`, `tools/componentizer/driver.py`, `tools/componentizer/whole_kernel/compile_source.py`, source extraction and lowering passes, `runtime/link/pipeline.py` |
| Verification | Upstream verifier/JIT and libbpf in `kernel/`, source contract passes in `tools/componentizer/scope/`, `runtime/link/context_contract.py`, component preparation |
| AOT boot per rung | `tools/aot/build.py`, `tools/aot/rung.py`, rung configuration files, `tools/eval/whole_image/image_workloads.py`, `tools/kvm_guest/` |
| Full-configuration AOT link and boot | `tools/aot/build.py`, `tools/aot/link.py`, `tools/aot/ld.py`, `tools/aot/place_sections.py`, `tools/aot/native_sections.py`, source section metadata and the normal Kbuild link |
| Runtime path | `runtime/link/image.py`, `runtime/link/pipeline.py`, the shared runtime component library, upstream entry-replacement links |
| Live replacement and rollback | `runtime/link/components.py`, the shared runtime component library, epoch and migration modules, upstream publication/restoration and code retirement |
| Per-scope versions | `tools/componentizer/binding_domains.cpp`, binding discovery, `runtime/link/` binding clients, upstream rule/view mappings and object/task binding points |
| Performance baseline | `tools/eval/whole_image/image_workloads.py`, guest workload timing and low-level workload controls, `tools/kvm_guest/` |

The per-file [inventory](../experiments/onecode/modules.csv) also records interfaces, direct static callers and duplicate candidates. Tables include source files, headers, scripts, test controls, registries and fixtures under tools/, runtime/, kernel/kernel/ebpfos/ and tests/, plus the root test/build entry points. Generated headers and fixture copies are labelled as inputs. A shared include or a distinct analysis stage is not itself a duplicate implementation. Static caller discovery does not establish that a retained command is still used.

Each area has a short description followed by its module table. Tables are collapsed to keep the relationships visible.

## Shared commands and checks

The root Makefile runs pytest and LLVM lit; conftest.py supplies common test discovery and build inputs. Build commands use `make LANE=<lane>` for `/workspaces/<lane>-inputs/build`; IMAGE is the default producer. `BUILD_ROOT`, `KERNEL_OUT`, `KERNEL_IMAGE`, `LIBBPF_OUT` and `BPFTOOL_OUT` accept supplied paths. Both kernel recipes reuse an existing configuration; only a fresh output initializes the base configuration. Consumers can use the producer's `KERNEL_IMAGE` directly for guest tests. The compiler, runtime and evaluation commands below each dispatch to their existing libraries.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| Makefile | [Makefile](../Makefile) | Route builds through a lane input directory and run shared checks. |
| test_build_scripts.py | [tests/test_build_scripts.py](../tests/test_build_scripts.py) | Exercise build output routing and configuration reuse with GNU make and Linux's merge script, including KVM shell controls. |
| conftest.py | [conftest.py](../conftest.py) | Shared discovery and options for host and real guest tests. |
| pytest.ini | [pytest.ini](../pytest.ini) | Configure pytest discovery, import mode and real-guest test markers. |
| compiler.py | [tools/compiler.py](../tools/compiler.py) | Expose the single compiler command and delegate to the area registry. |
| rt.py | [tools/rt.py](../tools/rt.py) | Expose runtime component, source-build, import and compatibility commands. |

</details>

## Compiler shared types and driver

tools/compiler.py enters componentizer/driver.py. Each area registers its commands in commands.json; shell recipes build the C++ tools and LLVM plugins. Shared headers describe source identities, types, storage and ABI facts so area tools can use the same definitions.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| BTF-TYPES.md | [tools/componentizer/BTF-TYPES.md](../tools/componentizer/BTF-TYPES.md) | Documentation: Matching-image BTF recovery |
| README.md | [tools/componentizer/README.md](../tools/componentizer/README.md) | Documentation: Compiler |
| array_storage_segments.h | [tools/componentizer/array_storage_segments.h](../tools/componentizer/array_storage_segments.h) | Shared array storage segments definitions for componentizer. |
| binding_domains.cpp | [tools/componentizer/binding_domains.cpp](../tools/componentizer/binding_domains.cpp), [binding_domains.h](../tools/componentizer/binding_domains.h) | Define source context classes once for all consumers. Resolve shared source callees and immutable typed callback cells at dispatch points; close conservative contexts over shared inventories without named root classes. Preserve recorded kind/sleepability pairs through the same closure. |
| btf_container_pass.cpp | [tools/componentizer/btf_container_pass.cpp](../tools/componentizer/btf_container_pass.cpp) | Analyze enclosing-record read addresses without manufacturing authority. |
| btf_debug_types.h | [tools/componentizer/btf_debug_types.h](../tools/componentizer/btf_debug_types.h) | Import native BTF into ordinary LLVM DI nodes, preserving record and typedef ABI alignment annotations through BTF re-emission. |
| btf_context.h | [kernel/include/linux/btf_context.h](../kernel/include/linux/btf_context.h) | Decode source BTF context operations and sharing mode once for compiler readers and kernel cold entry compatibility; no capability or implementation proof is granted. |
| btf_image.h | Source BTF lookup and shared fixed/ellipsis prototype decoding for compiler analyses; no runtime binding. | Source BTF lookup for compiler analyses. This creates no runtime binding. |
| btf_image_types.h | [tools/componentizer/btf_image_types.h](../tools/componentizer/btf_image_types.h) | Shared source BTF/debug matching. Keep source scalar-tail facts independent of fixed-pointer roles; these descriptions confer no verifier provenance, bounds, ownership, or call permission. |
| btf_object_layout.h | [tools/componentizer/btf_object_layout.h](../tools/componentizer/btf_object_layout.h) | Shared btf object layout definitions for componentizer. |
| btf_storage_types.h | [tools/componentizer/btf_storage_types.h](../tools/componentizer/btf_storage_types.h) | Internal helpers for the LLVM matching-image BTF analysis. Check only a physical union's byte tail. Pointer fields before the tail remain represented by the selected native alternative; no alternative may hide a pointer in the byte array... |
| btf_type_pass.cpp | [tools/componentizer/btf_type_pass.cpp](../tools/componentizer/btf_type_pass.cpp) | Recover source type descriptions from matching-image BTF. These descriptions are not verifier provenance, allocation bounds, ownership or pointer trust. |
| build-btf-container.sh | [tools/componentizer/build-btf-container.sh](../tools/componentizer/build-btf-container.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-btf-types.sh | [tools/componentizer/build-btf-types.sh](../tools/componentizer/build-btf-types.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-source-return-types.sh | [tools/componentizer/build-source-return-types.sh](../tools/componentizer/build-source-return-types.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| compiler_functions.h | [tools/componentizer/compiler_functions.h](../tools/componentizer/compiler_functions.h) | Shared compiler functions definitions for componentizer. |
| debug_linkage.h | [tools/componentizer/debug_linkage.h](../tools/componentizer/debug_linkage.h) | Keep emitted BTF callable visibility consistent with LLVM internalization. |
| discarded_result_abi.h | [tools/componentizer/discarded_result_abi.h](../tools/componentizer/discarded_result_abi.h) | Shared discarded result abi definitions for componentizer. |
| driver.py | [tools/componentizer/driver.py](../tools/componentizer/driver.py) | Dispatch compiler operations to their existing Python, shell or binary implementation. |
| linker_data_aliases.h | [tools/componentizer/linker_data_aliases.h](../tools/componentizer/linker_data_aliases.h) | Shared linker data aliases definitions for componentizer. |
| native_constant_formals.h | [tools/componentizer/native_constant_formals.h](../tools/componentizer/native_constant_formals.h) | Shared native constant formals definitions for componentizer. |
| native_import_names.h | [tools/componentizer/native_import_names.h](../tools/componentizer/native_import_names.h) | Choose import names without collisions and preserve exact native targets and existing BTF flavors across eBPF imports and carried assembly operands. |
| native_linkage_metadata.h | [tools/componentizer/native_linkage_metadata.h](../tools/componentizer/native_linkage_metadata.h) | Shared native linkage metadata definitions for componentizer. |
| native_sections.h | [tools/componentizer/native_sections.h](../tools/componentizer/native_sections.h) | Shared native sections definitions for componentizer. |
| operations_owners.cpp | [tools/componentizer/operations_owners.cpp](../tools/componentizer/operations_owners.cpp) | Shared immutable table objects keep their address. Entry binding is local to that object only when no other owner or caller can reach the function. |
| operations_tables.cpp | [tools/componentizer/operations_tables.cpp](../tools/componentizer/operations_tables.cpp) | Derive callback paths and physical bit offsets through shared source types, including integer union initializers and allocated flexible tails; retain storage and optional table-copy analysis. |
| program_storage.h | [tools/componentizer/program_storage.h](../tools/componentizer/program_storage.h) | Shared program storage definitions for componentizer. |
| scalar_storage_expression.h | [tools/componentizer/scalar_storage_expression.h](../tools/componentizer/scalar_storage_expression.h) | Shared scalar storage expression definitions for componentizer. |
| side_storage.h | [tools/componentizer/side_storage.h](../tools/componentizer/side_storage.h) | Shared side storage definitions for componentizer. |
| source_identity.h | [tools/componentizer/source_identity.h](../tools/componentizer/source_identity.h) | Shared source identity definitions for componentizer. |
| source_return_types.cpp | [tools/componentizer/source_return_types.cpp](../tools/componentizer/source_return_types.cpp) | Implement source return types in componentizer. |
| source_return_types.h | [tools/componentizer/source_return_types.h](../tools/componentizer/source_return_types.h) | Carry the source return view before ordinary inlining erases the C cast. |
| variadic_abi.h | [tools/componentizer/variadic_abi.h](../tools/componentizer/variadic_abi.h) | Shared variadic abi definitions for componentizer. |

</details>

## Compiler: abi

Describe original source argument and result layouts for the compiler ABI. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| abi_debug_pass.cpp | [tools/componentizer/abi/abi_debug_pass.cpp](../tools/componentizer/abi/abi_debug_pass.cpp) | Describe generated ABI parameters so LLVM emits valid defined-function BTF. |
| native_pointer_results.h | [tools/componentizer/abi/native_pointer_results.h](../tools/componentizer/abi/native_pointer_results.h) | Shared native pointer results definitions for abi. |

</details>

## Compiler: btf

Read BTF, derive binding/type descriptions and supply the shared type model to compiler and runtime tools. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| binding_points.cpp | [tools/componentizer/btf/binding_points.cpp](../tools/componentizer/btf/binding_points.cpp) | Discover every BTF/source entry and callback/operations-pointer shape through the shared inventory; discovery grants no execution context. |
| source_bindings.h | [tools/componentizer/btf/source_bindings.h](../tools/componentizer/btf/source_bindings.h) | Shared BTF/source entry merge and callback geometry; incomplete and GNU zero-length views use concrete allocation tails, with fixed and embedded bounds preserved. |
| btf_c_enums.h | [tools/componentizer/btf/btf_c_enums.h](../tools/componentizer/btf/btf_c_enums.h) | Shared btf c enums definitions for btf. |
| btf_c_layouts.h | [tools/componentizer/btf/btf_c_layouts.h](../tools/componentizer/btf/btf_c_layouts.h) | Shared btf c layouts definitions for btf. |
| btf_header.c | [tools/componentizer/btf/btf_header.c](../tools/componentizer/btf/btf_header.c) | Emit the actual prototype's type closure through libbpf, without C parsing. |
| btf_model.cpp | [tools/componentizer/btf/btf_model.cpp](../tools/componentizer/btf/btf_model.cpp) | Read libbpf BTF and provide the shared type, layout, canonical JSON and digest model. |
| btf_model.h | [tools/componentizer/btf/btf_model.h](../tools/componentizer/btf/btf_model.h) | Shared btf model definitions for btf. |
| btf_report.py | [tools/componentizer/btf/btf_report.py](../tools/componentizer/btf/btf_report.py) | Orchestrate the C++ BTF report tool; all type analysis stays in libbpf/C++. |
| btf_versions.cpp | [tools/componentizer/btf/btf_versions.cpp](../tools/componentizer/btf/btf_versions.cpp) | Implement btf versions in btf. |
| build-btf-tools.sh | [tools/componentizer/btf/build-btf-tools.sh](../tools/componentizer/btf/build-btf-tools.sh) | Build or invoke build btf tools for btf. |
| commands.json | [tools/componentizer/btf/commands.json](../tools/componentizer/btf/commands.json) | Register the btf operations of the shared compiler command. |
| field_ownership.cpp | [tools/componentizer/btf/field_ownership.cpp](../tools/componentizer/btf/field_ownership.cpp) | Implement field ownership in btf. |
| test_btf_c_enums.py | [tools/componentizer/btf/test_btf_c_enums.py](../tools/componentizer/btf/test_btf_c_enums.py) | Check named enum width/sign preservation through real BTF header emission. |
| test_btf_c_layouts.py | [tools/componentizer/btf/test_btf_c_layouts.py](../tools/componentizer/btf/test_btf_c_layouts.py) | Host diagnostics for source C bounds, bitfield words and C++ observers. |
| test_btf_cpp.py | [tools/componentizer/btf/test_btf_cpp.py](../tools/componentizer/btf/test_btf_cpp.py) | Run compiled BTF/version and field-owner tools on real Clang BTF fixtures. |
| test_btf_distill.c | [tools/componentizer/btf/test_btf_distill.c](../tools/componentizer/btf/test_btf_distill.c) | Check btf distill in btf. |

</details>

## Compiler: changes

Retain upstream compiler/toolchain patches used by the production tools. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| function_spans.cpp | [tools/componentizer/changes/function_spans.cpp](../tools/componentizer/changes/function_spans.cpp) | Source footprint only: effects belong to tools/componentizer/effects. |

</details>

## Compiler: component_link

Prepare component members, typed imports and native entry layouts; the runtime consumes these compiler outputs. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/component_link/README.md](../tools/componentizer/component_link/README.md) | Documentation: Compiled component linking |
| atomic_rcu_regions.h | [tools/componentizer/component_link/atomic_rcu_regions.h](../tools/componentizer/component_link/atomic_rcu_regions.h) | Shared atomic rcu regions definitions for component link. |
| build-elf.sh | [tools/componentizer/component_link/build-elf.sh](../tools/componentizer/component_link/build-elf.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-entry.sh | [tools/componentizer/component_link/build-entry.sh](../tools/componentizer/component_link/build-entry.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-link-units.sh | [tools/componentizer/component_link/build-link-units.sh](../tools/componentizer/component_link/build-link-units.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-native-component.sh | [tools/componentizer/component_link/build-native-component.sh](../tools/componentizer/component_link/build-native-component.sh) | Sourced by tools/compiler.py. |
| build-native-version.sh | [tools/componentizer/component_link/build-native-version.sh](../tools/componentizer/component_link/build-native-version.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-operations-tables.sh | [tools/componentizer/component_link/build-operations-tables.sh](../tools/componentizer/component_link/build-operations-tables.sh) | Sourced by tools/compiler.py. |
| build.sh | [tools/componentizer/component_link/build.sh](../tools/componentizer/component_link/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_symbol_result_fixture.py | [tools/componentizer/component_link/build_symbol_result_fixture.py](../tools/componentizer/component_link/build_symbol_result_fixture.py) | Build the C++ finite-symbol observer using the ordinary graph fixture. |
| call_argument_policy.cpp | [tools/componentizer/component_link/call_argument_policy.cpp](../tools/componentizer/component_link/call_argument_policy.cpp) | Compose a pure scalar policy with one existing checked stateful boundary. This checks the added code's effect shape; it is not a BPF verifier or a proof of the native boundary's semantic domain or shared-state invariants. |
| call_cells.cpp | [tools/componentizer/component_link/call_cells.cpp](../tools/componentizer/component_link/call_cells.cpp) | Discover existing, read-only, typed Linux function-call cells from BTF/ELF. |
| callsite_contracts.h | [tools/componentizer/component_link/callsite_contracts.h](../tools/componentizer/component_link/callsite_contracts.h) | Shared callsite contracts definitions for component link. |
| code_address_arguments.h | [tools/componentizer/component_link/code_address_arguments.h](../tools/componentizer/component_link/code_address_arguments.h) | Shared code address arguments definitions for component link. |
| code_dependencies.h | [tools/componentizer/component_link/code_dependencies.h](../tools/componentizer/component_link/code_dependencies.h) | Shared code dependencies definitions for component link. |
| commands.json | [tools/componentizer/component_link/commands.json](../tools/componentizer/component_link/commands.json) | Register the component link operations of the shared compiler command. |
| compiled_imports.cpp | [tools/componentizer/component_link/compiled_imports.cpp](../tools/componentizer/component_link/compiled_imports.cpp) | Describe compiled imports with their provider's physical BPF prototype, after checking the original source ABI. An erased implementation result may be bound only when every direct caller discards the original C result. |
| compiler_rcu_scopes.h | [tools/componentizer/component_link/compiler_rcu_scopes.h](../tools/componentizer/component_link/compiler_rcu_scopes.h) | Shared compiler rcu scopes definitions for component link. |
| constant_imports.h | [tools/componentizer/component_link/constant_imports.h](../tools/componentizer/component_link/constant_imports.h) | Shared constant imports definitions for component link. |
| constant_text_variants.cpp | [tools/componentizer/component_link/constant_text_variants.cpp](../tools/componentizer/component_link/constant_text_variants.cpp) | Refuse erased native text variants on a constant source body. A constant return alone is not a completion witness for mutable alternatives/jump sites. |
| context_object.cpp | [tools/componentizer/component_link/context_object.cpp](../tools/componentizer/component_link/context_object.cpp) | Place source members in caller context while preserving independently checked reader contracts. Making an untrusted reader static erases its BTF entry contract; an address reloaded from component storage then becomes a scalar at its next... |
| contextual_arguments.h | [tools/componentizer/component_link/contextual_arguments.h](../tools/componentizer/component_link/contextual_arguments.h) | Shared contextual arguments definitions for component link. |
| cpu_descriptor_storage.h | [tools/componentizer/component_link/cpu_descriptor_storage.h](../tools/componentizer/component_link/cpu_descriptor_storage.h) | Shared cpu descriptor storage definitions for component link. |
| cpu_relocations.h | [tools/componentizer/component_link/cpu_relocations.h](../tools/componentizer/component_link/cpu_relocations.h) | Shared cpu relocations definitions for component link. |
| elf_link.cpp | [tools/componentizer/component_link/elf_link.cpp](../tools/componentizer/component_link/elf_link.cpp) | Bootstrap/compiler use of libbpf's standard BPF static linker. Match the source callable contract before ordinary ELF relocation. libbpf supplies ELF linking; the project's BTF model supplies type-version policy. |
| elf_prepare.cpp | [tools/componentizer/component_link/elf_prepare.cpp](../tools/componentizer/component_link/elf_prepare.cpp) | Prepare BPF objects for libbpf's ordinary ELF linker. |
| entry_abi.cpp | [tools/componentizer/component_link/entry_abi.cpp](../tools/componentizer/component_link/entry_abi.cpp) | Audit the native register ABI of a linked library without changing it. An erased scalar formal can receive a pointer-sized word without a cast, memory capability or executable adapter. Packet arguments remain distinct. |
| entry_plan.cpp | [tools/componentizer/component_link/entry_plan.cpp](../tools/componentizer/component_link/entry_plan.cpp) | Discover component entry holders from original LLVM IR; describe their native attachment prototypes from the execution image's BTF. Read-only. |
| entry_points.cpp | [tools/componentizer/component_link/entry_points.cpp](../tools/componentizer/component_link/entry_points.cpp) | Discover existing native entry trace sites for the register-compatible set. |
| exception_paths.h | [tools/componentizer/component_link/exception_paths.h](../tools/componentizer/component_link/exception_paths.h) | Shared exception paths definitions for component link. |
| export_abi.cpp | [tools/componentizer/component_link/export_abi.cpp](../tools/componentizer/component_link/export_abi.cpp) | Export selected, internally optimized functions through the source C ABI. The default keeps the implementation's convention; --inline-entry emits one C body and updates its existing direct callers at compile time. |
| field_relocate.cpp | [tools/componentizer/component_link/field_relocate.cpp](../tools/componentizer/component_link/field_relocate.cpp) | Relocate exact source write declarations between equal native storage layouts. This supplies field permissions, never a call ABI or pointer fact. |
| load_native_argument_capture.c | [tools/componentizer/component_link/fixtures/load_native_argument_capture.c](../tools/componentizer/component_link/fixtures/load_native_argument_capture.c) | Test input for fixtures: load native argument capture. |
| native_six_calls.c | [tools/componentizer/component_link/fixtures/native_six_calls.c](../tools/componentizer/component_link/fixtures/native_six_calls.c) | Test input for fixtures: native six calls. |
| projected_record.c | [tools/componentizer/component_link/fixtures/projected_record.c](../tools/componentizer/component_link/fixtures/projected_record.c) | Test input for fixtures: projected record. |
| global_fragment_debug.h | [tools/componentizer/component_link/global_fragment_debug.h](../tools/componentizer/component_link/global_fragment_debug.h) | Shared global fragment debug definitions for component link. |
| image_link.cpp | [tools/componentizer/component_link/image_link.cpp](../tools/componentizer/component_link/image_link.cpp) | Resolve retained typed IR against an execution image before ELF emission. Only image-local instruction bindings and named per-CPU coordinates change. |
| import_abi.h | [tools/componentizer/component_link/import_abi.h](../tools/componentizer/component_link/import_abi.h) | Shared import abi definitions for component link. |
| import_readonly_bodies.cpp | [tools/componentizer/component_link/import_readonly_bodies.cpp](../tools/componentizer/component_link/import_readonly_bodies.cpp) | Implement import readonly bodies in component link. |
| library_audit.cpp | [tools/componentizer/component_link/library_audit.cpp](../tools/componentizer/component_link/library_audit.cpp) | Audit ordinary component calls and the image-local instruction relocations retained in compiled IR. No bytecode, bodies or contracts are rewritten. |
| link.cpp | [tools/componentizer/component_link/link.cpp](../tools/componentizer/component_link/link.cpp) | Assemble compiled components; outside code stays a typed unresolved import. |
| link_units.cpp | [tools/componentizer/component_link/link_units.cpp](../tools/componentizer/component_link/link_units.cpp) | Source declarations and surviving Native copies with configured-unit ownership; keep ambiguous names/private conventions in holders and separate represented header instances and static-table coordinates even after LLVM promotion, without dropping inline or missing-unit records. Also derive unit-qualified constant and returned-argument caller holders from original compiler inputs, including erased bodies. Read raw and locally simplified original call edges, including readonly-table devirtualization and void holders. |
| loaded_exports.cpp | [tools/componentizer/component_link/loaded_exports.cpp](../tools/componentizer/component_link/loaded_exports.cpp) | Implement loaded exports in component link. |
| loaded_exports.h | [tools/componentizer/component_link/loaded_exports.h](../tools/componentizer/component_link/loaded_exports.h) | Shared loaded exports definitions for component link. |
| memory_call_contracts.h | [tools/componentizer/component_link/memory_call_contracts.h](../tools/componentizer/component_link/memory_call_contracts.h) | Shared memory call contracts definitions for component link. |
| minimal_components.h | [tools/componentizer/component_link/minimal_components.h](../tools/componentizer/component_link/minimal_components.h) | Derive global components or needed per-view caller paths using scoped Native copy ownership; republish private module bodies with caller/table holders and keep needed missing-holder obligations. |
| module_scope.cpp | [tools/componentizer/component_link/module_scope.cpp](../tools/componentizer/component_link/module_scope.cpp) | Retain an entire source module, including its owned callback/data tables. This is source selection only, before the normal compiler and verifier. |
| native_argument_requirements.h | [tools/componentizer/component_link/native_argument_requirements.h](../tools/componentizer/component_link/native_argument_requirements.h) | Shared native argument requirements definitions for component link. |
| native_array_shapes.h | [tools/componentizer/component_link/native_array_shapes.h](../tools/componentizer/component_link/native_array_shapes.h) | Shared native array shapes definitions for component link. |
| native_component.cpp | [tools/componentizer/component_link/native_component.cpp](../tools/componentizer/component_link/native_component.cpp) | Package Source roots and staged Native receipts, preserving callable identities and referenced bodies while removing private bodies already inlined into their holders. |
| native_context_requirements.h | [tools/componentizer/component_link/native_context_requirements.h](../tools/componentizer/component_link/native_context_requirements.h) | Shared native context requirements definitions for component link. |
| native_entry_abi.h | Plan native argument/result/context compatibility with shared kernel layout and provider unused-tail guarantees. | Plan native entry argument/result/context compatibility using the shared kernel BTF layout comparison. |
| native_entry_addresses.h | [tools/componentizer/component_link/native_entry_addresses.h](../tools/componentizer/component_link/native_entry_addresses.h) | Shared native entry addresses definitions for component link. |
| native_entry_contracts.h | [tools/componentizer/component_link/native_entry_contracts.h](../tools/componentizer/component_link/native_entry_contracts.h) | Shared native entry contracts definitions for component link. |
| native_entry_pointees.h | [tools/componentizer/component_link/native_entry_pointees.h](../tools/componentizer/component_link/native_entry_pointees.h) | Shared native entry pointees definitions for component link. |
| native_entry_registers.h | [tools/componentizer/component_link/native_entry_registers.h](../tools/componentizer/component_link/native_entry_registers.h) | Shared native entry registers definitions for component link. |
| native_entry_slots.h | [tools/componentizer/component_link/native_entry_slots.h](../tools/componentizer/component_link/native_entry_slots.h) | Shared native entry slots definitions for component link. |
| native_pointer_transport.h | [tools/componentizer/component_link/native_pointer_transport.h](../tools/componentizer/component_link/native_pointer_transport.h) | Shared native pointer transport definitions for component link. |
| native_query_scopes.h | [tools/componentizer/component_link/native_query_scopes.h](../tools/componentizer/component_link/native_query_scopes.h) | Shared native query scopes definitions for component link. |
| native_readonly_bodies.h | [tools/componentizer/component_link/native_readonly_bodies.h](../tools/componentizer/component_link/native_readonly_bodies.h) | Shared native readonly bodies definitions for component link. |
| native_register_prefix.h | [tools/componentizer/component_link/native_register_prefix.h](../tools/componentizer/component_link/native_register_prefix.h) | Shared native register prefix definitions for component link. |
| native_result_registers.h | [tools/componentizer/component_link/native_result_registers.h](../tools/componentizer/component_link/native_result_registers.h) | Shared native result registers definitions for component link. |
| native_scalar_record_abi.h | [tools/componentizer/component_link/native_scalar_record_abi.h](../tools/componentizer/component_link/native_scalar_record_abi.h) | Shared INTEGER layout proof and legacy scalar ABI projection; explicit typed pointer-field alignment preserves scalar-only defaults. |
| native_scalar_record_registers.h | [tools/componentizer/component_link/native_scalar_record_registers.h](../tools/componentizer/component_link/native_scalar_record_registers.h) | Shared native scalar record registers definitions for component link. |
| native_untrusted_address.h | [tools/componentizer/component_link/native_untrusted_address.h](../tools/componentizer/component_link/native_untrusted_address.h) | Shared native untrusted address definitions for component link. |
| native_version.cpp | [tools/componentizer/component_link/native_version.cpp](../tools/componentizer/component_link/native_version.cpp) | Extract ordinary C entry bodies, with unchanged storage imported, not cloned. |
| object_arguments.h | [tools/componentizer/component_link/object_arguments.h](../tools/componentizer/component_link/object_arguments.h) | Shared object arguments definitions for component link. |
| opaque_address.h | [tools/componentizer/component_link/opaque_address.h](../tools/componentizer/component_link/opaque_address.h) | Shared opaque address definitions for component link. |
| opaque_source_identity.h | [tools/componentizer/component_link/opaque_source_identity.h](../tools/componentizer/component_link/opaque_source_identity.h) | Shared opaque source identity definitions for component link. |
| overflow_results.h | [tools/componentizer/component_link/overflow_results.h](../tools/componentizer/component_link/overflow_results.h) | Shared overflow results definitions for component link. |
| parameter_debug.h | [tools/componentizer/component_link/parameter_debug.h](../tools/componentizer/component_link/parameter_debug.h) | Shared parameter debug definitions for component link. |
| pointer_write_paths.h | [tools/componentizer/component_link/pointer_write_paths.h](../tools/componentizer/component_link/pointer_write_paths.h) | Shared pointer write paths definitions for component link. |
| private_arguments.cpp | [tools/componentizer/component_link/private_arguments.cpp](../tools/componentizer/component_link/private_arguments.cpp) | Remove unused trailing scalar formals from closed, compiler-private bodies. Keep pointer formals, source interfaces, checks and body computations intact. |
| private_subprograms.h | [tools/componentizer/component_link/private_subprograms.h](../tools/componentizer/component_link/private_subprograms.h) | Describe compiler-private definitions and missing native declaration physical signatures while preserving opaque pointees and existing source contracts. |
| projected_record_arguments.h | [tools/componentizer/component_link/projected_record_arguments.h](../tools/componentizer/component_link/projected_record_arguments.h) | Shared projected record arguments definitions for component link. |
| promoted_pointer_debug.h | [tools/componentizer/component_link/promoted_pointer_debug.h](../tools/componentizer/component_link/promoted_pointer_debug.h) | Shared promoted pointer debug definitions for component link. |
| record_representation_readers.h | [tools/componentizer/component_link/record_representation_readers.h](../tools/componentizer/component_link/record_representation_readers.h) | Shared record representation readers definitions for component link. |
| register_results.h | [tools/componentizer/component_link/register_results.h](../tools/componentizer/component_link/register_results.h) | Shared register results definitions for component link. |
| retained_rcu_scopes.h | [tools/componentizer/component_link/retained_rcu_scopes.h](../tools/componentizer/component_link/retained_rcu_scopes.h) | Shared retained rcu scopes definitions for component link. |
| scalar_entry_proofs.h | [tools/componentizer/component_link/scalar_entry_proofs.h](../tools/componentizer/component_link/scalar_entry_proofs.h) | Shared scalar entry proofs definitions for component link. |
| scalar_object_readers.h | [tools/componentizer/component_link/scalar_object_readers.h](../tools/componentizer/component_link/scalar_object_readers.h) | Shared scalar object readers definitions for component link. |
| scalar_object_writers.h | [tools/componentizer/component_link/scalar_object_writers.h](../tools/componentizer/component_link/scalar_object_writers.h) | Shared scalar object writers definitions for component link. |
| scope_inventory.cpp | [tools/componentizer/component_link/scope_inventory.cpp](../tools/componentizer/component_link/scope_inventory.cpp) | Implement scope inventory in component link. |
| scopes.h | [tools/componentizer/component_link/scopes.h](../tools/componentizer/component_link/scopes.h) | Compiler placement evidence for explicit stock scope kfuncs, not a proof. Cyclic CFGs/call graphs and unequal exit effects remain unresolved. This is compiler placement evidence, never an admission proof. |
| source_fragment_type.h | [tools/componentizer/component_link/source_fragment_type.h](../tools/componentizer/component_link/source_fragment_type.h) | Shared source fragment type definitions for component link. |
| stack_borrows.h | [tools/componentizer/component_link/stack_borrows.h](../tools/componentizer/component_link/stack_borrows.h) | Shared stack borrows definitions for component link. |
| storage_relocations.h | [tools/componentizer/component_link/storage_relocations.h](../tools/componentizer/component_link/storage_relocations.h) | Shared storage relocations definitions for component link. |
| subprograms.cpp | [tools/componentizer/component_link/subprograms.cpp](../tools/componentizer/component_link/subprograms.cpp) | Implement subprograms in component link. |
| subprograms.h | [tools/componentizer/component_link/subprograms.h](../tools/componentizer/component_link/subprograms.h) | Shared subprograms definitions for component link. |
| symbol_result_import.h | [tools/componentizer/component_link/symbol_result_import.h](../tools/componentizer/component_link/symbol_result_import.h) | Shared symbol result import definitions for component link. |
| task_routes.cpp | [tools/componentizer/component_link/task_routes.cpp](../tools/componentizer/component_link/task_routes.cpp) | Closed private caller paths to actual syscall roots. Native staged code only. |
| test-caller-context.py | [tools/componentizer/component_link/test-caller-context.py](../tools/componentizer/component_link/test-caller-context.py) | Compiled helpers may be global or static in a component; host only. |
| test-data-aliases.py | [tools/componentizer/component_link/test-data-aliases.py](../tools/componentizer/component_link/test-data-aliases.py) | Linker data identities do not become native objects or size-only casts. |
| test-import-debug.py | [tools/componentizer/component_link/test-import-debug.py](../tools/componentizer/component_link/test-import-debug.py) | Check unresolved compiled symbols and BTF after linking their bodies. |
| test-link.sh | [tools/componentizer/component_link/test-link.sh](../tools/componentizer/component_link/test-link.sh) | Check link in component link. |
| test-parameter-debug.cpp | [tools/componentizer/component_link/test-parameter-debug.cpp](../tools/componentizer/component_link/test-parameter-debug.cpp) | Check parameter debug in component link. |
| test-plan.py | [tools/componentizer/component_link/test-plan.py](../tools/componentizer/component_link/test-plan.py) | Compiled-export/type-version controls for the C++ linker; host diagnostics. |
| test-private-subprograms.py | [tools/componentizer/component_link/test-private-subprograms.py](../tools/componentizer/component_link/test-private-subprograms.py) | Observe real MC-lowered private helper symbols/BTF without ELF repairs. |
| test-scope-effects.py | [tools/componentizer/component_link/test-scope-effects.py](../tools/componentizer/component_link/test-scope-effects.py) | Real LLVM CFG controls for alternative scope sites and unresolved effects. |
| test-unit-constants.py | [tools/componentizer/component_link/test-unit-constants.py](../tools/componentizer/component_link/test-unit-constants.py) | Clang read-only aggregate data across source units; host diagnostics only. |
| test-unit-pointees.py | [tools/componentizer/component_link/test-unit-pointees.py](../tools/componentizer/component_link/test-unit-pointees.py) | Actual Clang cached-unit pointee drift; host differentials, no KVM claim. |
| test-unit-types.py | [tools/componentizer/component_link/test-unit-types.py](../tools/componentizer/component_link/test-unit-types.py) | Real Clang aggregate units: type merging and ABI refusal, host diagnostics. |
| test_argument_extensions.py | [tools/componentizer/component_link/test_argument_extensions.py](../tools/componentizer/component_link/test_argument_extensions.py) | Independent BPF entries cannot assume native caller extension bits. |
| test_atomic_rcu_regions.cpp | [tools/componentizer/component_link/test_atomic_rcu_regions.cpp](../tools/componentizer/component_link/test_atomic_rcu_regions.cpp) | Check atomic RCU regions and independence of fixed-pointer roles from source scalar-tail metadata. |
| test_atomic_success_branches.py | [tools/componentizer/component_link/test_atomic_success_branches.py](../tools/componentizer/component_link/test_atomic_success_branches.py) | Preserve strong atomic effects and reject weak/non-branch rewrites. |
| test_binary_call_results.py | [tools/componentizer/component_link/test_binary_call_results.py](../tools/componentizer/component_link/test_binary_call_results.py) | Existing range, effect count and target controls for late Boolean lowering. |
| test_bound_native_imports.py | [tools/componentizer/component_link/test_bound_native_imports.py](../tools/componentizer/component_link/test_bound_native_imports.py) | Keep registered native calls distinct from real compiled source imports. |
| test_c_argument_extensions.py | [tools/componentizer/component_link/test_c_argument_extensions.py](../tools/componentizer/component_link/test_c_argument_extensions.py) | Checked C imports retain caller extensions and BPF callee normalization. |
| test_c_imports.py | [tools/componentizer/component_link/test_c_imports.py](../tools/componentizer/component_link/test_c_imports.py) | Check a source C import join, including native return-and-memory pairs. |
| test_call_argument_policy.py | [tools/componentizer/component_link/test_call_argument_policy.py](../tools/componentizer/component_link/test_call_argument_policy.py) | Effect-shape and composition regressions; host diagnostics, not admission. |
| test_callback_imports.py | [tools/componentizer/component_link/test_callback_imports.py](../tools/componentizer/component_link/test_callback_imports.py) | Class controls: restore erased, unobserved pointer formals for callbacks. |
| test_callback_relocations.cpp | [tools/componentizer/component_link/test_callback_relocations.cpp](../tools/componentizer/component_link/test_callback_relocations.cpp) | Check callback relocations in component link. |
| test_callback_symbol_result.cpp | [tools/componentizer/component_link/test_callback_symbol_result.cpp](../tools/componentizer/component_link/test_callback_symbol_result.cpp) | Check callback symbol result in component link. |
| test_callsite_contracts.py | [tools/componentizer/component_link/test_callsite_contracts.py](../tools/componentizer/component_link/test_callsite_contracts.py) | Check callsite contracts in component link. |
| test_code_address_arguments.py | [tools/componentizer/component_link/test_code_address_arguments.py](../tools/componentizer/component_link/test_code_address_arguments.py) | One code-address ABI family, plus pointer/contract/escape refusals. |
| test_compiled_argument_extensions.py | [tools/componentizer/component_link/test_compiled_argument_extensions.py](../tools/componentizer/component_link/test_compiled_argument_extensions.py) | One-way narrow-input ABI reconciliation; native host differential only. |
| test_compiled_unit_helpers.py | [tools/componentizer/component_link/test_compiled_unit_helpers.py](../tools/componentizer/component_link/test_compiled_unit_helpers.py) | Complete compiler products retain local helpers and their distinct identities. |
| test_compiler_functions.cpp | [tools/componentizer/component_link/test_compiler_functions.cpp](../tools/componentizer/component_link/test_compiler_functions.cpp) | Check compiler functions in component link. |
| test_compiler_rcu_scopes.cpp | [tools/componentizer/component_link/test_compiler_rcu_scopes.cpp](../tools/componentizer/component_link/test_compiler_rcu_scopes.cpp) | Check compiler rcu scopes in component link. |
| test_component_diagnostics.py | [tools/componentizer/component_link/test_component_diagnostics.py](../tools/componentizer/component_link/test_component_diagnostics.py) | A duplicate-data refusal must survive buffered progress in merged logs. |
| test_composed_finite_state_loops.py | [tools/componentizer/component_link/test_composed_finite_state_loops.py](../tools/componentizer/component_link/test_composed_finite_state_loops.py) | Compare composition before/after with finite-state and effect controls. |
| test_composed_source_loops.py | [tools/componentizer/component_link/test_composed_source_loops.py](../tools/componentizer/component_link/test_composed_source_loops.py) | Composed finite loops retain results, early exits and volatile effects. |
| test_composed_symbol_results.py | [tools/componentizer/component_link/test_composed_symbol_results.py](../tools/componentizer/component_link/test_composed_symbol_results.py) | Compose a finite result ABI after separately compiled provider import. |
| test_compound_imports.py | [tools/componentizer/component_link/test_compound_imports.py](../tools/componentizer/component_link/test_compound_imports.py) | Compose erased pointer registers with checked narrow scalar extensions. |
| test_constant_imports.py | [tools/componentizer/component_link/test_constant_imports.py](../tools/componentizer/component_link/test_constant_imports.py) | Check constant-specialized C exports without changing source arguments. |
| test_constant_text_variants.py | [tools/componentizer/component_link/test_constant_text_variants.py](../tools/componentizer/component_link/test_constant_text_variants.py) | Constant bodies cannot discharge mutable native-text choices. |
| test_context_object.py | [tools/componentizer/component_link/test_context_object.py](../tools/componentizer/component_link/test_context_object.py) | The context packager retains independent reader and pure-scalar contracts. |
| test_contextual_arguments.py | [tools/componentizer/component_link/test_contextual_arguments.py](../tools/componentizer/component_link/test_contextual_arguments.py) | Private unsized formals retain real caller context; public contracts remain. |
| test_cpu_descriptor_storage.cpp | [tools/componentizer/component_link/test_cpu_descriptor_storage.cpp](../tools/componentizer/component_link/test_cpu_descriptor_storage.cpp) | Check cpu descriptor storage in component link. |
| test_derived_cursor_copies.py | [tools/componentizer/component_link/test_derived_cursor_copies.py](../tools/componentizer/component_link/test_derived_cursor_copies.py) | Exercise saved cursor suffixes and sibling access obligations in the linker. |
| test_discarded_result.py | [tools/componentizer/component_link/test_discarded_result.py](../tools/componentizer/component_link/test_discarded_result.py) | Check the observed void implementation against its original int C contract. |
| test_elf_unwind.py | [tools/componentizer/component_link/test_elf_unwind.py](../tools/componentizer/component_link/test_elf_unwind.py) | Check BPF ELF preparation drops native unwind metadata while preserving code. |
| test_emitted_entry_abi.py | [tools/componentizer/component_link/test_emitted_entry_abi.py](../tools/componentizer/component_link/test_emitted_entry_abi.py) | Compare emitted-type planning with the actual L1 cold type comparator. |
| test_entry_plan.py | [tools/componentizer/component_link/test_entry_plan.py](../tools/componentizer/component_link/test_entry_plan.py) | Exercise callback holders and mismatched table layouts with real image BTF. |
| test_entry_unused_object.py | [tools/componentizer/component_link/test_entry_unused_object.py](../tools/componentizer/component_link/test_entry_unused_object.py) | Exercise unread complete-pointee ABI guards on a real erased-address unit. |
| test_entry_unused_opaque.py | [tools/componentizer/component_link/test_entry_unused_opaque.py](../tools/componentizer/component_link/test_entry_unused_opaque.py) | Check native-entry rejection boundaries using an actual erased-FWD unit. |
| test_entry_unused_variant.py | [tools/componentizer/component_link/test_entry_unused_variant.py](../tools/componentizer/component_link/test_entry_unused_variant.py) | Mutate a real unused-address entry; no fixture is loaded or executed. |
| test_export_abi.py | [tools/componentizer/component_link/test_export_abi.py](../tools/componentizer/component_link/test_export_abi.py) | Actual Clang internal convention, public C wrapper and strict refusal controls. |
| test_field_relocate.cpp | [tools/componentizer/component_link/test_field_relocate.cpp](../tools/componentizer/component_link/test_field_relocate.cpp) | Check field relocate in component link. |
| test_finite_argument_results.py | [tools/componentizer/component_link/test_finite_argument_results.py](../tools/componentizer/component_link/test_finite_argument_results.py) | Compiled argument/NULL selectors preserve effects and typed source imports. |
| test_finite_argument_runner.cpp | [tools/componentizer/component_link/test_finite_argument_runner.cpp](../tools/componentizer/component_link/test_finite_argument_runner.cpp) | Check finite argument runner in component link. |
| test_finite_data_result_fixture.cpp | [tools/componentizer/component_link/test_finite_data_result_fixture.cpp](../tools/componentizer/component_link/test_finite_data_result_fixture.cpp) | Test input for component link: finite data result fixture. |
| test_function_address_linkage.py | [tools/componentizer/component_link/test_function_address_linkage.py](../tools/componentizer/component_link/test_function_address_linkage.py) | Check BPF callback linkage while preserving exports and function bodies. |
| test_image_link.cpp | [tools/componentizer/component_link/test_image_link.cpp](../tools/componentizer/component_link/test_image_link.cpp) | Check image link in component link. |
| test_inferred_object_consumers.py | [tools/componentizer/component_link/test_inferred_object_consumers.py](../tools/componentizer/component_link/test_inferred_object_consumers.py) | Retained inferred object consumers keep their real access obligations. |
| test_inferred_object_contracts.py | [tools/componentizer/component_link/test_inferred_object_contracts.py](../tools/componentizer/component_link/test_inferred_object_contracts.py) | Composition retains an explicit non-NULL contract beside inferred typing. |
| test_integer_record_abi.c | [tools/componentizer/component_link/test_integer_record_abi.c](../tools/componentizer/component_link/test_integer_record_abi.c) | Check integer record abi in component link. |
| test_integer_record_abi.cpp | [tools/componentizer/component_link/test_integer_record_abi.cpp](../tools/componentizer/component_link/test_integer_record_abi.cpp) | Check integer record abi in component link. |
| test_interior_object_arguments.py | [tools/componentizer/component_link/test_interior_object_arguments.py](../tools/componentizer/component_link/test_interior_object_arguments.py) | Compose checked compiled interior-object requirements without pointer facts. |
| test_ksym_unit_namespace.py | [tools/componentizer/component_link/test_ksym_unit_namespace.py](../tools/componentizer/component_link/test_ksym_unit_namespace.py) | Keep existing ksym calls distinct from same-named compiled source bodies. |
| test_lazy_input.py | [tools/componentizer/component_link/test_lazy_input.py](../tools/componentizer/component_link/test_lazy_input.py) | Lazy image reading preserves selected bodies, imports, data and refusals. |
| test_library_call_abi.py | [tools/componentizer/component_link/test_library_call_abi.py](../tools/componentizer/component_link/test_library_call_abi.py) | Ordinary LLVM linking must not hide a compiled direct-call ABI mismatch. |
| test_library_entry_context.py | [tools/componentizer/component_link/test_library_entry_context.py](../tools/componentizer/component_link/test_library_entry_context.py) | Replay a real whole-component instruction refusal through the library audit. |
| test_literal_native_imports.py | [tools/componentizer/component_link/test_literal_native_imports.py](../tools/componentizer/component_link/test_literal_native_imports.py) | Native-name controls: real prototype import, ELF names and unchanged code. |
| test_loaded_memory_inlining.py | [tools/componentizer/component_link/test_loaded_memory_inlining.py](../tools/componentizer/component_link/test_loaded_memory_inlining.py) | Retain actual typed operations across memory calls fed by pointer values. |
| test_memory_call_contracts.py | [tools/componentizer/component_link/test_memory_call_contracts.py](../tools/componentizer/component_link/test_memory_call_contracts.py) | Memory calls retain their source bodies for link-time argument verification. |
| test_memory_call_views.py | [tools/componentizer/component_link/test_memory_call_views.py](../tools/componentizer/component_link/test_memory_call_views.py) | Memory views retain instructions and BTF obligations for L1 call checking. |
| test_memory_inline_contracts.py | [tools/componentizer/component_link/test_memory_inline_contracts.py](../tools/componentizer/component_link/test_memory_inline_contracts.py) | Preserve explicit memory contracts with source proofs or retained calls. |
| test_memory_inline_guards.py | [tools/componentizer/component_link/test_memory_inline_guards.py](../tools/componentizer/component_link/test_memory_inline_guards.py) | Missing source NULL proofs retain calls without adding a failure edge. |
| test_module_scope.py | [tools/componentizer/component_link/test_module_scope.py](../tools/componentizer/component_link/test_module_scope.py) | Complete originals, owned callback tables, outside declarations and callers. |
| test_native_argument_capture.cpp | [tools/componentizer/component_link/test_native_argument_capture.cpp](../tools/componentizer/component_link/test_native_argument_capture.cpp) | Check native argument capture in component link. |
| test_native_argument_requirements.cpp | [tools/componentizer/component_link/test_native_argument_requirements.cpp](../tools/componentizer/component_link/test_native_argument_requirements.cpp) | Check native argument requirements in component link. |
| test_native_array_shapes.py | [tools/componentizer/component_link/test_native_array_shapes.py](../tools/componentizer/component_link/test_native_array_shapes.py) | Compare fixed-array entry descriptions without changing source code or data. |
| test_native_call_transport.cpp | [tools/componentizer/component_link/test_native_call_transport.cpp](../tools/componentizer/component_link/test_native_call_transport.cpp) | Check native call transport in component link. |
| test_native_context_requirements.cpp | [tools/componentizer/component_link/test_native_context_requirements.cpp](../tools/componentizer/component_link/test_native_context_requirements.cpp) | Compare compiler/kernel cold context rules over synthetic cases and actual source-header ELF/BTF inputs. |
| test_native_entry_addresses.cpp | [tools/componentizer/component_link/test_native_entry_addresses.cpp](../tools/componentizer/component_link/test_native_entry_addresses.cpp) | Check native entry addresses in component link. |
| test_native_entry_addresses.py | [tools/componentizer/component_link/test_native_entry_addresses.py](../tools/componentizer/component_link/test_native_entry_addresses.py) | Check probe-only native entry transport and its capability exclusions. |
| test_native_entry_context.cpp | [tools/componentizer/component_link/test_native_entry_context.cpp](../tools/componentizer/component_link/test_native_entry_context.cpp) | Check native entry context in component link. |
| test_native_entry_contracts.py | [tools/componentizer/component_link/test_native_entry_contracts.py](../tools/componentizer/component_link/test_native_entry_contracts.py) | Check native-entry contracts against a retained Linux file reader. |
| test_native_entry_pointees.cpp | [tools/componentizer/component_link/test_native_entry_pointees.cpp](../tools/componentizer/component_link/test_native_entry_pointees.cpp) | Check native entry pointees in component link. |
| test_native_entry_slots.cpp | [tools/componentizer/component_link/test_native_entry_slots.cpp](../tools/componentizer/component_link/test_native_entry_slots.cpp) | Check native entry slots in component link. |
| test_native_inlined_objects.py | [tools/componentizer/component_link/test_native_inlined_objects.py](../tools/componentizer/component_link/test_native_inlined_objects.py) | Audit opaque declarations against real inlined C definitions and storage. |
| test_native_pointer_forwarding.py | [tools/componentizer/component_link/test_native_pointer_forwarding.py](../tools/componentizer/component_link/test_native_pointer_forwarding.py) | Audit opaque native pointer forwarding without changing code or contracts. |
| test_native_pointer_transport.cpp | [tools/componentizer/component_link/test_native_pointer_transport.cpp](../tools/componentizer/component_link/test_native_pointer_transport.cpp) | Check native pointer transport in component link. |
| test_native_pointer_transport.py | [tools/componentizer/component_link/test_native_pointer_transport.py](../tools/componentizer/component_link/test_native_pointer_transport.py) | One opaque-pointer transport ABI family; full CLI and native state oracle. |
| test_native_query_scopes.cpp | [tools/componentizer/component_link/test_native_query_scopes.cpp](../tools/componentizer/component_link/test_native_query_scopes.cpp) | Check native query scopes in component link. |
| test_native_reader_scopes.cpp | [tools/componentizer/component_link/test_native_reader_scopes.cpp](../tools/componentizer/component_link/test_native_reader_scopes.cpp) | Check native reader scopes in component link. |
| test_native_readonly_bodies.c | [tools/componentizer/component_link/test_native_readonly_bodies.c](../tools/componentizer/component_link/test_native_readonly_bodies.c) | Check native readonly bodies in component link. |
| test_native_readonly_bodies.py | [tools/componentizer/component_link/test_native_readonly_bodies.py](../tools/componentizer/component_link/test_native_readonly_bodies.py) | One actual-body reader family; unsupported effects keep their native edge. |
| test_native_readonly_execute.c | [tools/componentizer/component_link/test_native_readonly_execute.c](../tools/componentizer/component_link/test_native_readonly_execute.c) | Check native readonly execute in component link. |
| test_native_result_returns.cpp | [tools/componentizer/component_link/test_native_result_returns.cpp](../tools/componentizer/component_link/test_native_result_returns.cpp) | Check native result returns in component link. |
| test_native_scalar_record_abi.cpp | [tools/componentizer/component_link/test_native_scalar_record_abi.cpp](../tools/componentizer/component_link/test_native_scalar_record_abi.cpp) | Check native scalar record abi in component link. |
| test_native_scalar_span.cpp | [tools/componentizer/component_link/test_native_scalar_span.cpp](../tools/componentizer/component_link/test_native_scalar_span.cpp) | Check native scalar span in component link. |
| test_native_untrusted_address.cpp | [tools/componentizer/component_link/test_native_untrusted_address.cpp](../tools/componentizer/component_link/test_native_untrusted_address.cpp) | Check native untrusted address in component link. |
| test_native_used_fields.py | [tools/componentizer/component_link/test_native_used_fields.py](../tools/componentizer/component_link/test_native_used_fields.py) | Check used-field layout proofs against real native ELF BTF. |
| test_nested_memory_inlining.py | [tools/componentizer/component_link/test_nested_memory_inlining.py](../tools/componentizer/component_link/test_nested_memory_inlining.py) | Reach stable memory-call inlining without erasing nested contracts. |
| test_object_arguments.py | [tools/componentizer/component_link/test_object_arguments.py](../tools/componentizer/component_link/test_object_arguments.py) | Check object requirements first exposed by linked compiled consumers. |
| test_object_context.py | [tools/componentizer/component_link/test_object_context.py](../tools/componentizer/component_link/test_object_context.py) | Keep compulsory private object accesses in actual caller states. |
| test_object_context_layout.cpp | [tools/componentizer/component_link/test_object_context_layout.cpp](../tools/componentizer/component_link/test_object_context_layout.cpp) | Check object context layout in component link. |
| test_object_context_runner.cpp | [tools/componentizer/component_link/test_object_context_runner.cpp](../tools/componentizer/component_link/test_object_context_runner.cpp) | Check object context runner in component link. |
| test_opaque_identity.cpp | [tools/componentizer/component_link/test_opaque_identity.cpp](../tools/componentizer/component_link/test_opaque_identity.cpp) | Check opaque identity in component link. |
| test_opaque_source_identity.cpp | [tools/componentizer/component_link/test_opaque_source_identity.cpp](../tools/componentizer/component_link/test_opaque_source_identity.cpp) | Check opaque source identity in component link. |
| test_optional_writer_context.cpp | [tools/componentizer/component_link/test_optional_writer_context.cpp](../tools/componentizer/component_link/test_optional_writer_context.cpp) | Check optional writer context in component link. |
| test_optional_writer_context.py | [tools/componentizer/component_link/test_optional_writer_context.py](../tools/componentizer/component_link/test_optional_writer_context.py) | A private nullable writer retains its caller state after other ABI refinements. |
| test_ordinary_import_extensions.py | [tools/componentizer/component_link/test_ordinary_import_extensions.py](../tools/componentizer/component_link/test_ordinary_import_extensions.py) | Ordinary compiled imports reuse the checked one-way input ABI rule. |
| test_overflow_results.py | [tools/componentizer/component_link/test_overflow_results.py](../tools/componentizer/component_link/test_overflow_results.py) | Compare scalar checked products with the unchanged LLVM intrinsics on host. |
| test_parallel_pointer_selects.py | [tools/componentizer/component_link/test_parallel_pointer_selects.py](../tools/componentizer/component_link/test_parallel_pointer_selects.py) | Pointer-swap eligibility and source-effect controls; no timing. |
| test_partial_effect_loops.py | [tools/componentizer/component_link/test_partial_effect_loops.py](../tools/componentizer/component_link/test_partial_effect_loops.py) | Exact trip/effect/order controls for bounded partial source unrolling. |
| test_physical_type_representatives.py | [tools/componentizer/component_link/test_physical_type_representatives.py](../tools/componentizer/component_link/test_physical_type_representatives.py) | Equivalent LLVM storage types keep separate globals; incompatible shapes refuse. |
| test_pointer_graph_fixture.cpp | [tools/componentizer/component_link/test_pointer_graph_fixture.cpp](../tools/componentizer/component_link/test_pointer_graph_fixture.cpp) | Test input for component link: pointer graph fixture. |
| test_pointer_graph_runner.cpp | [tools/componentizer/component_link/test_pointer_graph_runner.cpp](../tools/componentizer/component_link/test_pointer_graph_runner.cpp) | Check pointer graph runner in component link. |
| test_pointer_loop_entry.cpp | [tools/componentizer/component_link/test_pointer_loop_entry.cpp](../tools/componentizer/component_link/test_pointer_loop_entry.cpp) | Test input for component link: pointer loop entry. |
| test_pointer_loop_runner.cpp | [tools/componentizer/component_link/test_pointer_loop_runner.cpp](../tools/componentizer/component_link/test_pointer_loop_runner.cpp) | Check pointer loop runner in component link. |
| test_pointer_result_contracts.py | [tools/componentizer/component_link/test_pointer_result_contracts.py](../tools/componentizer/component_link/test_pointer_result_contracts.py) | Private call composition preserves source contracts at every call site. |
| test_pointer_result_entry.cpp | [tools/componentizer/component_link/test_pointer_result_entry.cpp](../tools/componentizer/component_link/test_pointer_result_entry.cpp) | Test input for component link: pointer result entry. |
| test_pointer_result_runner.cpp | [tools/componentizer/component_link/test_pointer_result_runner.cpp](../tools/componentizer/component_link/test_pointer_result_runner.cpp) | Check pointer result runner in component link. |
| test_pointer_results.py | [tools/componentizer/component_link/test_pointer_results.py](../tools/componentizer/component_link/test_pointer_results.py) | Private pointer returns keep actual caller state; exports keep their ABI. |
| test_pointer_write_loops.cpp | [tools/componentizer/component_link/test_pointer_write_loops.cpp](../tools/componentizer/component_link/test_pointer_write_loops.cpp) | Check pointer write loops in component link. |
| test_pointer_write_paths.cpp | [tools/componentizer/component_link/test_pointer_write_paths.cpp](../tools/componentizer/component_link/test_pointer_write_paths.cpp) | Check pointer write paths in component link. |
| test_private_arguments.py | [tools/componentizer/component_link/test_private_arguments.py](../tools/componentizer/component_link/test_private_arguments.py) | Check closed-helper compaction, protected interfaces and native state pairs. |
| test_projected_record_arguments.py | [tools/componentizer/component_link/test_projected_record_arguments.py](../tools/componentizer/component_link/test_projected_record_arguments.py) | Check projected record arguments in component link. |
| test_promoted_pointer_debug.py | [tools/componentizer/component_link/test_promoted_pointer_debug.py](../tools/componentizer/component_link/test_promoted_pointer_debug.py) | Recover promoted source pointer identities across private callers. |
| test_rcu_query_duties.py | [tools/componentizer/component_link/test_rcu_query_duties.py](../tools/componentizer/component_link/test_rcu_query_duties.py) | Compare field walks and challenge every removed ambient-RCU assumption. |
| test_reader_joins.py | [tools/componentizer/component_link/test_reader_joins.py](../tools/componentizer/component_link/test_reader_joins.py) | Keep separately lowered read-helper ABIs through the checked LLVM join. |
| test_record_writer_fixture.cpp | [tools/componentizer/component_link/test_record_writer_fixture.cpp](../tools/componentizer/component_link/test_record_writer_fixture.cpp) | Test input for component link: record writer fixture. |
| test_record_writer_runner.cpp | [tools/componentizer/component_link/test_record_writer_runner.cpp](../tools/componentizer/component_link/test_record_writer_runner.cpp) | Check record writer runner in component link. |
| test_register_results.py | [tools/componentizer/component_link/test_register_results.py](../tools/componentizer/component_link/test_register_results.py) | Check private aggregate-call placement, refusals and native LLVM semantics. |
| test_required_memory_inlining.py | [tools/componentizer/component_link/test_required_memory_inlining.py](../tools/componentizer/component_link/test_required_memory_inlining.py) | Check ordinary inlining of retained fixed-memory extents into typed callers. |
| test_retained_rcu_scopes.cpp | [tools/componentizer/component_link/test_retained_rcu_scopes.cpp](../tools/componentizer/component_link/test_retained_rcu_scopes.cpp) | Check retained rcu scopes in component link. |
| test_scalar_diagnostic.py | [tools/componentizer/component_link/test_scalar_diagnostic.py](../tools/componentizer/component_link/test_scalar_diagnostic.py) | The scalar-signature diagnostic must leave real pointer code compilable. |
| test_scalar_entry_proofs.cpp | [tools/componentizer/component_link/test_scalar_entry_proofs.cpp](../tools/componentizer/component_link/test_scalar_entry_proofs.cpp) | Check scalar entry proofs in component link. |
| test_scalar_object_fixture.cpp | [tools/componentizer/component_link/test_scalar_object_fixture.cpp](../tools/componentizer/component_link/test_scalar_object_fixture.cpp) | Test input for component link: scalar object fixture. |
| test_scalar_object_readers.cpp | [tools/componentizer/component_link/test_scalar_object_readers.cpp](../tools/componentizer/component_link/test_scalar_object_readers.cpp) | Check scalar object readers in component link. |
| test_scalar_object_writers.py | [tools/componentizer/component_link/test_scalar_object_writers.py](../tools/componentizer/component_link/test_scalar_object_writers.py) | Closed record writers preserve code and explicit pointer contracts. |
| test_single_scalar_record_abi.cpp | [tools/componentizer/component_link/test_single_scalar_record_abi.cpp](../tools/componentizer/component_link/test_single_scalar_record_abi.cpp) | Check single scalar record abi in component link. |
| test_source_closure_imports.py | [tools/componentizer/component_link/test_source_closure_imports.py](../tools/componentizer/component_link/test_source_closure_imports.py) | Check source closure imports in component link. |
| test_source_data_linkage.py | [tools/componentizer/component_link/test_source_data_linkage.py](../tools/componentizer/component_link/test_source_data_linkage.py) | Split source data keeps one ordinary LLVM definition and shared mutations. |
| test_source_opaque_imports.py | [tools/componentizer/component_link/test_source_opaque_imports.py](../tools/componentizer/component_link/test_source_opaque_imports.py) | Source-only composition may compare an opaque C pointer without its layout. |
| test_source_result_imports.py | [tools/componentizer/component_link/test_source_result_imports.py](../tools/componentizer/component_link/test_source_result_imports.py) | Check source result imports in component link. |
| test_stack_borrows.py | [tools/componentizer/component_link/test_stack_borrows.py](../tools/componentizer/component_link/test_stack_borrows.py) | Check caller-frame placement without deleting the pointer construction. |
| test_static_result_runner.cpp | [tools/componentizer/component_link/test_static_result_runner.cpp](../tools/componentizer/component_link/test_static_result_runner.cpp) | Check static result runner in component link. |
| test_static_symbol_results.py | [tools/componentizer/component_link/test_static_symbol_results.py](../tools/componentizer/component_link/test_static_symbol_results.py) | Finite data-address results preserve bytes, effects, and source imports. |
| test_storage_joins.py | [tools/componentizer/component_link/test_storage_joins.py](../tools/componentizer/component_link/test_storage_joins.py) | Keep generated global bodies distinct through checked provider imports. |
| test_symbol_result_fixture.cpp | [tools/componentizer/component_link/test_symbol_result_fixture.cpp](../tools/componentizer/component_link/test_symbol_result_fixture.cpp) | Test input for component link: symbol result fixture. |
| test_typed_memory_writers.py | [tools/componentizer/component_link/test_typed_memory_writers.py](../tools/componentizer/component_link/test_typed_memory_writers.py) | Check ordinary inlining at typed-object/writable-memory boundaries. |
| test_undefined_operand.cpp | [tools/componentizer/component_link/test_undefined_operand.cpp](../tools/componentizer/component_link/test_undefined_operand.cpp) | Check undefined operand in component link. |
| test_unit_annotations.cpp | [tools/componentizer/component_link/test_unit_annotations.cpp](../tools/componentizer/component_link/test_unit_annotations.cpp) | Check unit annotations in component link. |
| test_unit_array_bounds.py | [tools/componentizer/component_link/test_unit_array_bounds.py](../tools/componentizer/component_link/test_unit_array_bounds.py) | C source arrays and generated explicit-zero bounds; no KVM claim. |
| test_unit_integer_encodings.cpp | [tools/componentizer/component_link/test_unit_integer_encodings.cpp](../tools/componentizer/component_link/test_unit_integer_encodings.cpp) | Check unit integer encodings in component link. |
| test_unreachable_exits.py | [tools/componentizer/component_link/test_unreachable_exits.py](../tools/componentizer/component_link/test_unreachable_exits.py) | Late exits retain all source work and only relax noreturn optimization facts. |
| test_unused_entry_layout.py | [tools/componentizer/component_link/test_unused_entry_layout.py](../tools/componentizer/component_link/test_unused_entry_layout.py) | An unused native word keeps nominal type, not an inaccessible old layout. |
| test_unused_pointer_chain.py | [tools/componentizer/component_link/test_unused_pointer_chain.py](../tools/componentizer/component_link/test_unused_pointer_chain.py) | One unused nested-pointer register ABI family; never a verifier model. |
| test_unused_pointer_imports.py | [tools/componentizer/component_link/test_unused_pointer_imports.py](../tools/componentizer/component_link/test_unused_pointer_imports.py) | Real separately lowered Linux entry: bind an erased, unused pointer to zero. |
| test_unused_register_entry.py | [tools/componentizer/component_link/test_unused_register_entry.py](../tools/componentizer/component_link/test_unused_register_entry.py) | Erase wholly unobserved native register words without inventing pointers. |
| transport_abi.h | [tools/componentizer/component_link/transport_abi.h](../tools/componentizer/component_link/transport_abi.h) | Shared transport abi definitions for component link. |
| typed_memory_writers.h | [tools/componentizer/component_link/typed_memory_writers.h](../tools/componentizer/component_link/typed_memory_writers.h) | Shared typed memory writers definitions for component link. |
| undefined_operand.h | [tools/componentizer/component_link/undefined_operand.h](../tools/componentizer/component_link/undefined_operand.h) | Diagnose explicit LLVM undefined values at executable semantic sinks. |
| unit_types.h | [tools/componentizer/component_link/unit_types.h](../tools/componentizer/component_link/unit_types.h) | Shared unit types definitions for component link. |
| unreachable_exits.h | [tools/componentizer/component_link/unreachable_exits.h](../tools/componentizer/component_link/unreachable_exits.h) | Shared unreachable exits definitions for component link. |
| unused_argument.h | [tools/componentizer/component_link/unused_argument.h](../tools/componentizer/component_link/unused_argument.h) | Shared unused argument definitions for component link. |
| value_debug.h | [tools/componentizer/component_link/value_debug.h](../tools/componentizer/component_link/value_debug.h) | Shared value debug definitions for component link. |
| version_object.cpp | [tools/componentizer/component_link/version_object.cpp](../tools/componentizer/component_link/version_object.cpp) | Namespace prepared component definitions and specialize stated scalar argument assumptions in the existing source body while preserving its entry ABI; publication must maintain the assumed scope. |

</details>

## Compiler: compose

Combine discovered members into component objects through the existing compiler stages. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/compose/README.md](../tools/componentizer/compose/README.md) | Documentation: Compiled call linking |
| build.sh | [tools/componentizer/compose/build.sh](../tools/componentizer/compose/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/compose/commands.json](../tools/componentizer/compose/commands.json) | Register the compose operations of the shared compiler command. |
| link.cpp | [tools/componentizer/compose/link.cpp](../tools/componentizer/compose/link.cpp) | Link compiled definitions before ordinary BPF codegen; unresolved calls stay unresolved. |

</details>

## Compiler: discovery

Discover functions, types and component relationships from the configured image. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| binding_domains.py | [tools/componentizer/discovery/binding_domains.py](../tools/componentizer/discovery/binding_domains.py) | Static F2 measurement; no compilation, verification or binding admission claim. |

</details>

## Compiler: effects

Read source effects and produce state/context obligations for the shared runtime checkers. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| asm_body_calls.h | [tools/componentizer/effects/asm_body_calls.h](../tools/componentizer/effects/asm_body_calls.h) | Shared asm body calls definitions for effects. |
| asm_control_effects.h | [tools/componentizer/effects/asm_control_effects.h](../tools/componentizer/effects/asm_control_effects.h) | Shared asm control effects definitions for effects. |
| asm_memory_effects.h | [tools/componentizer/effects/asm_memory_effects.h](../tools/componentizer/effects/asm_memory_effects.h) | Shared asm memory effects definitions for effects. |
| build-derived-obligations.sh | [tools/componentizer/effects/build-derived-obligations.sh](../tools/componentizer/effects/build-derived-obligations.sh) | Sourced by tools/compiler.py. |
| build-fields.sh | [tools/componentizer/effects/build-fields.sh](../tools/componentizer/effects/build-fields.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-state-contract.sh | [tools/componentizer/effects/build-state-contract.sh](../tools/componentizer/effects/build-state-contract.sh) | Sourced by tools/compiler.py. |
| build.sh | [tools/componentizer/effects/build.sh](../tools/componentizer/effects/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| check_results.py | [tools/componentizer/effects/check_results.py](../tools/componentizer/effects/check_results.py) | Compare shared effects control results with a retained reference run. |
| commands.json | [tools/componentizer/effects/commands.json](../tools/componentizer/effects/commands.json) | Register the effects operations of the shared compiler command. |
| contract.cpp | [tools/componentizer/effects/contract.cpp](../tools/componentizer/effects/contract.cpp) | Implement contract in effects. |
| contract.h | [tools/componentizer/effects/contract.h](../tools/componentizer/effects/contract.h) | Shared contract definitions for effects. |
| contract.py | [tools/componentizer/effects/contract.py](../tools/componentizer/effects/contract.py) | Python entry point to the same C++ comparison used by RT's host linker. |
| derived_context_certificate.h | [tools/componentizer/effects/derived_context_certificate.h](../tools/componentizer/effects/derived_context_certificate.h) | Emit context certificates from source blocks, IRQ states and KnownBits facts; retain uncertain paths and keep unbound borrowed memory unknown. Carry each recorded sleep permission and check inferred root scopes per complete context state. Use LLVM KnownBits for explicitly unsigned add/subtract at source expression precision; retain signed/unknown arithmetic paths. Use unsigned shift transfers only for nonnegative in-range counts at their own promoted precision. Join incoming KnownBits at source/IRQ points and requeue weaker facts to close changing counters without value enumeration or loop limits. Select proved conditional integer arms or intersect their converted KnownBits facts while retaining unknown selected values. Use LLVM KnownBits relational comparisons at matching converted operand precision/sign; missing signedness and uncertain results retain both paths. Filter only proved opposite edge predicates after complete successor binding; retain unknown paths and independent fallthrough/goto edges. |
| derived_obligations.cpp | [tools/componentizer/effects/derived_obligations.cpp](../tools/componentizer/effects/derived_obligations.cpp) | Consume shared BTF/source inventories and binding-domain closure to derive context/resource obligations; unknown kinds retain all supported cases. Export full kind/sleepability states alongside existing kind summaries. |
| derived_resource_flow.h | [tools/componentizer/effects/derived_resource_flow.h](../tools/componentizer/effects/derived_resource_flow.h) | Compute must-held resources, pointwise exclusions and lifetime invalidation over source CFG joins and loops; share state transfer with blocking observations and exports. |
| derived_resource_summary.h | [tools/componentizer/effects/derived_resource_summary.h](../tools/componentizer/effects/derived_resource_summary.h) | Compose typed source-call graphs and close scalar pointer-use footprints; bind proved private memory aliases separately from captured integer results and resource ownership; keep copied scalar parameters local and canonicalize capability object/address identity; retain lifetime/blocking and IRQ sharing. Preserve atomic memory sites as unknown effects and revoke private footprint assumptions. Close typed read-only pointer storage, keeping cell addresses, bound values and caller ownership distinct. Normalize equivalent typed member forms after binding; keep unbound borrowed member bases unresolved. Capture postfix from its prior read and prefix from its converted store without rereading mutated storage. Close same-address typed source pointer returns through the existing binder/footprint while retaining call effects, caller indices and internal global scope. Conditional pointer arms need equal proved identities; preserve condition effects, unbound-load rejection and common storage extents. Normalize typed constant-zero pointer selections after one binding through existing dereference/member and private-scalar rules; unknown indices and unproved roots remain unresolved. Scope binary/multiway edge predicates through source-call composition in one representation; missing switch predicates remain unknown. |
| derived_state_protocol.h | [tools/componentizer/effects/derived_state_protocol.h](../tools/componentizer/effects/derived_state_protocol.h) | Derive direct scalar users and control/resource protocols; separate field-store values from observed control and discard incidental compiler IDs. Keep atomic source effects opaque and memory-user closure incomplete. Ignore derived pointer-variable summaries while retaining original initialization and memory/control events. |
| differential.h | [tools/componentizer/effects/differential.h](../tools/componentizer/effects/differential.h) | Paired source IR, forward dependence slicing, and the existing source resolver. |
| field_authority.h | [tools/componentizer/effects/field_authority.h](../tools/componentizer/effects/field_authority.h) | Consume the shared source-effects result. No LLVM scan or alternative effects analysis lives here. Only exact scalar writes to direct arguments are currently representable as per-function component load permissions. |
| field_certificate.h | [tools/componentizer/effects/field_certificate.h](../tools/componentizer/effects/field_certificate.h) | Shared field certificate definitions for effects. |
| field_writes.cpp | [tools/componentizer/effects/field_writes.cpp](../tools/componentizer/effects/field_writes.cpp) | Whole-image source write declarations; the one implementation, also built through the retained alias `tools/componentizer/idioms/field_write_table.cpp`. No instruction or BTF is rewritten. |
| hints.py | [tools/componentizer/effects/hints.py](../tools/componentizer/effects/hints.py) | Check field proposals against the shared image's writes and initializers. |
| history.py | [tools/componentizer/effects/history.py](../tools/componentizer/effects/history.py) | Compare complete upstream translation units with the shared effects checker. |
| image.py | [tools/componentizer/effects/image.py](../tools/componentizer/effects/image.py) | Cache one source-effects CSV per IR/BTF image and shared analyzer build. |
| inventory.h | [tools/componentizer/effects/inventory.h](../tools/componentizer/effects/inventory.h) | Direct source uses, not library contracts. Inlined names describe the available debug scope; missing scopes remain unknown, never effect-free. |
| protocol_uses.h | [tools/componentizer/effects/protocol_uses.h](../tools/componentizer/effects/protocol_uses.h) | Shared protocol uses definitions for effects. |
| replay.py | [tools/componentizer/effects/replay.py](../tools/componentizer/effects/replay.py) | Replay retained source pairs with the shared reader and RT host comparator. |
| report.py | [tools/componentizer/effects/report.py](../tools/componentizer/effects/report.py) | Summarize a shared image, migration checks and completed control suites. |
| scalar.md | [tools/componentizer/effects/scalar.md](../tools/componentizer/effects/scalar.md) | Documentation: LLVM/ELF scalar leaf certificates |
| scalar.py | [tools/componentizer/effects/scalar.py](../tools/componentizer/effects/scalar.py) | Export and check a whole scalar leaf or field access's LLVM/ELF refinement certificate. |
| scalar_certificate.h | [tools/componentizer/effects/scalar_certificate.h](../tools/componentizer/effects/scalar_certificate.h) | Shared scalar certificate definitions for effects. |
| source_effects.cpp | [tools/componentizer/effects/source_effects.cpp](../tools/componentizer/effects/source_effects.cpp) | Source effects reader; the shared resolver is also used by differential admission. |
| source_effects_core.h | [tools/componentizer/effects/source_effects_core.h](../tools/componentizer/effects/source_effects_core.h) | Source effects for co-running native or eBPF versions. No IR rewriting. The shared query header also defines lowering entry points. This reader calls only its non-mutating MC memory-effect and operand-binding queries. |
| source_memory.h | [tools/componentizer/effects/source_memory.h](../tools/componentizer/effects/source_memory.h) | Source read/write and frame queries shared by differential admission. |
| state_contract.cpp | [tools/componentizer/effects/state_contract.cpp](../tools/componentizer/effects/state_contract.cpp) | Check scalar contracts from IR/BTF and all matching emitted private copies of derived source writers. |
| test_address_conversions.py | [tools/componentizer/effects/test_address_conversions.py](../tools/componentizer/effects/test_address_conversions.py) | Exact source address conversions do not establish memory storage or bounds. |
| test_address_graphs.py | [tools/componentizer/effects/test_address_graphs.py](../tools/componentizer/effects/test_address_graphs.py) | Exact source address graphs; no index, lifetime or verifier proof. |
| test_array_records.py | [tools/componentizer/effects/test_array_records.py](../tools/componentizer/effects/test_array_records.py) | Constant array cells retain source pointee layouts, not live-pointer facts. |
| test_asm_effects.py | [tools/componentizer/effects/test_asm_effects.py](../tools/componentizer/effects/test_asm_effects.py) | MC memory-effect controls shared by current compiler passes. |
| test_asm_memory_effects.cpp | [tools/componentizer/effects/test_asm_memory_effects.cpp](../tools/componentizer/effects/test_asm_memory_effects.cpp) | Check asm memory effects in effects. |
| test_assembly.py | [tools/componentizer/effects/test_assembly.py](../tools/componentizer/effects/test_assembly.py) | MC footprints plus exact assembly contracts; no execution or bounds claim. |
| test_assumptions.py | [tools/componentizer/effects/test_assumptions.py](../tools/componentizer/effects/test_assumptions.py) | Keep bare source assumptions exact without inventing memory effects or guards. |
| test_atomic_writers.py | [tools/componentizer/effects/test_atomic_writers.py](../tools/componentizer/effects/test_atomic_writers.py) | Strict source atomic footprints retain new-word and phase obligations. |
| test_bulk_stack_writers.py | [tools/componentizer/effects/test_bulk_stack_writers.py](../tools/componentizer/effects/test_bulk_stack_writers.py) | Check source-declared local bulk writes without granting field authority. |
| test_byte_operations.py | [tools/componentizer/effects/test_byte_operations.py](../tools/componentizer/effects/test_byte_operations.py) | Exercise source byte effects through the shared checker and RT host preflight. |
| test_closed_syscalls.py | [tools/componentizer/effects/test_closed_syscalls.py](../tools/componentizer/effects/test_closed_syscalls.py) | An explicit empty-policy extension is confined to a closed syscall entry. |
| test_complete_source.py | [tools/componentizer/effects/test_complete_source.py](../tools/componentizer/effects/test_complete_source.py) | Host source-analysis controls; no kernel binding or KVM execution credit. |
| test_contract_host.cpp | [tools/componentizer/effects/test_contract_host.cpp](../tools/componentizer/effects/test_contract_host.cpp) | Check contract host in effects. |
| test_contracts.py | [tools/componentizer/effects/test_contracts.py](../tools/componentizer/effects/test_contracts.py) | Source-derived write containment and the real RT host preflight agree. |
| test_derived_resource_flow.cpp | [tools/componentizer/effects/test_derived_resource_flow.cpp](../tools/componentizer/effects/test_derived_resource_flow.cpp) | Check derived resource flow in effects. |
| test_differential.py | [tools/componentizer/effects/test_differential.py](../tools/componentizer/effects/test_differential.py) | Actual C/LLVM controls for change-dependent effects and RT co-running checks. |
| test_entry_returns.py | [tools/componentizer/effects/test_entry_returns.py](../tools/componentizer/effects/test_entry_returns.py) | Entry results ignore unrelated tables; actual escaped callbacks stay exact. |
| test_enum_layouts.py | [tools/componentizer/effects/test_enum_layouts.py](../tools/componentizer/effects/test_enum_layouts.py) | Enum layout identity must retain constants without granting value bounds. |
| test_exact_write_identity.py | [tools/componentizer/effects/test_exact_write_identity.py](../tools/componentizer/effects/test_exact_write_identity.py) | Conflicting nominal GEP types cannot supply exact field authority. |
| test_field_authority.cpp | [tools/componentizer/effects/test_field_authority.cpp](../tools/componentizer/effects/test_field_authority.cpp) | Check field authority in effects. |
| test_field_authority_consumer.cpp | [tools/componentizer/effects/test_field_authority_consumer.cpp](../tools/componentizer/effects/test_field_authority_consumer.cpp) | Check field authority consumer in effects. |
| test_field_certificate.py | [tools/componentizer/effects/test_field_certificate.py](../tools/componentizer/effects/test_field_certificate.py) | Whole-function field certificates reject semantic source/object mismatches. |
| test_flexible_fields.py | [tools/componentizer/effects/test_flexible_fields.py](../tools/componentizer/effects/test_flexible_fields.py) | Source flexible-array fields supply element paths, never allocation bounds. |
| test_function_addresses.py | [tools/componentizer/effects/test_function_addresses.py](../tools/componentizer/effects/test_function_addresses.py) | Source callback addresses retain their complete available effect closure. |
| test_global_storage.py | [tools/componentizer/effects/test_global_storage.py](../tools/componentizer/effects/test_global_storage.py) | Bind source constant data, including transitive globals, in RT contracts. |
| test_guarded_source.py | [tools/componentizer/effects/test_guarded_source.py](../tools/componentizer/effects/test_guarded_source.py) | Check explicit guard edits of a complete Linux translation unit through RT. |
| test_hints.py | [tools/componentizer/effects/test_hints.py](../tools/componentizer/effects/test_hints.py) | Real source inventories exercise every-writer field-contract refusals. |
| test_image.py | [tools/componentizer/effects/test_image.py](../tools/componentizer/effects/test_image.py) | Exercise field writes, source protocol uses, cache reuse and invalidation. |
| test_linux_primitives.py | [tools/componentizer/effects/test_linux_primitives.py](../tools/componentizer/effects/test_linux_primitives.py) | Read Linux protocol calls before inlining; retain all source/IR inputs. |
| test_loaded_records.py | [tools/componentizer/effects/test_loaded_records.py](../tools/componentizer/effects/test_loaded_records.py) | Retain source layouts reached through pointer loads; no pointer safety claim. |
| test_local_storage.py | [tools/componentizer/effects/test_local_storage.py](../tools/componentizer/effects/test_local_storage.py) | Source stack objects retain exact effects; no safety or lifetime proof. |
| test_pointer_cells.py | [tools/componentizer/effects/test_pointer_cells.py](../tools/componentizer/effects/test_pointer_cells.py) | Source pointer-cell identity survives indexed paths and whole-word reads. |
| test_protocol_inventory.py | [tools/componentizer/effects/test_protocol_inventory.py](../tools/componentizer/effects/test_protocol_inventory.py) | Source protocol observations do not grant a primitive contract or read fact. |
| test_protocol_records.py | [tools/componentizer/effects/test_protocol_records.py](../tools/componentizer/effects/test_protocol_records.py) | E records may identify the same source, but may not hide another change. |
| test_qualified_pointers.py | [tools/componentizer/effects/test_qualified_pointers.py](../tools/componentizer/effects/test_qualified_pointers.py) | Retain source pointer tags without granting lifetime or numeric facts. |
| test_read_bindings.py | [tools/componentizer/effects/test_read_bindings.py](../tools/componentizer/effects/test_read_bindings.py) | Repeated reads retain their distinct values in source effects and RT checks. |
| test_record_choices.py | [tools/componentizer/effects/test_record_choices.py](../tools/componentizer/effects/test_record_choices.py) | Source layouts for acyclic pointer choices retain all addresses and edges. |
| test_record_member_identity.py | [tools/componentizer/effects/test_record_member_identity.py](../tools/componentizer/effects/test_record_member_identity.py) | A complete sole record member supplies its own source nominal identity. |
| test_retained_reports.py | [tools/componentizer/effects/test_retained_reports.py](../tools/componentizer/effects/test_retained_reports.py) | Re-read retained source fixtures and audit an address-effects migration. |
| test_scalar_bytes.py | [tools/componentizer/effects/test_scalar_bytes.py](../tools/componentizer/effects/test_scalar_bytes.py) | Byte offsets retain declared integer storage, never pointer-cell or bound facts. |
| test_shared_storage.py | [tools/componentizer/effects/test_shared_storage.py](../tools/componentizer/effects/test_shared_storage.py) | Controls for the shared-storage comparison's conservative boundaries. |
| test_source_pointers.py | [tools/componentizer/effects/test_source_pointers.py](../tools/componentizer/effects/test_source_pointers.py) | Source pointer declarations identify effects, without proving safe accesses. |
| test_stack_writers.py | [tools/componentizer/effects/test_stack_writers.py](../tools/componentizer/effects/test_stack_writers.py) | Recover source stack writes while retaining phase and authority obligations. |
| test_store_certificate.py | [tools/componentizer/effects/test_store_certificate.py](../tools/componentizer/effects/test_store_certificate.py) | Prove whole original stores and refuse silently changed write effects. |
| test_type_authority.cpp | [tools/componentizer/effects/test_type_authority.cpp](../tools/componentizer/effects/test_type_authority.cpp) | Check type authority in effects. |
| test_type_authority_cli.py | [tools/componentizer/effects/test_type_authority_cli.py](../tools/componentizer/effects/test_type_authority_cli.py) | Check the compiler-table interface and per-function F records. |
| test_type_authority_source.py | [tools/componentizer/effects/test_type_authority_source.py](../tools/componentizer/effects/test_type_authority_source.py) | Source-type authority and change-dependent effects remain separate checks. |
| test_type_authority_subobject_effects.py | [tools/componentizer/effects/test_type_authority_subobject_effects.py](../tools/componentizer/effects/test_type_authority_subobject_effects.py) | A subobject F permission does not widen change-dependent source effects. |
| test_type_authority_subobjects.py | [tools/componentizer/effects/test_type_authority_subobjects.py](../tools/componentizer/effects/test_type_authority_subobjects.py) | F through actual BTF value subobjects must not grant neighboring storage. |
| test_union_effects.py | [tools/componentizer/effects/test_union_effects.py](../tools/componentizer/effects/test_union_effects.py) | Compare union byte effects without inferring an active member or ranges. |
| test_write_type_identity.py | [tools/componentizer/effects/test_write_type_identity.py](../tools/componentizer/effects/test_write_type_identity.py) | Ambiguous GEP names cannot add F authority; ordinary declarations stay equal. |
| test_write_types.py | [tools/componentizer/effects/test_write_types.py](../tools/componentizer/effects/test_write_types.py) | Source-written types do not depend on exact permissions or imply safety. |
| type_authority.cpp | [tools/componentizer/effects/type_authority.cpp](../tools/componentizer/effects/type_authority.cpp) | Optional F permission materialization; admission remains with the verifier. |
| type_authority.h | [tools/componentizer/effects/type_authority.h](../tools/componentizer/effects/type_authority.h) | Option F's permission decision only. The verifier must still check the destination, field bounds, stored value, address space and modeled lifetime. Read permissions and the differential effects contract do not use this set. |
| type_authority_subobjects.cpp | [tools/componentizer/effects/type_authority_subobjects.cpp](../tools/componentizer/effects/type_authority_subobjects.cpp) | Project the same source-written type authority through BTF value subobjects. No pointer is followed, and no enclosing type receives blanket authority. |
| type_authority_tables.h | [tools/componentizer/effects/type_authority_tables.h](../tools/componentizer/effects/type_authority_tables.h) | Shared type authority tables definitions for effects. |

</details>

## Compiler: fixtures

Provide reusable compiler fixture inputs. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| binding_domains.ll | [tools/componentizer/fixtures/binding_domains.ll](../tools/componentizer/fixtures/binding_domains.ll) | LLVM IR fixture: binding_domains.ll. |

</details>

## Compiler: idioms

Apply generic LLVM lowerings and emit source-derived verifier facts; stage tests exercise the same passes. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/idioms/README.md](../tools/componentizer/idioms/README.md) | Documentation: Kernel idiom and closure census |
| address_scalar_calls.h | [tools/componentizer/idioms/address_scalar_calls.h](../tools/componentizer/idioms/address_scalar_calls.h) | Shared address scalar calls definitions for idioms. |
| address_value_arguments.h | [tools/componentizer/idioms/address_value_arguments.h](../tools/componentizer/idioms/address_value_arguments.h) | Shared address value arguments definitions for idioms. |
| affine_read_loop_control.h | [tools/componentizer/idioms/affine_read_loop_control.h](../tools/componentizer/idioms/affine_read_loop_control.h) | Shared affine read loop control definitions for idioms. |
| affine_read_loop_states.h | [tools/componentizer/idioms/affine_read_loop_states.h](../tools/componentizer/idioms/affine_read_loop_states.h) | Shared affine read loop states definitions for idioms. |
| aggregate_returns.h | [tools/componentizer/idioms/aggregate_returns.h](../tools/componentizer/idioms/aggregate_returns.h) | Clang has already lowered an aggregate result to caller-owned storage. BPF uses that explicit pointer ABI. Keep the pointer and every instruction; describe the actual ABI in BTF and remove the target-specific sret marker. |
| assembly_calls.cpp | [tools/componentizer/idioms/assembly_calls.cpp](../tools/componentizer/idioms/assembly_calls.cpp) | Read-only MC dependency inventory, not an assembly lifter or code generator. |
| assembly_calls_fixture.ll | [tools/componentizer/idioms/assembly_calls_fixture.ll](../tools/componentizer/idioms/assembly_calls_fixture.ll) | LLVM IR fixture: assembly_calls_fixture.ll. |
| assembly_dependencies.h | [tools/componentizer/idioms/assembly_dependencies.h](../tools/componentizer/idioms/assembly_dependencies.h) | MC-discovered source dependencies. This does not bind or lower a call ABI. |
| atomic_memory_footprint.h | [tools/componentizer/idioms/atomic_memory_footprint.h](../tools/componentizer/idioms/atomic_memory_footprint.h) | Shared atomic memory footprint definitions for idioms. |
| atomic_retry_updates.h | [tools/componentizer/idioms/atomic_retry_updates.h](../tools/componentizer/idioms/atomic_retry_updates.h) | Recover an ordinary-memory atomic bitwise update from its strong-CAS expansion. There is no iteration bound: the winning old word is the RMW's old word. |
| atomic_success_branches.h | [tools/componentizer/idioms/atomic_success_branches.h](../tools/componentizer/idioms/atomic_success_branches.h) | Shared atomic success branches definitions for idioms. |
| binary_call_results.h | [tools/componentizer/idioms/binary_call_results.h](../tools/componentizer/idioms/binary_call_results.h) | Shared binary call results definitions for idioms. |
| bitfield_writes.h | [tools/componentizer/idioms/bitfield_writes.h](../tools/componentizer/idioms/bitfield_writes.h) | Shared bitfield writes definitions for idioms. |
| bitmap_scan_bounds.h | [tools/componentizer/idioms/bitmap_scan_bounds.h](../tools/componentizer/idioms/bitmap_scan_bounds.h) | A sparse bitmap cursor advances past the least remaining set bit. |
| bitmap_word_progress.h | [tools/componentizer/idioms/bitmap_word_progress.h](../tools/componentizer/idioms/bitmap_word_progress.h) | Source progress for a carried bitmap that clears its selected low bit. |
| bounded_writer_offsets.h | [tools/componentizer/idioms/bounded_writer_offsets.h](../tools/componentizer/idioms/bounded_writer_offsets.h) | Shared bounded writer offsets definitions for idioms. |
| buffer_cursor_windows.h | [tools/componentizer/idioms/buffer_cursor_windows.h](../tools/componentizer/idioms/buffer_cursor_windows.h) | Shared buffer cursor windows definitions for idioms. |
| buffer_mov_windows.h | [tools/componentizer/idioms/buffer_mov_windows.h](../tools/componentizer/idioms/buffer_mov_windows.h) | Shared buffer mov windows definitions for idioms. |
| buffer_size_arguments.h | [tools/componentizer/idioms/buffer_size_arguments.h](../tools/componentizer/idioms/buffer_size_arguments.h) | Shared buffer size arguments definitions for idioms. |
| buffer_size_contracts.h | [tools/componentizer/idioms/buffer_size_contracts.h](../tools/componentizer/idioms/buffer_size_contracts.h) | Shared buffer size contracts definitions for idioms. |
| buffer_suffix_sets.h | [tools/componentizer/idioms/buffer_suffix_sets.h](../tools/componentizer/idioms/buffer_suffix_sets.h) | Shared buffer suffix sets definitions for idioms. |
| build-field-write-table.sh | [tools/componentizer/idioms/build-field-write-table.sh](../tools/componentizer/idioms/build-field-write-table.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| bulk_write_region.h | [tools/componentizer/idioms/bulk_write_region.h](../tools/componentizer/idioms/bulk_write_region.h) | Shared bulk write region definitions for idioms. |
| census.cpp | [tools/componentizer/idioms/census.cpp](../tools/componentizer/idioms/census.cpp) | Measurement only: inspect the native IR; never change it or grant authority. |
| checked_address_identity.h | [tools/componentizer/idioms/checked_address_identity.h](../tools/componentizer/idioms/checked_address_identity.h) | Shared checked address identity definitions for idioms. |
| checked_pointer_reads.h | [tools/componentizer/idioms/checked_pointer_reads.h](../tools/componentizer/idioms/checked_pointer_reads.h) | Shared checked pointer reads definitions for idioms. |
| checked_read_body.h | [tools/componentizer/idioms/checked_read_body.h](../tools/componentizer/idioms/checked_read_body.h) | Shared checked read body definitions for idioms. |
| closed_image_nonnull.h | [tools/componentizer/idioms/closed_image_nonnull.h](../tools/componentizer/idioms/closed_image_nonnull.h) | Shared closed image nonnull definitions for idioms. |
| closure-body-fixture.ll | [tools/componentizer/idioms/closure-body-fixture.ll](../tools/componentizer/idioms/closure-body-fixture.ll) | LLVM IR fixture: closure-body-fixture.ll. |
| code_references.h | [tools/componentizer/idioms/code_references.h](../tools/componentizer/idioms/code_references.h) | Included after SourceTypes: read-only code-reference sites, not a rebind pass. |
| code_value_source.h | [tools/componentizer/idioms/code_value_source.h](../tools/componentizer/idioms/code_value_source.h) | Test input for idioms: code value source. |
| commands.json | [tools/componentizer/idioms/commands.json](../tools/componentizer/idioms/commands.json) | Register the idioms operations of the shared compiler command. |
| compare_load_sections.cpp | [tools/componentizer/idioms/compare_load_sections.cpp](../tools/componentizer/idioms/compare_load_sections.cpp) | Read-only object comparison for source-to-object experiment replay. libelf reads bytes; no BPF object is modified or emitted. |
| constant-loop-counts-fixture.c | [tools/componentizer/idioms/constant-loop-counts-fixture.c](../tools/componentizer/idioms/constant-loop-counts-fixture.c) | Test input for idioms: constant loop counts fixture. |
| constant-pointer-offsets-fixture.ll | [tools/componentizer/idioms/constant-pointer-offsets-fixture.ll](../tools/componentizer/idioms/constant-pointer-offsets-fixture.ll) | LLVM IR fixture: constant-pointer-offsets-fixture.ll. |
| constant_copy_bytes.h | [tools/componentizer/idioms/constant_copy_bytes.h](../tools/componentizer/idioms/constant_copy_bytes.h) | Shared constant byte representations and source permission for copying immutable address-insignificant constants. |
| constant_loop_counts.cpp | [tools/componentizer/idioms/constant_loop_counts.cpp](../tools/componentizer/idioms/constant_loop_counts.cpp) | Express compiler-proven constant loop counts with an independent scalar IV. |
| constant_pointer_arguments.h | [tools/componentizer/idioms/constant_pointer_arguments.h](../tools/componentizer/idioms/constant_pointer_arguments.h) | Shared constant pointer arguments definitions for idioms. |
| constant_pointer_offsets.cpp | [tools/componentizer/idioms/constant_pointer_offsets.cpp](../tools/componentizer/idioms/constant_pointer_offsets.cpp) | Recover constant byte offsets in integral pointer round trips. |
| constant_record_tables.h | [tools/componentizer/idioms/constant_record_tables.h](../tools/componentizer/idioms/constant_record_tables.h) | Shared constant record tables definitions for idioms. |
| constant_scalar_switches.cpp | [tools/componentizer/idioms/constant_scalar_switches.cpp](../tools/componentizer/idioms/constant_scalar_switches.cpp) | Keep large immutable scalar muxes from making every constant live at once. |
| constant_table_loads.cpp | [tools/componentizer/idioms/constant_table_loads.cpp](../tools/componentizer/idioms/constant_table_loads.cpp) | Select the actual contents of small immutable tables, retaining pointer roots. |
| constant_word_division.h | [tools/componentizer/idioms/constant_word_division.h](../tools/componentizer/idioms/constant_word_division.h) | Shared constant word division definitions for idioms. |
| container_argument_contracts.h | [tools/componentizer/idioms/container_argument_contracts.h](../tools/componentizer/idioms/container_argument_contracts.h) | Shared container argument contracts definitions for idioms. |
| coupled_bounds.cpp | [tools/componentizer/idioms/coupled_bounds.cpp](../tools/componentizer/idioms/coupled_bounds.cpp) | Express a guarded distance loop's exit in its existing absolute index. |
| cursor_result_offsets.h | [tools/componentizer/idioms/cursor_result_offsets.h](../tools/componentizer/idioms/cursor_result_offsets.h) | Shared cursor result offsets definitions for idioms. |
| debug_parameters.h | [tools/componentizer/idioms/debug_parameters.h](../tools/componentizer/idioms/debug_parameters.h) | Shared debug parameters definitions for idioms. |
| embedded_writer_fields.h | [tools/componentizer/idioms/embedded_writer_fields.h](../tools/componentizer/idioms/embedded_writer_fields.h) | Shared embedded writer fields definitions for idioms. |
| exact-loop-counts-fixture.c | [tools/componentizer/idioms/exact-loop-counts-fixture.c](../tools/componentizer/idioms/exact-loop-counts-fixture.c) | Test input for idioms: exact loop counts fixture. |
| field-census-fixture.c | [tools/componentizer/idioms/field-census-fixture.c](../tools/componentizer/idioms/field-census-fixture.c) | Test input for idioms: field census fixture. |
| field-census-fixture.ll | [tools/componentizer/idioms/field-census-fixture.ll](../tools/componentizer/idioms/field-census-fixture.ll) | LLVM IR fixture: field-census-fixture.ll. |
| field-write-table.md | [tools/componentizer/idioms/field-write-table.md](../tools/componentizer/idioms/field-write-table.md) | Documentation: Whole-image field-write build output |
| field_authority.c | [tools/componentizer/idioms/field_authority.c](../tools/componentizer/idioms/field_authority.c) | The load-test linker encodes the complete LLVM function name to avoid source-debug-name collisions. Recover only its exact, injective encoding; never match a source basename, prefix, component or another function. |
| field_authority.h | [tools/componentizer/idioms/field_authority.h](../tools/componentizer/idioms/field_authority.h) | Shared field authority definitions for idioms. |
| field_authority_load.c | [tools/componentizer/idioms/field_authority_load.c](../tools/componentizer/idioms/field_authority_load.c) | Implement field authority load in idioms. |
| field_census.cpp | [tools/componentizer/idioms/field_census.cpp](../tools/componentizer/idioms/field_census.cpp) | Read-only source access inventory. BTF names fields; it grants no authority. |
| finite-effect-loops-fixture.c | [tools/componentizer/idioms/finite-effect-loops-fixture.c](../tools/componentizer/idioms/finite-effect-loops-fixture.c) | Test input for idioms: finite effect loops fixture. |
| finite_data_addresses.h | [tools/componentizer/idioms/finite_data_addresses.h](../tools/componentizer/idioms/finite_data_addresses.h) | Shared finite data addresses definitions for idioms. |
| finite_effect_loops.h | [tools/componentizer/idioms/finite_effect_loops.h](../tools/componentizer/idioms/finite_effect_loops.h) | Expose small, exact-trip memory effects to ordinary LLVM alias analysis. |
| finite_global_loads.h | [tools/componentizer/idioms/finite_global_loads.h](../tools/componentizer/idioms/finite_global_loads.h) | Shared finite global loads definitions for idioms. |
| finite_loop_calls.h | [tools/componentizer/idioms/finite_loop_calls.h](../tools/componentizer/idioms/finite_loop_calls.h) | Shared finite loop calls definitions for idioms. |
| finite_recursion.h | [tools/componentizer/idioms/finite_recursion.h](../tools/componentizer/idioms/finite_recursion.h) | Shared finite recursion definitions for idioms. |
| finite_result_globals.h | [tools/componentizer/idioms/finite_result_globals.h](../tools/componentizer/idioms/finite_result_globals.h) | Shared finite result globals definitions for idioms. |
| finite_symbol_results.h | [tools/componentizer/idioms/finite_symbol_results.h](../tools/componentizer/idioms/finite_symbol_results.h) | Shared finite symbol results definitions for idioms. |
| fixed_global_array_indices.h | [tools/componentizer/idioms/fixed_global_array_indices.h](../tools/componentizer/idioms/fixed_global_array_indices.h) | Shared fixed global array indices definitions for idioms. |
| fixed_memory_equality.h | [tools/componentizer/idioms/fixed_memory_equality.h](../tools/componentizer/idioms/fixed_memory_equality.h) | Shared fixed memory equality definitions for idioms. |
| fixed_readonly_arguments.h | [tools/componentizer/idioms/fixed_readonly_arguments.h](../tools/componentizer/idioms/fixed_readonly_arguments.h) | Shared fixed readonly arguments definitions for idioms. |
| fixture.ll | [tools/componentizer/idioms/fixture.ll](../tools/componentizer/idioms/fixture.ll) | LLVM IR fixture: fixture.ll. |
| address_equality.c | [tools/componentizer/idioms/fixtures/address_equality.c](../tools/componentizer/idioms/fixtures/address_equality.c) | Test input for fixtures: address equality. |
| callsite_contracts.c | [tools/componentizer/idioms/fixtures/callsite_contracts.c](../tools/componentizer/idioms/fixtures/callsite_contracts.c) | Test input for fixtures: callsite contracts. |
| constant_data_tables.c | [tools/componentizer/idioms/fixtures/constant_data_tables.c](../tools/componentizer/idioms/fixtures/constant_data_tables.c) | Test input for fixtures: constant data tables. |
| constant_pointer_inputs.c | [tools/componentizer/idioms/fixtures/constant_pointer_inputs.c](../tools/componentizer/idioms/fixtures/constant_pointer_inputs.c) | Test input for fixtures: constant pointer inputs. |
| forward_enum_descriptions.c | [tools/componentizer/idioms/fixtures/forward_enum_descriptions.c](../tools/componentizer/idioms/fixtures/forward_enum_descriptions.c) | Test input for fixtures: forward enum descriptions. |
| frame_address_dereference.c | [tools/componentizer/idioms/fixtures/frame_address_dereference.c](../tools/componentizer/idioms/fixtures/frame_address_dereference.c) | Test input for fixtures: frame address dereference. |
| frame_addresses.c | [tools/componentizer/idioms/fixtures/frame_addresses.c](../tools/componentizer/idioms/fixtures/frame_addresses.c) | Test input for fixtures: frame addresses. |
| global_fragments.c | [tools/componentizer/idioms/fixtures/global_fragments.c](../tools/componentizer/idioms/fixtures/global_fragments.c) | Test input for fixtures: global fragments. |
| global_read_chain.c | [tools/componentizer/idioms/fixtures/global_read_chain.c](../tools/componentizer/idioms/fixtures/global_read_chain.c) | Test input for fixtures: global read chain. |
| guarded_callsite.c | [tools/componentizer/idioms/fixtures/guarded_callsite.c](../tools/componentizer/idioms/fixtures/guarded_callsite.c) | Test input for fixtures: guarded callsite. |
| hardware_fences.ll | [tools/componentizer/idioms/fixtures/hardware_fences.ll](../tools/componentizer/idioms/fixtures/hardware_fences.ll) | LLVM IR fixture: hardware_fences.ll. |
| hardware_fences_compare.c | [tools/componentizer/idioms/fixtures/hardware_fences_compare.c](../tools/componentizer/idioms/fixtures/hardware_fences_compare.c) | Test input for fixtures: hardware fences compare. |
| identity_only_tables.c | [tools/componentizer/idioms/fixtures/identity_only_tables.c](../tools/componentizer/idioms/fixtures/identity_only_tables.c) | Test input for fixtures: identity only tables. |
| integer_field_observations.c | [tools/componentizer/idioms/fixtures/integer_field_observations.c](../tools/componentizer/idioms/fixtures/integer_field_observations.c) | Test input for fixtures: integer field observations. |
| integer_result.c | [tools/componentizer/idioms/fixtures/integer_result.c](../tools/componentizer/idioms/fixtures/integer_result.c) | Test input for fixtures: integer result. |
| integer_stack_observations.c | [tools/componentizer/idioms/fixtures/integer_stack_observations.c](../tools/componentizer/idioms/fixtures/integer_stack_observations.c) | Test input for fixtures: integer stack observations. |
| local_bits_readonly.c | [tools/componentizer/idioms/fixtures/local_bits_readonly.c](../tools/componentizer/idioms/fixtures/local_bits_readonly.c) | Test input for fixtures: local bits readonly. |
| local_cmpxchg_readonly.c | [tools/componentizer/idioms/fixtures/local_cmpxchg_readonly.c](../tools/componentizer/idioms/fixtures/local_cmpxchg_readonly.c) | Test input for fixtures: local cmpxchg readonly. |
| memory_call_arguments.c | [tools/componentizer/idioms/fixtures/memory_call_arguments.c](../tools/componentizer/idioms/fixtures/memory_call_arguments.c) | Test input for fixtures: memory call arguments. |
| percpu_current_offset.c | [tools/componentizer/idioms/fixtures/percpu_current_offset.c](../tools/componentizer/idioms/fixtures/percpu_current_offset.c) | Test input for fixtures: percpu current offset. |
| percpu_effects.c | [tools/componentizer/idioms/fixtures/percpu_effects.c](../tools/componentizer/idioms/fixtures/percpu_effects.c) | Test input for fixtures: percpu effects. |
| percpu_selection.c | [tools/componentizer/idioms/fixtures/percpu_selection.c](../tools/componentizer/idioms/fixtures/percpu_selection.c) | Test input for fixtures: percpu selection. |
| pointer_predicates.c | [tools/componentizer/idioms/fixtures/pointer_predicates.c](../tools/componentizer/idioms/fixtures/pointer_predicates.c) | Test input for fixtures: pointer predicates. |
| promoted_scalar_args.c | [tools/componentizer/idioms/fixtures/promoted_scalar_args.c](../tools/componentizer/idioms/fixtures/promoted_scalar_args.c) | Test input for fixtures: promoted scalar args. |
| read_address_offsets.c | [tools/componentizer/idioms/fixtures/read_address_offsets.c](../tools/componentizer/idioms/fixtures/read_address_offsets.c) | Test input for fixtures: read address offsets. |
| read_root_types.c | [tools/componentizer/idioms/fixtures/read_root_types.c](../tools/componentizer/idioms/fixtures/read_root_types.c) | Test input for fixtures: read root types. |
| readonly_chain.c | [tools/componentizer/idioms/fixtures/readonly_chain.c](../tools/componentizer/idioms/fixtures/readonly_chain.c) | Test input for fixtures: readonly chain. |
| readonly_memory.c | [tools/componentizer/idioms/fixtures/readonly_memory.c](../tools/componentizer/idioms/fixtures/readonly_memory.c) | Test input for fixtures: readonly memory. |
| readonly_record.c | [tools/componentizer/idioms/fixtures/readonly_record.c](../tools/componentizer/idioms/fixtures/readonly_record.c) | Test input for fixtures: readonly record. |
| record_array_reads.c | [tools/componentizer/idioms/fixtures/record_array_reads.c](../tools/componentizer/idioms/fixtures/record_array_reads.c) | Test input for fixtures: record array reads. |
| run_shift_bounds.c | [tools/componentizer/idioms/fixtures/run_shift_bounds.c](../tools/componentizer/idioms/fixtures/run_shift_bounds.c) | Test input for fixtures: run shift bounds. |
| scalar_arg_packets.c | [tools/componentizer/idioms/fixtures/scalar_arg_packets.c](../tools/componentizer/idioms/fixtures/scalar_arg_packets.c) | Test input for fixtures: scalar arg packets. |
| scalar_arg_pointer_tail.c | [tools/componentizer/idioms/fixtures/scalar_arg_pointer_tail.c](../tools/componentizer/idioms/fixtures/scalar_arg_pointer_tail.c) | Test input for fixtures: scalar arg pointer tail. |
| scalar_outputs.c | [tools/componentizer/idioms/fixtures/scalar_outputs.c](../tools/componentizer/idioms/fixtures/scalar_outputs.c) | Test input for fixtures: scalar outputs. |
| shift_bounds_control.h | [tools/componentizer/idioms/fixtures/shift_bounds_control.h](../tools/componentizer/idioms/fixtures/shift_bounds_control.h) | Test input for fixtures: shift bounds control. |
| stack_array_reads.c | [tools/componentizer/idioms/fixtures/stack_array_reads.c](../tools/componentizer/idioms/fixtures/stack_array_reads.c) | Test input for fixtures: stack array reads. |
| wide_integer.c | [tools/componentizer/idioms/fixtures/wide_integer.c](../tools/componentizer/idioms/fixtures/wide_integer.c) | Test input for fixtures: wide integer. |
| wide_product_path.c | [tools/componentizer/idioms/fixtures/wide_product_path.c](../tools/componentizer/idioms/fixtures/wide_product_path.c) | Test input for fixtures: wide product path. |
| x86_descriptor_bindings.c | [tools/componentizer/idioms/fixtures/x86_descriptor_bindings.c](../tools/componentizer/idioms/fixtures/x86_descriptor_bindings.c) | Test input for fixtures: x86 descriptor bindings. |
| x86_locked_effects.c | [tools/componentizer/idioms/fixtures/x86_locked_effects.c](../tools/componentizer/idioms/fixtures/x86_locked_effects.c) | Test input for fixtures: x86 locked effects. |
| forwarded_buffer_arguments.h | [tools/componentizer/idioms/forwarded_buffer_arguments.h](../tools/componentizer/idioms/forwarded_buffer_arguments.h) | Shared forwarded buffer arguments definitions for idioms. |
| frame_addresses.h | [tools/componentizer/idioms/frame_addresses.h](../tools/componentizer/idioms/frame_addresses.h) | Shared frame addresses definitions for idioms. |
| generated_field_hints.h | [tools/componentizer/idioms/generated_field_hints.h](../tools/componentizer/idioms/generated_field_hints.h) | Shared generated field hints definitions for idioms. |
| global_read_address_cells.h | [tools/componentizer/idioms/global_read_address_cells.h](../tools/componentizer/idioms/global_read_address_cells.h) | Shared global read address cells definitions for idioms. |
| guarded-integer-roundtrips-fixture.ll | [tools/componentizer/idioms/guarded-integer-roundtrips-fixture.ll](../tools/componentizer/idioms/guarded-integer-roundtrips-fixture.ll) | LLVM IR fixture: guarded-integer-roundtrips-fixture.ll. |
| guarded_integer_roundtrips.cpp | [tools/componentizer/idioms/guarded_integer_roundtrips.cpp](../tools/componentizer/idioms/guarded_integer_roundtrips.cpp) | Recover scalar identity after narrowing where the source guards prove it. |
| hardware_fences.cpp | [tools/componentizer/idioms/hardware_fences.cpp](../tools/componentizer/idioms/hardware_fences.cpp) | Full x86 source barriers, then verifier-visible BPF full-order exchanges. |
| identity_only_function_tables.h | [tools/componentizer/idioms/identity_only_function_tables.h](../tools/componentizer/idioms/identity_only_function_tables.h) | Shared identity only function tables definitions for idioms. |
| image_field_construction.h | [tools/componentizer/idioms/image_field_construction.h](../tools/componentizer/idioms/image_field_construction.h) | Shared image field construction definitions for idioms. |
| image_global_pointer_cells.h | [tools/componentizer/idioms/image_global_pointer_cells.h](../tools/componentizer/idioms/image_global_pointer_cells.h) | Shared image global pointer cells definitions for idioms. |
| image_integer_bounds.h | [tools/componentizer/idioms/image_integer_bounds.h](../tools/componentizer/idioms/image_integer_bounds.h) | Shared image integer bounds definitions for idioms. |
| image_integer_contracts.h | [tools/componentizer/idioms/image_integer_contracts.h](../tools/componentizer/idioms/image_integer_contracts.h) | Shared image integer contracts definitions for idioms. |
| image_nonnull_arguments.h | [tools/componentizer/idioms/image_nonnull_arguments.h](../tools/componentizer/idioms/image_nonnull_arguments.h) | Shared image nonnull arguments definitions for idioms. |
| image_nonnull_assembly.h | [tools/componentizer/idioms/image_nonnull_assembly.h](../tools/componentizer/idioms/image_nonnull_assembly.h) | Shared image nonnull assembly definitions for idioms. |
| image_nonnull_contracts.h | [tools/componentizer/idioms/image_nonnull_contracts.h](../tools/componentizer/idioms/image_nonnull_contracts.h) | Shared image nonnull contracts definitions for idioms. |
| image_nonnull_table.cpp | [tools/componentizer/idioms/image_nonnull_table.cpp](../tools/componentizer/idioms/image_nonnull_table.cpp) | Implement image nonnull table in idioms. |
| incoming_address_copies.h | [tools/componentizer/idioms/incoming_address_copies.h](../tools/componentizer/idioms/incoming_address_copies.h) | Shared incoming address copies definitions for idioms. |
| indexed_global_scalar_reads.h | [tools/componentizer/idioms/indexed_global_scalar_reads.h](../tools/componentizer/idioms/indexed_global_scalar_reads.h) | Shared indexed global scalar reads definitions for idioms. |
| indexed_object_arguments.h | [tools/componentizer/idioms/indexed_object_arguments.h](../tools/componentizer/idioms/indexed_object_arguments.h) | Shared indexed object arguments definitions for idioms. |
| inline-owners-fixture.ll | [tools/componentizer/idioms/inline-owners-fixture.ll](../tools/componentizer/idioms/inline-owners-fixture.ll) | LLVM IR fixture: inline-owners-fixture.ll. |
| inline_assembly_inventory.cpp | [tools/componentizer/idioms/inline_assembly_inventory.cpp](../tools/componentizer/idioms/inline_assembly_inventory.cpp) | Read-only LLVM inventory for source assembly and retained callbr fault edges. |
| inline_owners.cpp | [tools/componentizer/idioms/inline_owners.cpp](../tools/componentizer/idioms/inline_owners.cpp) | Read-only inline-scope inventory. Missing debug scopes never exclude owners. |
| inlined_bodies.cpp | [tools/componentizer/idioms/inlined_bodies.cpp](../tools/componentizer/idioms/inlined_bodies.cpp) | Read-only evidence: surviving instructions attributed to inlined source bodies. |
| inlined_scalar_outputs.h | [tools/componentizer/idioms/inlined_scalar_outputs.h](../tools/componentizer/idioms/inlined_scalar_outputs.h) | Shared inlined scalar outputs definitions for idioms. |
| integer_field_observations.h | [tools/componentizer/idioms/integer_field_observations.h](../tools/componentizer/idioms/integer_field_observations.h) | Shared integer field observations definitions for idioms. |
| integer_result_abi.h | [tools/componentizer/idioms/integer_result_abi.h](../tools/componentizer/idioms/integer_result_abi.h) | Shared integer result abi definitions for idioms. |
| joined_writer_arguments.h | [tools/componentizer/idioms/joined_writer_arguments.h](../tools/componentizer/idioms/joined_writer_arguments.h) | Shared joined writer arguments definitions for idioms. |
| joined_writer_offsets.h | [tools/componentizer/idioms/joined_writer_offsets.h](../tools/componentizer/idioms/joined_writer_offsets.h) | Shared joined writer offsets definitions for idioms. |
| koperation_bindings.cpp | [tools/componentizer/idioms/koperation_bindings.cpp](../tools/componentizer/idioms/koperation_bindings.cpp) | Resolve instruction descriptors and Source complete-getter bindings through the shared body proof; never select Native imports by spelling. |
| koperation_descriptors.h | [tools/componentizer/idioms/koperation_descriptors.h](../tools/componentizer/idioms/koperation_descriptors.h) | Shared koperation descriptors definitions for idioms. |
| linker-storage-fixture.c | [tools/componentizer/idioms/linker-storage-fixture.c](../tools/componentizer/idioms/linker-storage-fixture.c) | Test input for idioms: linker storage fixture. |
| linker-storage-fixture.lds | [tools/componentizer/idioms/linker-storage-fixture.lds](../tools/componentizer/idioms/linker-storage-fixture.lds) | Test input for idioms: linker storage fixture. |
| linker_storage.cpp | [tools/componentizer/idioms/linker_storage.cpp](../tools/componentizer/idioms/linker_storage.cpp) | Retain linker-script zero-filled reservations as ordinary LLVM storage. |
| literal_pointer_storage.h | [tools/componentizer/idioms/literal_pointer_storage.h](../tools/componentizer/idioms/literal_pointer_storage.h) | Shared literal pointer storage definitions for idioms. |
| loaded_word_reads.h | [tools/componentizer/idioms/loaded_word_reads.h](../tools/componentizer/idioms/loaded_word_reads.h) | Shared loaded word reads definitions for idioms. |
| local-layout-btf-control.c | [tools/componentizer/idioms/local-layout-btf-control.c](../tools/componentizer/idioms/local-layout-btf-control.c) | Test-only BTF variants: duplicate a tag or change its declared field offset. |
| local-layout-fixture.c | [tools/componentizer/idioms/local-layout-fixture.c](../tools/componentizer/idioms/local-layout-fixture.c) | Test input for idioms: local layout fixture. |
| local_layouts.cpp | [tools/componentizer/idioms/local_layouts.cpp](../tools/componentizer/idioms/local_layouts.cpp) | Read-only nominal local-layout inventory; no pointer or admission authority. |
| local_suffix_sets.h | [tools/componentizer/idioms/local_suffix_sets.h](../tools/componentizer/idioms/local_suffix_sets.h) | Shared local suffix sets definitions for idioms. |
| locked_bits_footprint.h | [tools/componentizer/idioms/locked_bits_footprint.h](../tools/componentizer/idioms/locked_bits_footprint.h) | Shared locked bits footprint definitions for idioms. |
| loop_backedge_exit.h | [tools/componentizer/idioms/loop_backedge_exit.h](../tools/componentizer/idioms/loop_backedge_exit.h) | Shared loop backedge exit definitions for idioms. |
| memory_loops.cpp | [tools/componentizer/idioms/memory_loops.cpp](../tools/componentizer/idioms/memory_loops.cpp) | Lower unsupported constant/dynamic memory intrinsics through LLVM loops, retaining overlap and volatile access flags. |
| multidigit_induction.h | [tools/componentizer/idioms/multidigit_induction.h](../tools/componentizer/idioms/multidigit_induction.h) | Shared multidigit induction definitions for idioms. |
| mutable_address_copies.h | [tools/componentizer/idioms/mutable_address_copies.h](../tools/componentizer/idioms/mutable_address_copies.h) | Shared mutable address copies definitions for idioms. |
| narrow_atomic_bits.h | [tools/componentizer/idioms/narrow_atomic_bits.h](../tools/componentizer/idioms/narrow_atomic_bits.h) | Shared narrow atomic bits definitions for idioms. |
| narrow_bit_search.h | [tools/componentizer/idioms/narrow_bit_search.h](../tools/componentizer/idioms/narrow_bit_search.h) | Recover a low-byte binary search without guessing from a function name. |
| native_inlined_object_view.h | [tools/componentizer/idioms/native_inlined_object_view.h](../tools/componentizer/idioms/native_inlined_object_view.h) | Shared native inlined object view definitions for idioms. |
| native_memory_effects.h | [tools/componentizer/idioms/native_memory_effects.h](../tools/componentizer/idioms/native_memory_effects.h) | Shared native memory effects definitions for idioms. |
| native_returned_storage.h | [tools/componentizer/idioms/native_returned_storage.h](../tools/componentizer/idioms/native_returned_storage.h) | Shared native returned storage definitions for idioms. |
| native_used_fields.h | [tools/componentizer/idioms/native_used_fields.h](../tools/componentizer/idioms/native_used_fields.h) | Shared native used fields definitions for idioms. |
| native_va_lists.h | [tools/componentizer/idioms/native_va_lists.h](../tools/componentizer/idioms/native_va_lists.h) | Retain the native SysV GPR va_list layout and derive width-correct selective save/overflow requirements from shared typed tail facts. |
| nonnull_pointer_fields.h | [tools/componentizer/idioms/nonnull_pointer_fields.h](../tools/componentizer/idioms/nonnull_pointer_fields.h) | Shared nonnull pointer fields definitions for idioms. |
| numeric_address_uses.h | [tools/componentizer/idioms/numeric_address_uses.h](../tools/componentizer/idioms/numeric_address_uses.h) | Shared numeric address uses definitions for idioms. |
| numeric_pointer_reads.h | [tools/componentizer/idioms/numeric_pointer_reads.h](../tools/componentizer/idioms/numeric_pointer_reads.h) | Shared numeric pointer reads definitions for idioms. |
| numeric_union_storage.h | [tools/componentizer/idioms/numeric_union_storage.h](../tools/componentizer/idioms/numeric_union_storage.h) | Shared numeric union storage definitions for idioms. |
| object_writes.h | [tools/componentizer/idioms/object_writes.h](../tools/componentizer/idioms/object_writes.h) | Shared object writes definitions for idioms. |
| opaque_record_arguments.h | [tools/componentizer/idioms/opaque_record_arguments.h](../tools/componentizer/idioms/opaque_record_arguments.h) | Shared opaque record arguments definitions for idioms. |
| optional_record_writers.h | [tools/componentizer/idioms/optional_record_writers.h](../tools/componentizer/idioms/optional_record_writers.h) | Shared optional record writers definitions for idioms. |
| parallel_pointer_selects.h | [tools/componentizer/idioms/parallel_pointer_selects.h](../tools/componentizer/idioms/parallel_pointer_selects.h) | Shared parallel pointer selects definitions for idioms. |
| partition.cpp | [tools/componentizer/idioms/partition.cpp](../tools/componentizer/idioms/partition.cpp) | Analysis-only partition of LLVM structure inventory with measured call edges. |
| percpu_address.h | [tools/componentizer/idioms/percpu_address.h](../tools/componentizer/idioms/percpu_address.h) | Shared percpu address definitions for idioms. |
| percpu_area_types.h | [tools/componentizer/idioms/percpu_area_types.h](../tools/componentizer/idioms/percpu_area_types.h) | Shared percpu area types definitions for idioms. |
| percpu_current_offset.h | [tools/componentizer/idioms/percpu_current_offset.h](../tools/componentizer/idioms/percpu_current_offset.h) | Shared percpu current offset definitions for idioms. |
| percpu_effects.h | [tools/componentizer/idioms/percpu_effects.h](../tools/componentizer/idioms/percpu_effects.h) | Shared percpu effects definitions for idioms. |
| percpu_instance_expression.h | [tools/componentizer/idioms/percpu_instance_expression.h](../tools/componentizer/idioms/percpu_instance_expression.h) | Shared percpu instance expression definitions for idioms. |
| percpu_local_bits.h | [tools/componentizer/idioms/percpu_local_bits.h](../tools/componentizer/idioms/percpu_local_bits.h) | Shared percpu local bits definitions for idioms. |
| percpu_local_bits_data.h | [tools/componentizer/idioms/percpu_local_bits_data.h](../tools/componentizer/idioms/percpu_local_bits_data.h) | Shared percpu local bits data definitions for idioms. |
| percpu_local_effects.h | [tools/componentizer/idioms/percpu_local_effects.h](../tools/componentizer/idioms/percpu_local_effects.h) | Shared percpu local effects definitions for idioms. |
| percpu_pointer_type.h | [tools/componentizer/idioms/percpu_pointer_type.h](../tools/componentizer/idioms/percpu_pointer_type.h) | Shared percpu pointer type definitions for idioms. |
| percpu_selection.h | [tools/componentizer/idioms/percpu_selection.h](../tools/componentizer/idioms/percpu_selection.h) | Shared percpu selection definitions for idioms. |
| percpu_sources.h | [tools/componentizer/idioms/percpu_sources.h](../tools/componentizer/idioms/percpu_sources.h) | Shared percpu sources definitions for idioms. |
| percpu_store_footprint.h | [tools/componentizer/idioms/percpu_store_footprint.h](../tools/componentizer/idioms/percpu_store_footprint.h) | Shared percpu store footprint definitions for idioms. |
| percpu_symbol_types.h | [tools/componentizer/idioms/percpu_symbol_types.h](../tools/componentizer/idioms/percpu_symbol_types.h) | Bind actual per-CPU symbol/layout and typed-producer facts; distinguish instruction payload encoding from callable contracts. |
| periodic_read_loops.h | [tools/componentizer/idioms/periodic_read_loops.h](../tools/componentizer/idioms/periodic_read_loops.h) | Shared periodic read loops definitions for idioms. |
| pointer-argument-bits-fixture.ll | [tools/componentizer/idioms/pointer-argument-bits-fixture.ll](../tools/componentizer/idioms/pointer-argument-bits-fixture.ll) | LLVM IR fixture: pointer-argument-bits-fixture.ll. |
| pointer-argument-chain-fixture.ll | [tools/componentizer/idioms/pointer-argument-chain-fixture.ll](../tools/componentizer/idioms/pointer-argument-chain-fixture.ll) | LLVM IR fixture: pointer-argument-chain-fixture.ll. |
| pointer-identities-fixture.ll | [tools/componentizer/idioms/pointer-identities-fixture.ll](../tools/componentizer/idioms/pointer-identities-fixture.ll) | LLVM IR fixture: pointer-identities-fixture.ll. |
| pointer-induction-fixture.ll | [tools/componentizer/idioms/pointer-induction-fixture.ll](../tools/componentizer/idioms/pointer-induction-fixture.ll) | LLVM IR fixture: pointer-induction-fixture.ll. |
| pointer-observations-fixture.ll | [tools/componentizer/idioms/pointer-observations-fixture.ll](../tools/componentizer/idioms/pointer-observations-fixture.ll) | LLVM IR fixture: pointer-observations-fixture.ll. |
| pointer-register-state-fixture.ll | [tools/componentizer/idioms/pointer-register-state-fixture.ll](../tools/componentizer/idioms/pointer-register-state-fixture.ll) | LLVM IR fixture: pointer-register-state-fixture.ll. |
| pointer_argument_bits.cpp | [tools/componentizer/idioms/pointer_argument_bits.cpp](../tools/componentizer/idioms/pointer_argument_bits.cpp) | Move exact address projections to proved scalar expressions at private calls. |
| pointer_exchange_values.h | [tools/componentizer/idioms/pointer_exchange_values.h](../tools/componentizer/idioms/pointer_exchange_values.h) | Shared pointer exchange values definitions for idioms. |
| pointer_field_postconditions.h | [tools/componentizer/idioms/pointer_field_postconditions.h](../tools/componentizer/idioms/pointer_field_postconditions.h) | Shared pointer field postconditions definitions for idioms. |
| pointer_identities.cpp | [tools/componentizer/idioms/pointer_identities.cpp](../tools/componentizer/idioms/pointer_identities.cpp) | Reuse a dominating pointer when scalar evolution proves an exact identity. |
| pointer_induction.cpp | [tools/componentizer/idioms/pointer_induction.cpp](../tools/componentizer/idioms/pointer_induction.cpp) | Express coupled pointer/count recurrences using the existing pointer origin. |
| pointer_low_bits.cpp | [tools/componentizer/idioms/pointer_low_bits.cpp](../tools/componentizer/idioms/pointer_low_bits.cpp) | Preserve aligned pointer encodings and recover their scalar tag bits. |
| pointer_observations.cpp | [tools/componentizer/idioms/pointer_observations.cpp](../tools/componentizer/idioms/pointer_observations.cpp) | Read-only address-observation census. No migration or admission rule. |
| pointer_predicates.h | [tools/componentizer/idioms/pointer_predicates.h](../tools/componentizer/idioms/pointer_predicates.h) | Shared pointer predicates definitions for idioms. |
| pointer_register_state.cpp | [tools/componentizer/idioms/pointer_register_state.cpp](../tools/componentizer/idioms/pointer_register_state.cpp) | Recover pointer SSA from full-width integral assembly register arithmetic. |
| pointer_representation_stores.h | [tools/componentizer/idioms/pointer_representation_stores.h](../tools/componentizer/idioms/pointer_representation_stores.h) | Shared pointer representation stores definitions for idioms. |
| pointer_ssa_origin.h | [tools/componentizer/idioms/pointer_ssa_origin.h](../tools/componentizer/idioms/pointer_ssa_origin.h) | Shared pointer ssa origin definitions for idioms. |
| private-encoded-slots-fixture.ll | [tools/componentizer/idioms/private-encoded-slots-fixture.ll](../tools/componentizer/idioms/private-encoded-slots-fixture.ll) | LLVM IR fixture: private-encoded-slots-fixture.ll. |
| private_argument_equalities.h | [tools/componentizer/idioms/private_argument_equalities.h](../tools/componentizer/idioms/private_argument_equalities.h) | Preserve an equality already established by every direct private caller. |
| private_encoded_slots.h | [tools/componentizer/idioms/private_encoded_slots.h](../tools/componentizer/idioms/private_encoded_slots.h) | Preserve a proven private encoded word's pointer base as compiler state. |
| private_global_facts.cpp | [tools/componentizer/idioms/private_global_facts.cpp](../tools/componentizer/idioms/private_global_facts.cpp) | Recover constant slot facts before every call to a closed leaf. |
| private_pointer_spills.h | [tools/componentizer/idioms/private_pointer_spills.h](../tools/componentizer/idioms/private_pointer_spills.h) | Shared private pointer spills definitions for idioms. |
| private_scalar_ranges.cpp | [tools/componentizer/idioms/private_scalar_ranges.cpp](../tools/componentizer/idioms/private_scalar_ranges.cpp) | Carry LLVM-proven scalar bounds across private reloads and minimum distances. |
| private_scalar_ranges_fixture.c | [tools/componentizer/idioms/private_scalar_ranges_fixture.c](../tools/componentizer/idioms/private_scalar_ranges_fixture.c) | Test input for idioms: private scalar ranges fixture. |
| private_scalar_ranges_support.c | [tools/componentizer/idioms/private_scalar_ranges_support.c](../tools/componentizer/idioms/private_scalar_ranges_support.c) | Implement private scalar ranges support in idioms. |
| private_tag_facts.h | [tools/componentizer/idioms/private_tag_facts.h](../tools/componentizer/idioms/private_tag_facts.h) | Transfer proven low bits through private read-only calls, not pointer trust. |
| readonly_argument_contracts.h | [tools/componentizer/idioms/readonly_argument_contracts.h](../tools/componentizer/idioms/readonly_argument_contracts.h) | Shared source read-only argument proof. Describe it before outlining hides the original uses; the resulting untrusted interface grants no write, trust, bounds or lifetime permission. |
| readonly_record_arguments.h | [tools/componentizer/idioms/readonly_record_arguments.h](../tools/componentizer/idioms/readonly_record_arguments.h) | Shared readonly record arguments definitions for idioms. |
| readonly_record_views.h | [tools/componentizer/idioms/readonly_record_views.h](../tools/componentizer/idioms/readonly_record_views.h) | Shared readonly record views definitions for idioms. |
| readonly_source_types.h | [tools/componentizer/idioms/readonly_source_types.h](../tools/componentizer/idioms/readonly_source_types.h) | Shared readonly source types definitions for idioms. |
| record_representation_transfers.h | [tools/componentizer/idioms/record_representation_transfers.h](../tools/componentizer/idioms/record_representation_transfers.h) | Shared record representation transfers definitions for idioms. |
| recovered_record_writers.h | [tools/componentizer/idioms/recovered_record_writers.h](../tools/componentizer/idioms/recovered_record_writers.h) | Shared recovered record writers definitions for idioms. |
| required_object_arguments.h | [tools/componentizer/idioms/required_object_arguments.h](../tools/componentizer/idioms/required_object_arguments.h) | Shared required object arguments definitions for idioms. |
| required_writer_declarations.h | [tools/componentizer/idioms/required_writer_declarations.h](../tools/componentizer/idioms/required_writer_declarations.h) | Shared required writer declarations definitions for idioms. |
| rounded_indices.cpp | [tools/componentizer/idioms/rounded_indices.cpp](../tools/componentizer/idioms/rounded_indices.cpp) | Widen source-proved nonnegative rounded tail indices before decrementing. |
| same_object_pointer_differences.h | [tools/componentizer/idioms/same_object_pointer_differences.h](../tools/componentizer/idioms/same_object_pointer_differences.h) | Shared same object pointer differences definitions for idioms. |
| scalar-loop-count-fixture.ll | [tools/componentizer/idioms/scalar-loop-count-fixture.ll](../tools/componentizer/idioms/scalar-loop-count-fixture.ll) | LLVM IR fixture: scalar-loop-count-fixture.ll. |
| scalar_data_results.h | [tools/componentizer/idioms/scalar_data_results.h](../tools/componentizer/idioms/scalar_data_results.h) | Shared scalar data results definitions for idioms. |
| scalar_pair_progress.h | [tools/componentizer/idioms/scalar_pair_progress.h](../tools/componentizer/idioms/scalar_pair_progress.h) | Proved progress for unsigned pairs and pure contracted mask scans. |
| scalar_shift_counts.h | [tools/componentizer/idioms/scalar_shift_counts.h](../tools/componentizer/idioms/scalar_shift_counts.h) | Outline pure scalar calculations without losing facts needed by addresses. |
| scalar_source_bits.h | [tools/componentizer/idioms/scalar_source_bits.h](../tools/componentizer/idioms/scalar_source_bits.h) | Shared scalar source bits definitions for idioms. |
| scalar_source_storage.h | [tools/componentizer/idioms/scalar_source_storage.h](../tools/componentizer/idioms/scalar_source_storage.h) | Shared scalar source storage definitions for idioms. |
| scalar_store_authority_widths.h | [tools/componentizer/idioms/scalar_store_authority_widths.h](../tools/componentizer/idioms/scalar_store_authority_widths.h) | Shared scalar store authority widths definitions for idioms. |
| scalar_write_region.h | [tools/componentizer/idioms/scalar_write_region.h](../tools/componentizer/idioms/scalar_write_region.h) | Shared scalar write region definitions for idioms. |
| scaled-nonzero-guards-fixture.ll | [tools/componentizer/idioms/scaled-nonzero-guards-fixture.ll](../tools/componentizer/idioms/scaled-nonzero-guards-fixture.ll) | LLVM IR fixture: scaled-nonzero-guards-fixture.ll. |
| scaled_nonzero_guards.cpp | [tools/componentizer/idioms/scaled_nonzero_guards.cpp](../tools/componentizer/idioms/scaled_nonzero_guards.cpp) | Keep a nonzero guard on the same scalar quotient used by its guarded loop. |
| search_first_key.cpp | [tools/componentizer/idioms/search_first_key.cpp](../tools/componentizer/idioms/search_first_key.cpp) | Explicit agent proposal: probe the first element before a sorted-array search. This is opt-in for a named candidate, not an unconditional compiler rewrite. |
| shared_scalar_calls.cpp | [tools/componentizer/idioms/shared_scalar_calls.cpp](../tools/componentizer/idioms/shared_scalar_calls.cpp) | Implement shared scalar calls in idioms. |
| shared_scalar_calls.h | [tools/componentizer/idioms/shared_scalar_calls.h](../tools/componentizer/idioms/shared_scalar_calls.h) | Shared shared scalar calls definitions for idioms. |
| shift_loop_bounds.h | [tools/componentizer/idioms/shift_loop_bounds.h](../tools/componentizer/idioms/shift_loop_bounds.h) | Shared shift loop bounds definitions for idioms. |
| source-pointer-loop-bound-fixture.ll | [tools/componentizer/idioms/source-pointer-loop-bound-fixture.ll](../tools/componentizer/idioms/source-pointer-loop-bound-fixture.ll) | LLVM IR fixture: source-pointer-loop-bound-fixture.ll. |
| source_access_storage.h | [tools/componentizer/idioms/source_access_storage.h](../tools/componentizer/idioms/source_access_storage.h) | Shared source access storage definitions for idioms. |
| source_argument_storage.h | [tools/componentizer/idioms/source_argument_storage.h](../tools/componentizer/idioms/source_argument_storage.h) | Shared source argument storage definitions for idioms. |
| source_assembly_value_effects.h | [tools/componentizer/idioms/source_assembly_value_effects.h](../tools/componentizer/idioms/source_assembly_value_effects.h) | Shared source assembly value effects definitions for idioms. |
| source_call_field_writes.h | [tools/componentizer/idioms/source_call_field_writes.h](../tools/componentizer/idioms/source_call_field_writes.h) | Shared source call field writes definitions for idioms. |
| source_callable_abi.h | [tools/componentizer/idioms/source_callable_abi.h](../tools/componentizer/idioms/source_callable_abi.h) | Shared source callable abi definitions for idioms. |
| source_initializer_witnesses.h | [tools/componentizer/idioms/source_initializer_witnesses.h](../tools/componentizer/idioms/source_initializer_witnesses.h) | Shared source initializer witnesses definitions for idioms. |
| source_integer_bounds.h | [tools/componentizer/idioms/source_integer_bounds.h](../tools/componentizer/idioms/source_integer_bounds.h) | Shared source integer bounds definitions for idioms. |
| source_loop_progress.h | [tools/componentizer/idioms/source_loop_progress.h](../tools/componentizer/idioms/source_loop_progress.h) | Shared source loop progress definitions for idioms. |
| source_memory_effects.h | [tools/componentizer/idioms/source_memory_effects.h](../tools/componentizer/idioms/source_memory_effects.h) | Shared source memory effects definitions for idioms. |
| source_normal_returns.h | [tools/componentizer/idioms/source_normal_returns.h](../tools/componentizer/idioms/source_normal_returns.h) | Shared source normal returns definitions for idioms. |
| source_pointer_storage.h | [tools/componentizer/idioms/source_pointer_storage.h](../tools/componentizer/idioms/source_pointer_storage.h) | Shared source pointer storage definitions for idioms. |
| source_pointer_words.h | [tools/componentizer/idioms/source_pointer_words.h](../tools/componentizer/idioms/source_pointer_words.h) | Shared source pointer words definitions for idioms. |
| source_stored_integer_bounds.h | [tools/componentizer/idioms/source_stored_integer_bounds.h](../tools/componentizer/idioms/source_stored_integer_bounds.h) | Shared source stored integer bounds definitions for idioms. |
| source_write_identity.h | [tools/componentizer/idioms/source_write_identity.h](../tools/componentizer/idioms/source_write_identity.h) | Shared source write identity definitions for idioms. |
| stack_record_choices.cpp | [tools/componentizer/idioms/stack_record_choices.cpp](../tools/componentizer/idioms/stack_record_choices.cpp) | Expose fixed local record alternatives to ordinary scalar replacement. Keep each memory operation at its source point and execute exactly one arm. |
| stock_helper_reads.h | [tools/componentizer/idioms/stock_helper_reads.h](../tools/componentizer/idioms/stock_helper_reads.h) | Shared stock helper reads definitions for idioms. |
| strided_writer_offsets.h | [tools/componentizer/idioms/strided_writer_offsets.h](../tools/componentizer/idioms/strided_writer_offsets.h) | Shared strided writer offsets definitions for idioms. |
| structure-fixture.ll | [tools/componentizer/idioms/structure-fixture.ll](../tools/componentizer/idioms/structure-fixture.ll) | LLVM IR fixture: structure-fixture.ll. |
| structure.cpp | [tools/componentizer/idioms/structure.cpp](../tools/componentizer/idioms/structure.cpp) | Read-only configured-image structure census, not a partition/code generator. |
| subtraction_loops.h | [tools/componentizer/idioms/subtraction_loops.h](../tools/componentizer/idioms/subtraction_loops.h) | Replace pure unsigned repeated subtraction with its quotient/remainder. |
| test_address_scalar_calls.cpp | [tools/componentizer/idioms/test_address_scalar_calls.cpp](../tools/componentizer/idioms/test_address_scalar_calls.cpp) | Check address scalar calls in idioms. |
| test_address_scalar_calls.py | [tools/componentizer/idioms/test_address_scalar_calls.py](../tools/componentizer/idioms/test_address_scalar_calls.py) | Compiler controls; execution comparisons are in the KVM experiment. |
| test_affine_control_dependencies.py | [tools/componentizer/idioms/test_affine_control_dependencies.py](../tools/componentizer/idioms/test_affine_control_dependencies.py) | Check affine control dependencies in idioms. |
| test_assembly_calls.py | [tools/componentizer/idioms/test_assembly_calls.py](../tools/componentizer/idioms/test_assembly_calls.py) | Host checks: MC calls versus data, unknown operands and partial decoding. |
| test_assembly_value_writers.py | [tools/componentizer/idioms/test_assembly_value_writers.py](../tools/componentizer/idioms/test_assembly_value_writers.py) | Assembly value effects require a complete machine proof, never memory attributes. |
| test_atomic_retry_updates.py | [tools/componentizer/idioms/test_atomic_retry_updates.py](../tools/componentizer/idioms/test_atomic_retry_updates.py) | Ordinary atomic/scalar bitwise recovery; retry effects must survive. |
| test_atomic_stack_field_values.cpp | [tools/componentizer/idioms/test_atomic_stack_field_values.cpp](../tools/componentizer/idioms/test_atomic_stack_field_values.cpp) | Check atomic stack field values in idioms. |
| test_bit_write_footprints.cpp | [tools/componentizer/idioms/test_bit_write_footprints.cpp](../tools/componentizer/idioms/test_bit_write_footprints.cpp) | Check bit write footprints in idioms. |
| test_bitfield_cfg.cpp | [tools/componentizer/idioms/test_bitfield_cfg.cpp](../tools/componentizer/idioms/test_bitfield_cfg.cpp) | Check bitfield cfg in idioms. |
| test_bitfield_storage_arguments.py | [tools/componentizer/idioms/test_bitfield_storage_arguments.py](../tools/componentizer/idioms/test_bitfield_storage_arguments.py) | Bitfield memory contracts preserve storage accesses and the source layout. |
| test_bitfield_writes.py | [tools/componentizer/idioms/test_bitfield_writes.py](../tools/componentizer/idioms/test_bitfield_writes.py) | Source bit-mask declarations: preserve operations and refuse excess authority. |
| test_bitmap_scan_bounds.py | [tools/componentizer/idioms/test_bitmap_scan_bounds.py](../tools/componentizer/idioms/test_bitmap_scan_bounds.py) | Sparse bitmap progress and counterexamples to its source proof. |
| test_bitmap_word_progress.py | [tools/componentizer/idioms/test_bitmap_word_progress.py](../tools/componentizer/idioms/test_bitmap_word_progress.py) | Source bitmap/index pairs and counterexamples; host compiler controls. |
| test_borrowed_bytes.py | [tools/componentizer/idioms/test_borrowed_bytes.py](../tools/componentizer/idioms/test_borrowed_bytes.py) | A pointer field declares the source access path, never a payload extent. |
| test_bounded_pointer_writers.py | [tools/componentizer/idioms/test_bounded_pointer_writers.py](../tools/componentizer/idioms/test_bounded_pointer_writers.py) | Bounded array writers join one field fact; no admission claim. |
| test_buffer_cursor_windows.cpp | [tools/componentizer/idioms/test_buffer_cursor_windows.cpp](../tools/componentizer/idioms/test_buffer_cursor_windows.cpp) | Check buffer cursor windows in idioms. |
| test_buffer_cursor_windows.py | [tools/componentizer/idioms/test_buffer_cursor_windows.py](../tools/componentizer/idioms/test_buffer_cursor_windows.py) | Host source-proof diagnostics; no admission or kernel execution claim. |
| test_buffer_mov_windows.cpp | [tools/componentizer/idioms/test_buffer_mov_windows.cpp](../tools/componentizer/idioms/test_buffer_mov_windows.cpp) | Check buffer mov windows in idioms. |
| test_buffer_nonnull_contracts.cpp | [tools/componentizer/idioms/test_buffer_nonnull_contracts.cpp](../tools/componentizer/idioms/test_buffer_nonnull_contracts.cpp) | Check buffer nonnull contracts in idioms. |
| test_buffer_size_arguments.py | [tools/componentizer/idioms/test_buffer_size_arguments.py](../tools/componentizer/idioms/test_buffer_size_arguments.py) | Host checks for the generic source byte-buffer/count description. |
| test_buffer_suffix_sets.py | [tools/componentizer/idioms/test_buffer_suffix_sets.py](../tools/componentizer/idioms/test_buffer_suffix_sets.py) | Source suffix structure and absence-of-descriptor controls; KVM is separate. |
| test_bulk_copy_write_table.py | [tools/componentizer/idioms/test_bulk_copy_write_table.py](../tools/componentizer/idioms/test_bulk_copy_write_table.py) | Fixed source copies retain padding writes without granting pointer values. |
| test_bulk_writer_effects.py | [tools/componentizer/idioms/test_bulk_writer_effects.py](../tools/componentizer/idioms/test_bulk_writer_effects.py) | Complete/partial bulk writers, effect closure, and unchanged authority. |
| test_census.py | [tools/componentizer/idioms/test_census.py](../tools/componentizer/idioms/test_census.py) | Host checks for census measurements and its read-only property; no KVM claims. |
| test_closed_image_nonnull.cpp | [tools/componentizer/idioms/test_closed_image_nonnull.cpp](../tools/componentizer/idioms/test_closed_image_nonnull.cpp) | Check closed image nonnull in idioms. |
| test_coalesced_record_contracts.py | [tools/componentizer/idioms/test_coalesced_record_contracts.py](../tools/componentizer/idioms/test_coalesced_record_contracts.py) | Adjacent scalar fields grant a bounded ABI without rewriting instructions. |
| test_coalesced_scalar_stores.py | [tools/componentizer/idioms/test_coalesced_scalar_stores.py](../tools/componentizer/idioms/test_coalesced_scalar_stores.py) | One scalar-store family; host checks are diagnostics, not admission. |
| test_common_union_spans.py | [tools/componentizer/idioms/test_common_union_spans.py](../tools/componentizer/idioms/test_common_union_spans.py) | Check common union spans in idioms. |
| test_constant_copy_bytes.py | [tools/componentizer/idioms/test_constant_copy_bytes.py](../tools/componentizer/idioms/test_constant_copy_bytes.py) | Known bytes and complete pointer values retain their representations and identity. |
| test_constant_field_tables.py | [tools/componentizer/idioms/test_constant_field_tables.py](../tools/componentizer/idioms/test_constant_field_tables.py) | Exact immutable fields, padded records, and a wrapped cross-field address. |
| test_constant_loop_counts.py | [tools/componentizer/idioms/test_constant_loop_counts.py](../tools/componentizer/idioms/test_constant_loop_counts.py) | Compiler diagnostics; execution claims require the separate KVM pilot. |
| test_constant_pointer_arguments.py | [tools/componentizer/idioms/test_constant_pointer_arguments.py](../tools/componentizer/idioms/test_constant_pointer_arguments.py) | Constant address binding preserves real bodies, source types and other call sites. |
| test_constant_pointer_fields.py | [tools/componentizer/idioms/test_constant_pointer_fields.py](../tools/componentizer/idioms/test_constant_pointer_fields.py) | Immutable record fields keep initialized data addresses and NULL entries. |
| test_constant_pointer_offsets.py | [tools/componentizer/idioms/test_constant_pointer_offsets.py](../tools/componentizer/idioms/test_constant_pointer_offsets.py) | LLVM diagnostics; actual kernel execution is recorded by the assembly pilot. |
| test_constant_pointer_storage.py | [tools/componentizer/idioms/test_constant_pointer_storage.py](../tools/componentizer/idioms/test_constant_pointer_storage.py) | Dense pointer storage: preserve data identities, NULL and modular addresses. |
| test_constant_record_inputs.py | [tools/componentizer/idioms/test_constant_record_inputs.py](../tools/componentizer/idioms/test_constant_record_inputs.py) | Literal record inputs expose real initializer values without a new ABI. |
| test_constant_record_tables.py | [tools/componentizer/idioms/test_constant_record_tables.py](../tools/componentizer/idioms/test_constant_record_tables.py) | Mandatory immutable record walks expose real field values, not new bounds. |
| test_constant_storage_tables.py | [tools/componentizer/idioms/test_constant_storage_tables.py](../tools/componentizer/idioms/test_constant_storage_tables.py) | Check constant storage tables in idioms. |
| test_constant_table_loads.py | [tools/componentizer/idioms/test_constant_table_loads.py](../tools/componentizer/idioms/test_constant_table_loads.py) | Immutable data references survive lookup; actual object extents constrain folding. |
| test_constant_table_pool.py | [tools/componentizer/idioms/test_constant_table_pool.py](../tools/componentizer/idioms/test_constant_table_pool.py) | Bounded immutable integer reads use checked readonly constant storage. |
| test_constant_word_division.py | [tools/componentizer/idioms/test_constant_word_division.py](../tools/componentizer/idioms/test_constant_word_division.py) | Exact constant quotients, refusal controls and emitted BPF readback. |
| test_constructor_source_effects.cpp | [tools/componentizer/idioms/test_constructor_source_effects.cpp](../tools/componentizer/idioms/test_constructor_source_effects.cpp) | Check constructor source effects in idioms. |
| test_container_argument_contracts.py | [tools/componentizer/idioms/test_container_argument_contracts.py](../tools/componentizer/idioms/test_container_argument_contracts.py) | Host controls for enclosing-object argument descriptions; no KVM claim. |
| test_container_vocabulary.cpp | [tools/componentizer/idioms/test_container_vocabulary.cpp](../tools/componentizer/idioms/test_container_vocabulary.cpp) | Check container vocabulary in idioms. |
| test_container_vocabulary.py | [tools/componentizer/idioms/test_container_vocabulary.py](../tools/componentizer/idioms/test_container_vocabulary.py) | Host checks for verifier vocabulary in BTF containing legacy namesakes. |
| test_coupled_bounds.py | [tools/componentizer/idioms/test_coupled_bounds.py](../tools/componentizer/idioms/test_coupled_bounds.py) | Host controls for the guarded coupled-index exit; no admission claim. |
| test_cpu_pointer_writer_sources.cpp | [tools/componentizer/idioms/test_cpu_pointer_writer_sources.cpp](../tools/componentizer/idioms/test_cpu_pointer_writer_sources.cpp) | Check cpu pointer writer sources in idioms. |
| test_cpu_pointer_writer_sources.py | [tools/componentizer/idioms/test_cpu_pointer_writer_sources.py](../tools/componentizer/idioms/test_cpu_pointer_writer_sources.py) | Decode the original typed CPU producer before lowering; no read promotion. |
| test_cursor_reload_graphs.cpp | [tools/componentizer/idioms/test_cursor_reload_graphs.cpp](../tools/componentizer/idioms/test_cursor_reload_graphs.cpp) | Check cursor reload graphs in idioms. |
| test_cursor_reload_graphs.py | [tools/componentizer/idioms/test_cursor_reload_graphs.py](../tools/componentizer/idioms/test_cursor_reload_graphs.py) | Close cursor reads through exact scalar record fields and optimized local bindings. |
| test_cursor_result_offsets.py | [tools/componentizer/idioms/test_cursor_result_offsets.py](../tools/componentizer/idioms/test_cursor_result_offsets.py) | Same-object writer results retain their pointer meaning across unit ABIs. |
| test_debug_parameters.py | [tools/componentizer/idioms/test_debug_parameters.py](../tools/componentizer/idioms/test_debug_parameters.py) | Direct compiler parameter origins: source layouts, never pointer authority. |
| test_embedded_writer_fields.py | [tools/componentizer/idioms/test_embedded_writer_fields.py](../tools/componentizer/idioms/test_embedded_writer_fields.py) | Host checks for exact helper writes through embedded source arguments. |
| test_embedded_writer_objects.cpp | [tools/componentizer/idioms/test_embedded_writer_objects.cpp](../tools/componentizer/idioms/test_embedded_writer_objects.cpp) | Check embedded writer objects in idioms. |
| test_empty_record_clear.cpp | [tools/componentizer/idioms/test_empty_record_clear.cpp](../tools/componentizer/idioms/test_empty_record_clear.cpp) | Check empty record clear in idioms. |
| test_empty_record_clear.py | [tools/componentizer/idioms/test_empty_record_clear.py](../tools/componentizer/idioms/test_empty_record_clear.py) | Host source-layout diagnostics; execution evidence is reported separately. |
| test_enclosing_record_writers.py | [tools/componentizer/idioms/test_enclosing_record_writers.py](../tools/componentizer/idioms/test_enclosing_record_writers.py) | Check enclosing record writers in idioms. |
| test_exact_loop_counts.py | [tools/componentizer/idioms/test_exact_loop_counts.py](../tools/componentizer/idioms/test_exact_loop_counts.py) | Host compiler diagnostics for exact variable loop counts, not KVM evidence. |
| test_field_authority.c | [tools/componentizer/idioms/test_field_authority.c](../tools/componentizer/idioms/test_field_authority.c) | Check field authority in idioms. |
| test_field_authority_load.c | [tools/componentizer/idioms/test_field_authority_load.c](../tools/componentizer/idioms/test_field_authority_load.c) | Check field authority load in idioms. |
| test_field_write_table.py | [tools/componentizer/idioms/test_field_write_table.py](../tools/componentizer/idioms/test_field_write_table.py) | Host controls for whole-image scalar declarations; no admission claim. |
| test_finite_data_addresses.cpp | [tools/componentizer/idioms/test_finite_data_addresses.cpp](../tools/componentizer/idioms/test_finite_data_addresses.cpp) | Check finite data addresses in idioms. |
| test_finite_effect_loops.py | [tools/componentizer/idioms/test_finite_effect_loops.py](../tools/componentizer/idioms/test_finite_effect_loops.py) | Check finite effect loops in idioms. |
| test_finite_global_loads.py | [tools/componentizer/idioms/test_finite_global_loads.py](../tools/componentizer/idioms/test_finite_global_loads.py) | Real mutable reads retain updates and modular addresses; unsafe shapes stay loads. |
| test_finite_loop_calls.py | [tools/componentizer/idioms/test_finite_loop_calls.py](../tools/componentizer/idioms/test_finite_loop_calls.py) | Exact outputs/effects, unchanged general callers, and ordinary call refusals. |
| test_finite_record_loads.py | [tools/componentizer/idioms/test_finite_record_loads.py](../tools/componentizer/idioms/test_finite_record_loads.py) | Mutable record fields keep their exact loads, including modular row addresses. |
| test_finite_recursion.py | [tools/componentizer/idioms/test_finite_recursion.py](../tools/componentizer/idioms/test_finite_recursion.py) | Constant recursive edges: source effects, dynamic cycles and debug owners. |
| test_finite_recursion_pass.cpp | [tools/componentizer/idioms/test_finite_recursion_pass.cpp](../tools/componentizer/idioms/test_finite_recursion_pass.cpp) | Check finite recursion pass in idioms. |
| test_finite_recursion_units.py | [tools/componentizer/idioms/test_finite_recursion_units.py](../tools/componentizer/idioms/test_finite_recursion_units.py) | Preparation keeps source ABIs while extraction retains terminating copies. |
| test_finite_scalar_domains.py | [tools/componentizer/idioms/test_finite_scalar_domains.py](../tools/componentizer/idioms/test_finite_scalar_domains.py) | Host controls for exhaustive transfer of source-bounded scalar domains. |
| test_finite_symbol_results.cpp | [tools/componentizer/idioms/test_finite_symbol_results.cpp](../tools/componentizer/idioms/test_finite_symbol_results.cpp) | Check finite symbol results in idioms. |
| test_finite_symbol_results.py | [tools/componentizer/idioms/test_finite_symbol_results.py](../tools/componentizer/idioms/test_finite_symbol_results.py) | Finite result decoding preserves bytes, NULL, identity and source effects. |
| test_fixed_global_array_indices.py | [tools/componentizer/idioms/test_fixed_global_array_indices.py](../tools/componentizer/idioms/test_fixed_global_array_indices.py) | Scoped LLVM controls; host execution is diagnostic, not kernel evidence. |
| test_fixed_memory_equality.py | [tools/componentizer/idioms/test_fixed_memory_equality.py](../tools/componentizer/idioms/test_fixed_memory_equality.py) | Equality libcall semantics and closed unowned representation readers. |
| test_forwarded_buffer_arguments.py | [tools/componentizer/idioms/test_forwarded_buffer_arguments.py](../tools/componentizer/idioms/test_forwarded_buffer_arguments.py) | Scoped host controls for unchanged, checked buffer/count forwarding. |
| test_forwarded_cursor_reads.cpp | [tools/componentizer/idioms/test_forwarded_cursor_reads.cpp](../tools/componentizer/idioms/test_forwarded_cursor_reads.cpp) | Check forwarded cursor reads in idioms. |
| test_forwarded_cursor_reads.py | [tools/componentizer/idioms/test_forwarded_cursor_reads.py](../tools/componentizer/idioms/test_forwarded_cursor_reads.py) | Prepared read-result forwarding closes caller result uses and rechecks definitions. |
| test_frame_addresses.cpp | [tools/componentizer/idioms/test_frame_addresses.cpp](../tools/componentizer/idioms/test_frame_addresses.cpp) | Check frame addresses in idioms. |
| test_function_names.py | [tools/componentizer/idioms/test_function_names.py](../tools/componentizer/idioms/test_function_names.py) | Match loaded BTF names to distinct source symbols without suffix guessing. |
| test_generated_field_hints.cpp | [tools/componentizer/idioms/test_generated_field_hints.cpp](../tools/componentizer/idioms/test_generated_field_hints.cpp) | Check generated field hints in idioms. |
| test_generated_field_hints.py | [tools/componentizer/idioms/test_generated_field_hints.py](../tools/componentizer/idioms/test_generated_field_hints.py) | Generated obligations, source ordering, and open/unknown writer controls. |
| test_global_record_field_reads.py | [tools/componentizer/idioms/test_global_record_field_reads.py](../tools/componentizer/idioms/test_global_record_field_reads.py) | Allocation tails and excluded access domains; host checks are diagnostics. |
| test_global_write_contract.py | [tools/componentizer/idioms/test_global_write_contract.py](../tools/componentizer/idioms/test_global_write_contract.py) | Exact source-global contracts retain instructions and reject unsafe shapes. |
| test_global_write_identity.py | [tools/componentizer/idioms/test_global_write_identity.py](../tools/componentizer/idioms/test_global_write_identity.py) | A VAR's declared typedef names its write authority, not its stripped layout. |
| test_guarded_integer_roundtrips.py | [tools/componentizer/idioms/test_guarded_integer_roundtrips.py](../tools/componentizer/idioms/test_guarded_integer_roundtrips.py) | LLVM diagnostics for source-guarded narrowing; KVM evidence is separate. |
| test_hardware_fences.py | [tools/componentizer/idioms/test_hardware_fences.py](../tools/componentizer/idioms/test_hardware_fences.py) | Compiler diagnostics for full barriers; no KVM execution claim. |
| test_header_loop_exits.cpp | [tools/componentizer/idioms/test_header_loop_exits.cpp](../tools/componentizer/idioms/test_header_loop_exits.cpp) | Check header loop exits in idioms. |
| test_image_bound_writers.py | [tools/componentizer/idioms/test_image_bound_writers.py](../tools/componentizer/idioms/test_image_bound_writers.py) | Call/return bounds reach actual field writers without changing authority. |
| test_image_field_construction.cpp | [tools/componentizer/idioms/test_image_field_construction.cpp](../tools/componentizer/idioms/test_image_field_construction.cpp) | Check image field construction in idioms. |
| test_image_field_construction.py | [tools/componentizer/idioms/test_image_field_construction.py](../tools/componentizer/idioms/test_image_field_construction.py) | Optional actual-call construction rows preserve ordinary field outputs. |
| test_image_global_pointer_cells.cpp | [tools/componentizer/idioms/test_image_global_pointer_cells.cpp](../tools/componentizer/idioms/test_image_global_pointer_cells.cpp) | Check image global pointer cells in idioms. |
| test_image_integer_bounds.cpp | [tools/componentizer/idioms/test_image_integer_bounds.cpp](../tools/componentizer/idioms/test_image_integer_bounds.cpp) | Check image integer bounds in idioms. |
| test_image_integer_contracts.cpp | [tools/componentizer/idioms/test_image_integer_contracts.cpp](../tools/componentizer/idioms/test_image_integer_contracts.cpp) | Check image integer contracts in idioms. |
| test_image_integer_contracts.py | [tools/componentizer/idioms/test_image_integer_contracts.py](../tools/componentizer/idioms/test_image_integer_contracts.py) | Generated integer contracts retain all-caller proof and source widths. |
| test_image_nonnull_arguments.cpp | [tools/componentizer/idioms/test_image_nonnull_arguments.cpp](../tools/componentizer/idioms/test_image_nonnull_arguments.cpp) | Check image nonnull arguments in idioms. |
| test_image_nonnull_assembly.cpp | [tools/componentizer/idioms/test_image_nonnull_assembly.cpp](../tools/componentizer/idioms/test_image_nonnull_assembly.cpp) | Check image nonnull assembly in idioms. |
| test_image_nonnull_contracts.cpp | [tools/componentizer/idioms/test_image_nonnull_contracts.cpp](../tools/componentizer/idioms/test_image_nonnull_contracts.cpp) | Check image nonnull contracts in idioms. |
| test_incoming_address_copies.cpp | [tools/componentizer/idioms/test_incoming_address_copies.cpp](../tools/componentizer/idioms/test_incoming_address_copies.cpp) | Check incoming address copies in idioms. |
| test_incoming_address_copies.py | [tools/componentizer/idioms/test_incoming_address_copies.py](../tools/componentizer/idioms/test_incoming_address_copies.py) | Saving an incoming read address cannot create writable pointee authority. |
| test_indexed_object_arguments.cpp | [tools/componentizer/idioms/test_indexed_object_arguments.cpp](../tools/componentizer/idioms/test_indexed_object_arguments.cpp) | Check indexed object arguments in idioms. |
| test_induction_writer_slots.py | [tools/componentizer/idioms/test_induction_writer_slots.py](../tools/componentizer/idioms/test_induction_writer_slots.py) | Original bounded loops clear/link only complete declared pointer slots. |
| test_inferred_read_roles.cpp | [tools/componentizer/idioms/test_inferred_read_roles.cpp](../tools/componentizer/idioms/test_inferred_read_roles.cpp) | Check inferred read roles in idioms. |
| test_inferred_read_roles.py | [tools/componentizer/idioms/test_inferred_read_roles.py](../tools/componentizer/idioms/test_inferred_read_roles.py) | Recover only inferred, fully rechecked scalar-read interfaces. |
| test_inlined_scalar_outputs.py | [tools/componentizer/idioms/test_inlined_scalar_outputs.py](../tools/componentizer/idioms/test_inlined_scalar_outputs.py) | Host diagnostics for complete source output views in integer register adapters. |
| test_instruction_pointer_writers.py | [tools/componentizer/idioms/test_instruction_pointer_writers.py](../tools/componentizer/idioms/test_instruction_pointer_writers.py) | Check instruction pointer writers in idioms. |
| test_instruction_reader_arguments.cpp | [tools/componentizer/idioms/test_instruction_reader_arguments.cpp](../tools/componentizer/idioms/test_instruction_reader_arguments.cpp) | Check instruction reader arguments in idioms. |
| test_integer_sret_abi.py | [tools/componentizer/idioms/test_integer_sret_abi.py](../tools/componentizer/idioms/test_integer_sret_abi.py) | Check integer hidden-result storage and separately parsed component ABIs. |
| test_iterator_induction.py | [tools/componentizer/idioms/test_iterator_induction.py](../tools/componentizer/idioms/test_iterator_induction.py) | Iterator-derived affine counters preserve source exits and memory effects. |
| test_joined_source_access_storage.py | [tools/componentizer/idioms/test_joined_source_access_storage.py](../tools/componentizer/idioms/test_joined_source_access_storage.py) | All source address alternatives must retain exact store authority. |
| test_joined_write_destinations.py | [tools/componentizer/idioms/test_joined_write_destinations.py](../tools/componentizer/idioms/test_joined_write_destinations.py) | Destination joins name source writes without supplying pointer facts. |
| test_joined_writer_offsets.cpp | [tools/componentizer/idioms/test_joined_writer_offsets.cpp](../tools/componentizer/idioms/test_joined_writer_offsets.cpp) | Check joined writer offsets in idioms. |
| test_koperation_bindings.cpp | [tools/componentizer/idioms/test_koperation_bindings.cpp](../tools/componentizer/idioms/test_koperation_bindings.cpp) | Check koperation bindings in idioms. |
| test_large_constant_fields.py | [tools/componentizer/idioms/test_large_constant_fields.py](../tools/componentizer/idioms/test_large_constant_fields.py) | Proved immutable scalar lookups use compact literals; other reads stay real. |
| test_linker_storage.py | [tools/componentizer/idioms/test_linker_storage.py](../tools/componentizer/idioms/test_linker_storage.py) | Linker storage compiler checks; host comparisons are diagnostics only. |
| test_literal_pointer_storage.py | [tools/componentizer/idioms/test_literal_pointer_storage.py](../tools/componentizer/idioms/test_literal_pointer_storage.py) | Check literal pointer storage in idioms. |
| test_loaded_address_offsets.cpp | [tools/componentizer/idioms/test_loaded_address_offsets.cpp](../tools/componentizer/idioms/test_loaded_address_offsets.cpp) | Check loaded address offsets in idioms. |
| test_loaded_induction_fields.cpp | [tools/componentizer/idioms/test_loaded_induction_fields.cpp](../tools/componentizer/idioms/test_loaded_induction_fields.cpp) | Check loaded induction fields in idioms. |
| test_local_atomic_footprint.cpp | [tools/componentizer/idioms/test_local_atomic_footprint.cpp](../tools/componentizer/idioms/test_local_atomic_footprint.cpp) | Check local atomic footprint in idioms. |
| test_local_pointer_storage.cpp | [tools/componentizer/idioms/test_local_pointer_storage.cpp](../tools/componentizer/idioms/test_local_pointer_storage.cpp) | Check local pointer storage in idioms. |
| test_local_suffix_sets.cpp | [tools/componentizer/idioms/test_local_suffix_sets.cpp](../tools/componentizer/idioms/test_local_suffix_sets.cpp) | Check local suffix sets in idioms. |
| test_local_suffix_sets.py | [tools/componentizer/idioms/test_local_suffix_sets.py](../tools/componentizer/idioms/test_local_suffix_sets.py) | Check exact local suffix windows, source store metadata and all output bytes. |
| test_local_suffix_sets_native.cpp | [tools/componentizer/idioms/test_local_suffix_sets_native.cpp](../tools/componentizer/idioms/test_local_suffix_sets_native.cpp) | Check local suffix sets native in idioms. |
| test_local_write_footprints.cpp | [tools/componentizer/idioms/test_local_write_footprints.cpp](../tools/componentizer/idioms/test_local_write_footprints.cpp) | Check local write footprints in idioms. |
| test_locked_bits.py | [tools/componentizer/idioms/test_locked_bits.py](../tools/componentizer/idioms/test_locked_bits.py) | Decoded subword LOCK AND/OR/XOR: width, side effects and field footprints. |
| test_locked_write_contract.py | [tools/componentizer/idioms/test_locked_write_contract.py](../tools/componentizer/idioms/test_locked_write_contract.py) | Check decoded subword write declarations using a real original source unit. |
| test_lowered_bit_authority.py | [tools/componentizer/idioms/test_lowered_bit_authority.py](../tools/componentizer/idioms/test_lowered_bit_authority.py) | Replay a lowered bit writer; destination rows supply no pointer-value facts. |
| test_memory_call_arguments.py | [tools/componentizer/idioms/test_memory_call_arguments.py](../tools/componentizer/idioms/test_memory_call_arguments.py) | Memory-call ABI placement retains source effects, interfaces and open edges. |
| test_memory_intrinsic_arguments.cpp | [tools/componentizer/idioms/test_memory_intrinsic_arguments.cpp](../tools/componentizer/idioms/test_memory_intrinsic_arguments.cpp) | Check memory intrinsic arguments in idioms. |
| test_memory_loops.py | [tools/componentizer/idioms/test_memory_loops.py](../tools/componentizer/idioms/test_memory_loops.py) | Check memory-loop byte semantics, overlap, zero lengths, volatility and unchanged neighboring accesses. |
| test_minimum_distance.py | [tools/componentizer/idioms/test_minimum_distance.py](../tools/componentizer/idioms/test_minimum_distance.py) | Host controls for bounds of an unsigned minimum distance in a closed graph. |
| test_mixed_subtraction_loops.py | [tools/componentizer/idioms/test_mixed_subtraction_loops.py](../tools/componentizer/idioms/test_mixed_subtraction_loops.py) | Subtraction summaries preserve each accumulator's original arithmetic width. |
| test_mutable_address_copies.cpp | [tools/componentizer/idioms/test_mutable_address_copies.cpp](../tools/componentizer/idioms/test_mutable_address_copies.cpp) | Check mutable address copies in idioms. |
| test_mutable_address_copies.py | [tools/componentizer/idioms/test_mutable_address_copies.py](../tools/componentizer/idioms/test_mutable_address_copies.py) | Cross-record constructors keep each source extent and close every sibling use. |
| test_narrow_atomic_bits.cpp | [tools/componentizer/idioms/test_narrow_atomic_bits.cpp](../tools/componentizer/idioms/test_narrow_atomic_bits.cpp) | Check narrow atomic bits in idioms. |
| test_native_atomic_arguments.py | [tools/componentizer/idioms/test_native_atomic_arguments.py](../tools/componentizer/idioms/test_native_atomic_arguments.py) | Decoded fixed-width atomics retain scalar writer contracts after lifting. |
| test_native_scalar_family.c | [tools/componentizer/idioms/test_native_scalar_family.c](../tools/componentizer/idioms/test_native_scalar_family.c) | Check native scalar family in idioms. |
| test_native_scalar_observations.cpp | [tools/componentizer/idioms/test_native_scalar_observations.cpp](../tools/componentizer/idioms/test_native_scalar_observations.cpp) | Check native scalar observations in idioms. |
| test_nested_constant_tables.py | [tools/componentizer/idioms/test_nested_constant_tables.py](../tools/componentizer/idioms/test_nested_constant_tables.py) | Nested immutable lookup semantics, including valid modular addresses. |
| test_nominal_enclosing_windows.py | [tools/componentizer/idioms/test_nominal_enclosing_windows.py](../tools/componentizer/idioms/test_nominal_enclosing_windows.py) | Matching native prototypes must preserve proven enclosing memory windows. |
| test_nonnull_pointer_fields.cpp | [tools/componentizer/idioms/test_nonnull_pointer_fields.cpp](../tools/componentizer/idioms/test_nonnull_pointer_fields.cpp) | Check nonnull pointer fields in idioms. |
| test_numeric_call_observations.py | [tools/componentizer/idioms/test_numeric_call_observations.py](../tools/componentizer/idioms/test_numeric_call_observations.py) | Numeric call observations survive extraction without pointer authority. |
| test_numeric_read_observations.cpp | [tools/componentizer/idioms/test_numeric_read_observations.cpp](../tools/componentizer/idioms/test_numeric_read_observations.cpp) | Check numeric read observations in idioms. |
| test_numeric_record_addresses.py | [tools/componentizer/idioms/test_numeric_record_addresses.py](../tools/componentizer/idioms/test_numeric_record_addresses.py) | Numeric address writes preserve bodies without granting pointer authority. |
| test_numeric_record_sequences.py | [tools/componentizer/idioms/test_numeric_record_sequences.py](../tools/componentizer/idioms/test_numeric_record_sequences.py) | Check numeric record sequences in idioms. |
| test_object_writes.cpp | [tools/componentizer/idioms/test_object_writes.cpp](../tools/componentizer/idioms/test_object_writes.cpp) | Check object writes in idioms. |
| test_opaque_record_arguments.py | [tools/componentizer/idioms/test_opaque_record_arguments.py](../tools/componentizer/idioms/test_opaque_record_arguments.py) | Whole source views repair opaque prototypes without changing the logical ABI. |
| test_opaque_writer_effects.py | [tools/componentizer/idioms/test_opaque_writer_effects.py](../tools/componentizer/idioms/test_opaque_writer_effects.py) | Opaque calls must not close field proofs through optimization attributes. |
| test_optional_record_writers.cpp | [tools/componentizer/idioms/test_optional_record_writers.cpp](../tools/componentizer/idioms/test_optional_record_writers.cpp) | Check optional record writers in idioms. |
| test_optional_record_writers.py | [tools/componentizer/idioms/test_optional_record_writers.py](../tools/componentizer/idioms/test_optional_record_writers.py) | Host diagnostics for optional memory; stock execution is measured by WK. |
| test_percpu_arguments.cpp | [tools/componentizer/idioms/test_percpu_arguments.cpp](../tools/componentizer/idioms/test_percpu_arguments.cpp) | Check percpu arguments in idioms. |
| test_percpu_arithmetic.py | [tools/componentizer/idioms/test_percpu_arithmetic.py](../tools/componentizer/idioms/test_percpu_arithmetic.py) | Host decoder/address diagnostics; execution and admission require the KVM control. |
| test_percpu_callviews.cpp | [tools/componentizer/idioms/test_percpu_callviews.cpp](../tools/componentizer/idioms/test_percpu_callviews.cpp) | Check percpu callviews in idioms. |
| test_percpu_compare_choices.cpp | [tools/componentizer/idioms/test_percpu_compare_choices.cpp](../tools/componentizer/idioms/test_percpu_compare_choices.cpp) | Check percpu compare choices in idioms. |
| test_percpu_current_offset.cpp | [tools/componentizer/idioms/test_percpu_current_offset.cpp](../tools/componentizer/idioms/test_percpu_current_offset.cpp) | Check percpu current offset in idioms. |
| test_percpu_effects.cpp | [tools/componentizer/idioms/test_percpu_effects.cpp](../tools/componentizer/idioms/test_percpu_effects.cpp) | Check percpu effects in idioms. |
| test_percpu_initializers.py | [tools/componentizer/idioms/test_percpu_initializers.py](../tools/componentizer/idioms/test_percpu_initializers.py) | CPU template initializers and GS stores contribute to one field fact. |
| test_percpu_instance_joins.cpp | [tools/componentizer/idioms/test_percpu_instance_joins.cpp](../tools/componentizer/idioms/test_percpu_instance_joins.cpp) | Check percpu instance joins in idioms. |
| test_percpu_instance_joins.py | [tools/componentizer/idioms/test_percpu_instance_joins.py](../tools/componentizer/idioms/test_percpu_instance_joins.py) | Source CPU joins preserve selected indices and retain unsupported inputs. |
| test_percpu_local_bits.cpp | [tools/componentizer/idioms/test_percpu_local_bits.cpp](../tools/componentizer/idioms/test_percpu_local_bits.cpp) | Check percpu local bits in idioms. |
| test_percpu_local_effects.cpp | [tools/componentizer/idioms/test_percpu_local_effects.cpp](../tools/componentizer/idioms/test_percpu_local_effects.cpp) | Check percpu local effects in idioms. |
| test_percpu_pointer_type.cpp | [tools/componentizer/idioms/test_percpu_pointer_type.cpp](../tools/componentizer/idioms/test_percpu_pointer_type.cpp) | Check percpu pointer type in idioms. |
| test_percpu_read_producer.cpp | [tools/componentizer/idioms/test_percpu_read_producer.cpp](../tools/componentizer/idioms/test_percpu_read_producer.cpp) | Check percpu read producer in idioms. |
| test_percpu_selection.cpp | [tools/componentizer/idioms/test_percpu_selection.cpp](../tools/componentizer/idioms/test_percpu_selection.cpp) | Check percpu selection in idioms. |
| test_percpu_symbols.py | [tools/componentizer/idioms/test_percpu_symbols.py](../tools/componentizer/idioms/test_percpu_symbols.py) | Check percpu symbols in idioms. |
| test_percpu_table_deferral.py | [tools/componentizer/idioms/test_percpu_table_deferral.py](../tools/componentizer/idioms/test_percpu_table_deferral.py) | Keep source CPU producers until binding; ordinary finite reads still lower. |
| test_pointer_argument_bits.py | [tools/componentizer/idioms/test_pointer_argument_bits.py](../tools/componentizer/idioms/test_pointer_argument_bits.py) | Private compiled-call projection diagnostics; no kernel execution claims. |
| test_pointer_exchange_values.cpp | [tools/componentizer/idioms/test_pointer_exchange_values.cpp](../tools/componentizer/idioms/test_pointer_exchange_values.cpp) | Check pointer exchange values in idioms. |
| test_pointer_field_facts.py | [tools/componentizer/idioms/test_pointer_field_facts.py](../tools/componentizer/idioms/test_pointer_field_facts.py) | Host safety controls for all-writer facts; no KVM admission claim. |
| test_pointer_field_identity.py | [tools/componentizer/idioms/test_pointer_field_identity.py](../tools/componentizer/idioms/test_pointer_field_identity.py) | All writers of an embedded BTF pointer field share one nullable fact. |
| test_pointer_field_postconditions.py | [tools/componentizer/idioms/test_pointer_field_postconditions.py](../tools/componentizer/idioms/test_pointer_field_postconditions.py) | Normal-return construction facts never promote field reads. |
| test_pointer_identities.py | [tools/componentizer/idioms/test_pointer_identities.py](../tools/componentizer/idioms/test_pointer_identities.py) | Host LLVM diagnostics; assembly execution requires separate KVM runs. |
| test_pointer_induction.py | [tools/componentizer/idioms/test_pointer_induction.py](../tools/componentizer/idioms/test_pointer_induction.py) | Bounded host compiler diagnostics, not eBPF execution evidence. |
| test_pointer_low_bits.py | [tools/componentizer/idioms/test_pointer_low_bits.py](../tools/componentizer/idioms/test_pointer_low_bits.py) | Compiler-unit differential/negative controls; no source or IR generation. |
| test_pointer_predicates.py | [tools/componentizer/idioms/test_pointer_predicates.py](../tools/componentizer/idioms/test_pointer_predicates.py) | Check pointer truth tables, observable effects and BPF instruction selection. |
| test_pointer_register_state.py | [tools/componentizer/idioms/test_pointer_register_state.py](../tools/componentizer/idioms/test_pointer_register_state.py) | Host LLVM diagnostics for integral register-state pointer recovery. |
| test_pointer_representation_stores.py | [tools/componentizer/idioms/test_pointer_representation_stores.py](../tools/componentizer/idioms/test_pointer_representation_stores.py) | Check pointer representation stores in idioms. |
| test_pointer_union_write_table.py | [tools/componentizer/idioms/test_pointer_union_write_table.py](../tools/componentizer/idioms/test_pointer_union_write_table.py) | Exact source pointer union stores add destinations, never read facts. |
| test_private_argument_equalities.py | [tools/componentizer/idioms/test_private_argument_equalities.py](../tools/componentizer/idioms/test_private_argument_equalities.py) | Compare original/transformed fixture execution; LLVM owns all IR changes. |
| test_private_encoded_slots.c | [tools/componentizer/idioms/test_private_encoded_slots.c](../tools/componentizer/idioms/test_private_encoded_slots.c) | Check private encoded slots in idioms. |
| test_private_encoded_slots.cpp | [tools/componentizer/idioms/test_private_encoded_slots.cpp](../tools/componentizer/idioms/test_private_encoded_slots.cpp) | Check private encoded slots in idioms. |
| test_private_global_facts.py | [tools/componentizer/idioms/test_private_global_facts.py](../tools/componentizer/idioms/test_private_global_facts.py) | LLVM owns recovery; compare the original and transformed host fixtures. |
| test_private_loop_progress.py | [tools/componentizer/idioms/test_private_loop_progress.py](../tools/componentizer/idioms/test_private_loop_progress.py) | Private operand storage versus observable source loop progress. |
| test_private_pointer_spills.cpp | [tools/componentizer/idioms/test_private_pointer_spills.cpp](../tools/componentizer/idioms/test_private_pointer_spills.cpp) | Check private pointer spills in idioms. |
| test_private_scalar_ranges.py | [tools/componentizer/idioms/test_private_scalar_ranges.py](../tools/componentizer/idioms/test_private_scalar_ranges.py) | Host diagnostics for private scalar facts; no stock-admission claim. |
| test_private_tag_facts.py | [tools/componentizer/idioms/test_private_tag_facts.py](../tools/componentizer/idioms/test_private_tag_facts.py) | Private tag ABI diagnostics; LLVM parses and transforms the fixed IR fixture. |
| test_rcu_null_slots.py | [tools/componentizer/idioms/test_rcu_null_slots.py](../tools/componentizer/idioms/test_rcu_null_slots.py) | Only complete non-atomic NULL stores may erase a non-owning RCU slot. |
| test_readonly_argument_contracts.cpp | [tools/componentizer/idioms/test_readonly_argument_contracts.cpp](../tools/componentizer/idioms/test_readonly_argument_contracts.cpp) | Check readonly argument contracts in idioms. |
| test_record_fills.py | [tools/componentizer/idioms/test_record_fills.py](../tools/componentizer/idioms/test_record_fills.py) | Fixed scalar record fills keep their source instructions and byte extent. |
| test_record_pointer_choices.py | [tools/componentizer/idioms/test_record_pointer_choices.py](../tools/componentizer/idioms/test_record_pointer_choices.py) | Complete global allocations retain pointer cells, tail bytes and exact reads. |
| test_record_sentinel_exits.py | [tools/componentizer/idioms/test_record_sentinel_exits.py](../tools/componentizer/idioms/test_record_sentinel_exits.py) | Test mandatory next-row sentinels before an early exit, including side effects. |
| test_record_transfers.py | [tools/componentizer/idioms/test_record_transfers.py](../tools/componentizer/idioms/test_record_transfers.py) | Fixed scalar record transfers retain instructions and source byte extents. |
| test_record_writer_joins.py | [tools/componentizer/idioms/test_record_writer_joins.py](../tools/componentizer/idioms/test_record_writer_joins.py) | Joined writable addresses retain the original object, layout and branches. |
| test_record_zero_sentinels.py | [tools/componentizer/idioms/test_record_zero_sentinels.py](../tools/componentizer/idioms/test_record_zero_sentinels.py) | Exact wide-zero and NULL sentinels, including live payload uses. |
| test_recovered_record_writers.cpp | [tools/componentizer/idioms/test_recovered_record_writers.cpp](../tools/componentizer/idioms/test_recovered_record_writers.cpp) | Check recovered record writers in idioms. |
| test_remote_cpu_field_writes.py | [tools/componentizer/idioms/test_remote_cpu_field_writes.py](../tools/componentizer/idioms/test_remote_cpu_field_writes.py) | Source write-set controls for stock CPU selection; no pointer promotion. |
| test_required_object_arguments.cpp | [tools/componentizer/idioms/test_required_object_arguments.cpp](../tools/componentizer/idioms/test_required_object_arguments.cpp) | Check required object arguments in idioms. |
| test_required_writer_declarations.py | [tools/componentizer/idioms/test_required_writer_declarations.py](../tools/componentizer/idioms/test_required_writer_declarations.py) | Retained writer requirements survive extraction without granting effects. |
| test_returned_field_postconditions.cpp | [tools/componentizer/idioms/test_returned_field_postconditions.cpp](../tools/componentizer/idioms/test_returned_field_postconditions.cpp) | Check returned field postconditions in idioms. |
| test_returned_object_writers.py | [tools/componentizer/idioms/test_returned_object_writers.py](../tools/componentizer/idioms/test_returned_object_writers.py) | Returned source layout identifies writers without proving allocation facts. |
| test_rounded_indices.py | [tools/componentizer/idioms/test_rounded_indices.py](../tools/componentizer/idioms/test_rounded_indices.py) | Host controls for closed-caller rounded indices; no admission claim. |
| test_same_object_pointer_differences.py | [tools/componentizer/idioms/test_same_object_pointer_differences.py](../tools/componentizer/idioms/test_same_object_pointer_differences.py) | Check same object pointer differences in idioms. |
| test_saved_read_cursors.cpp | [tools/componentizer/idioms/test_saved_read_cursors.cpp](../tools/componentizer/idioms/test_saved_read_cursors.cpp) | Check saved read cursors in idioms. |
| test_saved_read_cursors.py | [tools/componentizer/idioms/test_saved_read_cursors.py](../tools/componentizer/idioms/test_saved_read_cursors.py) | Saved read cursors retain complete input-use and output-storage checks. |
| test_scalar_array_write_table.py | [tools/componentizer/idioms/test_scalar_array_write_table.py](../tools/componentizer/idioms/test_scalar_array_write_table.py) | Source scalar-array spans change only pre-load destination authority. |
| test_scalar_data_results.cpp | [tools/componentizer/idioms/test_scalar_data_results.cpp](../tools/componentizer/idioms/test_scalar_data_results.cpp) | Check scalar data results in idioms. |
| test_scalar_data_results.py | [tools/componentizer/idioms/test_scalar_data_results.py](../tools/componentizer/idioms/test_scalar_data_results.py) | Check prepared scalar data results independently from address results. |
| test_scalar_member_calls.py | [tools/componentizer/idioms/test_scalar_member_calls.py](../tools/componentizer/idioms/test_scalar_member_calls.py) | Closed scalar member calls retain record extents, code and logical types. |
| test_scalar_pair_progress.py | [tools/componentizer/idioms/test_scalar_pair_progress.py](../tools/componentizer/idioms/test_scalar_pair_progress.py) | Check scalar pair progress in idioms. |
| test_scalar_shift_counts.py | [tools/componentizer/idioms/test_scalar_shift_counts.py](../tools/componentizer/idioms/test_scalar_shift_counts.py) | Pure count extraction: real ABI, source effects, and arbitrary scalar inputs. |
| test_scalar_storage_authority.py | [tools/componentizer/idioms/test_scalar_storage_authority.py](../tools/componentizer/idioms/test_scalar_storage_authority.py) | Exact source write spans, with pointer overlays and padding refused. |
| test_scalar_storage_indices.py | [tools/componentizer/idioms/test_scalar_storage_indices.py](../tools/componentizer/idioms/test_scalar_storage_indices.py) | Exact scalar allocation views; host execution is a compiler diagnostic. |
| test_scalar_store_authority_widths.cpp | [tools/componentizer/idioms/test_scalar_store_authority_widths.cpp](../tools/componentizer/idioms/test_scalar_store_authority_widths.cpp) | Check scalar store authority widths in idioms. |
| test_scalar_union_write_table.py | [tools/componentizer/idioms/test_scalar_union_write_table.py](../tools/componentizer/idioms/test_scalar_union_write_table.py) | Common scalar union spans change only pre-load destination authority. |
| test_scalar_write_region.cpp | [tools/componentizer/idioms/test_scalar_write_region.cpp](../tools/componentizer/idioms/test_scalar_write_region.cpp) | Check scalar write region in idioms. |
| test_scaled_nonzero_guards.py | [tools/componentizer/idioms/test_scaled_nonzero_guards.py](../tools/componentizer/idioms/test_scaled_nonzero_guards.py) | LLVM diagnostics for guard normalization; stock KVM runs are separate. |
| test_selected_constant_tables.py | [tools/componentizer/idioms/test_selected_constant_tables.py](../tools/componentizer/idioms/test_selected_constant_tables.py) | Check selected constant tables in idioms. |
| test_self_record_links.py | [tools/componentizer/idioms/test_self_record_links.py](../tools/componentizer/idioms/test_self_record_links.py) | Within-record link stores preserve instructions and grant no external pointer authority. |
| test_shared_scalar_calls.py | [tools/componentizer/idioms/test_shared_scalar_calls.py](../tools/componentizer/idioms/test_shared_scalar_calls.py) | Full-word proof controls for the narrow search and shared scalar result. |
| test_shift_iterator_induction.py | [tools/componentizer/idioms/test_shift_iterator_induction.py](../tools/componentizer/idioms/test_shift_iterator_induction.py) | Check shifted recurrences past their width; host runs are compiler diagnostics. |
| test_source_access_storage.py | [tools/componentizer/idioms/test_source_access_storage.py](../tools/componentizer/idioms/test_source_access_storage.py) | Erased capture coordinates grant neither a pointer fact nor another writer. |
| test_source_alias_writers.py | [tools/componentizer/idioms/test_source_alias_writers.py](../tools/componentizer/idioms/test_source_alias_writers.py) | Replaceable aliases cannot close whole-image field-writer obligations. |
| test_source_argument_storage.py | [tools/componentizer/idioms/test_source_argument_storage.py](../tools/componentizer/idioms/test_source_argument_storage.py) | Check source argument storage in idioms. |
| test_source_array_storage.cpp | [tools/componentizer/idioms/test_source_array_storage.cpp](../tools/componentizer/idioms/test_source_array_storage.cpp) | Check source array storage in idioms. |
| test_source_array_writes.py | [tools/componentizer/idioms/test_source_array_writes.py](../tools/componentizer/idioms/test_source_array_writes.py) | Split array address calculations preserve source writes, never index facts. |
| test_source_assembly_value_effects.cpp | [tools/componentizer/idioms/test_source_assembly_value_effects.cpp](../tools/componentizer/idioms/test_source_assembly_value_effects.cpp) | Check source assembly value effects in idioms. |
| test_source_bit_writes.py | [tools/componentizer/idioms/test_source_bit_writes.py](../tools/componentizer/idioms/test_source_bit_writes.py) | MC-decoded bit updates name scalar words, never pointer or index facts. |
| test_source_call_field_writes.cpp | [tools/componentizer/idioms/test_source_call_field_writes.cpp](../tools/componentizer/idioms/test_source_call_field_writes.cpp) | Check source call field writes in idioms. |
| test_source_callable_abi_pass.cpp | [tools/componentizer/idioms/test_source_callable_abi_pass.cpp](../tools/componentizer/idioms/test_source_callable_abi_pass.cpp) | Check source callable abi pass in idioms. |
| test_source_cpu_store_authority.py | [tools/componentizer/idioms/test_source_cpu_store_authority.py](../tools/componentizer/idioms/test_source_cpu_store_authority.py) | Check source cpu store authority in idioms. |
| test_source_cpu_write_table.py | [tools/componentizer/idioms/test_source_cpu_write_table.py](../tools/componentizer/idioms/test_source_cpu_write_table.py) | Source CPU/global coordinates describe writes, never pointer or index facts. |
| test_source_cpu_writer_roots.py | [tools/componentizer/idioms/test_source_cpu_writer_roots.py](../tools/componentizer/idioms/test_source_cpu_writer_roots.py) | Segmented writer roots need source CPU-template evidence, not record type. |
| test_source_field_cell_forwarding.cpp | [tools/componentizer/idioms/test_source_field_cell_forwarding.cpp](../tools/componentizer/idioms/test_source_field_cell_forwarding.cpp) | Check source field cell forwarding in idioms. |
| test_source_initializer_witnesses.cpp | [tools/componentizer/idioms/test_source_initializer_witnesses.cpp](../tools/componentizer/idioms/test_source_initializer_witnesses.cpp) | Check source initializer witnesses in idioms. |
| test_source_integer_bounds.cpp | [tools/componentizer/idioms/test_source_integer_bounds.cpp](../tools/componentizer/idioms/test_source_integer_bounds.cpp) | Check source integer bounds in idioms. |
| test_source_loop_forest.py | [tools/componentizer/idioms/test_source_loop_forest.py](../tools/componentizer/idioms/test_source_loop_forest.py) | Independent proved loops keep effects and do not acquire repeated iterators. |
| test_source_loop_progress.py | [tools/componentizer/idioms/test_source_loop_progress.py](../tools/componentizer/idioms/test_source_loop_progress.py) | Retain zero behavior when source iteration effects supplied progress. |
| test_source_memory_effects.cpp | [tools/componentizer/idioms/test_source_memory_effects.cpp](../tools/componentizer/idioms/test_source_memory_effects.cpp) | Check source memory effects in idioms. |
| test_source_normal_returns.cpp | [tools/componentizer/idioms/test_source_normal_returns.cpp](../tools/componentizer/idioms/test_source_normal_returns.cpp) | Check source normal returns in idioms. |
| test_source_pointer_slots.py | [tools/componentizer/idioms/test_source_pointer_slots.py](../tools/componentizer/idioms/test_source_pointer_slots.py) | Full source pointer slots preserve NULL writes without granting pointers. |
| test_source_pointer_words.cpp | [tools/componentizer/idioms/test_source_pointer_words.cpp](../tools/componentizer/idioms/test_source_pointer_words.cpp) | Check source pointer words in idioms. |
| test_source_pointer_words.py | [tools/componentizer/idioms/test_source_pointer_words.py](../tools/componentizer/idioms/test_source_pointer_words.py) | Paired writer evidence for exact pointer words; no execution/read claim. |
| test_source_private_object.cpp | [tools/componentizer/idioms/test_source_private_object.cpp](../tools/componentizer/idioms/test_source_private_object.cpp) | Check source private object in idioms. |
| test_source_return_storage.py | [tools/componentizer/idioms/test_source_return_storage.py](../tools/componentizer/idioms/test_source_return_storage.py) | Check source return storage in idioms. |
| test_source_storage_writers.cpp | [tools/componentizer/idioms/test_source_storage_writers.cpp](../tools/componentizer/idioms/test_source_storage_writers.cpp) | Check source storage writers in idioms. |
| test_source_storage_writers.py | [tools/componentizer/idioms/test_source_storage_writers.py](../tools/componentizer/idioms/test_source_storage_writers.py) | Retain source CPU-field writers without closing their instance proof. |
| test_source_stored_integer_bounds.cpp | [tools/componentizer/idioms/test_source_stored_integer_bounds.cpp](../tools/componentizer/idioms/test_source_stored_integer_bounds.cpp) | Check source stored integer bounds in idioms. |
| test_source_symbolic_fields.cpp | [tools/componentizer/idioms/test_source_symbolic_fields.cpp](../tools/componentizer/idioms/test_source_symbolic_fields.cpp) | Check source symbolic fields in idioms. |
| test_stack_aggregate_reads.py | [tools/componentizer/idioms/test_stack_aggregate_reads.py](../tools/componentizer/idioms/test_stack_aggregate_reads.py) | A complete private array keeps exact loads through transparent records. |
| test_stack_array_reads.py | [tools/componentizer/idioms/test_stack_array_reads.py](../tools/componentizer/idioms/test_stack_array_reads.py) | Check stack array reads in idioms. |
| test_stack_field_writers.py | [tools/componentizer/idioms/test_stack_field_writers.py](../tools/componentizer/idioms/test_stack_field_writers.py) | A stack construction write cannot disappear from all-field inference. |
| test_stack_record_choices.py | [tools/componentizer/idioms/test_stack_record_choices.py](../tools/componentizer/idioms/test_stack_record_choices.py) | Local record selections preserve values, memory, pointer fields and ordering. |
| test_stored_value_bounds.py | [tools/componentizer/idioms/test_stored_value_bounds.py](../tools/componentizer/idioms/test_stored_value_bounds.py) | Every write contributes its new value, including decoded/atomic stores. |
| test_strided_record_writers.py | [tools/componentizer/idioms/test_strided_record_writers.py](../tools/componentizer/idioms/test_strided_record_writers.py) | Bounded strided writes cover real element spans, never intervening pointers. |
| test_typed_bulk_sets.py | [tools/componentizer/idioms/test_typed_bulk_sets.py](../tools/componentizer/idioms/test_typed_bulk_sets.py) | Check bulk byte effects, field store widths and unchanged unsupported inputs. |
| test_typed_cpu_store_widths.py | [tools/componentizer/idioms/test_typed_cpu_store_widths.py](../tools/componentizer/idioms/test_typed_cpu_store_widths.py) | Per-CPU width retention must not change atomics or infer unknown roots. |
| test_typed_memory_fields.cpp | [tools/componentizer/idioms/test_typed_memory_fields.cpp](../tools/componentizer/idioms/test_typed_memory_fields.cpp) | Check typed memory fields in idioms. |
| test_typed_memory_fields.py | [tools/componentizer/idioms/test_typed_memory_fields.py](../tools/componentizer/idioms/test_typed_memory_fields.py) | Check byte preservation, overlap and actual target field access widths. |
| test_typed_scalar_store_widths.cpp | [tools/componentizer/idioms/test_typed_scalar_store_widths.cpp](../tools/componentizer/idioms/test_typed_scalar_store_widths.cpp) | Check typed scalar store widths in idioms. |
| test_typed_scalar_store_widths.py | [tools/componentizer/idioms/test_typed_scalar_store_widths.py](../tools/componentizer/idioms/test_typed_scalar_store_widths.py) | Retain source field widths without changing any other IR operation. |
| test_union_pointer_slots.py | [tools/componentizer/idioms/test_union_pointer_slots.py](../tools/componentizer/idioms/test_union_pointer_slots.py) | Check union pointer slots in idioms. |
| test_union_representation_writes.cpp | [tools/componentizer/idioms/test_union_representation_writes.cpp](../tools/componentizer/idioms/test_union_representation_writes.cpp) | Check union representation writes in idioms. |
| test_unsigned_remaining_count.cpp | [tools/componentizer/idioms/test_unsigned_remaining_count.cpp](../tools/componentizer/idioms/test_unsigned_remaining_count.cpp) | Check unsigned remaining count in idioms. |
| test_unsigned_remaining_count.py | [tools/componentizer/idioms/test_unsigned_remaining_count.py](../tools/componentizer/idioms/test_unsigned_remaining_count.py) | Read-only host proof controls; no KVM/admission/execution claim. |
| test_unsigned_result_bounds.cpp | [tools/componentizer/idioms/test_unsigned_result_bounds.cpp](../tools/componentizer/idioms/test_unsigned_result_bounds.cpp) | Check unsigned result bounds in idioms. |
| test_unsigned_result_bounds.py | [tools/componentizer/idioms/test_unsigned_result_bounds.py](../tools/componentizer/idioms/test_unsigned_result_bounds.py) | Scoped host producer/consumer controls; no admission or execution claim. |
| test_user_address_values.cpp | [tools/componentizer/idioms/test_user_address_values.cpp](../tools/componentizer/idioms/test_user_address_values.cpp) | Check user address values in idioms. |
| test_user_pointer_clamp.py | [tools/componentizer/idioms/test_user_pointer_clamp.py](../tools/componentizer/idioms/test_user_pointer_clamp.py) | Host x86/LLVM clipping diagnostics; no user-memory execution claim. |
| test_wide_divide.cpp | [tools/componentizer/idioms/test_wide_divide.cpp](../tools/componentizer/idioms/test_wide_divide.cpp) | Check wide divide in idioms. |
| test_wide_divide_native.c | [tools/componentizer/idioms/test_wide_divide_native.c](../tools/componentizer/idioms/test_wide_divide_native.c) | Check wide divide native in idioms. |
| test_wide_integer.py | [tools/componentizer/idioms/test_wide_integer.py](../tools/componentizer/idioms/test_wide_integer.py) | Check both result words against native IR and exact modular arithmetic. |
| test_wide_product_path.cpp | [tools/componentizer/idioms/test_wide_product_path.cpp](../tools/componentizer/idioms/test_wide_product_path.cpp) | Check wide product path in idioms. |
| test_writable_byte_arguments.py | [tools/componentizer/idioms/test_writable_byte_arguments.py](../tools/componentizer/idioms/test_writable_byte_arguments.py) | Fixed array outputs use bounded memory while retaining their source ABI. |
| test_writable_record_arguments.py | [tools/componentizer/idioms/test_writable_record_arguments.py](../tools/componentizer/idioms/test_writable_record_arguments.py) | Writer contracts retain source layout/code and exclude pointer authority. |
| test_write_contract.py | [tools/componentizer/idioms/test_write_contract.py](../tools/componentizer/idioms/test_write_contract.py) | Check write contract in idioms. |
| test_write_fixture_types.c | [tools/componentizer/idioms/test_write_fixture_types.c](../tools/componentizer/idioms/test_write_fixture_types.c) | Test input for idioms: write fixture types. |
| test_write_subobjects.py | [tools/componentizer/idioms/test_write_subobjects.py](../tools/componentizer/idioms/test_write_subobjects.py) | Source-write controls for bounded subobject borrows and numeric zero storage. |
| test_writer_bound_evidence.py | [tools/componentizer/idioms/test_writer_bound_evidence.py](../tools/componentizer/idioms/test_writer_bound_evidence.py) | Source-edge bounds and unresolved writers; no trusted hint or execution. |
| test_written_object_fields.cpp | [tools/componentizer/idioms/test_written_object_fields.cpp](../tools/componentizer/idioms/test_written_object_fields.cpp) | Check written object fields in idioms. |
| test_x86_locked_effects.py | [tools/componentizer/idioms/test_x86_locked_effects.py](../tools/componentizer/idioms/test_x86_locked_effects.py) | Native x86 versus LLVM LOCK arithmetic: returned flags and memory together. |
| test_zero_fill_write_table.py | [tools/componentizer/idioms/test_zero_fill_write_table.py](../tools/componentizer/idioms/test_zero_fill_write_table.py) | Source zero fills include their written representation, not pointer overlays. |
| test_zero_pointer_fills.py | [tools/componentizer/idioms/test_zero_pointer_fills.py](../tools/componentizer/idioms/test_zero_pointer_fills.py) | Zero fills erase full pointer slots without creating pointer authority. |
| typed_cpu_store_widths.cpp | [tools/componentizer/idioms/typed_cpu_store_widths.cpp](../tools/componentizer/idioms/typed_cpu_store_widths.cpp) | Standalone candidate measurement; the default compiler does not call the additional selector-root helper. Existing scalar-width rules do the rewrite. |
| typed_memory_fields.h | [tools/componentizer/idioms/typed_memory_fields.h](../tools/componentizer/idioms/typed_memory_fields.h) | Shared typed memory fields definitions for idioms. |
| typed_scalar_store_widths.h | [tools/componentizer/idioms/typed_scalar_store_widths.h](../tools/componentizer/idioms/typed_scalar_store_widths.h) | Shared typed scalar store widths definitions for idioms. |
| union_representation_writes.h | [tools/componentizer/idioms/union_representation_writes.h](../tools/componentizer/idioms/union_representation_writes.h) | Shared union representation writes definitions for idioms. |
| unsigned_remaining_count.h | [tools/componentizer/idioms/unsigned_remaining_count.h](../tools/componentizer/idioms/unsigned_remaining_count.h) | Shared unsigned remaining count definitions for idioms. |
| unsigned_result_bounds.h | [tools/componentizer/idioms/unsigned_result_bounds.h](../tools/componentizer/idioms/unsigned_result_bounds.h) | Shared unsigned result bounds definitions for idioms. |
| user_address_values.h | [tools/componentizer/idioms/user_address_values.h](../tools/componentizer/idioms/user_address_values.h) | Shared user address values definitions for idioms. |
| user_pointer_clamp.cpp | [tools/componentizer/idioms/user_pointer_clamp.cpp](../tools/componentizer/idioms/user_pointer_clamp.cpp) | Lift x86 unsigned pointer/word clipping without inventing memory provenance. |
| user_pointer_clamp_compare.c | [tools/componentizer/idioms/user_pointer_clamp_compare.c](../tools/componentizer/idioms/user_pointer_clamp_compare.c) | Host compiler diagnostics only; the returned addresses are never accessed. |
| user_pointer_clamp_fixture.ll | [tools/componentizer/idioms/user_pointer_clamp_fixture.ll](../tools/componentizer/idioms/user_pointer_clamp_fixture.ll) | LLVM IR fixture: user_pointer_clamp_fixture.ll. |
| va_list_copies.h | [tools/componentizer/idioms/va_list_copies.h](../tools/componentizer/idioms/va_list_copies.h) | Shared va list copies definitions for idioms. |
| views.cpp | [tools/componentizer/idioms/views.cpp](../tools/componentizer/idioms/views.cpp) | Read-only view/object-flow census. No ownership or admission authority. |
| wait-effects-fixture.ll | [tools/componentizer/idioms/wait-effects-fixture.ll](../tools/componentizer/idioms/wait-effects-fixture.ll) | LLVM IR fixture: wait-effects-fixture.ll. |
| wait-liveness-fixture.ll | [tools/componentizer/idioms/wait-liveness-fixture.ll](../tools/componentizer/idioms/wait-liveness-fixture.ll) | LLVM IR fixture: wait-liveness-fixture.ll. |
| wait_effects.cpp | [tools/componentizer/idioms/wait_effects.cpp](../tools/componentizer/idioms/wait_effects.cpp) | Read-only wait operand/CFG observations, not an effect ledger or inverse proof. |
| wait_liveness.cpp | [tools/componentizer/idioms/wait_liveness.cpp](../tools/componentizer/idioms/wait_liveness.cpp) | Read-only SSA liveness at declared scheduling calls, not restart lowering. |
| wide_divide.h | [tools/componentizer/idioms/wide_divide.h](../tools/componentizer/idioms/wide_divide.h) | Shared wide divide definitions for idioms. |
| wide_integer.cpp | [tools/componentizer/idioms/wide_integer.cpp](../tools/componentizer/idioms/wide_integer.cpp) | BPF has word arithmetic, but no 128-bit multiply or dynamic wide shift. |
| writable_byte_arguments.h | [tools/componentizer/idioms/writable_byte_arguments.h](../tools/componentizer/idioms/writable_byte_arguments.h) | Shared writable byte arguments definitions for idioms. |
| writable_record_arguments.h | [tools/componentizer/idioms/writable_record_arguments.h](../tools/componentizer/idioms/writable_record_arguments.h) | Shared writable record arguments definitions for idioms. |
| writable_scalar_arguments.h | [tools/componentizer/idioms/writable_scalar_arguments.h](../tools/componentizer/idioms/writable_scalar_arguments.h) | Shared writable scalar arguments definitions for idioms. |
| writable_source_record_arguments.h | [tools/componentizer/idioms/writable_source_record_arguments.h](../tools/componentizer/idioms/writable_source_record_arguments.h) | Shared writable source record arguments definitions for idioms. |
| write_contract.cpp | [tools/componentizer/idioms/write_contract.cpp](../tools/componentizer/idioms/write_contract.cpp) | Source field-write contracts and complete-closure fixture preparation. |
| writer_argument_contracts.h | [tools/componentizer/idioms/writer_argument_contracts.h](../tools/componentizer/idioms/writer_argument_contracts.h) | Shared writer argument contracts definitions for idioms. |
| writer_pointer_slots.h | [tools/componentizer/idioms/writer_pointer_slots.h](../tools/componentizer/idioms/writer_pointer_slots.h) | Shared writer pointer slots definitions for idioms. |
| writer_unit_test.cpp | [tools/componentizer/idioms/writer_unit_test.cpp](../tools/componentizer/idioms/writer_unit_test.cpp) | Test-only separation/reassembly of original bodies and their type metadata. |
| written_object_fields.h | [tools/componentizer/idioms/written_object_fields.h](../tools/componentizer/idioms/written_object_fields.h) | Shared written object fields definitions for idioms. |
| x86_local_effects.h | [tools/componentizer/idioms/x86_local_effects.h](../tools/componentizer/idioms/x86_local_effects.h) | Shared x86 local effects definitions for idioms. |
| x86_locked_effects.h | [tools/componentizer/idioms/x86_locked_effects.h](../tools/componentizer/idioms/x86_locked_effects.h) | Shared x86 locked effects definitions for idioms. |

</details>

## Compiler: imports

Describe typed cross-component and native imports for packaging. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| build-semantics.sh | [tools/componentizer/imports/build-semantics.sh](../tools/componentizer/imports/build-semantics.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-spin-regions.sh | [tools/componentizer/imports/build-spin-regions.sh](../tools/componentizer/imports/build-spin-regions.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/imports/commands.json](../tools/componentizer/imports/commands.json) | Register the imports operations of the shared compiler command. |
| entry_context.cpp | [tools/componentizer/imports/entry_context.cpp](../tools/componentizer/imports/entry_context.cpp) | Analyze compiled component preemption effects; never manufacture a native caller. |
| semantics.cpp | [tools/componentizer/imports/semantics.cpp](../tools/componentizer/imports/semantics.cpp) | Read Clang's AST JSON, preserving kernel capability and cleanup metadata. |
| spin_regions.cpp | [tools/componentizer/imports/spin_regions.cpp](../tools/componentizer/imports/spin_regions.cpp) | Plain-spin candidate analysis. No native wrappers or semantic replacement. A future lowering must implement the primitive and its full eBPF closure. |
| subprograms.cpp | [tools/componentizer/imports/subprograms.cpp](../tools/componentizer/imports/subprograms.cpp) | Preserve each surviving C definition as a callable BPF global subprogram. |
| test_entry_context.py | [tools/componentizer/imports/test_entry_context.py](../tools/componentizer/imports/test_entry_context.py) | Check conservative, read-only summaries of declared preemption calls. |

</details>

## Compiler: indirect

Derive indirect-call information for shared compiler use. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/indirect/README.md](../tools/componentizer/indirect/README.md) | Documentation: Assembly and call diagnostics |
| module_asm.c | [tools/componentizer/indirect/fixtures/module_asm.c](../tools/componentizer/indirect/fixtures/module_asm.c) | Test input for fixtures: module asm. |
| module_asm.ll | [tools/componentizer/indirect/fixtures/module_asm.ll](../tools/componentizer/indirect/fixtures/module_asm.ll) | LLVM IR fixture: module_asm.ll. |
| module_asm.cpp | [tools/componentizer/indirect/module_asm.cpp](../tools/componentizer/indirect/module_asm.cpp) | Decode return and register-preserving assembly wrappers with MC before the cut. |
| runtime_constants.h | [tools/componentizer/indirect/runtime_constants.h](../tools/componentizer/indirect/runtime_constants.h) | Shared runtime constants definitions for indirect. |
| test-module-asm.cpp | [tools/componentizer/indirect/test-module-asm.cpp](../tools/componentizer/indirect/test-module-asm.cpp) | Check module asm in indirect. |
| test-module-asm.py | [tools/componentizer/indirect/test-module-asm.py](../tools/componentizer/indirect/test-module-asm.py) | Check module asm in indirect. |
| test-runtime-constants.py | [tools/componentizer/indirect/test-runtime-constants.py](../tools/componentizer/indirect/test-runtime-constants.py) | Native text-patch differential for MC runtime-const lowering (host only). |
| test-stack-calls.cpp | [tools/componentizer/indirect/test-stack-calls.cpp](../tools/componentizer/indirect/test-stack-calls.cpp) | Check stack calls in indirect. |
| test-stack-calls.py | [tools/componentizer/indirect/test-stack-calls.py](../tools/componentizer/indirect/test-stack-calls.py) | Check stack calls in indirect. |

</details>

## Compiler: link_compat

Compare component interfaces and source compatibility before runtime publication. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| build.sh | [tools/componentizer/link_compat/build.sh](../tools/componentizer/link_compat/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/link_compat/commands.json](../tools/componentizer/link_compat/commands.json) | Register the link compat operations of the shared compiler command. |

</details>

## Compiler: migrate

Derive type users, populations and migration plans consumed by runtime layout updates. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/migrate/README.md](../tools/componentizer/migrate/README.md) | Documentation: BTF migration compiler |
| add_btf_field.c | [tools/componentizer/migrate/add_btf_field.c](../tools/componentizer/migrate/add_btf_field.c) | Generate a new BTF struct version by appending one unsigned integer field. |
| append_layout.cpp | [tools/componentizer/migrate/append_layout.cpp](../tools/componentizer/migrate/append_layout.cpp) | Evolve an argument-owned source record from BTF. Tail addition preserves addresses; a prefix addition relocates each retained scalar memory access. Direct calls retain the complete object base, so every changed callee maps its own fields... |
| build-core-fields.sh | [tools/componentizer/migrate/build-core-fields.sh](../tools/componentizer/migrate/build-core-fields.sh) | Sourced by tools/compiler.py. |
| build-layout-fields.sh | [tools/componentizer/migrate/build-layout-fields.sh](../tools/componentizer/migrate/build-layout-fields.sh) | Sourced by tools/compiler.py. |
| build-layout-types.sh | [tools/componentizer/migrate/build-layout-types.sh](../tools/componentizer/migrate/build-layout-types.sh) | Sourced by tools/compiler.py. |
| build-layout-users.sh | [tools/componentizer/migrate/build-layout-users.sh](../tools/componentizer/migrate/build-layout-users.sh) | Sourced by tools/compiler.py. |
| build-link-migration.sh | [tools/componentizer/migrate/build-link-migration.sh](../tools/componentizer/migrate/build-link-migration.sh) | Sourced by tools/compiler.py. |
| build-object-fields.sh | [tools/componentizer/migrate/build-object-fields.sh](../tools/componentizer/migrate/build-object-fields.sh) | Sourced by tools/compiler.py. |
| build-owned-components.sh | [tools/componentizer/migrate/build-owned-components.sh](../tools/componentizer/migrate/build-owned-components.sh) | Sourced by tools/compiler.py. |
| build-side-fields.sh | [tools/componentizer/migrate/build-side-fields.sh](../tools/componentizer/migrate/build-side-fields.sh) | Sourced by tools/compiler.py. |
| build-static-roots.sh | [tools/componentizer/migrate/build-static-roots.sh](../tools/componentizer/migrate/build-static-roots.sh) | Sourced by tools/compiler.py. |
| build-version-pass.sh | [tools/componentizer/migrate/build-version-pass.sh](../tools/componentizer/migrate/build-version-pass.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/migrate/commands.json](../tools/componentizer/migrate/commands.json) | Register the migrate operations of the shared compiler command. |
| contained_graph.cpp | [tools/componentizer/migrate/contained_graph.cpp](../tools/componentizer/migrate/contained_graph.cpp) | Migrate a closed, by-value object graph. Pointer equality selects a BTF subobject; no pointer bits, offset integers or unchecked addresses are copied. |
| core_fields.cpp | [tools/componentizer/migrate/core_fields.cpp](../tools/componentizer/migrate/core_fields.cpp) | Emit standard field CO-RE relocations for static scalar record users. |
| enum_migration.h | [tools/componentizer/migrate/enum_migration.h](../tools/componentizer/migrate/enum_migration.h) | Shared enum migration definitions for migrate. |
| epoch_equivalence.cpp | [tools/componentizer/migrate/epoch_equivalence.cpp](../tools/componentizer/migrate/epoch_equivalence.cpp) | An epoch-only contract for closed scalar globals under a field permutation. The actual input IR is never changed or emitted. Temporary comparison functions name fields in the original layout; stock LLVM compares them. |
| epoch_equivalence.h | [tools/componentizer/migrate/epoch_equivalence.h](../tools/componentizer/migrate/epoch_equivalence.h) | Shared epoch equivalence definitions for migrate. |
| epoch_metadata.cpp | [tools/componentizer/migrate/epoch_metadata.cpp](../tools/componentizer/migrate/epoch_metadata.cpp) | Cold descriptors from the actual fixed-address ELF, BTF and source layouts. |
| field_paths.h | [tools/componentizer/migrate/field_paths.h](../tools/componentizer/migrate/field_paths.h) | One wildcard denotes one fixed-array subscript, never an arbitrary suffix. |
| field_records.h | [tools/componentizer/migrate/field_records.h](../tools/componentizer/migrate/field_records.h) | Shared field records definitions for migrate. |
| group_migration.h | [tools/componentizer/migrate/group_migration.h](../tools/componentizer/migrate/group_migration.h) | Compose supplied live populations into one stopped layout transaction. |
| layout_flow.h | [tools/componentizer/migrate/layout_flow.h](../tools/componentizer/migrate/layout_flow.h) | Source facts for layout populations and opaque lifetime calls. No tier choice. |
| layout_metadata.h | [tools/componentizer/migrate/layout_metadata.h](../tools/componentizer/migrate/layout_metadata.h) | Shared layout metadata definitions for migrate. |
| layout_types.cpp | [tools/componentizer/migrate/layout_types.cpp](../tools/componentizer/migrate/layout_types.cpp) | Classify requested source layouts before choosing a physical layout change. |
| layout_users.cpp | [tools/componentizer/migrate/layout_users.cpp](../tools/componentizer/migrate/layout_users.cpp) | Nominal source type users, including interfaces and folded layout constants. |
| link_migration.cpp | [tools/componentizer/migrate/link_migration.cpp](../tools/componentizer/migrate/link_migration.cpp) | Link a BTF-generated conversion into an ordinary BPF epoch callback. |
| native_epoch.cpp | [tools/componentizer/migrate/native_epoch.cpp](../tools/componentizer/migrate/native_epoch.cpp) | Compile a closed native epoch from its actual old/new C frontend inputs. |
| nominal_population.cpp | [tools/componentizer/migrate/nominal_population.cpp](../tools/componentizer/migrate/nominal_population.cpp) | Implement nominal population in migrate. |
| nominal_population.h | [tools/componentizer/migrate/nominal_population.h](../tools/componentizer/migrate/nominal_population.h) | Pair nominal C discovery with the actual LLVM global allocation and uses. |
| object_fields.cpp | [tools/componentizer/migrate/object_fields.cpp](../tools/componentizer/migrate/object_fields.cpp) | Lower a source record reached through an owner's cached opaque data slot. |
| object_roots.h | [tools/componentizer/migrate/object_roots.h](../tools/componentizer/migrate/object_roots.h) | Shared object roots definitions for migrate. |
| owned_components.cpp | [tools/componentizer/migrate/owned_components.cpp](../tools/componentizer/migrate/owned_components.cpp) | Attach original-source allocation/writer ownership to final components. |
| pointer_core.h | [tools/componentizer/migrate/pointer_core.h](../tools/componentizer/migrate/pointer_core.h) | Shared pointer core definitions for migrate. |
| rules.tsv | [tools/componentizer/migrate/rules.tsv](../tools/componentizer/migrate/rules.tsv) | Input table for migrate: rules. |
| side_fields.cpp | [tools/componentizer/migrate/side_fields.cpp](../tools/componentizer/migrate/side_fields.cpp) | Split added scalar fields of static objects from their original storage. Original fields remain native imports; only additions become BPF data. |
| source_population.cpp | [tools/componentizer/migrate/source_population.cpp](../tools/componentizer/migrate/source_population.cpp) | Nominal C records and their users, before LLVM merges equal layouts. |
| static_population.cpp | [tools/componentizer/migrate/static_population.cpp](../tools/componentizer/migrate/static_population.cpp) | Find the narrow class of layout populations consisting only of private, globals with closed field accesses and two equal-storage fields. This is source discovery; live code bindings and stopped publication remain linker duties. |
| static_roots.cpp | [tools/componentizer/migrate/static_roots.cpp](../tools/componentizer/migrate/static_roots.cpp) | Bind configured C storage geometry to its original LLVM allocations. |
| test_bitfield_graph.py | [tools/componentizer/migrate/test_bitfield_graph.py](../tools/componentizer/migrate/test_bitfield_graph.py) | Host diagnostics for empty C records and retained integer bitfields. |
| test_contained_graph.py | [tools/componentizer/migrate/test_contained_graph.py](../tools/componentizer/migrate/test_contained_graph.py) | Host diagnostics for the BTF generator; KVM execution is recorded by RT. |
| test_empty_union_graph.py | [tools/componentizer/migrate/test_empty_union_graph.py](../tools/componentizer/migrate/test_empty_union_graph.py) | Host checks for empty union values; execution evidence comes from RT KVM. |
| test_layout_metadata.py | [tools/componentizer/migrate/test_layout_metadata.py](../tools/componentizer/migrate/test_layout_metadata.py) | Retained source contracts must evolve with actual record layouts. |
| test_mutable_union_graph.py | [tools/componentizer/migrate/test_mutable_union_graph.py](../tools/componentizer/migrate/test_mutable_union_graph.py) | Mutable numeric union views copy; const objects and partial covers still refuse. |
| test_owned_void_graph.py | [tools/componentizer/migrate/test_owned_void_graph.py](../tools/componentizer/migrate/test_owned_void_graph.py) | Contained void/RCU references; external and other address spaces still refuse. |
| test_version_pass.py | [tools/componentizer/migrate/test_version_pass.py](../tools/componentizer/migrate/test_version_pass.py) | Test LLVM migration emission against real Clang BTF and native memory. |
| typed_migration.cpp | [tools/componentizer/migrate/typed_migration.cpp](../tools/componentizer/migrate/typed_migration.cpp) | BTF-derived record migration with actual C contracts and checked domains. |
| value_layout.h | [tools/componentizer/migrate/value_layout.h](../tools/componentizer/migrate/value_layout.h) | Shared value layout definitions for migrate. |
| value_relayout.cpp | [tools/componentizer/migrate/value_relayout.cpp](../tools/componentizer/migrate/value_relayout.cpp) | Recompile pointer-owned integer records and statically allocated local samples. Packed loads/stores keep their widths; only their register representation changes when retained fields move inside a machine word. |
| version_pass.cpp | [tools/componentizer/migrate/version_pass.cpp](../tools/componentizer/migrate/version_pass.cpp) | BTF schema migration emitted as LLVM IR; the native backend owns codegen. |

</details>

## Compiler: native_set

Retain original native symbol, type, argument, source and storage facts across compiled/native boundaries. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| TABLE_ENTRY_TYPES.md | [tools/componentizer/native_set/TABLE_ENTRY_TYPES.md](../tools/componentizer/native_set/TABLE_ENTRY_TYPES.md) | Documentation: Retaining callable table-entry types |
| append_function_types.cpp | [tools/componentizer/native_set/append_function_types.cpp](../tools/componentizer/native_set/append_function_types.cpp) | Append new substrate interfaces without renumbering retained native contracts. |
| append_static_vars.cpp | [tools/componentizer/native_set/append_static_vars.cpp](../tools/componentizer/native_set/append_static_vars.cpp) | Refresh retained image storage without replacing its nominal type graph. |
| append_storage_views.cpp | [tools/componentizer/native_set/append_storage_views.cpp](../tools/componentizer/native_set/append_storage_views.cpp) | Add allocation descriptions without renumbering an already linked image's function/type IDs. The native machine object and all FUNC graphs stay intact. |
| append_variable_types.cpp | [tools/componentizer/native_set/append_variable_types.cpp](../tools/componentizer/native_set/append_variable_types.cpp) | Recover omitted static VAR descriptions from actual native IR and encoded complete type graphs. This describes types, not storage or write authority. |
| apply_context_flags.cpp | [tools/componentizer/native_set/apply_context_flags.cpp](../tools/componentizer/native_set/apply_context_flags.cpp) | Apply stock context/reference contracts to linked registration metadata. Release requires and consumes an already-owned pointer; it creates no new reference. Apply acquired/nullable result requirements from existing stock witnesses; Native instructions, prototypes, existing flags and IDs retain. |
| array_native_fields.h | [tools/componentizer/native_set/array_native_fields.h](../tools/componentizer/native_set/array_native_fields.h) | Shared array native fields definitions for native set. |
| array_native_reader.c | [tools/componentizer/native_set/array_native_reader.c](../tools/componentizer/native_set/array_native_reader.c) | Implement array native reader in native set. |
| bound-object-consumers.md | [tools/componentizer/native_set/bound-object-consumers.md](../tools/componentizer/native_set/bound-object-consumers.md) | Documentation: Bound native objects at checked consumers |
| bound_object_consumers.h | [tools/componentizer/native_set/bound_object_consumers.h](../tools/componentizer/native_set/bound_object_consumers.h) | Shared bound object consumers definitions for native set. |
| boundary_census.cpp | [tools/componentizer/native_set/boundary_census.cpp](../tools/componentizer/native_set/boundary_census.cpp) | Scoped native interface diagnostics. No contracts or source are generated. BTF sizes describe static types, not dynamic allocation or pointer authority. |
| boundary_source_units.cpp | [tools/componentizer/native_set/boundary_source_units.cpp](../tools/componentizer/native_set/boundary_source_units.cpp) | Locate the original compilation unit of unavailable native code. This is source selection only: DWARF never substitutes for a callable BTF prototype. |
| build-native-contexts.sh | [tools/componentizer/native_set/build-native-contexts.sh](../tools/componentizer/native_set/build-native-contexts.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-user-contracts.sh | [tools/componentizer/native_set/build-user-contracts.sh](../tools/componentizer/native_set/build-user-contracts.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| call_cost.bpf.c | [tools/componentizer/native_set/call_cost.bpf.c](../tools/componentizer/native_set/call_cost.bpf.c) | Focused boundary timing diagnostic, not a replacement entry or admission gain. Every target uses this same body. The original symbol is a direct kfunc call. |
| call_cost.cpp | [tools/componentizer/native_set/call_cost.cpp](../tools/componentizer/native_set/call_cost.cpp) | Implement call cost in native set. |
| call_declarations.h | [tools/componentizer/native_set/call_declarations.h](../tools/componentizer/native_set/call_declarations.h) | Shared call declarations definitions for native set. |
| call_sites.h | [tools/componentizer/native_set/call_sites.h](../tools/componentizer/native_set/call_sites.h) | Shared call sites definitions for native set. |
| call_witness.h | [tools/componentizer/native_set/call_witness.h](../tools/componentizer/native_set/call_witness.h) | Retain checked native import identity through LLVM call merging; separate complete C-call binding identity from register-only consumers without weakening their operand checks. |
| check_storage_ids.cpp | [tools/componentizer/native_set/check_storage_ids.cpp](../tools/componentizer/native_set/check_storage_ids.cpp) | Check the property needed when reusing compiled descriptor/type IDs: every original type stays at its ID. Only allocated VAR storage descriptions may gain the existing zero-offset wrapper; callable contracts remain byte equal. |
| commands.json | [tools/componentizer/native_set/commands.json](../tools/componentizer/native_set/commands.json) | Register the native set operations of the shared compiler command. |
| compile_original_unit.py | [tools/componentizer/native_set/compile_original_unit.py](../tools/componentizer/native_set/compile_original_unit.py) | Replay configured C with actual ABI facts and source witnesses; share frontend-job removal and option retention with native type reconstruction. |
| compiler_imports.h | [tools/componentizer/native_set/compiler_imports.h](../tools/componentizer/native_set/compiler_imports.h) | Shared compiler imports definitions for native set. |
| complete_table_entry_types.cpp | Retain missing callable types from actual homogeneous tables and C declaration pointers; preserve the exact fixed/variadic signature without granting anonymous-argument contracts. | Retain missing callable types from actual homogeneous function-pointer tables. Optimized wrappers may carry an inlined callee's debug prototype instead. |
| computed_scalar_vars.h | [tools/componentizer/native_set/computed_scalar_vars.h](../tools/componentizer/native_set/computed_scalar_vars.h) | Shared computed scalar vars definitions for native set. |
| configured_source.h | [tools/componentizer/native_set/configured_source.h](../tools/componentizer/native_set/configured_source.h) | Test input for native set: configured source. |
| constant_formal_calls.h | [tools/componentizer/native_set/constant_formal_calls.h](../tools/componentizer/native_set/constant_formal_calls.h) | Shared constant formal calls definitions for native set. |
| constant_local_initializers.h | [tools/componentizer/native_set/constant_local_initializers.h](../tools/componentizer/native_set/constant_local_initializers.h) | Shared constant local initializers definitions for native set. |
| cpu_pointer_reads.h | [tools/componentizer/native_set/cpu_pointer_reads.h](../tools/componentizer/native_set/cpu_pointer_reads.h) | Shared complete CPU-getter body/layout proof for Native imports and Source holders; canonicalize only temporary Source bodies, retaining their actual instructions. |
| cpu_storage_calls.h | [tools/componentizer/native_set/cpu_storage_calls.h](../tools/componentizer/native_set/cpu_storage_calls.h) | Shared cpu storage calls definitions for native set. |
| data_descriptions.h | [tools/componentizer/native_set/data_descriptions.h](../tools/componentizer/native_set/data_descriptions.h) | Shared data descriptions definitions for native set. |
| debug_scalar_arguments.h | [tools/componentizer/native_set/debug_scalar_arguments.h](../tools/componentizer/native_set/debug_scalar_arguments.h) | Shared debug scalar arguments definitions for native set. |
| declarations.h | [tools/componentizer/native_set/declarations.h](../tools/componentizer/native_set/declarations.h) | Parse the shared X-macro list as data; do not generate source/prototypes. Own the kfunc context-flag values and the one row spelling test (flag name or numeric word). |
| derived_source_cfg.h | [tools/componentizer/native_set/derived_source_cfg.h](../tools/componentizer/native_set/derived_source_cfg.h) | Capture typed CFG/value/read/lifetime/update facts, fixed callback prototypes, array storage, assembly duties and ordered cleanup calls; no named entry contexts. Retain every Clang atomic expression as a typed opaque memory event at its CFG point. Record private pointer-cell candidates and initializer dominance through cleanup CFG points. Retain built-in integer increment/decrement promotions, converted stores and prefix/postfix value results. Retain typed conditional expressions with condition and both value arms. Bind ternary true/false successors through the existing CFG truth-edge path. Bind GNU integer omitted-middle common values and true-arm conversions to existing captured facts and CFG predicates without replaying effects. Retain integer statement-expression final values through existing captures and actual cleanup/lifetime order using Clang result selection. Bind complete owning switch case/range/default predicates to actual successors; balance default disjunctions without case limits. Share Clang builtin-ID prediction binding across captured converted values and CFG operations; explicit declaration/argument attributes retain the existing contract path and every argument effect remains. Classify local scalar/pointer uses through Clang-selected generic/choose expressions, excluding their unevaluated alternatives while retaining evaluated mutation and escape checks. Retain an incomplete source-CFG obligation for original variably modified parameter types whose entry extent evaluations are absent from Clang body CFGs; adjusted pointers cannot hide those effects. |
| derived_source_effects.h | [tools/componentizer/native_set/derived_source_effects.h](../tools/componentizer/native_set/derived_source_effects.h) | Bind source capability declarations, assumptions and variadic shared/exclusive tags for explicit and C cleanup calls through the shared parameter/local resource binder. Reuse the shared prediction-builtin binding to omit only unadorned pure builtin effects; annotated declarations retain their source contracts. |
| direct_storage_types.h | [tools/componentizer/native_set/direct_storage_types.h](../tools/componentizer/native_set/direct_storage_types.h) | Shared direct storage types definitions for native set. |
| encoded_storage_values.h | [tools/componentizer/native_set/encoded_storage_values.h](../tools/componentizer/native_set/encoded_storage_values.h) | Shared encoded storage values definitions for native set. |
| encoded_value_driver.cpp | [tools/componentizer/native_set/encoded_value_driver.cpp](../tools/componentizer/native_set/encoded_value_driver.cpp) | Implement encoded value driver in native set. |
| encoded_value_fixture.c | [tools/componentizer/native_set/encoded_value_fixture.c](../tools/componentizer/native_set/encoded_value_fixture.c) | Test input for native set: encoded value fixture. |
| encoded_value_program.c | [tools/componentizer/native_set/encoded_value_program.c](../tools/componentizer/native_set/encoded_value_program.c) | Implement encoded value program in native set. |
| equivalent_aliases.cpp | [tools/componentizer/native_set/equivalent_aliases.cpp](../tools/componentizer/native_set/equivalent_aliases.cpp) | Propose aliases only for identical source bodies already backed by a native provider. NativeSet still checks each source/call against actual image BTF. |
| export_body_abi.cpp | [tools/componentizer/native_set/export_body_abi.cpp](../tools/componentizer/native_set/export_body_abi.cpp) | Export the actual optimized Linux body through an ordinary C entry. No missing argument values or function bodies are reconstructed. |
| export_data_descriptions.cpp | [tools/componentizer/native_set/export_data_descriptions.cpp](../tools/componentizer/native_set/export_data_descriptions.cpp) | Describe real strong ELF objects through their configured C typeof witnesses. COMMON descriptions resolve to those objects; they supply no new storage. |
| export_retained_code.cpp | [tools/componentizer/native_set/export_retained_code.cpp](../tools/componentizer/native_set/export_retained_code.cpp) | Retain an init/exit body only when none of its executable dependencies expire. |
| export_scalar_loads.cpp | [tools/componentizer/native_set/export_scalar_loads.cpp](../tools/componentizer/native_set/export_scalar_loads.cpp) | Give an optimized load projection its own checked C prototype. Original native functions are retained without changing their instructions. |
| extend_registrations.cpp | [tools/componentizer/native_set/extend_registrations.cpp](../tools/componentizer/native_set/extend_registrations.cpp) | Append an ABI export plan to the complete registration catalog. Compiler source aliases are a subset; never rebuild registration from that subset. |
| extracted_declarations.h | [tools/componentizer/native_set/extracted_declarations.h](../tools/componentizer/native_set/extracted_declarations.h) | Preserve native declaration sections, prototypes and contracts while remapping every metadata value into the extracted module. |
| failed_native_selection.h | [tools/componentizer/native_set/failed_native_selection.h](../tools/componentizer/native_set/failed_native_selection.h) | Shared failed native selection definitions for native set. |
| fence_body_capture.c | [tools/componentizer/native_set/fence_body_capture.c](../tools/componentizer/native_set/fence_body_capture.c) | Emit the original statement macros as small native functions. These diagnostic definitions are not linked or registered; caller imports and execution/context contracts must be resolved separately. |
| finalize_btf.h | [tools/componentizer/native_set/finalize_btf.h](../tools/componentizer/native_set/finalize_btf.h) | Shared finalize btf definitions for native set. |
| finalize_linked_storage.cpp | [tools/componentizer/native_set/finalize_linked_storage.cpp](../tools/componentizer/native_set/finalize_linked_storage.cpp) | Rebind allocation coordinates after the final kallsyms link, without changing nominal IDs, adding storage, or moving the allocated native BTF section. |
| native_result_workload.sh | [tools/componentizer/native_set/fixtures/native_result_workload.sh](../tools/componentizer/native_set/fixtures/native_result_workload.sh) | Test input for fixtures: native result workload. |
| flexible_native_driver.cpp | [tools/componentizer/native_set/flexible_native_driver.cpp](../tools/componentizer/native_set/flexible_native_driver.cpp) | Implement flexible native driver in native set. |
| flexible_native_fields.h | [tools/componentizer/native_set/flexible_native_fields.h](../tools/componentizer/native_set/flexible_native_fields.h) | Shared flexible native fields definitions for native set. |
| flexible_native_oracle.c | [tools/componentizer/native_set/flexible_native_oracle.c](../tools/componentizer/native_set/flexible_native_oracle.c) | Native differential oracle only; no hook or extra call in compiled code. |
| flexible_native_program.c | [tools/componentizer/native_set/flexible_native_program.c](../tools/componentizer/native_set/flexible_native_program.c) | Implement flexible native program in native set. |
| flexible_native_reader.c | [tools/componentizer/native_set/flexible_native_reader.c](../tools/componentizer/native_set/flexible_native_reader.c) | Implement flexible native reader in native set. |
| flexible_storage_extent.h | [tools/componentizer/native_set/flexible_storage_extent.h](../tools/componentizer/native_set/flexible_storage_extent.h) | Shared flexible storage extent definitions for native set. |
| format_contract_capture.c | [tools/componentizer/native_set/format_contract_capture.c](../tools/componentizer/native_set/format_contract_capture.c) | Parse with the matching kernel configuration and format_contracts.cpp. |
| forwarded_addresses.h | [tools/componentizer/native_set/forwarded_addresses.h](../tools/componentizer/native_set/forwarded_addresses.h) | Shared forwarded addresses definitions for native set. |
| forwarded_scalar_bounds.h | [tools/componentizer/native_set/forwarded_scalar_bounds.h](../tools/componentizer/native_set/forwarded_scalar_bounds.h) | Shared forwarded scalar bounds definitions for native set. |
| forwarded_trusted_arguments.h | [tools/componentizer/native_set/forwarded_trusted_arguments.h](../tools/componentizer/native_set/forwarded_trusted_arguments.h) | Shared forwarded trusted arguments definitions for native set. |
| forwarded_user_contracts.h | [tools/componentizer/native_set/forwarded_user_contracts.h](../tools/componentizer/native_set/forwarded_user_contracts.h) | Shared forwarded user contracts definitions for native set. |
| function_static_driver.cpp | [tools/componentizer/native_set/function_static_driver.cpp](../tools/componentizer/native_set/function_static_driver.cpp) | Implement function static driver in native set. |
| function_static_program.c | [tools/componentizer/native_set/function_static_program.c](../tools/componentizer/native_set/function_static_program.c) | Implement function static program in native set. |
| function_static_reader.c | [tools/componentizer/native_set/function_static_reader.c](../tools/componentizer/native_set/function_static_reader.c) | Implement function static reader in native set. |
| global_declarations.h | [tools/componentizer/native_set/global_declarations.h](../tools/componentizer/native_set/global_declarations.h) | Shared global declarations definitions for native set. |
| global_identities.h | [tools/componentizer/native_set/global_identities.h](../tools/componentizer/native_set/global_identities.h) | Shared global identities definitions for native set. |
| global_object_uses.h | [tools/componentizer/native_set/global_object_uses.h](../tools/componentizer/native_set/global_object_uses.h) | Shared global object uses definitions for native set. |
| global_storage_views.h | [tools/componentizer/native_set/global_storage_views.h](../tools/componentizer/native_set/global_storage_views.h) | Shared global storage views definitions for native set. |
| header_prototype_capture.c | [tools/componentizer/native_set/header_prototype_capture.c](../tools/componentizer/native_set/header_prototype_capture.c) | Retain original header declarations, supplied with the configured kernel's -include options. This object adds types and addresses, never callable code. resolve_btfids still requires the original executable assembly symbol. |
| infer_user_contracts.cpp | [tools/componentizer/native_set/infer_user_contracts.cpp](../tools/componentizer/native_set/infer_user_contracts.cpp) | Infer native address contracts from image source bodies and checked leaves. No executable IR, image type ID, prototype or native binding is changed. |
| initializer_references.h | [tools/componentizer/native_set/initializer_references.h](../tools/componentizer/native_set/initializer_references.h) | Shared initializer references definitions for native set. |
| inline_body_capture.c | [tools/componentizer/native_set/inline_body_capture.c](../tools/componentizer/native_set/inline_body_capture.c) | Configured source-emission diagnostic. Taking an original inline function's address retains its original out-of-line body and declaration. No wrapper, prototype or assembly sequence is rewritten. This object is not registered or linked i... |
| integer_record_argument.c | [tools/componentizer/native_set/integer_record_argument.c](../tools/componentizer/native_set/integer_record_argument.c) | Record arguments are outside the single-register result change. |
| integer_record_result.h | [tools/componentizer/native_set/integer_record_result.h](../tools/componentizer/native_set/integer_record_result.h) | Project validated scalar bit intervals and physical INTEGER record results through one shared interval helper. |
| integer_record_test.bpf.c | [tools/componentizer/native_set/integer_record_test.bpf.c](../tools/componentizer/native_set/integer_record_test.bpf.c) | Implement integer record test BPF in native set. |
| integer_record_test.h | [tools/componentizer/native_set/integer_record_test.h](../tools/componentizer/native_set/integer_record_test.h) | Shared integer record test definitions for native set. |
| integer_record_test_module.c | [tools/componentizer/native_set/integer_record_test_module.c](../tools/componentizer/native_set/integer_record_test_module.c) | Implement integer record test module in native set. |
| jit_calls.cpp | [tools/componentizer/native_set/jit_calls.cpp](../tools/componentizer/native_set/jit_calls.cpp) | Decode the real loaded x86 JIT image; byte scanning is not instruction decoding. |
| jit_readback.h | [tools/componentizer/native_set/jit_readback.h](../tools/componentizer/native_set/jit_readback.h) | Diagnostic readback only. Call once after admission, outside the call path. |
| kernel_global_storage_pass.cpp | [tools/componentizer/native_set/kernel_global_storage_pass.cpp](../tools/componentizer/native_set/kernel_global_storage_pass.cpp) | Implement kernel global storage pass in native set. |
| kernel_linker_arrays.h | [tools/componentizer/native_set/kernel_linker_arrays.h](../tools/componentizer/native_set/kernel_linker_arrays.h) | Shared kernel linker arrays definitions for native set. |
| kernel_percpu_storage.h | [tools/componentizer/native_set/kernel_percpu_storage.h](../tools/componentizer/native_set/kernel_percpu_storage.h) | Shared kernel percpu storage definitions for native set. |
| kernel_storage_assembly.h | [tools/componentizer/native_set/kernel_storage_assembly.h](../tools/componentizer/native_set/kernel_storage_assembly.h) | Shared kernel storage assembly definitions for native set. |
| kernel_symbol_addresses.h | [tools/componentizer/native_set/kernel_symbol_addresses.h](../tools/componentizer/native_set/kernel_symbol_addresses.h) | Share native-symbol address descriptions and LLVM constant-aware operand replacement for storage, labels and original function entries/aliases; preserve direct/private/structural uses. |
| kernel_symbol_driver.cpp | [tools/componentizer/native_set/kernel_symbol_driver.cpp](../tools/componentizer/native_set/kernel_symbol_driver.cpp) | Implement kernel symbol driver in native set. |
| kernel_symbol_fixture.c | [tools/componentizer/native_set/kernel_symbol_fixture.c](../tools/componentizer/native_set/kernel_symbol_fixture.c) | Test input for native set: kernel symbol fixture. |
| local_initializer_driver.cpp | [tools/componentizer/native_set/local_initializer_driver.cpp](../tools/componentizer/native_set/local_initializer_driver.cpp) | Implement local initializer driver in native set. |
| local_initializer_fixture.c | [tools/componentizer/native_set/local_initializer_fixture.c](../tools/componentizer/native_set/local_initializer_fixture.c) | Test input for native set: local initializer fixture. |
| local_initializer_program.c | [tools/componentizer/native_set/local_initializer_program.c](../tools/componentizer/native_set/local_initializer_program.c) | Implement local initializer program in native set. |
| memory_effects.h | [tools/componentizer/native_set/memory_effects.h](../tools/componentizer/native_set/memory_effects.h) | Shared memory effects definitions for native set. |
| merge_exports.cpp | [tools/componentizer/native_set/merge_exports.cpp](../tools/componentizer/native_set/merge_exports.cpp) | Redirect existing bindings to checked export fragments, retaining every unrelated directive, including assembly prototype retention and contracts. |
| merge_provider_exports.cpp | [tools/componentizer/native_set/merge_provider_exports.cpp](../tools/componentizer/native_set/merge_provider_exports.cpp) | Replay generated exports into their owning native LLVM unit before final optimization. Import no second copy of the unit's original code or data. |
| named_alias_driver.cpp | [tools/componentizer/native_set/named_alias_driver.cpp](../tools/componentizer/native_set/named_alias_driver.cpp) | Implement named alias driver in native set. |
| named_alias_fixture.c | [tools/componentizer/native_set/named_alias_fixture.c](../tools/componentizer/native_set/named_alias_fixture.c) | Test input for native set: named alias fixture. |
| named_alias_program.c | [tools/componentizer/native_set/named_alias_program.c](../tools/componentizer/native_set/named_alias_program.c) | Implement named alias program in native set. |
| namespace_private_bodies.cpp | [tools/componentizer/native_set/namespace_private_bodies.cpp](../tools/componentizer/native_set/namespace_private_bodies.cpp) | Rename retained private bodies and apply actual objcopy namespaces to all retained C symbols and assembly references. |
| native-retention.md | [tools/componentizer/native_set/native-retention.md](../tools/componentizer/native_set/native-retention.md) | Documentation: Native C entries |
| native_abi_inventory.cpp | [tools/componentizer/native_set/native_abi_inventory.cpp](../tools/componentizer/native_set/native_abi_inventory.cpp) | Read the physical native entries after LTO. This is an inventory, not a registration decision: debug information alone does not prove an ABI. |
| native_alias.h | [tools/componentizer/native_set/native_alias.h](../tools/componentizer/native_set/native_alias.h) | Shared native alias definitions for native set. |
| native_asm_imports.h | [tools/componentizer/native_set/native_asm_imports.h](../tools/componentizer/native_set/native_asm_imports.h) | Shared native asm imports definitions for native set. |
| native_boundary_addresses.h | [tools/componentizer/native_set/native_boundary_addresses.h](../tools/componentizer/native_set/native_boundary_addresses.h) | Shared native boundary addresses definitions for native set. |
| native_constant_entry.h | [tools/componentizer/native_set/native_constant_entry.h](../tools/componentizer/native_set/native_constant_entry.h) | Shared LLVM body simplification, scalar Native ABI comparison and conservative constant/returned-argument dependency queries. Collect raw and simplified direct-call targets for the same dependency graph, remapping temporary self references. |
| native_context_contracts.cpp | [tools/componentizer/native_set/native_context_contracts.cpp](../tools/componentizer/native_set/native_context_contracts.cpp) | Positive source effects become stock kfunc checks. Absence of an effect is never a proof of atomic safety, locking, RCU protection or reference ownership. Retain recorded acquire/nullable result contracts on their exact Native boundary independently of effect selection; source aliases/callers gain no ownership. |
| native_context_contracts.h | [tools/componentizer/native_set/native_context_contracts.h](../tools/componentizer/native_set/native_context_contracts.h) | Share positive native sleepability registration decoding and compiled-call closure between native contract production and original function entry selection; require caller context without granting operand, memory, reference or RCU facts. |
| native_data.h | [tools/componentizer/native_set/native_data.h](../tools/componentizer/native_set/native_data.h) | Shared native data definitions for native set. |
| native_entry_bodies.cpp | [tools/componentizer/native_set/native_entry_bodies.cpp](../tools/componentizer/native_set/native_entry_bodies.cpp) | Direct entry-body aliases let a transaction include its resident providers. An alias skips only the existing ENDBR and reserved NOP, never a body operation. |
| native_entry_convention.h | [tools/componentizer/native_set/native_entry_convention.h](../tools/componentizer/native_set/native_entry_convention.h) | Shared native entry convention definitions for native set. |
| native_image_versions.cpp | [tools/componentizer/native_set/native_image_versions.cpp](../tools/componentizer/native_set/native_image_versions.cpp) | Compile resident native versions from source IR, sharing the original data and calling unchanged kernel symbols. No runtime generator or code cache. |
| native_import_plan.h | [tools/componentizer/native_set/native_import_plan.h](../tools/componentizer/native_set/native_import_plan.h) | Source dependencies for trusted native versions, not shared-state effects. Stop at unchanged native functions: their storage stays in the original image. Traverse helpers that have no native body so normal LLVM inlining can retain them i... |
| native_imports.cpp | [tools/componentizer/native_set/native_imports.cpp](../tools/componentizer/native_set/native_imports.cpp) | Make selected original C functions callable by ordinary GPL modules. |
| native_link_resolution.h | [tools/componentizer/native_set/native_link_resolution.h](../tools/componentizer/native_set/native_link_resolution.h) | Shared native link resolution definitions for native set. |
| native_memory_contracts.cpp | [tools/componentizer/native_set/native_memory_contracts.cpp](../tools/componentizer/native_set/native_memory_contracts.cpp) | Implement native memory contracts in native set. |
| native_memory_contracts.h | Infer complete provider input footprints through original Native bodies and call closures, including bounded nonescaping private scalar storage and an earned unused-variadic-tail guarantee; preserve explicit protocols. | Shared native memory contracts definitions for native set. |
| native_private_symbols.h | [tools/componentizer/native_set/native_private_symbols.h](../tools/componentizer/native_set/native_private_symbols.h) | Shared native private symbols definitions for native set. |
| native_public_data.h | [tools/componentizer/native_set/native_public_data.h](../tools/componentizer/native_set/native_public_data.h) | Shared native public data definitions for native set. |
| native_public_initializer.h | [tools/componentizer/native_set/native_public_initializer.h](../tools/componentizer/native_set/native_public_initializer.h) | Shared native public initializer definitions for native set. |
| native_public_padding.h | [tools/componentizer/native_set/native_public_padding.h](../tools/componentizer/native_set/native_public_padding.h) | Shared native public padding definitions for native set. |
| native_public_storage.h | [tools/componentizer/native_set/native_public_storage.h](../tools/componentizer/native_set/native_public_storage.h) | Shared native public storage definitions for native set. |
| native_rcu_source_family.c | [tools/componentizer/native_set/native_rcu_source_family.c](../tools/componentizer/native_set/native_rcu_source_family.c) | One source-scope/reference family. It uses the actual configured Linux primitive definitions; the compiler must retain their stock scope calls. |
| native_record_words.h | Decode aligned native record/scalar128 words, retaining typed pointer carriers beside bitfields, packed MEMORY classification and no-word void results. | Shared native record words definitions for native set. |
| native_reference_contracts.cpp | [tools/componentizer/native_set/native_reference_contracts.cpp](../tools/componentizer/native_set/native_reference_contracts.cpp) | Compose existing stock release and acquired-pointer contracts through exact identity-forwarding chains, checking complete image prototypes, arguments and return attributes. Preserve acquired-result nullability; leave opaque and verifier-special protocols unresolved. Pointee type alone supplies no reference domain. Match extra stock sleepable/RCU-protected requirements against already recorded Native contexts at every edge; preserve complete requirements. Follow exact forwarding sequences across complete unconditional CFG chains without a depth bound; cyclic/conditional/unvisited or effectful paths retain obligations. |
| native_result_attach.c | [tools/componentizer/native_set/native_result_attach.c](../tools/componentizer/native_set/native_result_attach.c) | A two-word native result can bind only through the checked entry service. |
| native_result_negative.bpf.c | [tools/componentizer/native_set/native_result_negative.bpf.c](../tools/componentizer/native_set/native_result_negative.bpf.c) | A declaration tag cannot grant a second native result register. |
| native_result_workload.c | [tools/componentizer/native_set/native_result_workload.c](../tools/componentizer/native_set/native_result_workload.c) | Native callers for differential checks of integer record result registers. Build the kernel arm as an extra diagnostic object, never a replacement. |
| native_retention.bpf.c | [tools/componentizer/native_set/native_retention.bpf.c](../tools/componentizer/native_set/native_retention.bpf.c) | Implement native retention BPF in native set. |
| native_retention.cpp | [tools/componentizer/native_set/native_retention.cpp](../tools/componentizer/native_set/native_retention.cpp) | Keep declared native entries callable with their original source C ABI. The initialized address table prevents native IPO from dropping argument slots. It adds no call, body adapter, dispatcher or executed check. |
| native_retention_module.c | [tools/componentizer/native_set/native_retention_module.c](../tools/componentizer/native_set/native_retention_module.c) | Fixture for a private native body whose unused first C formal is removed. |
| native_source_names.cpp | [tools/componentizer/native_set/native_source_names.cpp](../tools/componentizer/native_set/native_source_names.cpp) | Join source definitions by their declaration and compilation unit, not a linker-assigned numeric suffix. All renaming precedes native code generation. |
| native_symbol_relocations.h | [tools/componentizer/native_set/native_symbol_relocations.h](../tools/componentizer/native_set/native_symbol_relocations.h) | Bind native storage through the shared scalar symbol-address description without adding allocations or pointer authority. |
| native_table_entry.h | [tools/componentizer/native_set/native_table_entry.h](../tools/componentizer/native_set/native_table_entry.h) | Test input for native set: native table entry. |
| native_type_witnesses.cpp | Retain exact C declaration types, including ellipsis and physical ABI attributes, in data-only objects without recompiling native code. | Retain actual C declaration types without recompiling existing native code. |
| native_value_abi.h | Match original C fixed parameters and results, including variadic prefixes and native record register/storage attributes, against BTF. | Shared native value abi definitions for native set. |
| native_version_btf.cpp | [tools/componentizer/native_set/native_version_btf.cpp](../tools/componentizer/native_set/native_version_btf.cpp) | Preserve a source function's completed BTF prototype on identical native IR. |
| native_version_names.cpp | [tools/componentizer/native_set/native_version_names.cpp](../tools/componentizer/native_set/native_version_names.cpp) | Report the existing native manager's BTF name requirement before a batch. |
| nullable_result_calls.h | [tools/componentizer/native_set/nullable_result_calls.h](../tools/componentizer/native_set/nullable_result_calls.h) | Shared nullable result calls definitions for native set. |
| object_arguments.h | [tools/componentizer/native_set/object_arguments.h](../tools/componentizer/native_set/object_arguments.h) | Shared object arguments definitions for native set. |
| object_formals.h | [tools/componentizer/native_set/object_formals.h](../tools/componentizer/native_set/object_formals.h) | Shared object formals definitions for native set. |
| pahole-linkage-name.patch | [tools/componentizer/native_set/pahole-linkage-name.patch](../tools/componentizer/native_set/pahole-linkage-name.patch) | Preserve function and variable DWARF linkage names in upstream pahole, including defining variables with separate specifications; no layout or pointer-authority change. |
| pahole-native-abi.patch | [tools/componentizer/native_set/pahole-native-abi.patch](../tools/componentizer/native_set/pahole-native-abi.patch) | Retained upstream x86 INTEGER/MEMORY ABI classifier for expected entry registers and complete-layout packed-stack FUNC retention, built by scripts/build-pahole-globals.sh. |
| pahole-static-storage.md | [tools/componentizer/native_set/pahole-static-storage.md](../tools/componentizer/native_set/pahole-static-storage.md) | Documentation: Static kernel allocations in native BTF |
| pahole-static-storage.patch | [tools/componentizer/native_set/pahole-static-storage.patch](../tools/componentizer/native_set/pahole-static-storage.patch) | Encode real static storage and named larger-allocation prefixes; retain section-relative coordinates, external-linkage scope and whole-object alias checks, leaving complete flexible extents to the existing normalizer. |
| pointer_argument_layout.h | [tools/componentizer/native_set/pointer_argument_layout.h](../tools/componentizer/native_set/pointer_argument_layout.h) | Shared pointer argument layout definitions for native set. |
| pooled_static_reader.c | [tools/componentizer/native_set/pooled_static_reader.c](../tools/componentizer/native_set/pooled_static_reader.c) | Implement pooled static reader in native set. |
| prepare_global_vars.cpp | [tools/componentizer/native_set/prepare_global_vars.cpp](../tools/componentizer/native_set/prepare_global_vars.cpp) | Keep generated VAR/DATASEC descriptions consistent with the actual ELF. |
| program_string_storage.h | [tools/componentizer/native_set/program_string_storage.h](../tools/componentizer/native_set/program_string_storage.h) | Shared program string storage definitions for native set. |
| protocol_controls.c | [tools/componentizer/native_set/protocol_controls.c](../tools/componentizer/native_set/protocol_controls.c) | Load-only callers of the declared original native bodies. Never execute. |
| protocol_load.c | [tools/componentizer/native_set/protocol_load.c](../tools/componentizer/native_set/protocol_load.c) | Opens and loads one caller; never attaches or calls BPF_PROG_TEST_RUN. |
| prototype_capture.c | [tools/componentizer/native_set/prototype_capture.c](../tools/componentizer/native_set/prototype_capture.c) | Configured-build diagnostic, not linked into the kernel or registered. Keep source declarations through typed address variables. No prototypes are written here; original bodies and call/context contracts stay separate. The optional origi... |
| read_globals.h | [tools/componentizer/native_set/read_globals.h](../tools/componentizer/native_set/read_globals.h) | Shared read globals definitions for native set. |
| record_adapters.cpp | [tools/componentizer/native_set/record_adapters.cpp](../tools/componentizer/native_set/record_adapters.cpp) | One image-driven logical C adapter for every declared native boundary. Generated source is an input to ABI/layout checking, not registration proof. |
| record_calls.cpp | [tools/componentizer/native_set/record_calls.cpp](../tools/componentizer/native_set/record_calls.cpp) | Implement record calls in native set. |
| record_calls.h | [tools/componentizer/native_set/record_calls.h](../tools/componentizer/native_set/record_calls.h) | Inline generated C ABI codecs before the ordinary matching-image importer. |
| record_frame_memory.c | [tools/componentizer/native_set/record_frame_memory.c](../tools/componentizer/native_set/record_frame_memory.c) | Native backing for generated, image-typed call frames. Only the generated typed acquire/release entries are kfuncs; these untyped internals are not. |
| refresh_functions.cpp | [tools/componentizer/native_set/refresh_functions.cpp](../tools/componentizer/native_set/refresh_functions.cpp) | Refresh native substrate functions from their actual owning compilation unit. Preserve existing callers, storage identities and module assembly/initcall glue. |
| refresh_internal_unit.cpp | [tools/componentizer/native_set/refresh_internal_unit.cpp](../tools/componentizer/native_set/refresh_internal_unit.cpp) | Apply a rebuilt internal native unit before final native optimization. Existing initializers, callers, initcall assembly and public ABIs stay intact. |
| register_boundary.cpp | [tools/componentizer/native_set/register_boundary.cpp](../tools/componentizer/native_set/register_boundary.cpp) | Bulk native registration metadata from a generated boundary and original BTF. No bodies, prototypes, parameter tags or indirect target sets are invented. |
| relink_registered_image.py | [tools/componentizer/native_set/relink_registered_image.py](../tools/componentizer/native_set/relink_registered_image.py) | Relink native registration/header bodies using retained Linux objects in place; preserve native device-table names for compiled storage references. |
| relocate_percpu_view.cpp | [tools/componentizer/native_set/relocate_percpu_view.cpp](../tools/componentizer/native_set/relocate_percpu_view.cpp) | Offline native relink: relocate an existing per-CPU storage view to its ELF. No fields, write permissions, function contracts or type IDs are introduced. |
| replay_exports.py | [tools/componentizer/native_set/replay_exports.py](../tools/componentizer/native_set/replay_exports.py) | Replay complete export classes on a consumer's native IR and catalogs. |
| reserve_entry_slots.cpp | [tools/componentizer/native_set/reserve_entry_slots.cpp](../tools/componentizer/native_set/reserve_entry_slots.cpp) | Retain source entry addresses and restore proven closed native call ABIs. |
| retained_initcalls.py | [tools/componentizer/native_set/retained_initcalls.py](../tools/componentizer/native_set/retained_initcalls.py) | Keep native source initcall order when only standalone objects are rebuilt. |
| run_kvm.py | [tools/componentizer/native_set/run_kvm.py](../tools/componentizer/native_set/run_kvm.py) | Load scoped native-set callers in KVM and retain compressed verifier evidence. |
| run_protocol_controls.py | [tools/componentizer/native_set/run_protocol_controls.py](../tools/componentizer/native_set/run_protocol_controls.py) | Build native-set load-only protocol callers; optionally run the loader in a guest. |
| runtime_constant_driver.cpp | [tools/componentizer/native_set/runtime_constant_driver.cpp](../tools/componentizer/native_set/runtime_constant_driver.cpp) | Implement runtime constant driver in native set. |
| runtime_constant_program.c | [tools/componentizer/native_set/runtime_constant_program.c](../tools/componentizer/native_set/runtime_constant_program.c) | Implement runtime constant program in native set. |
| scalar_boundary.h | [tools/componentizer/native_set/scalar_boundary.h](../tools/componentizer/native_set/scalar_boundary.h) | Shared scalar boundary definitions for native set. |
| scalar_input_layout.h | [tools/componentizer/native_set/scalar_input_layout.h](../tools/componentizer/native_set/scalar_input_layout.h) | Shared scalar input layout definitions for native set. |
| scalar_linker_aliases.h | [tools/componentizer/native_set/scalar_linker_aliases.h](../tools/componentizer/native_set/scalar_linker_aliases.h) | Shared scalar linker aliases definitions for native set. |
| scalar_result_arguments.h | [tools/componentizer/native_set/scalar_result_arguments.h](../tools/componentizer/native_set/scalar_result_arguments.h) | Shared scalar result arguments definitions for native set. |
| scalar_result_layout.h | [tools/componentizer/native_set/scalar_result_layout.h](../tools/componentizer/native_set/scalar_result_layout.h) | Shared scalar result layout definitions for native set. |
| scalar_shift_domain.h | [tools/componentizer/native_set/scalar_shift_domain.h](../tools/componentizer/native_set/scalar_shift_domain.h) | Shared scalar shift domain definitions for native set. |
| select_compiler_catalog.cpp | [tools/componentizer/native_set/select_compiler_catalog.cpp](../tools/componentizer/native_set/select_compiler_catalog.cpp) | Registration can retain several exports; compiler source lookup is unique. |
| sleepable_registration_delta.c | [tools/componentizer/native_set/sleepable_registration_delta.c](../tools/componentizer/native_set/sleepable_registration_delta.c) | Cold additions to a retained image's native set. The generated definition list contains only previously unregistered original BTF FUNC prototypes. This deliberately supports sleepable syscall components only. |
| source_abi_views.h | [tools/componentizer/native_set/source_abi_views.h](../tools/componentizer/native_set/source_abi_views.h) | Shared source abi views definitions for native set. |
| source_array_storage.h | [tools/componentizer/native_set/source_array_storage.h](../tools/componentizer/native_set/source_array_storage.h) | Shared source array storage definitions for native set. |
| source_boundaries.cpp | [tools/componentizer/native_set/source_boundaries.cpp](../tools/componentizer/native_set/source_boundaries.cpp) | Preserve declared C call boundaries before source optimization in the eBPF preparation build. The ordinary native image does not use this plugin. This does not import a function: the later NativeSet pass still checks the matching image F... |
| source_boundary_calls.h | [tools/componentizer/native_set/source_boundary_calls.h](../tools/componentizer/native_set/source_boundary_calls.h) | Shared source boundary calls definitions for native set. |
| source_call_boundaries.h | [tools/componentizer/native_set/source_call_boundaries.h](../tools/componentizer/native_set/source_call_boundaries.h) | Shared source call boundaries definitions for native set. |
| source_context_effects.cpp | [tools/componentizer/native_set/source_context_effects.cpp](../tools/componentizer/native_set/source_context_effects.cpp) | Emit configured source effects, fixed function types, type users and ordered CFGs with translation-unit identity; shared modules discover entries. Reuse shared prediction-builtin identity for call discovery while traversing all evaluated arguments and preserving annotated declaration duties. |
| source_declaration_debug.h | [tools/componentizer/native_set/source_declaration_debug.h](../tools/componentizer/native_set/source_declaration_debug.h) | Shared source declaration debug definitions for native set. |
| source_declarations.cpp | [tools/componentizer/native_set/source_declarations.cpp](../tools/componentizer/native_set/source_declarations.cpp) | Preserve C declaration witnesses in their retained native job’s metadata mode, emit actual record/typedef alignment, and retain uniform source va_arg scalar types through complete local-list CFG paths. |
| source_rcu_calls.h | [tools/componentizer/native_set/source_rcu_calls.h](../tools/componentizer/native_set/source_rcu_calls.h) | Shared source rcu calls definitions for native set. |
| source_scalar_vars.h | [tools/componentizer/native_set/source_scalar_vars.h](../tools/componentizer/native_set/source_scalar_vars.h) | Shared source scalar vars definitions for native set. |
| source_scope_calls.h | [tools/componentizer/native_set/source_scope_calls.h](../tools/componentizer/native_set/source_scope_calls.h) | Shared source scope calls definitions for native set. |
| source_static_functions.h | [tools/componentizer/native_set/source_static_functions.h](../tools/componentizer/native_set/source_static_functions.h) | Shared source static functions definitions for native set. |
| source_static_variables.h | [tools/componentizer/native_set/source_static_variables.h](../tools/componentizer/native_set/source_static_variables.h) | Recover original local symbol names and exact storage coordinates from C declarations, original C files and Native debug locations; keep ordinary relocation recovery separate from typed-allocation evidence. |
| static_data_identity.h | [tools/componentizer/native_set/static_data_identity.h](../tools/componentizer/native_set/static_data_identity.h) | Index original native allocations and their ELF section coordinates; share extent and alias matching. |
| stock_current_task_reads.h | [tools/componentizer/native_set/stock_current_task_reads.h](../tools/componentizer/native_set/stock_current_task_reads.h) | Shared stock current task reads definitions for native set. |
| stock_helper_cpu_execute.c | [tools/componentizer/native_set/stock_helper_cpu_execute.c](../tools/componentizer/native_set/stock_helper_cpu_execute.c) | Read-only differential: emitted CPU/task helpers versus getcpu/getpid. |
| stock_helper_reads.h | [tools/componentizer/native_set/stock_helper_reads.h](../tools/componentizer/native_set/stock_helper_reads.h) | Shared stock helper reads definitions for native set. |
| stock_kfuncs.h | [tools/componentizer/native_set/stock_kfuncs.h](../tools/componentizer/native_set/stock_kfuncs.h) | Read existing linked stock kfunc flags and verifier-special IDs, retaining zero-size BTF_ID_LIST storage boundaries and following set/list owners. |
| stock_scope_aliases.cpp | [tools/componentizer/native_set/stock_scope_aliases.cpp](../tools/componentizer/native_set/stock_scope_aliases.cpp) | Exact source forwarding to an already registered stock scope kfunc. This generates compiler aliases, never registrations or pointer permissions. |
| storage_array_driver.cpp | [tools/componentizer/native_set/storage_array_driver.cpp](../tools/componentizer/native_set/storage_array_driver.cpp) | Implement storage array driver in native set. |
| storage_array_fixture.c | [tools/componentizer/native_set/storage_array_fixture.c](../tools/componentizer/native_set/storage_array_fixture.c) | Test input for native set: storage array fixture. |
| storage_array_program.c | [tools/componentizer/native_set/storage_array_program.c](../tools/componentizer/native_set/storage_array_program.c) | Implement storage array program in native set. |
| test_aggregate_storage.cpp | [tools/componentizer/native_set/test_aggregate_storage.cpp](../tools/componentizer/native_set/test_aggregate_storage.cpp) | Check aggregate storage in native set. |
| test_aggregate_storage.py | [tools/componentizer/native_set/test_aggregate_storage.py](../tools/componentizer/native_set/test_aggregate_storage.py) | Prove structured flexible tails against native types and real allocations. |
| test_anchored_storage.cpp | [tools/componentizer/native_set/test_anchored_storage.cpp](../tools/componentizer/native_set/test_anchored_storage.cpp) | Check anchored storage in native set. |
| test_anchored_storage.py | [tools/componentizer/native_set/test_anchored_storage.py](../tools/componentizer/native_set/test_anchored_storage.py) | Matched fields and unique aliases retain their exact native child IDs. |
| test_anonymous_kernel_constants.cpp | [tools/componentizer/native_set/test_anonymous_kernel_constants.cpp](../tools/componentizer/native_set/test_anonymous_kernel_constants.cpp) | Check anonymous kernel constants in native set. |
| test_anonymous_storage.cpp | [tools/componentizer/native_set/test_anonymous_storage.cpp](../tools/componentizer/native_set/test_anonymous_storage.cpp) | Check anonymous storage in native set. |
| test_anonymous_storage.py | [tools/componentizer/native_set/test_anonymous_storage.py](../tools/componentizer/native_set/test_anonymous_storage.py) | Anonymous native records must match through existing named field edges. |
| test_append_function_types.py | [tools/componentizer/native_set/test_append_function_types.py](../tools/componentizer/native_set/test_append_function_types.py) | Retained type identity, complete graph reuse and new function contracts. |
| test_append_static_vars.cpp | [tools/componentizer/native_set/test_append_static_vars.cpp](../tools/componentizer/native_set/test_append_static_vars.cpp) | Check append static vars in native set. |
| test_append_static_vars.py | [tools/componentizer/native_set/test_append_static_vars.py](../tools/componentizer/native_set/test_append_static_vars.py) | Check retained native allocations and conservative refusals on host fixtures. |
| test_append_variable_types.py | [tools/componentizer/native_set/test_append_variable_types.py](../tools/componentizer/native_set/test_append_variable_types.py) | Same-size private layouts must still match every actual source field. |
| test_array_private_storage.cpp | [tools/componentizer/native_set/test_array_private_storage.cpp](../tools/componentizer/native_set/test_array_private_storage.cpp) | Check array private storage in native set. |
| test_array_storage_layout.py | [tools/componentizer/native_set/test_array_storage_layout.py](../tools/componentizer/native_set/test_array_storage_layout.py) | Array constructor segments retain exact element boundaries and pointers. |
| test_array_storage_segments.cpp | [tools/componentizer/native_set/test_array_storage_segments.cpp](../tools/componentizer/native_set/test_array_storage_segments.cpp) | Check array storage segments in native set. |
| test_bitfield_storage.cpp | [tools/componentizer/native_set/test_bitfield_storage.cpp](../tools/componentizer/native_set/test_bitfield_storage.cpp) | Check bitfield storage in native set. |
| test_bitfield_storage.py | [tools/componentizer/native_set/test_bitfield_storage.py](../tools/componentizer/native_set/test_bitfield_storage.py) | Exact bitfield spans preserve storage types and contracts. |
| test_boolean_frames.py | [tools/componentizer/native_set/test_boolean_frames.py](../tools/componentizer/native_set/test_boolean_frames.py) | Host controls for the C boolean object and LLVM register representations. |
| test_bound_object_consumers.cpp | [tools/componentizer/native_set/test_bound_object_consumers.cpp](../tools/componentizer/native_set/test_bound_object_consumers.cpp) | Check bound object consumers in native set. |
| test_bound_object_consumers.py | [tools/componentizer/native_set/test_bound_object_consumers.py](../tools/componentizer/native_set/test_bound_object_consumers.py) | Bound allocation consumers, with loaded/unknown addresses left untouched. |
| test_boundary_selection.py | [tools/componentizer/native_set/test_boundary_selection.py](../tools/componentizer/native_set/test_boundary_selection.py) | Generic bulk-selection controls; no native entry is executed. |
| test_call_declarations.cpp | [tools/componentizer/native_set/test_call_declarations.cpp](../tools/componentizer/native_set/test_call_declarations.cpp) | Check call declarations in native set. |
| test_call_sites.cpp | [tools/componentizer/native_set/test_call_sites.cpp](../tools/componentizer/native_set/test_call_sites.cpp) | Check call sites in native set. |
| test_call_sites.ll | [tools/componentizer/native_set/test_call_sites.ll](../tools/componentizer/native_set/test_call_sites.ll) | LLVM IR fixture: test_call_sites.ll. |
| test_call_witness.cpp | [tools/componentizer/native_set/test_call_witness.cpp](../tools/componentizer/native_set/test_call_witness.cpp) | Check call witness in native set. |
| test_compiler_imports.cpp | [tools/componentizer/native_set/test_compiler_imports.cpp](../tools/componentizer/native_set/test_compiler_imports.cpp) | Check compiler imports in native set. |
| test_computed_scalar_vars.cpp | [tools/componentizer/native_set/test_computed_scalar_vars.cpp](../tools/componentizer/native_set/test_computed_scalar_vars.cpp) | Check computed scalar vars in native set. |
| test_computed_scalar_vars.py | [tools/componentizer/native_set/test_computed_scalar_vars.py](../tools/componentizer/native_set/test_computed_scalar_vars.py) | Computed native scalar locations retain exact object/type/value identity. |
| test_configured_source_tree.py | [tools/componentizer/native_set/test_configured_source_tree.py](../tools/componentizer/native_set/test_configured_source_tree.py) | A configured C refresh must consume the selected source tree's headers. |
| test_constant_formals.cpp | [tools/componentizer/native_set/test_constant_formals.cpp](../tools/componentizer/native_set/test_constant_formals.cpp) | Check constant formals in native set. |
| test_constant_local_initializers.cpp | [tools/componentizer/native_set/test_constant_local_initializers.cpp](../tools/componentizer/native_set/test_constant_local_initializers.cpp) | Check constant local initializers in native set. |
| test_constant_local_initializers.py | [tools/componentizer/native_set/test_constant_local_initializers.py](../tools/componentizer/native_set/test_constant_local_initializers.py) | Fold complete local constant copies while retaining their exact bytes. |
| test_cpu_pointer_reads.cpp | [tools/componentizer/native_set/test_cpu_pointer_reads.cpp](../tools/componentizer/native_set/test_cpu_pointer_reads.cpp) | Check cpu pointer reads in native set. |
| test_cpu_storage_calls.cpp | [tools/componentizer/native_set/test_cpu_storage_calls.cpp](../tools/componentizer/native_set/test_cpu_storage_calls.cpp) | Check cpu storage calls in native set. |
| test_current_task.bpf.c | [tools/componentizer/native_set/test_current_task.bpf.c](../tools/componentizer/native_set/test_current_task.bpf.c) | Check current task BPF in native set. |
| test_data_descriptions.py | [tools/componentizer/native_set/test_data_descriptions.py](../tools/componentizer/native_set/test_data_descriptions.py) | Configured data declarations: allocation controls and one linkage family. |
| test_declared_storage.cpp | [tools/componentizer/native_set/test_declared_storage.cpp](../tools/componentizer/native_set/test_declared_storage.cpp) | Check declared storage in native set. |
| test_declared_storage.py | [tools/componentizer/native_set/test_declared_storage.py](../tools/componentizer/native_set/test_declared_storage.py) | Declared stored targets retain kind, identity, qualifiers and contracts. |
| test_deferred_pointer_frames.py | [tools/componentizer/native_set/test_deferred_pointer_frames.py](../tools/componentizer/native_set/test_deferred_pointer_frames.py) | Check deferred pointer frames in native set. |
| test_direct_storage.cpp | [tools/componentizer/native_set/test_direct_storage.cpp](../tools/componentizer/native_set/test_direct_storage.cpp) | Check direct storage in native set. |
| test_direct_storage.py | [tools/componentizer/native_set/test_direct_storage.py](../tools/componentizer/native_set/test_direct_storage.py) | Direct native DWARF storage: complete graphs and unchanged source accesses. |
| test_discarded_addressability.cpp | [tools/componentizer/native_set/test_discarded_addressability.cpp](../tools/componentizer/native_set/test_discarded_addressability.cpp) | Check discarded addressability in native set. |
| test_discarded_addressability.py | [tools/componentizer/native_set/test_discarded_addressability.py](../tools/componentizer/native_set/test_discarded_addressability.py) | Generic linked-section controls; no kernel execution or closure fixture. |
| test_encoded_private_storage.cpp | [tools/componentizer/native_set/test_encoded_private_storage.cpp](../tools/componentizer/native_set/test_encoded_private_storage.cpp) | Check encoded private storage in native set. |
| test_encoded_storage.cpp | [tools/componentizer/native_set/test_encoded_storage.cpp](../tools/componentizer/native_set/test_encoded_storage.cpp) | Check encoded storage in native set. |
| test_encoded_storage.py | [tools/componentizer/native_set/test_encoded_storage.py](../tools/componentizer/native_set/test_encoded_storage.py) | Describe compressed native integer cells without inventing source decoding. |
| test_encoded_value_guest.py | [tools/componentizer/native_set/test_encoded_value_guest.py](../tools/componentizer/native_set/test_encoded_value_guest.py) | Execute storage-width normalization against separate native C in KVM. |
| test_encoded_values.py | [tools/componentizer/native_set/test_encoded_values.py](../tools/componentizer/native_set/test_encoded_values.py) | Compose retained two-state value expressions before binding native bytes. |
| test_equality_kernel_globals.py | [tools/componentizer/native_set/test_equality_kernel_globals.py](../tools/componentizer/native_set/test_equality_kernel_globals.py) | Base-address comparisons do not expose nested callback layouts. |
| test_equivalent_aliases.py | [tools/componentizer/native_set/test_equivalent_aliases.py](../tools/componentizer/native_set/test_equivalent_aliases.py) | Generic identical-body alias controls, with no native entry execution. |
| test_export_catalog_composition.py | [tools/componentizer/native_set/test_export_catalog_composition.py](../tools/componentizer/native_set/test_export_catalog_composition.py) | Compose redirects and new APIs without losing registration-only providers. |
| test_extend_registrations.py | [tools/componentizer/native_set/test_extend_registrations.py](../tools/componentizer/native_set/test_extend_registrations.py) | Registration is a superset of compiler aliases; ABI exports preserve it. |
| test_external_encoded_values.py | [tools/componentizer/native_set/test_external_encoded_values.py](../tools/componentizer/native_set/test_external_encoded_values.py) | Whole-image compressed external declarations retain their native cells. |
| test_extracted_declarations.py | [tools/componentizer/native_set/test_extracted_declarations.py](../tools/componentizer/native_set/test_extracted_declarations.py) | Exercise the boundary between a typed ksym import and a cut eBPF callee. |
| test_failed_native_selection.cpp | [tools/componentizer/native_set/test_failed_native_selection.cpp](../tools/componentizer/native_set/test_failed_native_selection.cpp) | Check failed native selection in native set. |
| test_final_storage.py | [tools/componentizer/native_set/test_final_storage.py](../tools/componentizer/native_set/test_final_storage.py) | Real ELF/BTF final-link storage controls; no kernel execution. |
| test_finalize_btf.cpp | [tools/componentizer/native_set/test_finalize_btf.cpp](../tools/componentizer/native_set/test_finalize_btf.cpp) | Check finalize btf in native set. |
| test_finalize_linked_storage.py | [tools/componentizer/native_set/test_finalize_linked_storage.py](../tools/componentizer/native_set/test_finalize_linked_storage.py) | Host checks over every real linked allocation; no original body executes. |
| test_flexible_kernel_uses.cpp | [tools/componentizer/native_set/test_flexible_kernel_uses.cpp](../tools/componentizer/native_set/test_flexible_kernel_uses.cpp) | Check flexible kernel uses in native set. |
| test_flexible_kernel_uses.py | [tools/componentizer/native_set/test_flexible_kernel_uses.py](../tools/componentizer/native_set/test_flexible_kernel_uses.py) | Constant pointer joins preserve a single native allocation's full bound. |
| test_flexible_native_guest.py | [tools/componentizer/native_set/test_flexible_native_guest.py](../tools/componentizer/native_set/test_flexible_native_guest.py) | Read an initialized Linux flexible allocation in place, against native C. |
| test_flexible_native_input.cpp | [tools/componentizer/native_set/test_flexible_native_input.cpp](../tools/componentizer/native_set/test_flexible_native_input.cpp) | Check flexible native input in native set. |
| test_flexible_storage.cpp | [tools/componentizer/native_set/test_flexible_storage.cpp](../tools/componentizer/native_set/test_flexible_storage.cpp) | Check flexible storage in native set. |
| test_flexible_storage.py | [tools/componentizer/native_set/test_flexible_storage.py](../tools/componentizer/native_set/test_flexible_storage.py) | Prove flexible allocation identity and C-prefix binding on host fixtures. |
| test_flexible_storage_access.cpp | [tools/componentizer/native_set/test_flexible_storage_access.cpp](../tools/componentizer/native_set/test_flexible_storage_access.cpp) | Check flexible storage access in native set. |
| test_forward_enum_storage.cpp | [tools/componentizer/native_set/test_forward_enum_storage.cpp](../tools/componentizer/native_set/test_forward_enum_storage.cpp) | Check forward enum storage in native set. |
| test_forwarded_call_witness.py | [tools/componentizer/native_set/test_forwarded_call_witness.py](../tools/componentizer/native_set/test_forwarded_call_witness.py) | Compose object contracts through checked source aliases; host LLVM controls. |
| test_forwarded_trusted_arguments.py | [tools/componentizer/native_set/test_forwarded_trusted_arguments.py](../tools/componentizer/native_set/test_forwarded_trusted_arguments.py) | Actual native-import and compiled-global BTF contract controls. |
| test_fresh_storage.cpp | [tools/componentizer/native_set/test_fresh_storage.cpp](../tools/componentizer/native_set/test_fresh_storage.cpp) | Check fresh storage in native set. |
| test_fresh_storage.py | [tools/componentizer/native_set/test_fresh_storage.py](../tools/componentizer/native_set/test_fresh_storage.py) | Check fresh storage in native set. |
| test_function_static_guest.py | [tools/componentizer/native_set/test_function_static_guest.py](../tools/componentizer/native_set/test_function_static_guest.py) | Renamed C statics bind to and read the real native allocation. |
| test_function_static_input.cpp | [tools/componentizer/native_set/test_function_static_input.cpp](../tools/componentizer/native_set/test_function_static_input.cpp) | Check function static input in native set. |
| test_function_storage.cpp | [tools/componentizer/native_set/test_function_storage.cpp](../tools/componentizer/native_set/test_function_storage.cpp) | Check function storage in native set. |
| test_function_storage.py | [tools/componentizer/native_set/test_function_storage.py](../tools/componentizer/native_set/test_function_storage.py) | Stored callbacks retain complete return and parameter types. |
| test_global_declarations.py | [tools/componentizer/native_set/test_global_declarations.py](../tools/componentizer/native_set/test_global_declarations.py) | Retain source extern descriptions without importing storage or granting access. |
| test_global_identities.cpp | [tools/componentizer/native_set/test_global_identities.cpp](../tools/componentizer/native_set/test_global_identities.cpp) | Check global identities in native set. |
| test_global_identities.py | [tools/componentizer/native_set/test_global_identities.py](../tools/componentizer/native_set/test_global_identities.py) | Host controls for typed allocation identity; no guest or source fixture. |
| test_global_object_uses.py | [tools/componentizer/native_set/test_global_object_uses.py](../tools/componentizer/native_set/test_global_object_uses.py) | Check native allocation identity, member call contracts and initializer reachability. |
| test_global_storage_records.cpp | [tools/componentizer/native_set/test_global_storage_records.cpp](../tools/componentizer/native_set/test_global_storage_records.cpp) | Check global storage records in native set. |
| test_global_storage_views.cpp | [tools/componentizer/native_set/test_global_storage_views.cpp](../tools/componentizer/native_set/test_global_storage_views.cpp) | Check global storage views in native set. |
| test_graph_storage.cpp | [tools/componentizer/native_set/test_graph_storage.cpp](../tools/componentizer/native_set/test_graph_storage.cpp) | Check graph storage in native set. |
| test_graph_storage.py | [tools/componentizer/native_set/test_graph_storage.py](../tools/componentizer/native_set/test_graph_storage.py) | Check complete cyclic C graphs beyond the old compiler recursion limit. |
| test_inert_storage.cpp | [tools/componentizer/native_set/test_inert_storage.cpp](../tools/componentizer/native_set/test_inert_storage.cpp) | Check inert storage in native set. |
| test_inert_storage.py | [tools/componentizer/native_set/test_inert_storage.py](../tools/componentizer/native_set/test_inert_storage.py) | Check unused externs without allowing live objects or private definitions. |
| test_initcall_archive.py | [tools/componentizer/native_set/test_initcall_archive.py](../tools/componentizer/native_set/test_initcall_archive.py) | One archive family: preserve same-counter initcalls before IR aggregation. |
| test_initializer_references.cpp | [tools/componentizer/native_set/test_initializer_references.cpp](../tools/componentizer/native_set/test_initializer_references.cpp) | Check initializer references in native set. |
| test_initializer_references.py | [tools/componentizer/native_set/test_initializer_references.py](../tools/componentizer/native_set/test_initializer_references.py) | Compiler controls for source initializer evidence and emitted data. |
| test_integer_record_kvm.cpp | [tools/componentizer/native_set/test_integer_record_kvm.cpp](../tools/componentizer/native_set/test_integer_record_kvm.cpp) | Check integer record kvm in native set. |
| test_integer_record_result.cpp | [tools/componentizer/native_set/test_integer_record_result.cpp](../tools/componentizer/native_set/test_integer_record_result.cpp) | Check integer record result in native set. |
| test_jit_calls.py | [tools/componentizer/native_set/test_jit_calls.py](../tools/componentizer/native_set/test_jit_calls.py) | The readback auditor must decode instructions and reject incomplete images. |
| test_kernel_flexible_storage.py | [tools/componentizer/native_set/test_kernel_flexible_storage.py](../tools/componentizer/native_set/test_kernel_flexible_storage.py) | Test global/static Kbuild flexible allocations, stale identities and aliases beyond nominal prefixes without enlarging C types. |
| test_kernel_linker_array_access.cpp | [tools/componentizer/native_set/test_kernel_linker_array_access.cpp](../tools/componentizer/native_set/test_kernel_linker_array_access.cpp) | Check kernel linker array access in native set. |
| test_kernel_linker_arrays.py | [tools/componentizer/native_set/test_kernel_linker_arrays.py](../tools/componentizer/native_set/test_kernel_linker_arrays.py) | Exact native linker arrays: host transformations and conservative refusals. |
| test_kernel_percpu_storage.py | [tools/componentizer/native_set/test_kernel_percpu_storage.py](../tools/componentizer/native_set/test_kernel_percpu_storage.py) | Original CPU layout/selection compiler controls; no execution claim. |
| test_kernel_storage_assembly.cpp | [tools/componentizer/native_set/test_kernel_storage_assembly.cpp](../tools/componentizer/native_set/test_kernel_storage_assembly.cpp) | Check kernel storage assembly in native set. |
| test_kernel_storage_calls.cpp | [tools/componentizer/native_set/test_kernel_storage_calls.cpp](../tools/componentizer/native_set/test_kernel_storage_calls.cpp) | Check kernel storage calls in native set. |
| test_kernel_symbol_addresses.cpp | [tools/componentizer/native_set/test_kernel_symbol_addresses.cpp](../tools/componentizer/native_set/test_kernel_symbol_addresses.cpp) | Check kernel symbol addresses in native set. |
| test_kernel_symbol_addresses.py | [tools/componentizer/native_set/test_kernel_symbol_addresses.py](../tools/componentizer/native_set/test_kernel_symbol_addresses.py) | Exercise live address observations and publication refusals on host inputs. |
| test_kernel_symbol_guest.py | [tools/componentizer/native_set/test_kernel_symbol_guest.py](../tools/componentizer/native_set/test_kernel_symbol_guest.py) | Keep linker addresses scalar while compiling all source uses unchanged. |
| test_local_initializer_guest.py | [tools/componentizer/native_set/test_local_initializer_guest.py](../tools/componentizer/native_set/test_local_initializer_guest.py) | Compile a local constant record without importing a nonexistent object. |
| test_memory_effects.cpp | [tools/componentizer/native_set/test_memory_effects.cpp](../tools/componentizer/native_set/test_memory_effects.cpp) | Check memory effects in native set. |
| test_merge_exports.py | [tools/componentizer/native_set/test_merge_exports.py](../tools/componentizer/native_set/test_merge_exports.py) | Keep original native flags and argument contracts when composing exports. |
| test_merge_provider_exports.py | [tools/componentizer/native_set/test_merge_provider_exports.py](../tools/componentizer/native_set/test_merge_provider_exports.py) | One native-export composition family; host results are diagnostics only. |
| test_merged_storage.cpp | [tools/componentizer/native_set/test_merged_storage.cpp](../tools/componentizer/native_set/test_merged_storage.cpp) | Check merged storage in native set. |
| test_merged_storage.py | [tools/componentizer/native_set/test_merged_storage.py](../tools/componentizer/native_set/test_merged_storage.py) | ConstantMerge preserves one named declaration beside anonymous literals. |
| test_missing_inline_boundaries.py | [tools/componentizer/native_set/test_missing_inline_boundaries.py](../tools/componentizer/native_set/test_missing_inline_boundaries.py) | Frontend controls: absent image entries must not manufacture inline imports. |
| test_mixed_storage_calls.cpp | [tools/componentizer/native_set/test_mixed_storage_calls.cpp](../tools/componentizer/native_set/test_mixed_storage_calls.cpp) | Check mixed storage calls in native set. |
| test_named_alias_guest.py | [tools/componentizer/native_set/test_named_alias_guest.py](../tools/componentizer/native_set/test_named_alias_guest.py) | Bind a named object retained with anonymous ConstantMerge debug data. |
| test_native_aliases.py | [tools/componentizer/native_set/test_native_aliases.py](../tools/componentizer/native_set/test_native_aliases.py) | Actual source aliases retain a fixed C ABI, without promoting private roots. |
| test_native_context_contracts.py | [tools/componentizer/native_set/test_native_context_contracts.py](../tools/componentizer/native_set/test_native_context_contracts.py) | One source-effect family; all execution-context claims require KVM. Cover recorded reference requirements, nullable-only contracts, alias/caller negatives, selected effects, pending interfaces and repeat retention. |
| test_native_context_family.c | [tools/componentizer/native_set/test_native_context_family.c](../tools/componentizer/native_set/test_native_context_family.c) | Check native context family in native set. |
| test_native_entry_convention.cpp | [tools/componentizer/native_set/test_native_entry_convention.cpp](../tools/componentizer/native_set/test_native_entry_convention.cpp) | Check native entry convention in native set. |
| test_native_entry_convention.py | [tools/componentizer/native_set/test_native_entry_convention.py](../tools/componentizer/native_set/test_native_entry_convention.py) | Check closed native call ABI changes, refusals, IPO and complete host state. |
| test_native_entry_conventions.c | [tools/componentizer/native_set/test_native_entry_conventions.c](../tools/componentizer/native_set/test_native_entry_conventions.c) | Check native entry conventions in native set. |
| test_native_enum_storage.cpp | [tools/componentizer/native_set/test_native_enum_storage.cpp](../tools/componentizer/native_set/test_native_enum_storage.cpp) | Check native enum storage in native set. |
| test_native_enum_storage.py | [tools/componentizer/native_set/test_native_enum_storage.py](../tools/componentizer/native_set/test_native_enum_storage.py) | Exact native enum descriptions recover omitted local storage; mismatches refuse. |
| test_native_memory_contracts.py | [tools/componentizer/native_set/test_native_memory_contracts.py](../tools/componentizer/native_set/test_native_memory_contracts.py) | Native provider facts follow the complete body and preserve machine code. |
| test_native_objtool.py | [tools/componentizer/native_set/test_native_objtool.py](../tools/componentizer/native_set/test_native_objtool.py) | The native relinker must retain Kbuild's ORC output, not just bootable text. |
| test_native_parameter_contracts.cpp | [tools/componentizer/native_set/test_native_parameter_contracts.cpp](../tools/componentizer/native_set/test_native_parameter_contracts.cpp) | Check native parameter contracts in native set. |
| test_native_pool_input.cpp | [tools/componentizer/native_set/test_native_pool_input.cpp](../tools/componentizer/native_set/test_native_pool_input.cpp) | Check native pool input in native set. |
| test_native_rcu_family.c | [tools/componentizer/native_set/test_native_rcu_family.c](../tools/componentizer/native_set/test_native_rcu_family.c) | Check native rcu family in native set. |
| test_native_reference_contracts.py | [tools/componentizer/native_set/test_native_reference_contracts.py](../tools/componentizer/native_set/test_native_reference_contracts.py) | Checked release/acquired-return chains, nullability, special-protocol barriers and idempotent flag application. Host checks are diagnostics, not admission. Cover matched/missing entry contexts and unmodeled stock flags without deriving context permissions. Exercise complete context requirements before registration flag application. |
| test_native_retention.py | [tools/componentizer/native_set/test_native_retention.py](../tools/componentizer/native_set/test_native_retention.py) | Retained native entries keep erased C argument slots through LLVM IPO. |
| test_native_retention_kvm.cpp | [tools/componentizer/native_set/test_native_retention_kvm.cpp](../tools/componentizer/native_set/test_native_retention_kvm.cpp) | Check native retention kvm in native set. |
| test_native_set.py | [tools/componentizer/native_set/test_native_set.py](../tools/componentizer/native_set/test_native_set.py) | Check native set in native set. |
| test_native_symbol_relocations.py | [tools/componentizer/native_set/test_native_symbol_relocations.py](../tools/componentizer/native_set/test_native_symbol_relocations.py) | Missing native type descriptions become symbol relocations, never copies. |
| test_nullable_result_calls.cpp | [tools/componentizer/native_set/test_nullable_result_calls.cpp](../tools/componentizer/native_set/test_nullable_result_calls.cpp) | Check nullable result calls in native set. |
| test_object_argument_fixed_point.py | [tools/componentizer/native_set/test_object_argument_fixed_point.py](../tools/componentizer/native_set/test_object_argument_fixed_point.py) | Settle inferred read and consumer contracts before source uses are captured. |
| test_object_arguments.py | [tools/componentizer/native_set/test_object_arguments.py](../tools/componentizer/native_set/test_object_arguments.py) | Host controls for original global addresses at checked native boundaries. |
| test_opaque_global_storage.py | [tools/componentizer/native_set/test_opaque_global_storage.py](../tools/componentizer/native_set/test_opaque_global_storage.py) | Keep opaque-assembly storage obligations without private kernel copies. |
| test_optional_storage_types.py | [tools/componentizer/native_set/test_optional_storage_types.py](../tools/componentizer/native_set/test_optional_storage_types.py) | Native references emit even when the entire image type graph is absent. |
| test_prepare_flexible_storage.py | [tools/componentizer/native_set/test_prepare_flexible_storage.py](../tools/componentizer/native_set/test_prepare_flexible_storage.py) | Check the default native-image preparer's real flexible allocations. |
| test_private_source_origins.py | [tools/componentizer/native_set/test_private_source_origins.py](../tools/componentizer/native_set/test_private_source_origins.py) | Private native aliases need their owning C unit and definition, not a suffix. |
| test_promoted_pointer_fields.py | [tools/componentizer/native_set/test_promoted_pointer_fields.py](../tools/componentizer/native_set/test_promoted_pointer_fields.py) | One promoted pointer-field family; actual caller cells prove positions. |
| test_promoted_scalar_fields.py | [tools/componentizer/native_set/test_promoted_scalar_fields.py](../tools/componentizer/native_set/test_promoted_scalar_fields.py) | One multi-field projection family, including reordered inputs and aliases. |
| test_read_globals.py | [tools/componentizer/native_set/test_read_globals.py](../tools/componentizer/native_set/test_read_globals.py) | Check typed global reads without adding writer authority. |
| test_record_adapters.py | [tools/componentizer/native_set/test_record_adapters.py](../tools/componentizer/native_set/test_record_adapters.py) | One BTF-driven record-adapter family; kernel admission is a separate check. |
| test_record_frames_execute.c | [tools/componentizer/native_set/test_record_frames_execute.c](../tools/componentizer/native_set/test_record_frames_execute.c) | Check record frames execute in native set. |
| test_refresh_functions.py | [tools/componentizer/native_set/test_refresh_functions.py](../tools/componentizer/native_set/test_refresh_functions.py) | Owning-unit refresh preserves callers, shared storage and assembly glue. |
| test_refresh_internal_unit.cpp | [tools/componentizer/native_set/test_refresh_internal_unit.cpp](../tools/componentizer/native_set/test_refresh_internal_unit.cpp) | Check refresh internal unit in native set. |
| test_refresh_internal_unit.py | [tools/componentizer/native_set/test_refresh_internal_unit.py](../tools/componentizer/native_set/test_refresh_internal_unit.py) | Actual L1 unit refresh and ownership/ABI refusal controls; host only. |
| test_refresh_opaque_declarations.py | [tools/componentizer/native_set/test_refresh_opaque_declarations.py](../tools/componentizer/native_set/test_refresh_opaque_declarations.py) | Check refresh opaque declarations in native set. |
| test_registration_capacity.py | [tools/componentizer/native_set/test_registration_capacity.py](../tools/componentizer/native_set/test_registration_capacity.py) | Exercise the actual registry allocation function with host allocation stubs. |
| test_resolver_btf_finalization.py | [tools/componentizer/native_set/test_resolver_btf_finalization.py](../tools/componentizer/native_set/test_resolver_btf_finalization.py) | Finalize resolver metadata after generated types, before numeric ID lookup. |
| test_retained_code.py | [tools/componentizer/native_set/test_retained_code.py](../tools/componentizer/native_set/test_retained_code.py) | One retained-code family; expiring dependencies must remain unavailable. |
| test_retained_initcalls.py | [tools/componentizer/native_set/test_retained_initcalls.py](../tools/componentizer/native_set/test_retained_initcalls.py) | The retained native order must cover every actual ordinary initializer. |
| test_retained_storage.cpp | [tools/componentizer/native_set/test_retained_storage.cpp](../tools/componentizer/native_set/test_retained_storage.cpp) | Check retained storage in native set. |
| test_retained_storage.py | [tools/componentizer/native_set/test_retained_storage.py](../tools/componentizer/native_set/test_retained_storage.py) | Complete retained storage from the current machine ELF without renumbering. |
| test_retained_storage_wrapper.py | [tools/componentizer/native_set/test_retained_storage_wrapper.py](../tools/componentizer/native_set/test_retained_storage_wrapper.py) | Exercise retained-BTF and fresh-DWARF encoder orchestration on host inputs. |
| test_runtime_capture_storage.cpp | [tools/componentizer/native_set/test_runtime_capture_storage.cpp](../tools/componentizer/native_set/test_runtime_capture_storage.cpp) | Check runtime capture storage in native set. |
| test_runtime_capture_storage.py | [tools/componentizer/native_set/test_runtime_capture_storage.py](../tools/componentizer/native_set/test_runtime_capture_storage.py) | Bind word captures under the existing immutable native storage contract. |
| test_runtime_constant_guest.py | [tools/componentizer/native_set/test_runtime_constant_guest.py](../tools/componentizer/native_set/test_runtime_constant_guest.py) | Native and compiled readers use the same original boot capture cells. |
| test_scalar_alias_header_abi.py | [tools/componentizer/native_set/test_scalar_alias_header_abi.py](../tools/componentizer/native_set/test_scalar_alias_header_abi.py) | Retained plugins and rebuilt consumers must agree on symbol-table storage. |
| test_scalar_global_declarations.py | [tools/componentizer/native_set/test_scalar_global_declarations.py](../tools/componentizer/native_set/test_scalar_global_declarations.py) | Metadata for a complete scalar interface with unread incomplete pointees. |
| test_scalar_linker_aliases.py | [tools/componentizer/native_set/test_scalar_linker_aliases.py](../tools/componentizer/native_set/test_scalar_linker_aliases.py) | Scalar linker aliases keep the real object, source operations and refusals. |
| test_scalar_linker_aliases_image.cpp | [tools/componentizer/native_set/test_scalar_linker_aliases_image.cpp](../tools/componentizer/native_set/test_scalar_linker_aliases_image.cpp) | Check scalar linker aliases image in native set. |
| test_scalar_loads.py | [tools/componentizer/native_set/test_scalar_loads.py](../tools/componentizer/native_set/test_scalar_loads.py) | One generic scalar-load projection family: graph refusals and executable pairs. |
| test_scalar_storage_expression.cpp | [tools/componentizer/native_set/test_scalar_storage_expression.cpp](../tools/componentizer/native_set/test_scalar_storage_expression.cpp) | Check scalar storage expression in native set. |
| test_select_compiler_catalog.py | [tools/componentizer/native_set/test_select_compiler_catalog.py](../tools/componentizer/native_set/test_select_compiler_catalog.py) | Keep explicit compiler ABIs while extending a larger registration catalog. |
| test_sized_object_arguments.py | [tools/componentizer/native_set/test_sized_object_arguments.py](../tools/componentizer/native_set/test_sized_object_arguments.py) | Mixed native object/buffer contracts retain each argument's own role. |
| test_source_abi_views.cpp | [tools/componentizer/native_set/test_source_abi_views.cpp](../tools/componentizer/native_set/test_source_abi_views.cpp) | Check source abi views in native set. |
| test_source_array_storage.py | [tools/componentizer/native_set/test_source_array_storage.py](../tools/componentizer/native_set/test_source_array_storage.py) | Configured C arrays describe actual native allocations without copies. |
| test_source_boundary_opacity.py | [tools/componentizer/native_set/test_source_boundary_opacity.py](../tools/componentizer/native_set/test_source_boundary_opacity.py) | Native caller optimization must retain defined, checked ABI operands. |
| test_source_context_requirements.py | [tools/componentizer/native_set/test_source_context_requirements.py](../tools/componentizer/native_set/test_source_context_requirements.py) | Retain actual Linux source preconditions without changing executable IR. |
| test_source_declarations.py | [tools/componentizer/native_set/test_source_declarations.py](../tools/componentizer/native_set/test_source_declarations.py) | Real frontend controls: extern declaration evidence adds no executable code. |
| test_source_prototypes.py | [tools/componentizer/native_set/test_source_prototypes.py](../tools/componentizer/native_set/test_source_prototypes.py) | Scoped host controls using the actual configured source-prototype capture. |
| test_source_registers.py | [tools/componentizer/native_set/test_source_registers.py](../tools/componentizer/native_set/test_source_registers.py) | Complete native source-register exports and unchanged-body controls. |
| test_source_retention.py | [tools/componentizer/native_set/test_source_retention.py](../tools/componentizer/native_set/test_source_retention.py) | Host controls for original native call ABI retention before optimization. |
| test_source_scalar_vars.cpp | [tools/componentizer/native_set/test_source_scalar_vars.cpp](../tools/componentizer/native_set/test_source_scalar_vars.cpp) | Check source scalar vars in native set. |
| test_source_scalar_vars.py | [tools/componentizer/native_set/test_source_scalar_vars.py](../tools/componentizer/native_set/test_source_scalar_vars.py) | C extern scalar types plus real ELF objects; never local-name guesses. |
| test_source_static_function_guest.py | [tools/componentizer/native_set/test_source_static_function_guest.py](../tools/componentizer/native_set/test_source_static_function_guest.py) | Bind an original source import against a real kernel and record both loads. |
| test_source_static_functions.cpp | [tools/componentizer/native_set/test_source_static_functions.cpp](../tools/componentizer/native_set/test_source_static_functions.cpp) | Check source static functions in native set. |
| test_source_static_functions.py | [tools/componentizer/native_set/test_source_static_functions.py](../tools/componentizer/native_set/test_source_static_functions.py) | LTO spelling changes preserve the original C function declaration. |
| test_source_static_variables.py | [tools/componentizer/native_set/test_source_static_variables.py](../tools/componentizer/native_set/test_source_static_variables.py) | Renamed file and function statics bind to the same native C declaration. |
| test_stack_identity_calls.py | [tools/componentizer/native_set/test_stack_identity_calls.py](../tools/componentizer/native_set/test_stack_identity_calls.py) | Check retained call-site stack facts with the existing SSA/CFG transport proof. |
| test_static_storage_encoding.py | [tools/componentizer/native_set/test_static_storage_encoding.py](../tools/componentizer/native_set/test_static_storage_encoding.py) | Native static VAR encoding: real ELF allocations, not computed locations. |
| test_static_storage_vars.cpp | [tools/componentizer/native_set/test_static_storage_vars.cpp](../tools/componentizer/native_set/test_static_storage_vars.cpp) | Check static storage vars in native set. |
| test_stock_current_task_reads.py | [tools/componentizer/native_set/test_stock_current_task_reads.py](../tools/componentizer/native_set/test_stock_current_task_reads.py) | Match current-task reads to native helper IR with configured Linux types. |
| test_stock_helper_reads.py | [tools/componentizer/native_set/test_stock_helper_reads.py](../tools/componentizer/native_set/test_stock_helper_reads.py) | Match source scalar reads against the selected kernel's actual helper IR. |
| test_stock_macro_scopes.py | [tools/componentizer/native_set/test_stock_macro_scopes.py](../tools/componentizer/native_set/test_stock_macro_scopes.py) | Check stock macro scopes in native set. |
| test_stock_source_scopes.py | [tools/componentizer/native_set/test_stock_source_scopes.py](../tools/componentizer/native_set/test_stock_source_scopes.py) | Check stock source scopes in native set. |
| test_storage_array_guest.py | [tools/componentizer/native_set/test_storage_array_guest.py](../tools/componentizer/native_set/test_storage_array_guest.py) | Bind split array storage and compare mutable fixture cells in KVM. |
| test_storage_declarations.py | [tools/componentizer/native_set/test_storage_declarations.py](../tools/componentizer/native_set/test_storage_declarations.py) | Configured capture keeps unused extern types and selects its own headers. |
| test_storage_variables.cpp | [tools/componentizer/native_set/test_storage_variables.cpp](../tools/componentizer/native_set/test_storage_variables.cpp) | Check storage variables in native set. |
| test_storage_variables.py | [tools/componentizer/native_set/test_storage_variables.py](../tools/componentizer/native_set/test_storage_variables.py) | Duplicate descriptions must agree with the loader and one live allocation. |
| test_tagged_storage.cpp | [tools/componentizer/native_set/test_tagged_storage.cpp](../tools/componentizer/native_set/test_tagged_storage.cpp) | Check tagged storage in native set. |
| test_tagged_storage.py | [tools/componentizer/native_set/test_tagged_storage.py](../tools/componentizer/native_set/test_tagged_storage.py) | Match native pointer tags without erasing any storage contract. |
| test_typed_kernel_globals.py | [tools/componentizer/native_set/test_typed_kernel_globals.py](../tools/componentizer/native_set/test_typed_kernel_globals.py) | Check real-symbol storage forms without granting pointer trust or stores. |
| test_unavailable_inline_frames.py | [tools/componentizer/native_set/test_unavailable_inline_frames.py](../tools/componentizer/native_set/test_unavailable_inline_frames.py) | Keep unavailable native inline frames executable as their original source. |
| test_unsized_storage.cpp | [tools/componentizer/native_set/test_unsized_storage.cpp](../tools/componentizer/native_set/test_unsized_storage.cpp) | Check unsized storage in native set. |
| test_unsized_storage.py | [tools/componentizer/native_set/test_unsized_storage.py](../tools/componentizer/native_set/test_unsized_storage.py) | Keep unsized C types separate from unique ELF allocation extents. |
| test_untyped_static_symbols.py | [tools/componentizer/native_set/test_untyped_static_symbols.py](../tools/componentizer/native_set/test_untyped_static_symbols.py) | An address-only binding does not require a typed allocation-size proof. |
| test_unused_declarations.py | [tools/componentizer/native_set/test_unused_declarations.py](../tools/componentizer/native_set/test_unused_declarations.py) | Check metadata-only versus live native callbacks in a retained source unit. |
| test_user_contract_family.c | [tools/componentizer/native_set/test_user_contract_family.c](../tools/componentizer/native_set/test_user_contract_family.c) | Check user contract family in native set. |
| test_user_contract_image.py | [tools/componentizer/native_set/test_user_contract_image.py](../tools/componentizer/native_set/test_user_contract_image.py) | Check user contract image in native set. |
| test_user_contracts.py | [tools/componentizer/native_set/test_user_contracts.py](../tools/componentizer/native_set/test_user_contracts.py) | Whole-source address-use and image/source type controls; host diagnostics. |
| test_void_storage.cpp | [tools/componentizer/native_set/test_void_storage.cpp](../tools/componentizer/native_set/test_void_storage.cpp) | Check void storage in native set. |
| test_void_storage.py | [tools/componentizer/native_set/test_void_storage.py](../tools/componentizer/native_set/test_void_storage.py) | Qualified and aliased void pointer targets retain their exact contracts. |
| timed_loop.bpf.c | [tools/componentizer/native_set/timed_loop.bpf.c](../tools/componentizer/native_set/timed_loop.bpf.c) | One stock timed-loop family; no kernel function replacement. |
| timed_loop.cpp | [tools/componentizer/native_set/timed_loop.cpp](../tools/componentizer/native_set/timed_loop.cpp) | Compare the complete loop result/store prefix, including a timed escape. |
| typed_kernel_globals.cpp | [tools/componentizer/native_set/typed_kernel_globals.cpp](../tools/componentizer/native_set/typed_kernel_globals.cpp) | Implement typed kernel globals in native set. |
| typed_kernel_globals.h | [tools/componentizer/native_set/typed_kernel_globals.h](../tools/componentizer/native_set/typed_kernel_globals.h) | Shared typed kernel globals definitions for native set. |

</details>

## Compiler: plan

Lower architecture operations and assembly through LLVM and retain their machine effects. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/plan/README.md](../tools/componentizer/plan/README.md) | Documentation: Boundary planner (experimental IR report) |
| asm_argument_roles.h | [tools/componentizer/plan/asm_argument_roles.h](../tools/componentizer/plan/asm_argument_roles.h) | Shared asm argument roles definitions for plan. |
| asm_caller_registers.h | [tools/componentizer/plan/asm_caller_registers.h](../tools/componentizer/plan/asm_caller_registers.h) | Shared asm caller registers definitions for plan. |
| asm_direction_abi.h | [tools/componentizer/plan/asm_direction_abi.h](../tools/componentizer/plan/asm_direction_abi.h) | Shared asm direction abi definitions for plan. |
| asm_direction_flag.h | [tools/componentizer/plan/asm_direction_flag.h](../tools/componentizer/plan/asm_direction_flag.h) | Shared asm direction flag definitions for plan. |
| asm_fault_lifter.h | [tools/componentizer/plan/asm_fault_lifter.h](../tools/componentizer/plan/asm_fault_lifter.h) | Shared asm fault lifter definitions for plan. |
| asm_file_batch.cpp | [tools/componentizer/plan/asm_file_batch.cpp](../tools/componentizer/plan/asm_file_batch.cpp) | Standalone batch and a module-pass entry point for WK's preparation stage. |
| asm_file_batch.h | [tools/componentizer/plan/asm_file_batch.h](../tools/componentizer/plan/asm_file_batch.h) | Shared MC assembly-file lifting and binding of C-callable views, including caller contexts and result projection. |
| asm_file_binding.h | [tools/componentizer/plan/asm_file_binding.h](../tools/componentizer/plan/asm_file_binding.h) | Shared asm file binding definitions for plan. |
| asm_file_census.cpp | [tools/componentizer/plan/asm_file_census.cpp](../tools/componentizer/plan/asm_file_census.cpp) | Read-only join of the saved M2 graph and the configured machine image. |
| asm_file_closure.h | [tools/componentizer/plan/asm_file_closure.h](../tools/componentizer/plan/asm_file_closure.h) | Shared asm file closure definitions for plan. |
| asm_file_lift.cpp | [tools/componentizer/plan/asm_file_lift.cpp](../tools/componentizer/plan/asm_file_lift.cpp) | Translate selected native object functions to C-callable IR views through the shared MC lifter. |
| asm_file_user_window.h | [tools/componentizer/plan/asm_file_user_window.h](../tools/componentizer/plan/asm_file_user_window.h) | Shared asm file user window definitions for plan. |
| asm_function_lifter.h | [tools/componentizer/plan/asm_function_lifter.h](../tools/componentizer/plan/asm_function_lifter.h) | Shared asm function lifter definitions for plan. |
| asm_immediate_constraints.h | [tools/componentizer/plan/asm_immediate_constraints.h](../tools/componentizer/plan/asm_immediate_constraints.h) | Shared asm immediate constraints definitions for plan. |
| asm_indirect_outputs.h | [tools/componentizer/plan/asm_indirect_outputs.h](../tools/componentizer/plan/asm_indirect_outputs.h) | Shared asm indirect outputs definitions for plan. |
| asm_barrier.h | [tools/componentizer/plan/asm_barrier.h](../tools/componentizer/plan/asm_barrier.h) | Share empty-template, pseudo-clobber and IRQ/RFLAGS shape predicates across AST and IR consumers; representation adapters retain source facts and memory effects. |
| asm_inline_constraints.h | [tools/componentizer/plan/asm_inline_constraints.h](../tools/componentizer/plan/asm_inline_constraints.h) | Shared asm inline constraints definitions for plan. |
| asm_inline_inventory.h | [tools/componentizer/plan/asm_inline_inventory.h](../tools/componentizer/plan/asm_inline_inventory.h) | Shared asm inline inventory definitions for plan. |
| asm_inline_lifter.h | [tools/componentizer/plan/asm_inline_lifter.h](../tools/componentizer/plan/asm_inline_lifter.h) | Shared asm inline lifter definitions for plan. |
| asm_inline_requirements.h | [tools/componentizer/plan/asm_inline_requirements.h](../tools/componentizer/plan/asm_inline_requirements.h) | Optional MC/lifter diagnostics, preserving existing refusal records through the shared non-mutating metadata lookup. |
| asm_irq_exports.h | [tools/componentizer/plan/asm_irq_exports.h](../tools/componentizer/plan/asm_irq_exports.h) | Exact instruction-effect leaves retain their original function, pointer argument and linkage. Only caller-context stock verification can establish that this pointer denotes an IRQ-token slot and that restoration is owed. |
| asm_lifter.h | [tools/componentizer/plan/asm_lifter.h](../tools/componentizer/plan/asm_lifter.h) | Shared MC/IR assembly lifter, IRQ-state decoder and RFLAGS snapshot decoder used by lowering and source facts. |
| asm_module_object.cpp | [tools/componentizer/plan/asm_module_object.cpp](../tools/componentizer/plan/asm_module_object.cpp) | Assemble original module-level assembly, without compiling or rewriting C. |
| asm_module_symbols.h | [tools/componentizer/plan/asm_module_symbols.h](../tools/componentizer/plan/asm_module_symbols.h) | Parse assembler definitions, aliases and real references; export-registration values do not create executable caller roots. |
| asm_object.h | [tools/componentizer/plan/asm_object.h](../tools/componentizer/plan/asm_object.h) | Shared asm object definitions for plan. |
| asm_object_assembler.h | [tools/componentizer/plan/asm_object_assembler.h](../tools/componentizer/plan/asm_object_assembler.h) | Shared asm object assembler definitions for plan. |
| asm_private_frames.h | [tools/componentizer/plan/asm_private_frames.h](../tools/componentizer/plan/asm_private_frames.h) | Shared asm private frames definitions for plan. |
| asm_protected_call.h | [tools/componentizer/plan/asm_protected_call.h](../tools/componentizer/plan/asm_protected_call.h) | Shared asm protected call definitions for plan. |
| asm_register_progress.h | [tools/componentizer/plan/asm_register_progress.h](../tools/componentizer/plan/asm_register_progress.h) | Shared asm register progress definitions for plan. |
| asm_register_results.h | [tools/componentizer/plan/asm_register_results.h](../tools/componentizer/plan/asm_register_results.h) | Project register-result identities, constants and progress in C-callable views, reconstructing the source callers' results. |
| asm_runtime_sites.h | [tools/componentizer/plan/asm_runtime_sites.h](../tools/componentizer/plan/asm_runtime_sites.h) | Shared asm runtime sites definitions for plan. |
| asm_sections.h | [tools/componentizer/plan/asm_sections.h](../tools/componentizer/plan/asm_sections.h) | Shared asm sections definitions for plan. |
| asm_stack_call.h | [tools/componentizer/plan/asm_stack_call.h](../tools/componentizer/plan/asm_stack_call.h) | Shared asm stack call definitions for plan. |
| asm_string_store.h | [tools/componentizer/plan/asm_string_store.h](../tools/componentizer/plan/asm_string_store.h) | Shared asm string store definitions for plan. |
| asm_successor_results.h | [tools/componentizer/plan/asm_successor_results.h](../tools/componentizer/plan/asm_successor_results.h) | Shared asm successor results definitions for plan. |
| asm_terminal_trap.h | [tools/componentizer/plan/asm_terminal_trap.h](../tools/componentizer/plan/asm_terminal_trap.h) | Shared asm terminal trap definitions for plan. |
| asm_user_window.h | [tools/componentizer/plan/asm_user_window.h](../tools/componentizer/plan/asm_user_window.h) | Shared asm user window definitions for plan. |
| asm_user_window_opcode.h | [tools/componentizer/plan/asm_user_window_opcode.h](../tools/componentizer/plan/asm_user_window_opcode.h) | Shared asm user window opcode definitions for plan. |
| asm_vector_state.h | [tools/componentizer/plan/asm_vector_state.h](../tools/componentizer/plan/asm_vector_state.h) | Shared asm vector state definitions for plan. |
| btf_entry_compare.c | [tools/componentizer/plan/btf_entry_compare.c](../tools/componentizer/plan/btf_entry_compare.c) | Compare one ops-slot BTF prototype with its named function in one vmlinux. |
| btf_function_arg.c | [tools/componentizer/plan/btf_function_arg.c](../tools/componentizer/plan/btf_function_arg.c) | Report a named BTF FUNC parameter's pointer target in one ELF image. |
| btf_function_probe.c | [tools/componentizer/plan/btf_function_probe.c](../tools/componentizer/plan/btf_function_probe.c) | Report same-image BTF FUNC prototype IDs and their coarse LLVM ABI shape. |
| btf_member_at_offset.c | [tools/componentizer/plan/btf_member_at_offset.c](../tools/componentizer/plan/btf_member_at_offset.c) | Report same-size BTF struct members at an LLVM GEP byte offset. |
| btf_named_type_probe.c | [tools/componentizer/plan/btf_named_type_probe.c](../tools/componentizer/plan/btf_named_type_probe.c) | Report named aggregate availability in one same-image BTF read. |
| btf_set8_membership.py | [tools/componentizer/plan/btf_set8_membership.py](../tools/componentizer/plan/btf_set8_membership.py) | Audit provider BTF IDs against resolved set8 data in the same vmlinux. |
| buffer_mov_data.h | [tools/componentizer/plan/buffer_mov_data.h](../tools/componentizer/plan/buffer_mov_data.h) | Shared buffer mov data definitions for plan. |
| buffer_stos_data.h | [tools/componentizer/plan/buffer_stos_data.h](../tools/componentizer/plan/buffer_stos_data.h) | Shared buffer stos data definitions for plan. |
| bug_flags_round.py | [tools/componentizer/plan/bug_flags_round.py](../tools/componentizer/plan/bug_flags_round.py) | Inventory BUG/WARN callsite flags in saved component LLVM IR. |
| build-asm-files.sh | [tools/componentizer/plan/build-asm-files.sh](../tools/componentizer/plan/build-asm-files.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build-x86.sh | [tools/componentizer/plan/build-x86.sh](../tools/componentizer/plan/build-x86.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build.sh | [tools/componentizer/plan/build.sh](../tools/componentizer/plan/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| call_abi_audit.cpp | [tools/componentizer/plan/call_abi_audit.cpp](../tools/componentizer/plan/call_abi_audit.cpp) | List IR calls above the five-register BPF call limit without changing IR. |
| call_abi_frontier.py | [tools/componentizer/plan/call_abi_frontier.py](../tools/componentizer/plan/call_abi_frontier.py) | Audit over-limit IR calls in saved BPF codegen failures. |
| call_abi_pack.cpp | [tools/componentizer/plan/call_abi_pack.cpp](../tools/componentizer/plan/call_abi_pack.cpp) | Pack direct internal calls above BPF's five-register ABI into an IR frame. |
| call_abi_pack_trial.py | [tools/componentizer/plan/call_abi_pack_trial.py](../tools/componentizer/plan/call_abi_pack_trial.py) | Try the optional direct-call frame pass on saved call ABI failures. |
| closure_frontier.py | [tools/componentizer/plan/closure_frontier.py](../tools/componentizer/plan/closure_frontier.py) | Rank all observed machine-operation blockers in a saved codegen round. |
| commands.json | [tools/componentizer/plan/commands.json](../tools/componentizer/plan/commands.json) | Register the plan operations of the shared compiler command. |
| constructor_execute_fixture.c | [tools/componentizer/plan/constructor_execute_fixture.c](../tools/componentizer/plan/constructor_execute_fixture.c) | Test input for plan: constructor execute fixture. |
| constructor_fixture.h | [tools/componentizer/plan/constructor_fixture.h](../tools/componentizer/plan/constructor_fixture.h) | Test input for plan: constructor fixture. |
| constructor_lens_fixture.c | [tools/componentizer/plan/constructor_lens_fixture.c](../tools/componentizer/plan/constructor_lens_fixture.c) | Test input for plan: constructor lens fixture. |
| constructor_source_fixture.c | [tools/componentizer/plan/constructor_source_fixture.c](../tools/componentizer/plan/constructor_source_fixture.c) | Test input for plan: constructor source fixture. |
| cut_sensitivity.py | [tools/componentizer/plan/cut_sensitivity.py](../tools/componentizer/plan/cut_sensitivity.py) | Rerun the four ownership cuts with scaled measured execution weights. |
| cut_site_influence.py | [tools/componentizer/plan/cut_site_influence.py](../tools/componentizer/plan/cut_site_influence.py) | Vary one matched dynamic field key at a time in a combined cut. |
| dead_stackframes.cpp | [tools/componentizer/plan/dead_stackframes.cpp](../tools/componentizer/plan/dead_stackframes.cpp) | Drop stack save/restore pairs after inlining removes all dynamic allocas. |
| dynamic_key_audit.py | [tools/componentizer/plan/dynamic_key_audit.py](../tools/componentizer/plan/dynamic_key_audit.py) | Audit which earlier E2 dynamic field keys match the planner's exact IR sites. |
| fault_load_data.h | [tools/componentizer/plan/fault_load_data.h](../tools/componentizer/plan/fault_load_data.h) | Shared fault load data definitions for plan. |
| fault_rep_data.h | [tools/componentizer/plan/fault_rep_data.h](../tools/componentizer/plan/fault_rep_data.h) | Shared fault rep data definitions for plan. |
| fault_store_data.h | [tools/componentizer/plan/fault_store_data.h](../tools/componentizer/plan/fault_store_data.h) | Shared fault store data definitions for plan. |
| asm_avx2_state.S | [tools/componentizer/plan/fixtures/asm_avx2_state.S](../tools/componentizer/plan/fixtures/asm_avx2_state.S) | Test input for fixtures: asm avx2 state. |
| asm_c_count_registers.S | [tools/componentizer/plan/fixtures/asm_c_count_registers.S](../tools/componentizer/plan/fixtures/asm_c_count_registers.S) | Test input for fixtures: asm c count registers. |
| asm_cache.S | [tools/componentizer/plan/fixtures/asm_cache.S](../tools/componentizer/plan/fixtures/asm_cache.S) | Test input for fixtures: asm cache. |
| asm_call_effect.c | [tools/componentizer/plan/fixtures/asm_call_effect.c](../tools/componentizer/plan/fixtures/asm_call_effect.c) | Test input for fixtures: asm call effect. |
| asm_caller_registers.S | [tools/componentizer/plan/fixtures/asm_caller_registers.S](../tools/componentizer/plan/fixtures/asm_caller_registers.S) | Test input for fixtures: asm caller registers. |
| asm_calls.S | [tools/componentizer/plan/fixtures/asm_calls.S](../tools/componentizer/plan/fixtures/asm_calls.S) | Test input for fixtures: asm calls. |
| asm_cfg_state.S | [tools/componentizer/plan/fixtures/asm_cfg_state.S](../tools/componentizer/plan/fixtures/asm_cfg_state.S) | Test input for fixtures: asm cfg state. |
| asm_constant_calls.S | [tools/componentizer/plan/fixtures/asm_constant_calls.S](../tools/componentizer/plan/fixtures/asm_constant_calls.S) | Test input for fixtures: asm constant calls. |
| asm_constant_tables.S | [tools/componentizer/plan/fixtures/asm_constant_tables.S](../tools/componentizer/plan/fixtures/asm_constant_tables.S) | Test input for fixtures: asm constant tables. |
| asm_fault_movzx.S | [tools/componentizer/plan/fixtures/asm_fault_movzx.S](../tools/componentizer/plan/fixtures/asm_fault_movzx.S) | Test input for fixtures: asm fault movzx. |
| asm_fault_prefetch.S | [tools/componentizer/plan/fixtures/asm_fault_prefetch.S](../tools/componentizer/plan/fixtures/asm_fault_prefetch.S) | Test input for fixtures: asm fault prefetch. |
| asm_fences.S | [tools/componentizer/plan/fixtures/asm_fences.S](../tools/componentizer/plan/fixtures/asm_fences.S) | Test input for fixtures: asm fences. |
| asm_files.S | [tools/componentizer/plan/fixtures/asm_files.S](../tools/componentizer/plan/fixtures/asm_files.S) | Test input for fixtures: asm files. |
| asm_indexed_frames.S | [tools/componentizer/plan/fixtures/asm_indexed_frames.S](../tools/componentizer/plan/fixtures/asm_indexed_frames.S) | Test input for fixtures: asm indexed frames. |
| asm_linked_entries.S | [tools/componentizer/plan/fixtures/asm_linked_entries.S](../tools/componentizer/plan/fixtures/asm_linked_entries.S) | Test input for fixtures: asm linked entries. |
| asm_module_object.ll | [tools/componentizer/plan/fixtures/asm_module_object.ll](../tools/componentizer/plan/fixtures/asm_module_object.ll) | LLVM IR fixture: asm_module_object.ll. |
| asm_module_symbols.cpp | [tools/componentizer/plan/fixtures/asm_module_symbols.cpp](../tools/componentizer/plan/fixtures/asm_module_symbols.cpp) | Test input for fixtures: asm module symbols. |
| asm_phase_frames.S | [tools/componentizer/plan/fixtures/asm_phase_frames.S](../tools/componentizer/plan/fixtures/asm_phase_frames.S) | Test input for fixtures: asm phase frames. |
| asm_protected_calls.S | [tools/componentizer/plan/fixtures/asm_protected_calls.S](../tools/componentizer/plan/fixtures/asm_protected_calls.S) | Test input for fixtures: asm protected calls. |
| asm_queries.S | [tools/componentizer/plan/fixtures/asm_queries.S](../tools/componentizer/plan/fixtures/asm_queries.S) | Test input for fixtures: asm queries. |
| asm_register_alignment.S | [tools/componentizer/plan/fixtures/asm_register_alignment.S](../tools/componentizer/plan/fixtures/asm_register_alignment.S) | Test input for fixtures: asm register alignment. |
| asm_register_progress.S | [tools/componentizer/plan/fixtures/asm_register_progress.S](../tools/componentizer/plan/fixtures/asm_register_progress.S) | Test input for fixtures: asm register progress. |
| asm_register_progress_tail.S | [tools/componentizer/plan/fixtures/asm_register_progress_tail.S](../tools/componentizer/plan/fixtures/asm_register_progress_tail.S) | Test input for fixtures: asm register progress tail. |
| asm_sha256_state.S | [tools/componentizer/plan/fixtures/asm_sha256_state.S](../tools/componentizer/plan/fixtures/asm_sha256_state.S) | Test input for fixtures: asm sha256 state. |
| asm_shared_fixup.S | [tools/componentizer/plan/fixtures/asm_shared_fixup.S](../tools/componentizer/plan/fixtures/asm_shared_fixup.S) | Test input for fixtures: asm shared fixup. |
| step_entry.c | [tools/componentizer/plan/fixtures/step_entry.c](../tools/componentizer/plan/fixtures/step_entry.c) | Test input for fixtures: step entry. |
| step_entry.h | [tools/componentizer/plan/fixtures/step_entry.h](../tools/componentizer/plan/fixtures/step_entry.h) | Test input for fixtures: step entry. |
| import_callback_target_compare.py | [tools/componentizer/plan/import_callback_target_compare.py](../tools/componentizer/plan/import_callback_target_compare.py) | Compare direct type targets named by matched callback typedefs. |
| import_dwarf_compare.py | [tools/componentizer/plan/import_dwarf_compare.py](../tools/componentizer/plan/import_dwarf_compare.py) | Compare consumer and provider C prototypes in same-build object DWARF. |
| import_layout_compare.py | [tools/componentizer/plan/import_layout_compare.py](../tools/componentizer/plan/import_layout_compare.py) | Compare direct aggregate pointee layouts in same-build object DWARF. |
| import_second_hop_compare.py | [tools/componentizer/plan/import_second_hop_compare.py](../tools/componentizer/plan/import_second_hop_compare.py) | Compare the next named pointer targets of matching one-hop import layouts. |
| import_typedef_member_compare.py | [tools/componentizer/plan/import_typedef_member_compare.py](../tools/componentizer/plan/import_typedef_member_compare.py) | Compare typedef pointer members of already-matched direct pointee layouts. |
| inventory_pass.cpp | [tools/componentizer/plan/inventory_pass.cpp](../tools/componentizer/plan/inventory_pass.cpp) | Record typed callback tables and inline assembly beside E2's in-Kbuild IR. |
| irq_restore_data.h | [tools/componentizer/plan/irq_restore_data.h](../tools/componentizer/plan/irq_restore_data.h) | Shared irq restore data definitions for plan. |
| koperation-data.md | [tools/componentizer/plan/koperation-data.md](../tools/componentizer/plan/koperation-data.md) | Documentation: P/Q KOperation data interface |
| koperation_binding.h | [tools/componentizer/plan/koperation_binding.h](../tools/componentizer/plan/koperation_binding.h) | Shared koperation binding definitions for plan. |
| koperation_bindings.cpp | [tools/componentizer/plan/koperation_bindings.cpp](../tools/componentizer/plan/koperation_bindings.cpp) | Small bootstrap entry for image-ID discovery before a pass plugin exists. The LLVM pass and this entry use the same MC-encoded C++ recipe catalog. |
| koperation_btf_id.c | [tools/componentizer/plan/koperation_btf_id.c](../tools/componentizer/plan/koperation_btf_id.c) | Implement koperation btf id in plan. |
| koperation_data.h | [tools/componentizer/plan/koperation_data.h](../tools/componentizer/plan/koperation_data.h) | Shared by the instruction lifter and its data-emission pass. Runtime descriptor expansion and native emission remain in the L1 substrate. |
| koperation_emitter.h | [tools/componentizer/plan/koperation_emitter.h](../tools/componentizer/plan/koperation_emitter.h) | Encode compiler KOperation calls once for source lowering and target-image binding before BPF instruction selection. |
| koperation_frontier.py | [tools/componentizer/plan/koperation_frontier.py](../tools/componentizer/plan/koperation_frontier.py) | Report C++ provider inventories against saved lowering/operation metadata. |
| koperation_image_ids.sh | [tools/componentizer/plan/koperation_image_ids.sh](../tools/componentizer/plan/koperation_image_ids.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| koperation_result.h | [tools/componentizer/plan/koperation_result.h](../tools/componentizer/plan/koperation_result.h) | Share KOperation result descriptions and const instruction-metadata lookup without interning absent kind names; reused by assembly diagnostics. |
| koperation_smoke.py | [tools/componentizer/plan/koperation_smoke.py](../tools/componentizer/plan/koperation_smoke.py) | Compile every ready x86 asm form through the IR pass to BPF ELF. |
| mc_bit_update.h | [tools/componentizer/plan/mc_bit_update.h](../tools/componentizer/plan/mc_bit_update.h) | Include after asm_lifter.h. Non-LOCK x86 bit-string updates, decoded by MC. |
| mc_form_probe.cpp | [tools/componentizer/plan/mc_form_probe.cpp](../tools/componentizer/plan/mc_form_probe.cpp) | Classify inventory forms through the same constraint binder and MC lifter as P. |
| mc_instruction_stream.h | [tools/componentizer/plan/mc_instruction_stream.h](../tools/componentizer/plan/mc_instruction_stream.h) | Shared mc instruction stream definitions for plan. |
| mc_locked_bit_update.h | [tools/componentizer/plan/mc_locked_bit_update.h](../tools/componentizer/plan/mc_locked_bit_update.h) | Shared mc locked bit update definitions for plan. |
| mc_narrow_locked_bits.h | [tools/componentizer/plan/mc_narrow_locked_bits.h](../tools/componentizer/plan/mc_narrow_locked_bits.h) | Shared mc narrow locked bits definitions for plan. |
| mincut.cpp | [tools/componentizer/plan/mincut.cpp](../tools/componentizer/plan/mincut.cpp) | Integer-capacity s/t min-cut for the ownership graph. Input: N E, then E directed edges (from, to, capacity). Nodes 0/1 are source/sink. |
| module_machine_frontier.py | [tools/componentizer/plan/module_machine_frontier.py](../tools/componentizer/plan/module_machine_frontier.py) | Report executable module assembly retained by U's linked C closures. |
| ops-bindings.md | [tools/componentizer/plan/ops-bindings.md](../tools/componentizer/plan/ops-bindings.md) | Documentation: Bind typed operations when an object is constructed |
| ops-constructor.md | [tools/componentizer/plan/ops-constructor.md](../tools/componentizer/plan/ops-constructor.md) | Documentation: Retarget an operations store in an original constructor |
| ops-projection.md | [tools/componentizer/plan/ops-projection.md](../tools/componentizer/plan/ops-projection.md) | Documentation: Compile an owner field path from BTF |
| ops_bindings.cpp | [tools/componentizer/plan/ops_bindings.cpp](../tools/componentizer/plan/ops_bindings.cpp) | Lower explicit typed export bindings to construction-time operations stores. This does not infer that an object owns its table or a reference to its view. |
| ops_bindings_fixture.c | [tools/componentizer/plan/ops_bindings_fixture.c](../tools/componentizer/plan/ops_bindings_fixture.c) | Test input for plan: ops bindings fixture. |
| ops_constructor.cpp | [tools/componentizer/plan/ops_constructor.cpp](../tools/componentizer/plan/ops_constructor.cpp) | Retarget an original operations-table store through an owner's typed lens. |
| ops_owned_fixture.c | [tools/componentizer/plan/ops_owned_fixture.c](../tools/componentizer/plan/ops_owned_fixture.c) | Test input for plan: ops owned fixture. |
| ops_owner_path.h | [tools/componentizer/plan/ops_owner_path.h](../tools/componentizer/plan/ops_owner_path.h) | Discover a source allocation/table/publication association, not its lifetime. |
| ops_projection.cpp | [tools/componentizer/plan/ops_projection.cpp](../tools/componentizer/plan/ops_projection.cpp) | Compile an owner's declared BTF field path to a read-only LLVM projection. |
| ops_publication.h | [tools/componentizer/plan/ops_publication.h](../tools/componentizer/plan/ops_publication.h) | Discover a constant record table published into a declared argument field. |
| owner_publication_fixture.c | [tools/componentizer/plan/owner_publication_fixture.c](../tools/componentizer/plan/owner_publication_fixture.c) | Test input for plan: owner publication fixture. |
| pointer_tag_inventory.cpp | [tools/componentizer/plan/pointer_tag_inventory.cpp](../tools/componentizer/plan/pointer_tag_inventory.cpp) | Inventory low pointer-tag masks in defined roots, preserving origin limits. |
| publication_source_fixture.c | [tools/componentizer/plan/publication_source_fixture.c](../tools/componentizer/plan/publication_source_fixture.c) | Test input for plan: publication source fixture. |
| rdmsr_data.h | [tools/componentizer/plan/rdmsr_data.h](../tools/componentizer/plan/rdmsr_data.h) | Shared rdmsr data definitions for plan. |
| register_frontier.py | [tools/componentizer/plan/register_frontier.py](../tools/componentizer/plan/register_frontier.py) | Classify first BPF register-constraint failures from a whole-tree round. |
| runtime_capture.h | [tools/componentizer/plan/runtime_capture.h](../tools/componentizer/plan/runtime_capture.h) | Preserve original native boot patch loops and their capture stores during source lowering. |
| service_btf_compare.py | [tools/componentizer/plan/service_btf_compare.py](../tools/componentizer/plan/service_btf_compare.py) | Compare proposed L1 service ABIs and static kfunc-set membership in one image. |
| table_output_slots.cpp | [tools/componentizer/plan/table_output_slots.cpp](../tools/componentizer/plan/table_output_slots.cpp) | Bounded same-TU trace from a caller-output pointer slot to direct load uses. This identifies candidate paths; it does not prove intervening memory effects. |
| table_parameter_flow.cpp | [tools/componentizer/plan/table_parameter_flow.cpp](../tools/componentizer/plan/table_parameter_flow.cpp) | Bounded, same-build LLVM IR trace from a pointer parameter to direct stores. Only SSA forwarding and direct calls are followed; aliases through memory, indirect calls, PHIs and selects are deliberately outside this analysis. |
| table_return_uses.cpp | [tools/componentizer/plan/table_return_uses.cpp](../tools/componentizer/plan/table_return_uses.cpp) | Report immediate SSA uses of calls receiving a typed ops-table global. Stops when the returned pointer enters memory or another call. |
| table_use_replay.py | [tools/componentizer/plan/table_use_replay.py](../tools/componentizer/plan/table_use_replay.py) | Replay saved Kbuild compile commands with the planner inventory plugin. |
| test_asm_adc.py | [tools/componentizer/plan/test_asm_adc.py](../tools/componentizer/plan/test_asm_adc.py) | Check asm adc in plan. |
| test_asm_argument_roles.cpp | [tools/componentizer/plan/test_asm_argument_roles.cpp](../tools/componentizer/plan/test_asm_argument_roles.cpp) | Check asm argument roles in plan. |
| test_asm_avx2.py | [tools/componentizer/plan/test_asm_avx2.py](../tools/componentizer/plan/test_asm_avx2.py) | MC SIMD diagnostics; native/eBPF execution evidence comes from KVM. |
| test_asm_batch_refusals.py | [tools/componentizer/plan/test_asm_batch_refusals.py](../tools/componentizer/plan/test_asm_batch_refusals.py) | Actual file-batch MC refusals; host controls, no admission claims. |
| test_asm_bit_test.cpp | [tools/componentizer/plan/test_asm_bit_test.cpp](../tools/componentizer/plan/test_asm_bit_test.cpp) | Check asm bit test in plan. |
| test_asm_bit_test.py | [tools/componentizer/plan/test_asm_bit_test.py](../tools/componentizer/plan/test_asm_bit_test.py) | Native differential of memory BT opcodes and carry outputs. |
| test_asm_cache_control.py | [tools/componentizer/plan/test_asm_cache_control.py](../tools/componentizer/plan/test_asm_cache_control.py) | Host controls; fixture descriptor IDs are never used for a load. |
| test_asm_calls.py | [tools/componentizer/plan/test_asm_calls.py](../tools/componentizer/plan/test_asm_calls.py) | Host diagnostics for linked assembly calls; not KVM execution evidence. |
| test_asm_cmov_access.py | [tools/componentizer/plan/test_asm_cmov_access.py](../tools/componentizer/plan/test_asm_cmov_access.py) | Host controls for memory CMOV's unconditionally executed source load. |
| test_asm_cmpxchg.py | [tools/componentizer/plan/test_asm_cmpxchg.py](../tools/componentizer/plan/test_asm_cmpxchg.py) | Check asm cmpxchg in plan. |
| test_asm_configured_cfg.py | [tools/componentizer/plan/test_asm_configured_cfg.py](../tools/componentizer/plan/test_asm_configured_cfg.py) | Configured MC diagnostics; joined lowering also requires ASM_INLINE_PLUGIN. |
| test_asm_control_writes.py | [tools/componentizer/plan/test_asm_control_writes.py](../tools/componentizer/plan/test_asm_control_writes.py) | Scoped control-register MC/ABI checks; one KVM family owns execution. |
| test_asm_dead_lea.py | [tools/componentizer/plan/test_asm_dead_lea.py](../tools/componentizer/plan/test_asm_dead_lea.py) | Check asm dead lea in plan. |
| test_asm_direction_extraction.py | [tools/componentizer/plan/test_asm_direction_extraction.py](../tools/componentizer/plan/test_asm_direction_extraction.py) | A decoded native DF summary survives extraction without its hidden callee. |
| test_asm_direction_flag.py | [tools/componentizer/plan/test_asm_direction_flag.py](../tools/componentizer/plan/test_asm_direction_flag.py) | Compiler diagnostics for source DF facts; no Linux/KVM coverage claim. |
| test_asm_div64.py | [tools/componentizer/plan/test_asm_div64.py](../tools/componentizer/plan/test_asm_div64.py) | Compare the MC DIV64r lift with native x86 divq on its defined domain. |
| test_asm_fault_rep.py | [tools/componentizer/plan/test_asm_fault_rep.py](../tools/componentizer/plan/test_asm_fault_rep.py) | Host structural controls for REP exception-state binding; KVM is separate. |
| test_asm_fault_store.py | [tools/componentizer/plan/test_asm_fault_store.py](../tools/componentizer/plan/test_asm_fault_store.py) | Structural controls for decoded MOV stores with Linux recovery records. |
| test_asm_file_batch.py | [tools/componentizer/plan/test_asm_file_batch.py](../tools/componentizer/plan/test_asm_file_batch.py) | Host controls for batch binding and C-view result projection; native-boundary execution is checked by the shared AOT KVM fixture. |
| test_asm_file_census.py | [tools/componentizer/plan/test_asm_file_census.py](../tools/componentizer/plan/test_asm_file_census.py) | Read-only graph recovery must retain M2's direct-call and ABI scope. |
| test_asm_file_closure.py | [tools/componentizer/plan/test_asm_file_closure.py](../tools/componentizer/plan/test_asm_file_closure.py) | Assembly definitions change structural barriers, never imply admission. |
| test_asm_file_user_windows.py | [tools/componentizer/plan/test_asm_file_user_windows.py](../tools/componentizer/plan/test_asm_file_user_windows.py) | File STAC/CLAC CFG controls; host diagnostics, never execute opcodes. |
| test_asm_files.py | [tools/componentizer/plan/test_asm_files.py](../tools/componentizer/plan/test_asm_files.py) | Host MC-lifter and native oracle controls, including fixed-register C-call bindings; not KVM evidence. |
| test_asm_frozen_stack.cpp | [tools/componentizer/plan/test_asm_frozen_stack.cpp](../tools/componentizer/plan/test_asm_frozen_stack.cpp) | Check asm frozen stack in plan. |
| test_asm_frozen_stack.py | [tools/componentizer/plan/test_asm_frozen_stack.py](../tools/componentizer/plan/test_asm_frozen_stack.py) | Freeze preserves a proved RSP field; poison, escape and changes refuse. |
| test_asm_fsbase_read.py | [tools/componentizer/plan/test_asm_fsbase_read.py](../tools/componentizer/plan/test_asm_fsbase_read.py) | MC controls for FS-base reads; placeholder IDs are never loaded. |
| test_asm_idtr.py | [tools/componentizer/plan/test_asm_idtr.py](../tools/componentizer/plan/test_asm_idtr.py) | IDTR MC, fixed memory-span and hardware-dependency host controls. |
| test_asm_inline_constraints.py | [tools/componentizer/plan/test_asm_inline_constraints.py](../tools/componentizer/plan/test_asm_inline_constraints.py) | Check MC constraint diagnostics and unchanged bitcode with absent, unrelated or existing refusal metadata; execution evidence is in KVM. |
| test_asm_irq_exports.py | [tools/componentizer/plan/test_asm_irq_exports.py](../tools/componentizer/plan/test_asm_irq_exports.py) | IRQ effect-leaf structural controls. Host diagnostics; no opcode execution. |
| test_asm_irq_flags.cpp | [tools/componentizer/plan/test_asm_irq_flags.cpp](../tools/componentizer/plan/test_asm_irq_flags.cpp) | Check asm irq flags in plan. |
| test_asm_irq_koperations.py | [tools/componentizer/plan/test_asm_irq_koperations.py](../tools/componentizer/plan/test_asm_irq_koperations.py) | Scoped MC IRQ KOperation controls; execution belongs to one KVM family. |
| test_asm_irq_regions.py | [tools/componentizer/plan/test_asm_irq_regions.py](../tools/componentizer/plan/test_asm_irq_regions.py) | Check asm irq regions in plan. |
| test_asm_lifter.py | [tools/componentizer/plan/test_asm_lifter.py](../tools/componentizer/plan/test_asm_lifter.py) | Check asm lifter in plan. |
| test_asm_locked_rmw.py | [tools/componentizer/plan/test_asm_locked_rmw.py](../tools/componentizer/plan/test_asm_locked_rmw.py) | Locked memory arithmetic stays atomic and preserves source barriers. |
| test_asm_mc_lifetime.cpp | [tools/componentizer/plan/test_asm_mc_lifetime.cpp](../tools/componentizer/plan/test_asm_mc_lifetime.cpp) | Check asm mc lifetime in plan. |
| test_asm_mc_refusal.py | [tools/componentizer/plan/test_asm_mc_refusal.py](../tools/componentizer/plan/test_asm_mc_refusal.py) | Host controls for the opcode refused by the actual MC lifting attempt. |
| test_asm_memory_logical.py | [tools/componentizer/plan/test_asm_memory_logical.py](../tools/componentizer/plan/test_asm_memory_logical.py) | MC binding and flag-contract controls for one unlocked memory AND/OR. |
| test_asm_memory_move.py | [tools/componentizer/plan/test_asm_memory_move.py](../tools/componentizer/plan/test_asm_memory_move.py) | Check asm memory move in plan. |
| test_asm_module_object.py | [tools/componentizer/plan/test_asm_module_object.py](../tools/componentizer/plan/test_asm_module_object.py) | MC assembly diagnostics; no kernel execution is claimed by these tests. |
| test_asm_msr_default.py | [tools/componentizer/plan/test_asm_msr_default.py](../tools/componentizer/plan/test_asm_msr_default.py) | MC default-MSR recovery controls; native/eBPF execution is a KVM test. |
| test_asm_mul64.py | [tools/componentizer/plan/test_asm_mul64.py](../tools/componentizer/plan/test_asm_mul64.py) | Check asm mul64 in plan. |
| test_asm_narrow_atomic_words.py | [tools/componentizer/plan/test_asm_narrow_atomic_words.py](../tools/componentizer/plan/test_asm_narrow_atomic_words.py) | A source atomic access establishes a scalar word, never an invented span. |
| test_asm_narrow_xchg.py | [tools/componentizer/plan/test_asm_narrow_xchg.py](../tools/componentizer/plan/test_asm_narrow_xchg.py) | MC narrow-XCHG binding controls; placeholder IDs are never loaded. |
| test_asm_ntstore.py | [tools/componentizer/plan/test_asm_ntstore.py](../tools/componentizer/plan/test_asm_ntstore.py) | MC controls for ordinary MOVNTI; execution/footprints are tested in KVM. |
| test_asm_pause.py | [tools/componentizer/plan/test_asm_pause.py](../tools/componentizer/plan/test_asm_pause.py) | Check asm pause in plan. |
| test_asm_private_frames.py | [tools/componentizer/plan/test_asm_private_frames.py](../tools/componentizer/plan/test_asm_private_frames.py) | Private frame and opcode diagnostics; execution evidence comes from KVM. |
| test_asm_protected_calls.py | [tools/componentizer/plan/test_asm_protected_calls.py](../tools/componentizer/plan/test_asm_protected_calls.py) | Scoped protected CALL compiler controls; host checks claim no admission. |
| test_asm_rdmsr.py | [tools/componentizer/plan/test_asm_rdmsr.py](../tools/componentizer/plan/test_asm_rdmsr.py) | MC and exception-state controls. RDMSR execution is tested in KVM. |
| test_asm_rdmsr_unchecked.py | [tools/componentizer/plan/test_asm_rdmsr_unchecked.py](../tools/componentizer/plan/test_asm_rdmsr_unchecked.py) | Scoped MC type-9 recovery checks; differential execution belongs to KVM. |
| test_asm_register_progress.py | [tools/componentizer/plan/test_asm_register_progress.py](../tools/componentizer/plan/test_asm_register_progress.py) | Source result transport controls, not execution or admission claims. |
| test_asm_register_widths.py | [tools/componentizer/plan/test_asm_register_widths.py](../tools/componentizer/plan/test_asm_register_widths.py) | Host controls for constraint bits versus decoded full-register writes. |
| test_asm_reload_pair.py | [tools/componentizer/plan/test_asm_reload_pair.py](../tools/componentizer/plan/test_asm_reload_pair.py) | MC controls for a current-CR3 reload in one source asm site. |
| test_asm_runtime_sites.cpp | [tools/componentizer/plan/test_asm_runtime_sites.cpp](../tools/componentizer/plan/test_asm_runtime_sites.cpp) | Check asm runtime sites in plan. |
| test_asm_selector_read.py | [tools/componentizer/plan/test_asm_selector_read.py](../tools/componentizer/plan/test_asm_selector_read.py) | MC selector-read controls; placeholder descriptor IDs are never loaded. |
| test_asm_sha256.py | [tools/componentizer/plan/test_asm_sha256.py](../tools/componentizer/plan/test_asm_sha256.py) | Instruction-level native diagnostics; whole-body eBPF evidence uses KVM. |
| test_asm_source_direction.cpp | [tools/componentizer/plan/test_asm_source_direction.cpp](../tools/componentizer/plan/test_asm_source_direction.cpp) | Check asm source direction in plan. |
| test_asm_source_direction.py | [tools/componentizer/plan/test_asm_source_direction.py](../tools/componentizer/plan/test_asm_source_direction.py) | Extraction preserves a proved C DF ABI, with unknown/set-state controls. |
| test_asm_string_store.py | [tools/componentizer/plan/test_asm_string_store.py](../tools/componentizer/plan/test_asm_string_store.py) | Native differentials for MC-bound REP STOS and its returned operands. |
| test_asm_trap_context.py | [tools/componentizer/plan/test_asm_trap_context.py](../tools/componentizer/plan/test_asm_trap_context.py) | Host controls for terminal UD2 and retained returning-trap obligations. |
| test_asm_trap_extraction.py | [tools/componentizer/plan/test_asm_trap_extraction.py](../tools/componentizer/plan/test_asm_trap_extraction.py) | Keep hardware-event dependencies with emitted operations across extraction. |
| test_asm_unsigned_multiply.py | [tools/componentizer/plan/test_asm_unsigned_multiply.py](../tools/componentizer/plan/test_asm_unsigned_multiply.py) | MUL defines CF/OF; other flag observations retain assembly for the backend. |
| test_asm_user_windows.py | [tools/componentizer/plan/test_asm_user_windows.py](../tools/componentizer/plan/test_asm_user_windows.py) | One AC-window family: pairing and source-control-flow refusals (host only). |
| test_asm_volatile_move.py | [tools/componentizer/plan/test_asm_volatile_move.py](../tools/componentizer/plan/test_asm_volatile_move.py) | Check asm volatile move in plan. |
| test_asm_wrmsr.py | [tools/componentizer/plan/test_asm_wrmsr.py](../tools/componentizer/plan/test_asm_wrmsr.py) | MC controls for Linux safe-WRMSR recovery; execution evidence is in KVM. |
| test_asm_wrmsr_unchecked.py | [tools/componentizer/plan/test_asm_wrmsr_unchecked.py](../tools/componentizer/plan/test_asm_wrmsr_unchecked.py) | Scoped MC type-8 recovery checks; differential execution belongs to KVM. |
| test_asm_xadd.py | [tools/componentizer/plan/test_asm_xadd.py](../tools/componentizer/plan/test_asm_xadd.py) | Check asm xadd in plan. |
| test_asm_xchg.py | [tools/componentizer/plan/test_asm_xchg.py](../tools/componentizer/plan/test_asm_xchg.py) | Check asm xchg in plan. |
| test_call_abi_pack.py | [tools/componentizer/plan/test_call_abi_pack.py](../tools/componentizer/plan/test_call_abi_pack.py) | Check frame-packed direct calls preserve values and emit BPF ELF. |
| test_dead_stackframes.py | [tools/componentizer/plan/test_dead_stackframes.py](../tools/componentizer/plan/test_dead_stackframes.py) | Check dead stackframes in plan. |
| test_koperation_btf.c | [tools/componentizer/plan/test_koperation_btf.c](../tools/componentizer/plan/test_koperation_btf.c) | Check koperation btf in plan. |
| test_koperation_btf.py | [tools/componentizer/plan/test_koperation_btf.py](../tools/componentizer/plan/test_koperation_btf.py) | Check catalog ABI discovery through real libbpf C type metadata. |
| test_koperation_data.py | [tools/componentizer/plan/test_koperation_data.py](../tools/componentizer/plan/test_koperation_data.py) | Orchestrate tests of the C++ MC encoder; Python produces no product data. |
| test_koperation_frontier.py | [tools/componentizer/plan/test_koperation_frontier.py](../tools/componentizer/plan/test_koperation_frontier.py) | Provider reporting uses real C++ inventories and saved metadata only. |
| test_koperation_mc.cpp | [tools/componentizer/plan/test_koperation_mc.cpp](../tools/componentizer/plan/test_koperation_mc.cpp) | Check koperation mc in plan. |
| test_locked_bit_footprint.cpp | [tools/componentizer/plan/test_locked_bit_footprint.cpp](../tools/componentizer/plan/test_locked_bit_footprint.cpp) | Check locked bit footprint in plan. |
| test_mc_probe_debug.py | [tools/componentizer/plan/test_mc_probe_debug.py](../tools/componentizer/plan/test_mc_probe_debug.py) | Check mc probe debug in plan. |
| test_memcpy_loops.py | [tools/componentizer/plan/test_memcpy_loops.py](../tools/componentizer/plan/test_memcpy_loops.py) | Compare LLVM memcpy loop expansion with native C, including guard bytes. |
| test_memset_loops.py | [tools/componentizer/plan/test_memset_loops.py](../tools/componentizer/plan/test_memset_loops.py) | Compare native memset with the C++ LLVM loop lowering, including guards. |
| test_narrow_offsets_fixture.cpp | [tools/componentizer/plan/test_narrow_offsets_fixture.cpp](../tools/componentizer/plan/test_narrow_offsets_fixture.cpp) | Test input for plan: narrow offsets fixture. |
| test_no_native_effect_fallback.py | [tools/componentizer/plan/test_no_native_effect_fallback.py](../tools/componentizer/plan/test_no_native_effect_fallback.py) | A recorded native-effect rule must leave unsupported assembly visible. |
| test_ops_bindings.cpp | [tools/componentizer/plan/test_ops_bindings.cpp](../tools/componentizer/plan/test_ops_bindings.cpp) | Check ops bindings in plan. |
| test_ops_bindings.py | [tools/componentizer/plan/test_ops_bindings.py](../tools/componentizer/plan/test_ops_bindings.py) | Run focused typed-table compiler diagnostics, retaining commands and facts. |
| test_ops_constructor.py | [tools/componentizer/plan/test_ops_constructor.py](../tools/componentizer/plan/test_ops_constructor.py) | Focused LLVM constructor-store diagnostics; generated code executes on host. |
| test_ops_owned.py | [tools/componentizer/plan/test_ops_owned.py](../tools/componentizer/plan/test_ops_owned.py) | Host diagnostics for generated view-reference/table preparation and release. |
| test_ops_owner.py | [tools/componentizer/plan/test_ops_owner.py](../tools/componentizer/plan/test_ops_owner.py) | Check ops owner in plan. |
| test_ops_projection.py | [tools/componentizer/plan/test_ops_projection.py](../tools/componentizer/plan/test_ops_projection.py) | Host diagnostics for BTF owner paths, including source/BTF layout drift. |
| test_ops_publication.py | [tools/componentizer/plan/test_ops_publication.py](../tools/componentizer/plan/test_ops_publication.py) | Check ops publication in plan. |
| test_runtime_capture.py | [tools/componentizer/plan/test_runtime_capture.py](../tools/componentizer/plan/test_runtime_capture.py) | Boot capture and MC consumer contracts; host diagnostics only. |
| ud2_terminal_data.h | [tools/componentizer/plan/ud2_terminal_data.h](../tools/componentizer/plan/ud2_terminal_data.h) | Shared ud2 terminal data definitions for plan. |
| user_window_data.h | [tools/componentizer/plan/user_window_data.h](../tools/componentizer/plan/user_window_data.h) | Shared user window data definitions for plan. |
| wrmsr_data.h | [tools/componentizer/plan/wrmsr_data.h](../tools/componentizer/plan/wrmsr_data.h) | Shared wrmsr data definitions for plan. |
| x86_ir_pass.cpp | [tools/componentizer/plan/x86_ir_pass.cpp](../tools/componentizer/plan/x86_ir_pass.cpp) | Inventory target-dependent calls in normal x86 Kbuild IR. |

</details>

## Compiler: scope

Carry verifier scope options and checked source facts without adding call-path checks. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/scope/README.md](../tools/componentizer/scope/README.md) | Documentation: README |
| argument_preparation.py | [tools/componentizer/scope/argument_preparation.py](../tools/componentizer/scope/argument_preparation.py) | Invoke the measured C++ argument rules without generating source code. |
| arguments.cpp | [tools/componentizer/scope/arguments.cpp](../tools/componentizer/scope/arguments.cpp) | Experimental argument contracts for the approved verifier scopes. This tool does not change the default compiler pipeline or insert executable checks. |
| body_scope.h | [tools/componentizer/scope/body_scope.h](../tools/componentizer/scope/body_scope.h) | Shared body scope definitions for scope. |
| build.sh | [tools/componentizer/scope/build.sh](../tools/componentizer/scope/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_callx.sh | [tools/componentizer/scope/build_callx.sh](../tools/componentizer/scope/build_callx.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_compare_records.sh | [tools/componentizer/scope/build_compare_records.sh](../tools/componentizer/scope/build_compare_records.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_loops.sh | [tools/componentizer/scope/build_loops.sh](../tools/componentizer/scope/build_loops.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_read_contracts.sh | [tools/componentizer/scope/build_read_contracts.sh](../tools/componentizer/scope/build_read_contracts.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_roundtrip.sh | [tools/componentizer/scope/build_roundtrip.sh](../tools/componentizer/scope/build_roundtrip.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| build_write_type_aliases.sh | [tools/componentizer/scope/build_write_type_aliases.sh](../tools/componentizer/scope/build_write_type_aliases.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| callx.cpp | [tools/componentizer/scope/callx.cpp](../tools/componentizer/scope/callx.cpp) | Implement callx in scope. |
| callx.h | [tools/componentizer/scope/callx.h](../tools/componentizer/scope/callx.h) | Shared callx definitions for scope. |
| callx_test.bpf.c | [tools/componentizer/scope/callx_test.bpf.c](../tools/componentizer/scope/callx_test.bpf.c) | Implement callx test BPF in scope. |
| callx_test_module.c | [tools/componentizer/scope/callx_test_module.c](../tools/componentizer/scope/callx_test_module.c) | Test inputs and a native oracle, not a dispatcher on the compiler path. |
| callx_test_types.h | [tools/componentizer/scope/callx_test_types.h](../tools/componentizer/scope/callx_test_types.h) | Shared callx test types definitions for scope. |
| commands.json | [tools/componentizer/scope/commands.json](../tools/componentizer/scope/commands.json) | Register the scope operations of the shared compiler command. |
| compare_records.cpp | [tools/componentizer/scope/compare_records.cpp](../tools/componentizer/scope/compare_records.cpp) | Read scope records and compare the rest of serialized compiler units. This diagnostic emits no bitcode and establishes no verifier admission. |
| field_registry.c | [tools/componentizer/scope/field_registry.c](../tools/componentizer/scope/field_registry.c) | Ordinary kfunc registration for compiler-generated native field entries. scope-fields.def lists entries, never possible callback targets. |
| fixture.bpf.c | [tools/componentizer/scope/fixture.bpf.c](../tools/componentizer/scope/fixture.bpf.c) | Test input for scope: fixture BPF. |
| fixture.c | [tools/componentizer/scope/fixture.c](../tools/componentizer/scope/fixture.c) | Test input for scope: fixture. |
| fixture_load.c | [tools/componentizer/scope/fixture_load.c](../tools/componentizer/scope/fixture_load.c) | Test input for scope: fixture load. |
| loops.cpp | [tools/componentizer/scope/loops.cpp](../tools/componentizer/scope/loops.cpp) | Experimental source-loop contract selection. No executable instruction edit. |
| narrow_calls.c | [tools/componentizer/scope/narrow_calls.c](../tools/componentizer/scope/narrow_calls.c) | Implement narrow calls in scope. |
| prepare.py | [tools/componentizer/scope/prepare.py](../tools/componentizer/scope/prepare.py) | Compile approved verifier scopes at the measured image stage. |
| protocol_loops.h | [tools/componentizer/scope/protocol_loops.h](../tools/componentizer/scope/protocol_loops.h) | Shared protocol loops definitions for scope. |
| read_contracts.cpp | [tools/componentizer/scope/read_contracts.cpp](../tools/componentizer/scope/read_contracts.cpp) | Diagnose function annotations blocking ordinary address-result analysis. The annotation-free view exists only in this process; emit no IR or object. |
| read_uses.cpp | [tools/componentizer/scope/read_uses.cpp](../tools/componentizer/scope/read_uses.cpp) | Inspect existing A argument records using the compiler's read-use analysis. No contracts, instructions or option records are changed. |
| roundtrip.cpp | [tools/componentizer/scope/roundtrip.cpp](../tools/componentizer/scope/roundtrip.cpp) | Compare serialized compiler inputs, including ordinary SSA use-list order. Detailed LLVM hashes are diagnostics, not an equivalence proof or admission. |
| source_context.h | [tools/componentizer/scope/source_context.h](../tools/componentizer/scope/source_context.h) | Shared source context definitions for scope. |
| test_abi_metadata.py | [tools/componentizer/scope/test_abi_metadata.py](../tools/componentizer/scope/test_abi_metadata.py) | Reproduce scope-record loss at both function ABI replacement sites. |
| test_argument_observations.py | [tools/componentizer/scope/test_argument_observations.py](../tools/componentizer/scope/test_argument_observations.py) | Observe owned A/B object profiles without inventing contracts or proofs. |
| test_argument_preparation.py | [tools/componentizer/scope/test_argument_preparation.py](../tools/componentizer/scope/test_argument_preparation.py) | Routing controls; actual C++ and whole-image outcomes remain separate. |
| test_arguments.py | [tools/componentizer/scope/test_arguments.py](../tools/componentizer/scope/test_arguments.py) | Check source NULL paths and unchanged instructions in candidate contracts. |
| test_body_scope.py | [tools/componentizer/scope/test_body_scope.py](../tools/componentizer/scope/test_body_scope.py) | Exercise closed scalar/stack scope facts using real LLVM inputs. |
| test_callx.cpp | [tools/componentizer/scope/test_callx.cpp](../tools/componentizer/scope/test_callx.cpp) | Check callx in scope. |
| test_callx_kvm.cpp | [tools/componentizer/scope/test_callx_kvm.cpp](../tools/componentizer/scope/test_callx_kvm.cpp) | Check callx kvm in scope. |
| test_loop_effects.py | [tools/componentizer/scope/test_loop_effects.py](../tools/componentizer/scope/test_loop_effects.py) | An effects decision cannot transfer a native loop's progress assumption. |
| test_loop_inputs.py | [tools/componentizer/scope/test_loop_inputs.py](../tools/componentizer/scope/test_loop_inputs.py) | A loop's unchanged body does not preserve its source progress dependencies. |
| test_loops.py | [tools/componentizer/scope/test_loops.py](../tools/componentizer/scope/test_loops.py) | Complete loop forests must support the experimental E declaration. |
| test_read_contracts.py | [tools/componentizer/scope/test_read_contracts.py](../tools/componentizer/scope/test_read_contracts.py) | Check the scope reader's annotated-result diagnostics, without compiling BPF. |
| test_read_uses.py | [tools/componentizer/scope/test_read_uses.py](../tools/componentizer/scope/test_read_uses.py) | Read-use diagnostics must follow loaded pointers and preserve source files. |
| test_records.py | [tools/componentizer/scope/test_records.py](../tools/componentizer/scope/test_records.py) | Scope metadata is not an admission verdict or a proof of absent options. |
| test_roundtrip.py | [tools/componentizer/scope/test_roundtrip.py](../tools/componentizer/scope/test_roundtrip.py) | Exercise a noncanonical SSA use-list order across bitcode output. |
| test_source_context.py | [tools/componentizer/scope/test_source_context.py](../tools/componentizer/scope/test_source_context.py) | Check D reports, real helper IDs and propagation without rewriting inputs. |
| test_write_type_aliases.py | [tools/componentizer/scope/test_write_type_aliases.py](../tools/componentizer/scope/test_write_type_aliases.py) | A merged LLVM record name cannot establish a source write's nominal type. |
| tiers.h | [tools/componentizer/scope/tiers.h](../tools/componentizer/scope/tiers.h) | Shared tiers definitions for scope. |
| write_type_aliases.cpp | [tools/componentizer/scope/write_type_aliases.cpp](../tools/componentizer/scope/write_type_aliases.cpp) | Report equal-sized source/IR record-name mismatches at writes. Explicit source casts can also differ; a mismatch alone proves no error. This reader emits no authority, annotations, bitcode or admission decision. |

</details>

## Compiler: sections

Preserve source code sections through compiler output for the ordinary image link. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| capture-features.sh | [tools/componentizer/sections/capture-features.sh](../tools/componentizer/sections/capture-features.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/sections/commands.json](../tools/componentizer/sections/commands.json) | Register the sections operations of the shared compiler command. |
| guest_features.bpf.c | [tools/componentizer/sections/guest_features.bpf.c](../tools/componentizer/sections/guest_features.bpf.c) | Implement guest features BPF in sections. |
| guest_features.c | [tools/componentizer/sections/guest_features.c](../tools/componentizer/sections/guest_features.c) | Implement guest features in sections. |
| pass.cpp | [tools/componentizer/sections/pass.cpp](../tools/componentizer/sections/pass.cpp) | Interpret x86 metadata-only sections before the instruction lifter runs. |
| test.py | [tools/componentizer/sections/test.py](../tools/componentizer/sections/test.py) | Differential test for the section-convention pass (U). |
| test_alternative.py | [tools/componentizer/sections/test_alternative.py](../tools/componentizer/sections/test_alternative.py) | Exercise x86 alt_instr feature and inverted-feature selection natively. |

</details>

## Compiler: tests

Exercise the shared compiler driver, passes and their real KVM controls. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/tests/README.md](../tools/componentizer/tests/README.md) | Documentation: Compiler controls |
| test_guest.py | [tools/componentizer/tests/callx/test_guest.py](../tools/componentizer/tests/callx/test_guest.py) | Compile ordinary indirect calls and execute their field prototypes in KVM. |
| check_driver_commands.py | [tools/componentizer/tests/check_driver_commands.py](../tools/componentizer/tests/check_driver_commands.py) | Compare old CLI help and shell compiler arguments with the shared driver. |
| compare_driver.py | [tools/componentizer/tests/compare_driver.py](../tools/componentizer/tests/compare_driver.py) | Compare a retained pre-move frontend with the compiler library and driver. |
| default_scope_entry.cpp | [tools/componentizer/tests/default_scope_entry.cpp](../tools/componentizer/tests/default_scope_entry.cpp) | Test input for tests: default scope entry. |
| field_native_entry.cpp | [tools/componentizer/tests/field_native_entry.cpp](../tools/componentizer/tests/field_native_entry.cpp) | Test input for tests: field native entry. |
| driver.cpp | [tools/componentizer/tests/frames/driver.cpp](../tools/componentizer/tests/frames/driver.cpp) | Implement driver in frames. |
| program.c | [tools/componentizer/tests/frames/program.c](../tools/componentizer/tests/frames/program.c) | Implement program in frames. |
| test_guest.py | [tools/componentizer/tests/frames/test_guest.py](../tools/componentizer/tests/frames/test_guest.py) | Execute native-stack frames and retain precision and budget refusals. |
| AggregateMakefile | [tools/componentizer/tests/native_abi/AggregateMakefile](../tools/componentizer/tests/native_abi/AggregateMakefile) | Implement AggregateMakefile in native abi. |
| CountMakefile | [tools/componentizer/tests/native_abi/CountMakefile](../tools/componentizer/tests/native_abi/CountMakefile) | Implement CountMakefile in native abi. |
| Makefile | [tools/componentizer/tests/native_abi/Makefile](../tools/componentizer/tests/native_abi/Makefile) | Build native abi fixtures. |
| NativeRecordMakefile | [tools/componentizer/tests/native_abi/NativeRecordMakefile](../tools/componentizer/tests/native_abi/NativeRecordMakefile) | Implement NativeRecordMakefile in native abi. |
| PointerMakefile | [tools/componentizer/tests/native_abi/PointerMakefile](../tools/componentizer/tests/native_abi/PointerMakefile) | Implement PointerMakefile in native abi. |
| RecordPointerMakefile | [tools/componentizer/tests/native_abi/RecordPointerMakefile](../tools/componentizer/tests/native_abi/RecordPointerMakefile) | Implement RecordPointerMakefile in native abi. |
| RecordResultMakefile | [tools/componentizer/tests/native_abi/RecordResultMakefile](../tools/componentizer/tests/native_abi/RecordResultMakefile) | Implement RecordResultMakefile in native abi. |
| ScalarMakefile | [tools/componentizer/tests/native_abi/ScalarMakefile](../tools/componentizer/tests/native_abi/ScalarMakefile) | Implement ScalarMakefile in native abi. |
| StackMakefile | [tools/componentizer/tests/native_abi/StackMakefile](../tools/componentizer/tests/native_abi/StackMakefile) | Implement StackMakefile in native abi. |
| aggregate_calls.h | [tools/componentizer/tests/native_abi/aggregate_calls.h](../tools/componentizer/tests/native_abi/aggregate_calls.h) | Shared aggregate calls definitions for native abi. |
| aggregate_driver.cpp | [tools/componentizer/tests/native_abi/aggregate_driver.cpp](../tools/componentizer/tests/native_abi/aggregate_driver.cpp) | Implement aggregate driver in native abi. |
| aggregate_module.c | [tools/componentizer/tests/native_abi/aggregate_module.c](../tools/componentizer/tests/native_abi/aggregate_module.c) | Implement aggregate module in native abi. |
| aggregate_program.c | [tools/componentizer/tests/native_abi/aggregate_program.c](../tools/componentizer/tests/native_abi/aggregate_program.c) | Implement aggregate program in native abi. |
| count_calls.h | [tools/componentizer/tests/native_abi/count_calls.h](../tools/componentizer/tests/native_abi/count_calls.h) | Shared count calls definitions for native abi. |
| count_driver.cpp | [tools/componentizer/tests/native_abi/count_driver.cpp](../tools/componentizer/tests/native_abi/count_driver.cpp) | Implement count driver in native abi. |
| count_module.c | [tools/componentizer/tests/native_abi/count_module.c](../tools/componentizer/tests/native_abi/count_module.c) | Implement count module in native abi. |
| count_program.c | [tools/componentizer/tests/native_abi/count_program.c](../tools/componentizer/tests/native_abi/count_program.c) | Implement count program in native abi. |
| driver.cpp | [tools/componentizer/tests/native_abi/driver.cpp](../tools/componentizer/tests/native_abi/driver.cpp) | Implement driver in native abi. |
| module.c | [tools/componentizer/tests/native_abi/module.c](../tools/componentizer/tests/native_abi/module.c) | Implement module in native abi. |
| native_record.h | [tools/componentizer/tests/native_abi/native_record.h](../tools/componentizer/tests/native_abi/native_record.h) | Shared native record definitions for native abi. |
| native_record_driver.cpp | [tools/componentizer/tests/native_abi/native_record_driver.cpp](../tools/componentizer/tests/native_abi/native_record_driver.cpp) | Implement native record driver in native abi. |
| native_record_module.c | [tools/componentizer/tests/native_abi/native_record_module.c](../tools/componentizer/tests/native_abi/native_record_module.c) | Implement native record module in native abi. |
| native_record_program.c | [tools/componentizer/tests/native_abi/native_record_program.c](../tools/componentizer/tests/native_abi/native_record_program.c) | Implement native record program in native abi. |
| pointer_calls.h | [tools/componentizer/tests/native_abi/pointer_calls.h](../tools/componentizer/tests/native_abi/pointer_calls.h) | Shared pointer calls definitions for native abi. |
| pointer_driver.cpp | [tools/componentizer/tests/native_abi/pointer_driver.cpp](../tools/componentizer/tests/native_abi/pointer_driver.cpp) | Implement pointer driver in native abi. |
| pointer_module.c | [tools/componentizer/tests/native_abi/pointer_module.c](../tools/componentizer/tests/native_abi/pointer_module.c) | Implement pointer module in native abi. |
| pointer_program.c | [tools/componentizer/tests/native_abi/pointer_program.c](../tools/componentizer/tests/native_abi/pointer_program.c) | Implement pointer program in native abi. |
| program.c | [tools/componentizer/tests/native_abi/program.c](../tools/componentizer/tests/native_abi/program.c) | Implement program in native abi. |
| record_pointer.h | [tools/componentizer/tests/native_abi/record_pointer.h](../tools/componentizer/tests/native_abi/record_pointer.h) | Shared record pointer definitions for native abi. |
| record_pointer_driver.cpp | [tools/componentizer/tests/native_abi/record_pointer_driver.cpp](../tools/componentizer/tests/native_abi/record_pointer_driver.cpp) | Implement record pointer driver in native abi. |
| record_pointer_module.c | [tools/componentizer/tests/native_abi/record_pointer_module.c](../tools/componentizer/tests/native_abi/record_pointer_module.c) | Implement record pointer module in native abi. |
| record_pointer_program.c | [tools/componentizer/tests/native_abi/record_pointer_program.c](../tools/componentizer/tests/native_abi/record_pointer_program.c) | Implement record pointer program in native abi. |
| record_result.h | [tools/componentizer/tests/native_abi/record_result.h](../tools/componentizer/tests/native_abi/record_result.h) | Shared record result definitions for native abi. |
| record_result_driver.cpp | [tools/componentizer/tests/native_abi/record_result_driver.cpp](../tools/componentizer/tests/native_abi/record_result_driver.cpp) | Implement record result driver in native abi. |
| record_result_module.c | [tools/componentizer/tests/native_abi/record_result_module.c](../tools/componentizer/tests/native_abi/record_result_module.c) | Implement record result module in native abi. |
| record_result_program.c | [tools/componentizer/tests/native_abi/record_result_program.c](../tools/componentizer/tests/native_abi/record_result_program.c) | Implement record result program in native abi. |
| scalar_calls.h | [tools/componentizer/tests/native_abi/scalar_calls.h](../tools/componentizer/tests/native_abi/scalar_calls.h) | Shared scalar calls definitions for native abi. |
| scalar_driver.cpp | [tools/componentizer/tests/native_abi/scalar_driver.cpp](../tools/componentizer/tests/native_abi/scalar_driver.cpp) | Implement scalar driver in native abi. |
| scalar_module.c | [tools/componentizer/tests/native_abi/scalar_module.c](../tools/componentizer/tests/native_abi/scalar_module.c) | Implement scalar module in native abi. |
| scalar_program.c | [tools/componentizer/tests/native_abi/scalar_program.c](../tools/componentizer/tests/native_abi/scalar_program.c) | Implement scalar program in native abi. |
| stack.c | [tools/componentizer/tests/native_abi/stack.c](../tools/componentizer/tests/native_abi/stack.c) | Implement stack in native abi. |
| stack_controls.h | [tools/componentizer/tests/native_abi/stack_controls.h](../tools/componentizer/tests/native_abi/stack_controls.h) | Shared stack controls definitions for native abi. |
| stack_driver.cpp | [tools/componentizer/tests/native_abi/stack_driver.cpp](../tools/componentizer/tests/native_abi/stack_driver.cpp) | Implement stack driver in native abi. |
| stack_link.c | [tools/componentizer/tests/native_abi/stack_link.c](../tools/componentizer/tests/native_abi/stack_link.c) | Implement stack link in native abi. |
| stack_link_driver.cpp | [tools/componentizer/tests/native_abi/stack_link_driver.cpp](../tools/componentizer/tests/native_abi/stack_link_driver.cpp) | Implement stack link driver in native abi. |
| stack_module.c | [tools/componentizer/tests/native_abi/stack_module.c](../tools/componentizer/tests/native_abi/stack_module.c) | Separate native bodies make an unchanged/fallback entry observable. |
| stack_types.h | [tools/componentizer/tests/native_abi/stack_types.h](../tools/componentizer/tests/native_abi/stack_types.h) | Shared stack types definitions for native abi. |
| test_aggregate_guest.py | [tools/componentizer/tests/native_abi/test_aggregate_guest.py](../tools/componentizer/tests/native_abi/test_aggregate_guest.py) | Execute aggregate stack arguments through native kfunc and callx calls. |
| test_count_guest.py | [tools/componentizer/tests/native_abi/test_count_guest.py](../tools/componentizer/tests/native_abi/test_count_guest.py) | Execute count stack arguments through native kfunc and callx calls. |
| test_guest.py | [tools/componentizer/tests/native_abi/test_guest.py](../tools/componentizer/tests/native_abi/test_guest.py) | Execute the sixth native argument across compiled, kfunc and field calls. |
| test_native_record_guest.py | [tools/componentizer/tests/native_abi/test_native_record_guest.py](../tools/componentizer/tests/native_abi/test_native_record_guest.py) | Execute prototype-typed native record results through kfuncs and callx in KVM. |
| test_pointer_guest.py | [tools/componentizer/tests/native_abi/test_pointer_guest.py](../tools/componentizer/tests/native_abi/test_pointer_guest.py) | Execute pointer stack arguments through native kfunc and callx calls. |
| test_record_pointer_guest.py | [tools/componentizer/tests/native_abi/test_record_pointer_guest.py](../tools/componentizer/tests/native_abi/test_record_pointer_guest.py) | Execute record_pointer stack arguments through native kfunc and callx calls. |
| test_record_result_guest.py | [tools/componentizer/tests/native_abi/test_record_result_guest.py](../tools/componentizer/tests/native_abi/test_record_result_guest.py) | Execute checked pointer fields in native record results in KVM. |
| test_scalar_guest.py | [tools/componentizer/tests/native_abi/test_scalar_guest.py](../tools/componentizer/tests/native_abi/test_scalar_guest.py) | Execute scalar stack arguments through native kfunc and callx calls. |
| test_stack_guest.py | [tools/componentizer/tests/native_abi/test_stack_guest.py](../tools/componentizer/tests/native_abi/test_stack_guest.py) | Execute native stack arguments and hidden result buffers in a real guest. |
| test_stack_link_guest.py | Capture one collected Native ABI fixture and exercise published native C entries through Native/component/callx routes, including variadic MEMORY arguments/results and unchanged rejection controls. | Exercise published native C entries through native callers, independent component imports and typed callx, with argument/result rejection controls. |
| types.h | [tools/componentizer/tests/native_abi/types.h](../tools/componentizer/tests/native_abi/types.h) | Shared types definitions for native abi. |
| owned_native_entry.cpp | [tools/componentizer/tests/owned_native_entry.cpp](../tools/componentizer/tests/owned_native_entry.cpp) | Test input for tests: owned native entry. |
| driver.cpp | [tools/componentizer/tests/percpu/driver.cpp](../tools/componentizer/tests/percpu/driver.cpp) | Implement driver in percpu. |
| program.c | [tools/componentizer/tests/percpu/program.c](../tools/componentizer/tests/percpu/program.c) | Implement program in percpu. |
| test_guest.py | [tools/componentizer/tests/percpu/test_guest.py](../tools/componentizer/tests/percpu/test_guest.py) | Execute the production per-CPU lowering on each of four guest CPUs. |
| README.md | [tools/componentizer/tests/protocol_loops/README.md](../tools/componentizer/tests/protocol_loops/README.md) | Documentation: Protocol loops |
| driver.c | [tools/componentizer/tests/protocol_loops/driver.c](../tools/componentizer/tests/protocol_loops/driver.c) | Implement driver in protocol loops. |
| observe.h | [tools/componentizer/tests/protocol_loops/observe.h](../tools/componentizer/tests/protocol_loops/observe.h) | Shared observe definitions for protocol loops. |
| program.c | [tools/componentizer/tests/protocol_loops/program.c](../tools/componentizer/tests/protocol_loops/program.c) | Implement program in protocol loops. |
| test_guest.py | [tools/componentizer/tests/protocol_loops/test_guest.py](../tools/componentizer/tests/protocol_loops/test_guest.py) | Paired KVM diagnostics for the proposed generic protocol-loop contract. |
| replay_driver.py | [tools/componentizer/tests/replay_driver.py](../tools/componentizer/tests/replay_driver.py) | Replay the final compiler stage on retained frozen-name inputs, host only. |
| test_abi_debug.py | [tools/componentizer/tests/test_abi_debug.py](../tools/componentizer/tests/test_abi_debug.py) | Check abi debug in tests. |
| test_abi_debug_ir.cpp | [tools/componentizer/tests/test_abi_debug_ir.cpp](../tools/componentizer/tests/test_abi_debug_ir.cpp) | Check abi debug ir in tests. |
| test_abi_frame_types.py | [tools/componentizer/tests/test_abi_frame_types.py](../tools/componentizer/tests/test_abi_frame_types.py) | Read-only BTF parsing shared by compiler host tests. |
| test_argument_field_publication.py | [tools/componentizer/tests/test_argument_field_publication.py](../tools/componentizer/tests/test_argument_field_publication.py) | Check argument field publication in tests. |
| test_argument_field_publication_callers.cpp | [tools/componentizer/tests/test_argument_field_publication_callers.cpp](../tools/componentizer/tests/test_argument_field_publication_callers.cpp) | Check argument field publication callers in tests. |
| test_binding_domains.py | [tools/componentizer/tests/test_binding_domains.py](../tools/componentizer/tests/test_binding_domains.py) | Binding cuts must distinguish asynchronous object dispatch from direct bypass. |
| test_bounded_readonly_arguments.py | [tools/componentizer/tests/test_bounded_readonly_arguments.py](../tools/componentizer/tests/test_bounded_readonly_arguments.py) | Original finite index ranges describe checked read-only argument regions. |
| test_btf_array_layout.cpp | [tools/componentizer/tests/test_btf_array_layout.cpp](../tools/componentizer/tests/test_btf_array_layout.cpp) | Check btf array layout in tests. |
| test_btf_definition_parameters.py | [tools/componentizer/tests/test_btf_definition_parameters.py](../tools/componentizer/tests/test_btf_definition_parameters.py) | Native input descriptions survive unused-return elimination and WK naming. |
| test_btf_duplicate_primitives.cpp | [tools/componentizer/tests/test_btf_duplicate_primitives.cpp](../tools/componentizer/tests/test_btf_duplicate_primitives.cpp) | Check btf duplicate primitives in tests. |
| test_btf_forward_enums.py | [tools/componentizer/tests/test_btf_forward_enums.py](../tools/componentizer/tests/test_btf_forward_enums.py) | Incomplete enum metadata must use an unambiguous matching-image definition. |
| test_btf_kfunc_marker.py | [tools/componentizer/tests/test_btf_kfunc_marker.py](../tools/componentizer/tests/test_btf_kfunc_marker.py) | Check btf kfunc marker in tests. |
| test_btf_koperation_readers.py | [tools/componentizer/tests/test_btf_koperation_readers.py](../tools/componentizer/tests/test_btf_koperation_readers.py) | Check btf koperation readers in tests. |
| test_btf_readonly_memory.py | [tools/componentizer/tests/test_btf_readonly_memory.py](../tools/componentizer/tests/test_btf_readonly_memory.py) | Check btf readonly memory in tests. |
| test_btf_readonly_records.py | [tools/componentizer/tests/test_btf_readonly_records.py](../tools/componentizer/tests/test_btf_readonly_records.py) | Check btf readonly records in tests. |
| test_btf_renamed_functions.py | [tools/componentizer/tests/test_btf_renamed_functions.py](../tools/componentizer/tests/test_btf_renamed_functions.py) | Generic memory contracts survive LLVM symbol renaming; native identities stay exact. |
| test_btf_source_records.py | [tools/componentizer/tests/test_btf_source_records.py](../tools/componentizer/tests/test_btf_source_records.py) | Check btf source records in tests. |
| test_btf_storage.cpp | [tools/componentizer/tests/test_btf_storage.cpp](../tools/componentizer/tests/test_btf_storage.cpp) | Check btf storage in tests. |
| test_btf_storage.py | [tools/componentizer/tests/test_btf_storage.py](../tools/componentizer/tests/test_btf_storage.py) | Check btf storage in tests. |
| test_btf_storage_arrays.cpp | [tools/componentizer/tests/test_btf_storage_arrays.cpp](../tools/componentizer/tests/test_btf_storage_arrays.cpp) | Check btf storage arrays in tests. |
| test_btf_storage_tails.cpp | [tools/componentizer/tests/test_btf_storage_tails.cpp](../tools/componentizer/tests/test_btf_storage_tails.cpp) | Check btf storage tails in tests. |
| test_btf_storage_tails.py | [tools/componentizer/tests/test_btf_storage_tails.py](../tools/componentizer/tests/test_btf_storage_tails.py) | Compare complete native union layouts and keep pointer tails refused. |
| test_btf_type_ir.cpp | [tools/componentizer/tests/test_btf_type_ir.cpp](../tools/componentizer/tests/test_btf_type_ir.cpp) | Check btf type ir in tests. |
| test_btf_types.py | [tools/componentizer/tests/test_btf_types.py](../tools/componentizer/tests/test_btf_types.py) | Check btf types in tests. |
| test_btf_unobserved_arguments.py | [tools/componentizer/tests/test_btf_unobserved_arguments.py](../tools/componentizer/tests/test_btf_unobserved_arguments.py) | Check btf unobserved arguments in tests. |
| test_btf_unobserved_pointees.py | [tools/componentizer/tests/test_btf_unobserved_pointees.py](../tools/componentizer/tests/test_btf_unobserved_pointees.py) | Check btf unobserved pointees in tests. |
| test_driver.py | [tools/componentizer/tests/test_driver.py](../tools/componentizer/tests/test_driver.py) | Exercise command routing with real argument parsing and report generation. |
| test_driver_snapshot.py | [tools/componentizer/tests/test_driver_snapshot.py](../tools/componentizer/tests/test_driver_snapshot.py) | Source bundles retain command dispatch without changing compiler inputs. |
| test_elf_types.py | [tools/componentizer/tests/test_elf_types.py](../tools/componentizer/tests/test_elf_types.py) | Read-only ELF/BTF inspection for compiler regression tests. |
| test_fragment_unused_parameters.py | [tools/componentizer/tests/test_fragment_unused_parameters.py](../tools/componentizer/tests/test_fragment_unused_parameters.py) | Check fragment unused parameters in tests. |
| test_global_fragment_debug.py | [tools/componentizer/tests/test_global_fragment_debug.py](../tools/componentizer/tests/test_global_fragment_debug.py) | Check source-field global BTF against actual storage and executable bytes. |
| test_global_publication_arguments.py | [tools/componentizer/tests/test_global_publication_arguments.py](../tools/componentizer/tests/test_global_publication_arguments.py) | Native pointer publication adds checked input requirements, never value facts. |
| test_halving_loop_bounds.py | [tools/componentizer/tests/test_halving_loop_bounds.py](../tools/componentizer/tests/test_halving_loop_bounds.py) | Retain source loop predicates and native boundary semantics without extra guards. |
| test_implicit_integer_results.py | [tools/componentizer/tests/test_implicit_integer_results.py](../tools/componentizer/tests/test_implicit_integer_results.py) | Check recovered hidden integer-result slots and numeric read observations. |
| test_implicit_result_ir.cpp | [tools/componentizer/tests/test_implicit_result_ir.cpp](../tools/componentizer/tests/test_implicit_result_ir.cpp) | Check implicit result ir in tests. |
| test_koperation_types.cpp | [tools/componentizer/tests/test_koperation_types.cpp](../tools/componentizer/tests/test_koperation_types.cpp) | Check koperation types in tests. |
| test_koperation_types.py | [tools/componentizer/tests/test_koperation_types.py](../tools/componentizer/tests/test_koperation_types.py) | Check koperation types in tests. |
| test_operations_owners.py | [tools/componentizer/tests/test_operations_owners.py](../tools/componentizer/tests/test_operations_owners.py) | Shared table entry binding covers only the table's closed caller graph. |
| test_operations_tables.py | [tools/componentizer/tests/test_operations_tables.py](../tools/componentizer/tests/test_operations_tables.py) | Copying operations must preserve native table equality and ordering. |
| test_pointer_publication_arguments.cpp | [tools/componentizer/tests/test_pointer_publication_arguments.cpp](../tools/componentizer/tests/test_pointer_publication_arguments.cpp) | Check pointer publication arguments in tests. |
| test_pointer_result_abi.py | [tools/componentizer/tests/test_pointer_result_abi.py](../tools/componentizer/tests/test_pointer_result_abi.py) | Check pointer result abi in tests. |
| test_pruned_integer_result.py | [tools/componentizer/tests/test_pruned_integer_result.py](../tools/componentizer/tests/test_pruned_integer_result.py) | Check physical result metadata after LLVM prunes integer record returns. |
| test_publication_callers.cpp | [tools/componentizer/tests/test_publication_callers.cpp](../tools/componentizer/tests/test_publication_callers.cpp) | Check publication callers in tests. |
| test_readonly_profile_fixedpoint.py | [tools/componentizer/tests/test_readonly_profile_fixedpoint.py](../tools/componentizer/tests/test_readonly_profile_fixedpoint.py) | Whole-image caller facts and scalar byte profiles settle in one emission. |
| test_required_object_inputs.py | [tools/componentizer/tests/test_required_object_inputs.py](../tools/componentizer/tests/test_required_object_inputs.py) | Check required object inputs in tests. |
| test_scalar_register_records.py | [tools/componentizer/tests/test_scalar_register_records.py](../tools/componentizer/tests/test_scalar_register_records.py) | Check scalar register records in tests. |
| test_shift_threshold_bounds.py | [tools/componentizer/tests/test_shift_threshold_bounds.py](../tools/componentizer/tests/test_shift_threshold_bounds.py) | Logical shifts terminate at unsigned thresholds; retain every source effect. |
| test_source_return_types.py | [tools/componentizer/tests/test_source_return_types.py](../tools/componentizer/tests/test_source_return_types.py) | Caller-owned return views keep caller debug frames after ordinary inlining. |
| test_stored_pointer_arrays.cpp | [tools/componentizer/tests/test_stored_pointer_arrays.cpp](../tools/componentizer/tests/test_stored_pointer_arrays.cpp) | Check stored pointer arrays in tests. |
| test_stored_pointer_arrays.py | [tools/componentizer/tests/test_stored_pointer_arrays.py](../tools/componentizer/tests/test_stored_pointer_arrays.py) | Stored pointer arrays retain nominal targets and independent access checks. |
| test_undefined_scalar_calls.py | [tools/componentizer/tests/test_undefined_scalar_calls.py](../tools/componentizer/tests/test_undefined_scalar_calls.py) | An unused integer ABI operand still needs a scalar at a BPF call. |
| README.md | [tools/componentizer/tests/type_authority/README.md](../tools/componentizer/tests/type_authority/README.md) | Documentation: Type-level write authority |
| driver.cpp | [tools/componentizer/tests/type_authority/driver.cpp](../tools/componentizer/tests/type_authority/driver.cpp) | Load-only comparison of exact-field and source-type authority. No program in this diagnostic is attached, test-run or published. |
| program.c | [tools/componentizer/tests/type_authority/program.c](../tools/componentizer/tests/type_authority/program.c) | Implement program in type authority. |
| test_guest.py | [tools/componentizer/tests/type_authority/test_guest.py](../tools/componentizer/tests/type_authority/test_guest.py) | Load-only KVM controls for source-type write authority; no kernel patch. |

</details>

## Compiler: whole_kernel

Prepare configured source units and compiler inputs; shared image and evaluation tools consume these outputs. The table includes the implementation, its build recipes and focused controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/componentizer/whole_kernel/README.md](../tools/componentizer/whole_kernel/README.md) | Documentation: Source function units and closures |
| assembly_declarations.h | [tools/componentizer/whole_kernel/assembly_declarations.h](../tools/componentizer/whole_kernel/assembly_declarations.h) | Shared assembly declarations definitions for whole kernel. |
| audit_call_abi.py | [tools/componentizer/whole_kernel/audit_call_abi.py](../tools/componentizer/whole_kernel/audit_call_abi.py) | Classify first BPF call-ABI codegen failures in a whole-kernel census. |
| audit_externs.py | [tools/componentizer/whole_kernel/audit_externs.py](../tools/componentizer/whole_kernel/audit_externs.py) | Classify libbpf's missing extern BTF symbols against the matching LTO IR. |
| audit_invalid_access.py | [tools/componentizer/whole_kernel/audit_invalid_access.py](../tools/componentizer/whole_kernel/audit_invalid_access.py) | Extract the failing register state from verifier invalid-access rows. |
| audit_unknown_opcodes.py | [tools/componentizer/whole_kernel/audit_unknown_opcodes.py](../tools/componentizer/whole_kernel/audit_unknown_opcodes.py) | Match first unknown-opcode failures to the saved whole-kernel guest logs. |
| batch_driver.cpp | [tools/componentizer/whole_kernel/batch_driver.cpp](../tools/componentizer/whole_kernel/batch_driver.cpp) | Expose original C function roots with their BTF prototypes; select required sleepable contexts through the shared native-context computation and retain recorded sections, with diagnostic entry construction separate. |
| batch_load.cpp | [tools/componentizer/whole_kernel/batch_load.cpp](../tools/componentizer/whole_kernel/batch_load.cpp) | Measurement loader: libbpf and the guest's unmodified BPF_PROG_LOAD path. |
| batch_units.cpp | [tools/componentizer/whole_kernel/batch_units.cpp](../tools/componentizer/whole_kernel/batch_units.cpp) | Stream lazy units and map callable aliases; project private root parameter ABIs before export, and share validated immutable type graphs while preserving source contracts and deterministic unit bytes. |
| bit_count_driver.cpp | [tools/componentizer/whole_kernel/bit_count_driver.cpp](../tools/componentizer/whole_kernel/bit_count_driver.cpp) | Implement bit count driver in whole kernel. |
| bit_count_fixture.c | [tools/componentizer/whole_kernel/bit_count_fixture.c](../tools/componentizer/whole_kernel/bit_count_fixture.c) | Native/BPF bit-count fixture with typed volatile global state for extraction and execution controls. |
| bit_count_fixture.h | [tools/componentizer/whole_kernel/bit_count_fixture.h](../tools/componentizer/whole_kernel/bit_count_fixture.h) | Test input for whole kernel: bit count fixture. |
| bit_count_program.c | [tools/componentizer/whole_kernel/bit_count_program.c](../tools/componentizer/whole_kernel/bit_count_program.c) | Implement bit count program in whole kernel. |
| bpf_codegen.cpp | [tools/componentizer/whole_kernel/bpf_codegen.cpp](../tools/componentizer/whole_kernel/bpf_codegen.cpp) | Emit through the modified upstream LLVM BPF target; bind target-image KOperations and request compiler-owned constant-pool metadata. |
| bpf_spill_layout.h | [tools/componentizer/whole_kernel/bpf_spill_layout.h](../tools/componentizer/whole_kernel/bpf_spill_layout.h) | Pack isolated four-byte BPF scalar spills after wide frame objects. |
| btf_function_names.h | [tools/componentizer/whole_kernel/btf_function_names.h](../tools/componentizer/whole_kernel/btf_function_names.h) | Measurement names distinguish LTO functions whose source debug names collide. |
| build-native-backend.sh | [tools/componentizer/whole_kernel/build-native-backend.sh](../tools/componentizer/whole_kernel/build-native-backend.sh) | Build and atomically publish the modified upstream LLVM BPF target while preserving hardlinked retained profiles. |
| build-native-linkage.sh | [tools/componentizer/whole_kernel/build-native-linkage.sh](../tools/componentizer/whole_kernel/build-native-linkage.sh) | Sourced by tools/compiler.py. |
| build-native-targets.sh | [tools/componentizer/whole_kernel/build-native-targets.sh](../tools/componentizer/whole_kernel/build-native-targets.sh) | Sourced by tools/compiler.py. |
| build-source-image.sh | [tools/componentizer/whole_kernel/build-source-image.sh](../tools/componentizer/whole_kernel/build-source-image.sh) | Sourced by tools/compiler.py. Save the native image and its own full-LTO IR. |
| build-trusted-component.sh | [tools/componentizer/whole_kernel/build-trusted-component.sh](../tools/componentizer/whole_kernel/build-trusted-component.sh) | Sourced by tools/compiler.py. |
| build.sh | [tools/componentizer/whole_kernel/build.sh](../tools/componentizer/whole_kernel/build.sh) | Sourced by tools/compiler.py; arguments and $0 retain the original recipe. |
| commands.json | [tools/componentizer/whole_kernel/commands.json](../tools/componentizer/whole_kernel/commands.json) | Register the whole kernel operations of the shared compiler command. |
| compile_source.py | [tools/componentizer/whole_kernel/compile_source.py](../tools/componentizer/whole_kernel/compile_source.py) | Compile streamed function units with CPU process workers; continue independent modules after an extractor exit while preserving the first failure and incomplete status; cache complete splits and terminal outcomes, retain durable source bytes, and record job memory/wall time. |
| compiled_calls.cpp | [tools/componentizer/whole_kernel/compiled_calls.cpp](../tools/componentizer/whole_kernel/compiled_calls.cpp) | Retain direct-call and hardware-event dependencies introduced by compilation. |
| component_rebuild_inventory.cpp | [tools/componentizer/whole_kernel/component_rebuild_inventory.cpp](../tools/componentizer/whole_kernel/component_rebuild_inventory.cpp) | Select a whole-image source class for rebuilding retained component outputs. |
| default_scope.h | [tools/componentizer/whole_kernel/default_scope.h](../tools/componentizer/whole_kernel/default_scope.h) | Shared default scope definitions for whole kernel. |
| enum_btf_test.cpp | [tools/componentizer/whole_kernel/enum_btf_test.cpp](../tools/componentizer/whole_kernel/enum_btf_test.cpp) | Implement enum btf test in whole kernel. |
| extern_use_audit.cpp | [tools/componentizer/whole_kernel/extern_use_audit.cpp](../tools/componentizer/whole_kernel/extern_use_audit.cpp) | Classify first missing BTF symbols by their exact linked-IR uses. |
| field_ranges.h | [tools/componentizer/whole_kernel/field_ranges.h](../tools/componentizer/whole_kernel/field_ranges.h) | Shared field ranges definitions for whole kernel. |
| fixed_writer_addresses.h | [tools/componentizer/whole_kernel/fixed_writer_addresses.h](../tools/componentizer/whole_kernel/fixed_writer_addresses.h) | Shared fixed writer addresses definitions for whole kernel. |
| frame_probe.c | [tools/componentizer/whole_kernel/frame_probe.c](../tools/componentizer/whole_kernel/frame_probe.c) | Implement frame probe in whole kernel. |
| frame_probe.h | [tools/componentizer/whole_kernel/frame_probe.h](../tools/componentizer/whole_kernel/frame_probe.h) | Shared frame probe definitions for whole kernel. |
| frame_probe_driver.cpp | [tools/componentizer/whole_kernel/frame_probe_driver.cpp](../tools/componentizer/whole_kernel/frame_probe_driver.cpp) | Implement frame probe driver in whole kernel. |
| global_ref_audit.cpp | [tools/componentizer/whole_kernel/global_ref_audit.cpp](../tools/componentizer/whole_kernel/global_ref_audit.cpp) | Find how a function uses a global whose initializer references a callback. |
| global_writes.h | [tools/componentizer/whole_kernel/global_writes.h](../tools/componentizer/whole_kernel/global_writes.h) | Shared global writes definitions for whole kernel. |
| expected-ids.tsv | [tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv](../tools/componentizer/whole_kernel/koperation-inputs-fixture/expected-ids.tsv) | Input table for koperation inputs fixture: expected ids. |
| btf-bindings.tsv | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/btf-bindings.tsv) | Input table for recorded: btf bindings. |
| intrinsic-opcodes.tsv | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/intrinsic-opcodes.tsv](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/intrinsic-opcodes.tsv) | Input table for recorded: intrinsic opcodes. |
| koperation_atomic32.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic32.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic32.generated.h) | Generated koperation atomic32 definitions consumed by compiler controls; not a second source implementation. |
| koperation_atomic64.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_atomic64.generated.h) | Generated koperation atomic64 definitions consumed by compiler controls; not a second source implementation. |
| koperation_bit64.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_bit64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_bit64.generated.h) | Generated koperation bit64 definitions consumed by compiler controls; not a second source implementation. |
| koperation_cmp_mask.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_cmp_mask.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_cmp_mask.generated.h) | Generated koperation cmp mask definitions consumed by compiler controls; not a second source implementation. |
| koperation_compiler_barrier.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_compiler_barrier.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_compiler_barrier.generated.h) | Generated koperation compiler barrier definitions consumed by compiler controls; not a second source implementation. |
| koperation_current_task.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_current_task.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_current_task.generated.h) | Generated koperation current task definitions consumed by compiler controls; not a second source implementation. |
| koperation_load32.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_load32.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_load32.generated.h) | Generated koperation load32 definitions consumed by compiler controls; not a second source implementation. |
| koperation_opcode.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_opcode.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_opcode.generated.h) | Generated koperation opcode definitions consumed by compiler controls; not a second source implementation. |
| koperation_tzcnt64.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_tzcnt64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_tzcnt64.generated.h) | Generated koperation tzcnt64 definitions consumed by compiler controls; not a second source implementation. |
| koperation_xadd64.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_xadd64.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/koperation_xadd64.generated.h) | Generated koperation xadd64 definitions consumed by compiler controls; not a second source implementation. |
| opcode-manifest.tsv | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/opcode-manifest.tsv) | Input table for recorded: opcode manifest. |
| pointer-tag-manifest.json | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/pointer-tag-manifest.json](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/pointer-tag-manifest.json) | Configuration or test inputs for recorded: pointer tag manifest. |
| pointer_tag.generated.h | [tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/pointer_tag.generated.h](../tools/componentizer/whole_kernel/koperation-inputs-fixture/recorded/pointer_tag.generated.h) | Generated pointer tag definitions consumed by compiler controls; not a second source implementation. |
| CMakeLists.txt | [tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt](../tools/componentizer/whole_kernel/llvm_bpf/CMakeLists.txt) | Input table for llvm bpf: CMakeLists. |
| README.md | [tools/componentizer/whole_kernel/llvm_bpf/README.md](../tools/componentizer/whole_kernel/llvm_bpf/README.md) | Documentation: README |
| backend-errors.patch | [tools/componentizer/whole_kernel/llvm_bpf/backend-errors.patch](../tools/componentizer/whole_kernel/llvm_bpf/backend-errors.patch) | Emit residual native frame/return-address intrinsics from the incoming frame; keep other expected BPF operation rejections as ordinary compiler outcomes with raw diagnostics. |
| constant-pools.patch | [tools/componentizer/whole_kernel/llvm_bpf/constant-pools.patch](../tools/componentizer/whole_kernel/llvm_bpf/constant-pools.patch) | Extend the existing LLVM BTF emitter and target ELF allocation naming for complete compiler-owned constant-pool descriptions and bindings. |
| bit-counts.patch | [tools/componentizer/whole_kernel/llvm_bpf/bit-counts.patch](../tools/componentizer/whole_kernel/llvm_bpf/bit-counts.patch) | Retained upstream patch for bit counts. |
| enum-forward.patch | [tools/componentizer/whole_kernel/llvm_bpf/enum-forward.patch](../tools/componentizer/whole_kernel/llvm_bpf/enum-forward.patch) | Retained upstream patch for enum forward. |
| native-abi.patch | [tools/componentizer/whole_kernel/llvm_bpf/native-abi.patch](../tools/componentizer/whole_kernel/llvm_bpf/native-abi.patch) | Retained upstream patch for native abi. |
| native-call-clobbers.patch | [tools/componentizer/whole_kernel/llvm_bpf/native-call-clobbers.patch](../tools/componentizer/whole_kernel/llvm_bpf/native-call-clobbers.patch) | Retained upstream patch for native call clobbers. |
| native-sequences.patch | [tools/componentizer/whole_kernel/llvm_bpf/native-sequences.patch](../tools/componentizer/whole_kernel/llvm_bpf/native-sequences.patch) | Retained upstream native-sequence transport; shared aligned transfers, legacy high-byte addresses and zero-byte capture liveness preserve native frames; BTF line records follow emitted instruction boundaries. |
| native-varargs.patch | [tools/componentizer/whole_kernel/llvm_bpf/native-varargs.patch](../tools/componentizer/whole_kernel/llvm_bpf/native-varargs.patch) | Retained upstream patch for native varargs. |
| native-word-memory.patch | [tools/componentizer/whole_kernel/llvm_bpf/native-word-memory.patch](../tools/componentizer/whole_kernel/llvm_bpf/native-word-memory.patch) | Retained upstream patch for native word memory. |
| stack-args.patch | [tools/componentizer/whole_kernel/llvm_bpf/stack-args.patch](../tools/componentizer/whole_kernel/llvm_bpf/stack-args.patch) | Retained upstream patch for stack args. |
| unreachable-exit.patch | [tools/componentizer/whole_kernel/llvm_bpf/unreachable-exit.patch](../tools/componentizer/whole_kernel/llvm_bpf/unreachable-exit.patch) | Retained upstream patch for unreachable exit. |
| upstream-files.txt | [tools/componentizer/whole_kernel/llvm_bpf/upstream-files.txt](../tools/componentizer/whole_kernel/llvm_bpf/upstream-files.txt) | Input table for llvm bpf: upstream files. |
| local_recursion.h | [tools/componentizer/whole_kernel/local_recursion.h](../tools/componentizer/whole_kernel/local_recursion.h) | Shared local recursion definitions for whole kernel. |
| lower_cttz.cpp | [tools/componentizer/whole_kernel/lower_cttz.cpp](../tools/componentizer/whole_kernel/lower_cttz.cpp) | Expand LLVM zero counts to integer operations for the BPF v3 backend. |
| lower_memset.cpp | [tools/componentizer/whole_kernel/lower_memset.cpp](../tools/componentizer/whole_kernel/lower_memset.cpp) | Implement lower memset in whole kernel. |
| modules.py | [tools/componentizer/whole_kernel/modules.py](../tools/componentizer/whole_kernel/modules.py) | Recover optimized LLVM IR for every module in an LTO kernel build. |
| native_call_clobber_driver.cpp | [tools/componentizer/whole_kernel/native_call_clobber_driver.cpp](../tools/componentizer/whole_kernel/native_call_clobber_driver.cpp) | Implement native call clobber driver in whole kernel. |
| native_call_clobber_fixture.c | [tools/componentizer/whole_kernel/native_call_clobber_fixture.c](../tools/componentizer/whole_kernel/native_call_clobber_fixture.c) | Test input for whole kernel: native call clobber fixture. |
| native_call_clobber_fixture.h | [tools/componentizer/whole_kernel/native_call_clobber_fixture.h](../tools/componentizer/whole_kernel/native_call_clobber_fixture.h) | Test input for whole kernel: native call clobber fixture. |
| native_context_alignment.h | [tools/componentizer/whole_kernel/native_context_alignment.h](../tools/componentizer/whole_kernel/native_context_alignment.h) | Retain complete ABI slots for exclusive tracing contexts, including sleepable modify-return and session sections; native C function entries retain their own argument alignment. |
| native_linkage_names.cpp | [tools/componentizer/whole_kernel/native_linkage_names.cpp](../tools/componentizer/whole_kernel/native_linkage_names.cpp) | Keep native linkage names and original boot captures for compiled readers. |
| native_record_extent.c | [tools/componentizer/whole_kernel/native_record_extent.c](../tools/componentizer/whole_kernel/native_record_extent.c) | Test inputs use the configured native headers, including generated config. |
| native_record_extent_driver.cpp | [tools/componentizer/whole_kernel/native_record_extent_driver.cpp](../tools/componentizer/whole_kernel/native_record_extent_driver.cpp) | Implement native record extent driver in whole kernel. |
| native_record_extent_program.c | [tools/componentizer/whole_kernel/native_record_extent_program.c](../tools/componentizer/whole_kernel/native_record_extent_program.c) | Implement native record extent program in whole kernel. |
| native_result_inventory.cpp | [tools/componentizer/whole_kernel/native_result_inventory.cpp](../tools/componentizer/whole_kernel/native_result_inventory.cpp) | Compare normalization on retained compiler units without regenerating them. |
| native_scalar_results.h | [tools/componentizer/whole_kernel/native_scalar_results.h](../tools/componentizer/whole_kernel/native_scalar_results.h) | Shared native scalar results definitions for whole kernel. |
| native_sequence_fixture.ll | [tools/componentizer/whole_kernel/native_sequence_fixture.ll](../tools/componentizer/whole_kernel/native_sequence_fixture.ll) | LLVM IR fixture: native_sequence_fixture.ll. |
| native_sequence_inputs.h | [tools/componentizer/whole_kernel/native_sequence_inputs.h](../tools/componentizer/whole_kernel/native_sequence_inputs.h) | Shared native sequence inputs definitions for whole kernel. |
| native_sequence_kvm.py | [tools/componentizer/whole_kernel/native_sequence_kvm.py](../tools/componentizer/whole_kernel/native_sequence_kvm.py) | Compare shared C/LLVM native, trusted JIT and linked AOT bodies through the existing export/object replacement modules; retain the missing-frame JIT rejection control. |
| native_storage_inputs.h | [tools/componentizer/whole_kernel/native_storage_inputs.h](../tools/componentizer/whole_kernel/native_storage_inputs.h) | Shared native storage inputs definitions for whole kernel. |
| native_targets.cpp | [tools/componentizer/whole_kernel/native_targets.cpp](../tools/componentizer/whole_kernel/native_targets.cpp) | Resolve source component entries against the execution image's real BTF. |
| native_va_list_driver.cpp | [tools/componentizer/whole_kernel/native_va_list_driver.cpp](../tools/componentizer/whole_kernel/native_va_list_driver.cpp) | Implement native va list driver in whole kernel. |
| native_va_list_fixture.c | [tools/componentizer/whole_kernel/native_va_list_fixture.c](../tools/componentizer/whole_kernel/native_va_list_fixture.c) | Test input for whole kernel: native va list fixture. |
| native_va_list_fixture.h | [tools/componentizer/whole_kernel/native_va_list_fixture.h](../tools/componentizer/whole_kernel/native_va_list_fixture.h) | Test input for whole kernel: native va list fixture. |
| native_varargs_driver.cpp | [tools/componentizer/whole_kernel/native_varargs_driver.cpp](../tools/componentizer/whole_kernel/native_varargs_driver.cpp) | Implement native varargs driver in whole kernel. |
| native_varargs_fixture.c | [tools/componentizer/whole_kernel/native_varargs_fixture.c](../tools/componentizer/whole_kernel/native_varargs_fixture.c) | Test input for whole kernel: native varargs fixture. |
| native_varargs_fixture.h | [tools/componentizer/whole_kernel/native_varargs_fixture.h](../tools/componentizer/whole_kernel/native_varargs_fixture.h) | Test input for whole kernel: native varargs fixture. |
| null_results.h | [tools/componentizer/whole_kernel/null_results.h](../tools/componentizer/whole_kernel/null_results.h) | Shared null results definitions for whole kernel. |
| owned_types.h | [tools/componentizer/whole_kernel/owned_types.h](../tools/componentizer/whole_kernel/owned_types.h) | Shared owned types definitions for whole kernel. |
| private_parameter_abi.h | [tools/componentizer/whole_kernel/private_parameter_abi.h](../tools/componentizer/whole_kernel/private_parameter_abi.h) | Shared private parameter abi definitions for whole kernel. |
| prune_unit.cpp | [tools/componentizer/whole_kernel/prune_unit.cpp](../tools/componentizer/whole_kernel/prune_unit.cpp) | Remove compiled definitions that become unreachable after lowering. |
| readonly_results.h | [tools/componentizer/whole_kernel/readonly_results.h](../tools/componentizer/whole_kernel/readonly_results.h) | Shared readonly results definitions for whole kernel. |
| record_readonly_results.h | [tools/componentizer/whole_kernel/record_readonly_results.h](../tools/componentizer/whole_kernel/record_readonly_results.h) | Shared record readonly results definitions for whole kernel. |
| refusal_inventory.py | [tools/componentizer/whole_kernel/refusal_inventory.py](../tools/componentizer/whole_kernel/refusal_inventory.py) | Inventory compiler diagnostics against a retained whole-image checkpoint. |
| refusal_replay.cpp | [tools/componentizer/whole_kernel/refusal_replay.cpp](../tools/componentizer/whole_kernel/refusal_replay.cpp) | Compare a pass before/after a refusal deletion on retained whole-image units. This is a compiler diagnostic; it does not load or execute any BPF program. |
| result_codec.cpp | [tools/componentizer/whole_kernel/result_codec.cpp](../tools/componentizer/whole_kernel/result_codec.cpp) | Compress completed experiment records; never changes BPF code or verdicts. |
| scalar_context.h | [tools/componentizer/whole_kernel/scalar_context.h](../tools/componentizer/whole_kernel/scalar_context.h) | Shared scalar context definitions for whole kernel. |
| scalar_test_driver.cpp | [tools/componentizer/whole_kernel/scalar_test_driver.cpp](../tools/componentizer/whole_kernel/scalar_test_driver.cpp) | Signature-based differential driver. Source bodies and storage are cloned; the driver supplies scalar values, unobserved pointers or source-described storage for constant-offset integer and pointer-field reads, and records results. |
| scalar_writer_test_driver.cpp | [tools/componentizer/whole_kernel/scalar_writer_test_driver.cpp](../tools/componentizer/whole_kernel/scalar_writer_test_driver.cpp) | Diagnostic writer driver: clone one real direct-call unit unchanged, supply private source-sized records, and observe scalar fields / within-record link identity. Absolute addresses from independently owned guests are never compared. |
| source_control.cpp | [tools/componentizer/whole_kernel/source_control.cpp](../tools/componentizer/whole_kernel/source_control.cpp) | A late audit cannot recover control erased by LLVM's poison refinement. |
| source_ownership.cpp | [tools/componentizer/whole_kernel/source_ownership.cpp](../tools/componentizer/whole_kernel/source_ownership.cpp) | Read compiled source ownership/checksums and record layouts, including anonymous records and their source locations, without changing bodies. |
| split.cpp | [tools/componentizer/whole_kernel/split.cpp](../tools/componentizer/whole_kernel/split.cpp) | Per-function compilation units, or complete source closures for diagnostics. |
| subprograms.cpp | [tools/componentizer/whole_kernel/subprograms.cpp](../tools/componentizer/whole_kernel/subprograms.cpp) | Run the existing compiler rule, then name measurement BTF functions uniquely. |
| test-function-units.py | [tools/componentizer/whole_kernel/test-function-units.py](../tools/componentizer/whole_kernel/test-function-units.py) | Per-function/source-closure extraction and compiled linking; host only. |
| test_assembly_declarations.py | [tools/componentizer/whole_kernel/test_assembly_declarations.py](../tools/componentizer/whole_kernel/test_assembly_declarations.py) | Scoped host checks for MC-named source prototypes; no admission claim. |
| test_audit_invalid_access.py | [tools/componentizer/whole_kernel/test_audit_invalid_access.py](../tools/componentizer/whole_kernel/test_audit_invalid_access.py) | The saved-verdict report works without the retired census runner. |
| test_batch_selection.py | [tools/componentizer/whole_kernel/test_batch_selection.py](../tools/componentizer/whole_kernel/test_batch_selection.py) | Scoped extraction keeps inventory IDs and composes with range/shard filters. |
| test_bit_count_guest.py | [tools/componentizer/whole_kernel/test_bit_count_guest.py](../tools/componentizer/whole_kernel/test_bit_count_guest.py) | Compare split alias-bearing BPF bit-count inputs and typed globals against native C in KVM; compare assembly/structured-static/per-CPU unit instructions with whole-module output. |
| test_bit_counts.py | [tools/componentizer/whole_kernel/test_bit_counts.py](../tools/componentizer/whole_kernel/test_bit_counts.py) | The upstream BPF target expands every scalar zero-count form. |
| test_bpf_spill_layout.cpp | [tools/componentizer/whole_kernel/test_bpf_spill_layout.cpp](../tools/componentizer/whole_kernel/test_bpf_spill_layout.cpp) | Check bpf spill layout in whole kernel. |
| test_code_dependencies.cpp | [tools/componentizer/whole_kernel/test_code_dependencies.cpp](../tools/componentizer/whole_kernel/test_code_dependencies.cpp) | Check code dependencies in whole kernel. |
| test_compiled_calls.py | [tools/componentizer/whole_kernel/test_compiled_calls.py](../tools/componentizer/whole_kernel/test_compiled_calls.py) | Check compiled calls in whole kernel. |
| test_compiled_scalar_results.cpp | [tools/componentizer/whole_kernel/test_compiled_scalar_results.cpp](../tools/componentizer/whole_kernel/test_compiled_scalar_results.cpp) | Check compiled scalar results in whole kernel. |
| test_component_driver.py | [tools/componentizer/whole_kernel/test_component_driver.py](../tools/componentizer/whole_kernel/test_component_driver.py) | Host controls: one library retains every load root and real direct call. |
| test_cttz.py | [tools/componentizer/whole_kernel/test_cttz.py](../tools/componentizer/whole_kernel/test_cttz.py) | Host controls for late zero-count lowering; not an admission count. |
| test_cttz_instruction.py | [tools/componentizer/whole_kernel/test_cttz_instruction.py](../tools/componentizer/whole_kernel/test_cttz_instruction.py) | Instruction binding/fallback controls; no timing or native KOp execution. |
| test_enum_btf.py | [tools/componentizer/whole_kernel/test_enum_btf.py](../tools/componentizer/whole_kernel/test_enum_btf.py) | Forward enum declarations emit loadable BTF without changing definitions. |
| test_frame_probe.py | [tools/componentizer/whole_kernel/test_frame_probe.py](../tools/componentizer/whole_kernel/test_frame_probe.py) | Production architecture lowering selects existing frame KOperations. |
| test_frame_probe_guest.py | [tools/componentizer/whole_kernel/test_frame_probe_guest.py](../tools/componentizer/whole_kernel/test_frame_probe_guest.py) | Original frame observations compile through existing KOperations in KVM. |
| test_global_writes.cpp | [tools/componentizer/whole_kernel/test_global_writes.cpp](../tools/componentizer/whole_kernel/test_global_writes.cpp) | Check global writes in whole kernel. |
| test_global_writes.py | [tools/componentizer/whole_kernel/test_global_writes.py](../tools/componentizer/whole_kernel/test_global_writes.py) | Native symbol write facts stay local to actual source stores. |
| test_lazy_units.py | [tools/componentizer/whole_kernel/test_lazy_units.py](../tools/componentizer/whole_kernel/test_lazy_units.py) | Compare lazy/eager units, aliases, closures and contracts; retain exact bytes and observe focused alias/global-type extraction memory against a prior producer. |
| test_linker_data_aliases.py | [tools/componentizer/whole_kernel/test_linker_data_aliases.py](../tools/componentizer/whole_kernel/test_linker_data_aliases.py) | Exact linker aliases keep one mutable object across extraction and O2. |
| test_load_driver_address_capabilities.cpp | [tools/componentizer/whole_kernel/test_load_driver_address_capabilities.cpp](../tools/componentizer/whole_kernel/test_load_driver_address_capabilities.cpp) | Check load driver address capabilities in whole kernel. |
| test_load_driver_buffers.py | [tools/componentizer/whole_kernel/test_load_driver_buffers.py](../tools/componentizer/whole_kernel/test_load_driver_buffers.py) | Host diagnostic: valid sized callers retain independent global bodies. |
| test_load_driver_lowered_containers.py | [tools/componentizer/whole_kernel/test_load_driver_lowered_containers.py](../tools/componentizer/whole_kernel/test_load_driver_lowered_containers.py) | Check diagnostic inputs on an already lowered, supplied Linux unit. |
| test_load_driver_native_objects.py | [tools/componentizer/whole_kernel/test_load_driver_native_objects.py](../tools/componentizer/whole_kernel/test_load_driver_native_objects.py) | Check typed measurement inputs on supplied source units; no execution claim. |
| test_load_driver_nominal_capabilities.py | [tools/componentizer/whole_kernel/test_load_driver_nominal_capabilities.py](../tools/componentizer/whole_kernel/test_load_driver_nominal_capabilities.py) | Ordinary native inputs do not require enclosing-offset vocabulary; host only. |
| test_load_driver_nominal_outputs.py | [tools/componentizer/whole_kernel/test_load_driver_nominal_outputs.py](../tools/componentizer/whole_kernel/test_load_driver_nominal_outputs.py) | Host controls: output effects do not turn nominal objects into byte buffers. |
| test_load_driver_percpu.py | [tools/componentizer/whole_kernel/test_load_driver_percpu.py](../tools/componentizer/whole_kernel/test_load_driver_percpu.py) | Native per-CPU templates must survive preparation before GS lowering. |
| test_load_driver_published_addresses.py | [tools/componentizer/whole_kernel/test_load_driver_published_addresses.py](../tools/componentizer/whole_kernel/test_load_driver_published_addresses.py) | Existing address contracts never receive diagnostic map-pointer values. |
| test_load_driver_sret.py | [tools/componentizer/whole_kernel/test_load_driver_sret.py](../tools/componentizer/whole_kernel/test_load_driver_sret.py) | The pre-lowering load entry must own the physical SRet output extent. |
| test_load_driver_storage_reuse.py | [tools/componentizer/whole_kernel/test_load_driver_storage_reuse.py](../tools/componentizer/whole_kernel/test_load_driver_storage_reuse.py) | Compatible kernel inputs may alias unless the source requires disjointness. |
| test_native_call_clobber_guest.py | [tools/componentizer/whole_kernel/test_native_call_clobber_guest.py](../tools/componentizer/whole_kernel/test_native_call_clobber_guest.py) | A sixth argument survives a nested call that changes its native register. |
| test_native_call_clobbers.py | [tools/componentizer/whole_kernel/test_native_call_clobbers.py](../tools/componentizer/whole_kernel/test_native_call_clobbers.py) | The actual call instructions preserve a sixth argument needed afterwards. |
| test_native_context_alignment.cpp | [tools/componentizer/whole_kernel/test_native_context_alignment.cpp](../tools/componentizer/whole_kernel/test_native_context_alignment.cpp) | Check native context alignment in whole kernel. Check all supported native section forms, unchanged IR instructions/volatility and ordinary/callable/escaped/narrow exclusions. |
| test_native_encoder.py | [tools/componentizer/whole_kernel/test_native_encoder.py](../tools/componentizer/whole_kernel/test_native_encoder.py) | Native BTF linkage and allocation checks across ELF forms and DWARF address encodings, including alias exclusion and unchanged allocated bytes. |
| test_native_export_linkage.py | [tools/componentizer/whole_kernel/test_native_export_linkage.py](../tools/componentizer/whole_kernel/test_native_export_linkage.py) | Public native exports need global proofs; private callees keep their scope. |
| test_native_inventory.py | [tools/componentizer/whole_kernel/test_native_inventory.py](../tools/componentizer/whole_kernel/test_native_inventory.py) | Host inventory controls for NativeSet's actual-call metadata boundary. |
| test_native_linkage_names.py | [tools/componentizer/whole_kernel/test_native_linkage_names.py](../tools/componentizer/whole_kernel/test_native_linkage_names.py) | Native linkage metadata changes without changing source identity or code. |
| test_native_named_pools.py | [tools/componentizer/whole_kernel/test_native_named_pools.py](../tools/componentizer/whole_kernel/test_native_named_pools.py) | Merged named constants retain local symbols without changing their bytes. |
| test_native_record_extent_guest.py | [tools/componentizer/whole_kernel/test_native_record_extent_guest.py](../tools/componentizer/whole_kernel/test_native_record_extent_guest.py) | Execute the retained native-source layout expressions as ordinary BPF. |
| test_native_runtime_capture.py | [tools/componentizer/whole_kernel/test_native_runtime_capture.py](../tools/componentizer/whole_kernel/test_native_runtime_capture.py) | Native patch loops supply permanent cells without changing their readers. |
| test_native_scalar_results.cpp | [tools/componentizer/whole_kernel/test_native_scalar_results.cpp](../tools/componentizer/whole_kernel/test_native_scalar_results.cpp) | Check native scalar results in whole kernel. |
| test_native_sequence_inputs.py | [tools/componentizer/whole_kernel/test_native_sequence_inputs.py](../tools/componentizer/whole_kernel/test_native_sequence_inputs.py) | Existing fixed-input and stack-contract controls cover packed, ordinary and over-aligned assembly locals plus increasing BTF line offsets across inlined assembly branches. |
| test_native_sequences.py | [tools/componentizer/whole_kernel/test_native_sequences.py](../tools/componentizer/whole_kernel/test_native_sequences.py) | Inspect real backend output at the compiler/JIT boundary, including production-packaged address/output separation; no execution claim. |
| test_native_source_capture.py | [tools/componentizer/whole_kernel/test_native_source_capture.py](../tools/componentizer/whole_kernel/test_native_source_capture.py) | The compiler retains native source after configuration and full LTO. |
| test_native_static_linkage.py | [tools/componentizer/whole_kernel/test_native_static_linkage.py](../tools/componentizer/whole_kernel/test_native_static_linkage.py) | Inlining keeps a static object's actual linkage in ordinary debug data. |
| test_native_storage_inputs.cpp | [tools/componentizer/whole_kernel/test_native_storage_inputs.cpp](../tools/componentizer/whole_kernel/test_native_storage_inputs.cpp) | Check native storage inputs in whole kernel. |
| test_native_storage_members.cpp | [tools/componentizer/whole_kernel/test_native_storage_members.cpp](../tools/componentizer/whole_kernel/test_native_storage_members.cpp) | Check native storage members in whole kernel. |
| test_native_symbol_calls.py | [tools/componentizer/whole_kernel/test_native_symbol_calls.py](../tools/componentizer/whole_kernel/test_native_symbol_calls.py) | Only function symbols are direct callees; data addresses remain callx. |
| test_native_targets.py | [tools/componentizer/whole_kernel/test_native_targets.py](../tools/componentizer/whole_kernel/test_native_targets.py) | Real image BTF supplies hints; unresolved entries still reach the loader. |
| test_native_va_list_guest.py | [tools/componentizer/whole_kernel/test_native_va_list_guest.py](../tools/componentizer/whole_kernel/test_native_va_list_guest.py) | Compare lowered native va_list operations with a real variadic C caller. |
| test_native_va_lists.py | [tools/componentizer/whole_kernel/test_native_va_lists.py](../tools/componentizer/whole_kernel/test_native_va_lists.py) | Borrowed native argument lists retain their complete source layout. |
| test_native_value_encoder.py | [tools/componentizer/whole_kernel/test_native_value_encoder.py](../tools/componentizer/whole_kernel/test_native_value_encoder.py) | Native x86 value arguments retain logical BTF with the register filter enabled. |
| test_native_varargs.py | [tools/componentizer/whole_kernel/test_native_varargs.py](../tools/componentizer/whole_kernel/test_native_varargs.py) | Check native variadic source ABI and actual backend frame metadata for packed records and records following stack arguments. |
| test_native_varargs_guest.py | [tools/componentizer/whole_kernel/test_native_varargs_guest.py](../tools/componentizer/whole_kernel/test_native_varargs_guest.py) | Real source va_start, va_arg and va_copy agree across GP/stack boundaries. |
| test_native_word_memory.py | [tools/componentizer/whole_kernel/test_native_word_memory.py](../tools/componentizer/whole_kernel/test_native_word_memory.py) | Native scalar accesses retain their width at an honest alignment of one. |
| test_null_results.cpp | [tools/componentizer/whole_kernel/test_null_results.cpp](../tools/componentizer/whole_kernel/test_null_results.cpp) | Check null results in whole kernel. |
| test_null_results.py | [tools/componentizer/whole_kernel/test_null_results.py](../tools/componentizer/whole_kernel/test_null_results.py) | NULL contracts preserve source instructions and do not erase other results. |
| test_optional_object_inputs.py | [tools/componentizer/whole_kernel/test_optional_object_inputs.py](../tools/componentizer/whole_kernel/test_optional_object_inputs.py) | Diagnostic callers preserve optional versus mandatory object contracts. |
| test_primitive_readers.cpp | [tools/componentizer/whole_kernel/test_primitive_readers.cpp](../tools/componentizer/whole_kernel/test_primitive_readers.cpp) | Check primitive readers in whole kernel. |
| test_primitive_readers.py | [tools/componentizer/whole_kernel/test_primitive_readers.py](../tools/componentizer/whole_kernel/test_primitive_readers.py) | Original primitive reader contracts remain read-only and preserve source roles. |
| test_program_storage.cpp | [tools/componentizer/whole_kernel/test_program_storage.cpp](../tools/componentizer/whole_kernel/test_program_storage.cpp) | Check program storage in whole kernel. |
| test_published_inputs.py | [tools/componentizer/whole_kernel/test_published_inputs.py](../tools/componentizer/whole_kernel/test_published_inputs.py) | A load-only caller must use the published global's actual argument contract. |
| test_readonly_kernel_results.cpp | [tools/componentizer/whole_kernel/test_readonly_kernel_results.cpp](../tools/componentizer/whole_kernel/test_readonly_kernel_results.cpp) | Check readonly kernel results in whole kernel. |
| test_readonly_kernel_results.py | [tools/componentizer/whole_kernel/test_readonly_kernel_results.py](../tools/componentizer/whole_kernel/test_readonly_kernel_results.py) | Permanent result descriptions preserve the existing program-lifetime ABI. |
| test_record_readers.cpp | [tools/componentizer/whole_kernel/test_record_readers.cpp](../tools/componentizer/whole_kernel/test_record_readers.cpp) | Check record readers in whole kernel. |
| test_record_readers.py | [tools/componentizer/whole_kernel/test_record_readers.py](../tools/componentizer/whole_kernel/test_record_readers.py) | Read-only record arguments retain layout and never gain write authority. |
| test_scalar_context.cpp | [tools/componentizer/whole_kernel/test_scalar_context.cpp](../tools/componentizer/whole_kernel/test_scalar_context.cpp) | Check scalar context in whole kernel. |
| test_scalar_context.py | [tools/componentizer/whole_kernel/test_scalar_context.py](../tools/componentizer/whole_kernel/test_scalar_context.py) | Only an original mandatory scalar output access supplies a source assumption. |
| test_scalar_result_driver.py | [tools/componentizer/whole_kernel/test_scalar_result_driver.py](../tools/componentizer/whole_kernel/test_scalar_result_driver.py) | Check complete integer-result observations against the existing ABI fixture. |
| test_source_call_prototypes.py | [tools/componentizer/whole_kernel/test_source_call_prototypes.py](../tools/componentizer/whole_kernel/test_source_call_prototypes.py) | Keep real C caller interfaces through extraction; invent none for externs. |
| test_source_control.py | [tools/componentizer/whole_kernel/test_source_control.py](../tools/componentizer/whole_kernel/test_source_control.py) | Host controls: source poison must be refused before LLVM can erase it. |
| test_source_ownership.py | [tools/componentizer/whole_kernel/test_source_ownership.py](../tools/componentizer/whole_kernel/test_source_ownership.py) | A lazy function must retain its real compilation unit; unknowns stay unknown. |
| test_static_storage_inputs.cpp | [tools/componentizer/whole_kernel/test_static_storage_inputs.cpp](../tools/componentizer/whole_kernel/test_static_storage_inputs.cpp) | Check static storage inputs in whole kernel. |
| test_trusted_component.py | [tools/componentizer/whole_kernel/test_trusted_component.py](../tools/componentizer/whole_kernel/test_trusted_component.py) | Component cuts preserve native calls and their original debug prototypes. |
| test_trusted_entry.py | [tools/componentizer/whole_kernel/test_trusted_entry.py](../tools/componentizer/whole_kernel/test_trusted_entry.py) | A trusted load caller must leave the Linux function's instructions alone. |
| test_trusted_field_inputs.cpp | [tools/componentizer/whole_kernel/test_trusted_field_inputs.cpp](../tools/componentizer/whole_kernel/test_trusted_field_inputs.cpp) | Check trusted field inputs in whole kernel. |
| test_typed_argument_inputs.py | [tools/componentizer/whole_kernel/test_typed_argument_inputs.py](../tools/componentizer/whole_kernel/test_typed_argument_inputs.py) | Typed diagnostic inputs on supplied, already compiled Linux bodies. |
| test_typed_readonly_results.cpp | [tools/componentizer/whole_kernel/test_typed_readonly_results.cpp](../tools/componentizer/whole_kernel/test_typed_readonly_results.cpp) | Check typed readonly results in whole kernel. |
| test_typed_readonly_results.py | [tools/componentizer/whole_kernel/test_typed_readonly_results.py](../tools/componentizer/whole_kernel/test_typed_readonly_results.py) | Typed permanent results describe source storage without rewriting its uses. |
| test_unit_context.py | [tools/componentizer/whole_kernel/test_unit_context.py](../tools/componentizer/whole_kernel/test_unit_context.py) | Unrelated LLVMContext metadata registrations must not invalidate a unit. |
| test_unreachable_exit.py | [tools/componentizer/whole_kernel/test_unreachable_exit.py](../tools/componentizer/whole_kernel/test_unreachable_exit.py) | A source no-return call must not fall into the next BPF subprogram. |
| test_verifier_successes.cpp | [tools/componentizer/whole_kernel/test_verifier_successes.cpp](../tools/componentizer/whole_kernel/test_verifier_successes.cpp) | Check verifier successes in whole kernel. |
| test_writer_observations.py | [tools/componentizer/whole_kernel/test_writer_observations.py](../tools/componentizer/whole_kernel/test_writer_observations.py) | A differential driver must not hide nonzero writes behind link identity. |
| trusted_component.cpp | [tools/componentizer/whole_kernel/trusted_component.cpp](../tools/componentizer/whole_kernel/trusted_component.cpp) | Cut discovered Source components and private callbacks, preserving private always-inline requirements, aliases, direct-call ABI and shared Native address imports. |
| trusted_entry.h | [tools/componentizer/whole_kernel/trusted_entry.h](../tools/componentizer/whole_kernel/trusted_entry.h) | Expose original compiled C functions as program roots, retaining prototypes and entry identity without a synthetic context reader or call adapter. |
| trusted_field_inputs.h | [tools/componentizer/whole_kernel/trusted_field_inputs.h](../tools/componentizer/whole_kernel/trusted_field_inputs.h) | Shared trusted field inputs definitions for whole kernel. |
| typed_readonly_results.h | [tools/componentizer/whole_kernel/typed_readonly_results.h](../tools/componentizer/whole_kernel/typed_readonly_results.h) | Shared typed readonly results definitions for whole kernel. |
| verifier_successes.h | [tools/componentizer/whole_kernel/verifier_successes.h](../tools/componentizer/whole_kernel/verifier_successes.h) | One instance belongs to one loader invocation: every retry uses the same ELF and field authority. Keep only explicit independent global successes; assumed-valid calls and the final program load result mean different things. |

</details>

## Runtime linker

runtime/link/api.py exposes catalogs, component versions and entry links. component_version.py binds component_version.c, which uses libbpf and the kernel entry-link API. The layout, context, state and source modules prepare their distinct link-time obligations. image.py prepares a batch; image_link.c loads and publishes it. pipeline.py is shared by live and AOT preparation.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| api.py | [runtime/link/api.py](../runtime/link/api.py) | Expose the component catalog, BPF component versions, links and staged native versions as one library. |
| autobind.md | [runtime/link/autobind.md](../runtime/link/autobind.md) | Documentation: Automatic binding (L9, in progress) |
| btf_slots.h | [runtime/link/btf_slots.h](../runtime/link/btf_slots.h) | Resolve BTF fields and callable providers from actual VAR allocations, including bounded flexible tails; retain storage coordinates, split-provider identity and inherited Core functions. |
| cgroup_rule.c | [runtime/link/cgroup_rule.c](../runtime/link/cgroup_rule.c) | Load cgroup predicates and publish the rule with its enforced cgroup subtree scope. |
| cgroup_rule.h | [runtime/link/cgroup_rule.h](../runtime/link/cgroup_rule.h) | A verified predicate over the operation's cgroup ancestry. The cgroup FD supplies a scalar context key; it is never a version attachment target. |
| compatibility.py | [runtime/link/compatibility.py](../runtime/link/compatibility.py) | Compare source effects before publishing native or eBPF versions. |
| compatibility_batch.py | [runtime/link/compatibility_batch.py](../runtime/link/compatibility_batch.py) | Complete source batches across translation units, using U's shared checker. |
| component_epoch.h | [runtime/link/component_epoch.h](../runtime/link/component_epoch.h) | Borrow entry fds from distinct component objects for one cold transaction. |
| component_version.c | [runtime/link/component_version.c](../runtime/link/component_version.c) | Load component objects with common libbpf native section/context preparation; keep default Native FUNC identities independent of Source spelling through global/cgroup publication and pin reopen, while preserving explicit targets and table-only methods; create, update and remove links. |
| component_version.h | [runtime/link/component_version.h](../runtime/link/component_version.h) | Shared component version definitions for link. |
| component_version.md | [runtime/link/component_version.md](../runtime/link/component_version.md) | Documentation: Component versions |
| component_version.py | [runtime/link/component_version.py](../runtime/link/component_version.py) | Build the shared component library with its entry/operations-map implementation and expose version loading, selection and links to Python. |
| components.py | [runtime/link/components.py](../runtime/link/components.py) | Read the compiler's component catalog; replay configured Native callers through saved recipes and scoped owner identities while preserving supplied IR. |
| context_admission.c | [runtime/link/context_admission.c](../runtime/link/context_admission.c) | Implement context admission in link. |
| context_admission.h | [runtime/link/context_admission.h](../runtime/link/context_admission.h) | The owner has already compiled and loaded every proposed program. These calls check the composition before publication; they decide no code tier. |
| context_contract.c | [runtime/link/context_contract.c](../runtime/link/context_contract.c) | Check source context/resource certificates and pointwise IRQ-state duties after code loading. |
| context_contract.h | [runtime/link/context_contract.h](../runtime/link/context_contract.h) | Shared context contract definitions for link. |
| context_contract.md | [runtime/link/context_contract.md](../runtime/link/context_contract.md) | Documentation: Execution contexts at link admission |
| context_contract.py | [runtime/link/context_contract.py](../runtime/link/context_contract.py) | Marshal explicit and source-derived certificates into the existing post-load C context checker. |
| derived_obligations.md | [runtime/link/derived_obligations.md](../runtime/link/derived_obligations.md) | Documentation: Derived obligations from configured source |
| entry_bpf.c | [runtime/link/entry_bpf.c](../runtime/link/entry_bpf.c) | Construct entry and epoch BPF transactions through the complete-object functions; expose the existing entry APIs. |
| entry_bpf.h | [runtime/link/entry_bpf.h](../runtime/link/entry_bpf.h) | Declare entry, epoch and operations transaction interfaces and the complete-object description. |
| entry_bpf.md | [runtime/link/entry_bpf.md](../runtime/link/entry_bpf.md) | Documentation: entry bpf |
| epoch_capture.h | [runtime/link/epoch_capture.h](../runtime/link/epoch_capture.h) | Descriptors and address arrays are private Native control storage. All populations must enumerate before any data buffer is written. This checks declared virtual spans; allocation validity/lifetime and other mappings of the same memory r... |
| epoch_population.bpf.c | [runtime/link/epoch_population.bpf.c](../runtime/link/epoch_population.bpf.c) | A generic bounded population callback; field conversion is linked from BTF. |
| epoch_population.h | [runtime/link/epoch_population.h](../runtime/link/epoch_population.h) | Snapshot/commit buffers contain this header followed by count records. Capacity is supplied by the source population contract. Native adapters enumerate live objects afresh for APPLY and retain their rollback snapshot only for the stoppe... |
| epoch_snapshot.h | [runtime/link/epoch_snapshot.h](../runtime/link/epoch_snapshot.h) | Staged native source adapters supply storage and enumerate live payloads. Every operation here belongs to one stopped transaction. targets are not object references: begin discards them before the next enumeration, and restore is valid o... |
| source_compatibility.h | [runtime/link/host/source_compatibility.h](../runtime/link/host/source_compatibility.h) | A session retains global and every published view's source effects. Closing a descriptor or changing selection does not retire an object's contract. A named owner may retire only after its code's last kernel lease is gone. Native bodies ... |
| image.md | [runtime/link/image.md](../runtime/link/image.md) | Documentation: Loading an eBPF image transaction |
| image.py | [runtime/link/image.py](../runtime/link/image.py) | Package actual source function entries and prepare text/table plans through the common emitter and ELF frame reader; retain boot-only programs without relinking retired init text. |
| image_contracts.py | [runtime/link/image_contracts.py](../runtime/link/image_contracts.py) | Run shared compiler contract passes before component entry packaging. |
| image_link.c | [runtime/link/image_link.c](../runtime/link/image_link.c) | Load source objects through verification, trusted retry and the upstream JIT with common libbpf program contexts; publish scoped Native targets and table fields in one transaction; supply the AOT export loader. Reserve retained program descriptors from the complete plan even without sysctl. |
| image_native.py | [runtime/link/image_native.py](../runtime/link/image_native.py) | List every native source member and its reason in a prepared image. |
| image_rebuild.py | [runtime/link/image_rebuild.py](../runtime/link/image_rebuild.py) | Recompile a source failure class and prepare the complete image transaction. |
| image_source.py | [runtime/link/image_source.py](../runtime/link/image_source.py) | Compile discovered components from Source or retained per-root products (shared TSV or UNITS compilation manifest) through the shared component linker, storage binding, entry driver and packager; prepare holder bindings with the production LLVM BPF backend. |
| image_tiers.h | [runtime/link/image_tiers.h](../runtime/link/image_tiers.h) | Existing transaction receipts for actual text and table-field publication and restoration; unbound loads remain distinct. |
| imports.py | [runtime/link/imports.py](../runtime/link/imports.py) | Select checked native declarations from scoped objects and load refusals. |
| inline_inputs.py | [runtime/link/inline_inputs.py](../runtime/link/inline_inputs.py) | Recover inliner input modules from retained successful optimizer commands. |
| inlining_records.py | [runtime/link/inlining_records.py](../runtime/link/inlining_records.py) | Retain LLVM inlining decisions at each native compilation stage. |
| kernel_rule.c | [runtime/link/kernel_rule.c](../runtime/link/kernel_rule.c) | Load verified rules, publish global or cgroup-scoped links and update their policies. |
| kernel_rule.h | [runtime/link/kernel_rule.h](../runtime/link/kernel_rule.h) | Rule load/publication API, including an optional enforced cgroup FD scope. |
| kernel_rule.md | [runtime/link/kernel_rule.md](../runtime/link/kernel_rule.md) | Documentation: Late-binding rule objects |
| layout_callbacks.py | [runtime/link/layout_callbacks.py](../runtime/link/layout_callbacks.py) | Symbolic indirect-call effects, substituted separately at each source call. |
| layout_flow.py | [runtime/link/layout_flow.py](../runtime/link/layout_flow.py) | Compose nominal source populations and opaque call users, without tier policy. |
| layout_sources.py | [runtime/link/layout_sources.py](../runtime/link/layout_sources.py) | Read changed-type users from every member of a configured image archive. Shares recipe_commands in the configured-source compiler module and relocate_source_command with layout intake; native_build retains the recipe_commands export. |
| layout_update.py | [runtime/link/layout_update.py](../runtime/link/layout_update.py) | Prepare requested layouts in CO-RE, side-field, then owned-epoch order. |
| layout_users.py | [runtime/link/layout_users.py](../runtime/link/layout_users.py) | Prepare one publication from source layout users and final native units. |
| link_unit_census.py | [runtime/link/link_unit_census.py](../runtime/link/link_unit_census.py) | Compare source-unit preparation on frozen name cohorts, without claiming execution. |
| link_units.py | [runtime/link/link_units.py](../runtime/link/link_units.py) | Prepare source link units independently of a version's trust tier. |
| native-sequence-load.md | [runtime/link/native-sequence-load.md](../runtime/link/native-sequence-load.md) | Documentation: Loading and exporting native sequences |
| native-sequence.md | [runtime/link/native-sequence.md](../runtime/link/native-sequence.md) | Documentation: Native-sequence object format, version 1 |
| native_component.py | [runtime/link/native_component.py](../runtime/link/native_component.py) | Build and install staged native members through the component interface. |
| object_epoch.h | [runtime/link/object_epoch.h](../runtime/link/object_epoch.h) | Native owner metadata, separate from the managed payload. Version IDs name the owner's prepared layout/conversion generations; the link plan retains their BTF hashes. Zero is invalid, including during conversion or after free. Call only ... |
| object_side.h | [runtime/link/object_side.h](../runtime/link/object_side.h) | Native first-use/lifetime adapter, not an ordinary-call accessor. The owner supplies a live original object, its existing exclusion, drained operations and aliases, and a complete free hook. Cache the returned pointer only after success;... |
| pipeline.py | [runtime/link/pipeline.py](../runtime/link/pipeline.py) | Run shared compiler commands in their required build directory, classify fresh and cached results, retain raw failures, and recover saved LLVM recipes. |
| ptview.md | [runtime/link/ptview.md](../runtime/link/ptview.md) | Documentation: L8 page-table prototype |
| resource_lock.py | [runtime/link/resource_lock.py](../runtime/link/resource_lock.py) | Protect a shared output directory from concurrent writers and snapshots. |
| sdk.py | [runtime/link/sdk.py](../runtime/link/sdk.py) | Headers shared by runtime builders using a frozen Linux SDK. |
| source_module.py | [runtime/link/source_module.py](../runtime/link/source_module.py) | Build source-effect and callback inputs; emit callback objects through the shared compiler command implementation. |
| source_names.py | [runtime/link/source_names.py](../runtime/link/source_names.py) | Resolve C definitions and referring units through the retained Native archive and Kbuild recipes, keeping scoped requests distinct from Native symbol names and preserving local and weak identity. |
| source_populations.py | [runtime/link/source_populations.py](../runtime/link/source_populations.py) | Read nominal private C record populations from configured kernel recipes. |
| state_admission.c | [runtime/link/state_admission.c](../runtime/link/state_admission.c) | Implement state admission in link. |
| state_admission.h | [runtime/link/state_admission.h](../runtime/link/state_admission.h) | A family fragment: original first, then every co-running version. Fragments naming the same object share the first fragment's original. Each writer preserves that envelope, and that envelope establishes every peer's entry invariant. No a... |
| state_contract.c | [runtime/link/state_contract.c](../runtime/link/state_contract.c) | Implement state contract in link. |
| state_contract.h | [runtime/link/state_contract.h](../runtime/link/state_contract.h) | Generated from source IR plus the BTF used by that source. Meanings, accepted states and entry lock/lifetime obligations are declarations; derivation checks all accesses and computes every possible stored value. No field in this descript... |
| state_contract.md | [runtime/link/state_contract.md](../runtime/link/state_contract.md) | Documentation: Shared state at link admission |
| state_contract.py | [runtime/link/state_contract.py](../runtime/link/state_contract.py) | Use the C shared-state checker for loaded component rule admission. |
| static_population.h | [runtime/link/static_population.h](../runtime/link/static_population.h) | Emitted by the compiler from original storage declarations. Dimensions stay symbolic, so a large C array does not create a large descriptor table. Use only inside an epoch after every source user has drained. Static storage then needs no... |
| static_populations.py | [runtime/link/static_populations.py](../runtime/link/static_populations.py) | Compile source-derived static spans beside the original image allocations. |

</details>

## Native source versions

native_build.py reuses saved Kbuild recipes for changed source. native_image_versions.py prepares source-native image versions and native_imports.py supplies their original source declarations. runtime/link/native_component.py presents those versions through the component API; these remain staged native exceptions.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| native_build.py | [runtime/native/native_build.py](../runtime/native/native_build.py) | Compile changed Linux C entries with their saved Kbuild recipe into a module. Shares recipe_commands in the configured-source compiler module and relocate_source_command with layout intake; native_build retains the recipe_commands export. |
| native_entries.py | [runtime/native/native_entries.py](../runtime/native/native_entries.py) | Prepare native entry and data-only C type jobs; inherit ABI metadata mode while installing each declaration frontend action once. |
| native_image_report.py | [runtime/native/native_image_report.py](../runtime/native/native_image_report.py) | Read native image switching evidence, frozen plans and remaining classes. |
| native_image_versions.py | [runtime/native/native_image_versions.py](../runtime/native/native_image_versions.py) | Build resident same-source native versions with the stock Linux image link. |
| native_imports.py | [runtime/native/native_imports.py](../runtime/native/native_imports.py) | Expose unchanged source functions through ordinary Linux GPL exports. |
| native_prandom.py | [runtime/native/native_prandom.py](../runtime/native/native_prandom.py) | Check native PRNG outputs and state against Linux selftests and a KVM baseline. |

</details>

## Runtime observations

These modules collect or read test observations: body-entry evidence, traces, keyboard input, perf callbacks and workload pressure. measurement.py reads and writes result tables. They support experiments and do not implement another compiler or linker.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| bounded_readonly.bpf.c | [runtime/measure/bounded_readonly.bpf.c](../runtime/measure/bounded_readonly.bpf.c) | Implement bounded readonly BPF in measure. |
| budget_load.cpp | [runtime/measure/budget_load.cpp](../runtime/measure/budget_load.cpp) | Focused budget measurements start with the existing maximum verbose buffer. Reuse the census loader's contracts, verdicts and retained-success reader. This saves repeated verification after smaller diagnostic buffers fill. |
| context_slot.bpf.c | [runtime/measure/context_slot.bpf.c](../runtime/measure/context_slot.bpf.c) | Implement context slot BPF in measure. The existing fixture accepts its real section declaration for native and sleepable tracing controls. |
| context_slot_load.c | [runtime/measure/context_slot_load.c](../runtime/measure/context_slot_load.c) | Implement context slot load in measure. Record actual prepared type/attach/flags through the existing libbpf callback and observe complete words in live trace calls. |
| default_scope_load.c | [runtime/measure/default_scope_load.c](../runtime/measure/default_scope_load.c) | Implement default scope load in measure. |
| default_scope_source.bpf.c | [runtime/measure/default_scope_source.bpf.c](../runtime/measure/default_scope_source.bpf.c) | Implement default scope source BPF in measure. |
| entry_bytes.bpf.c | [runtime/measure/entry_bytes.bpf.c](../runtime/measure/entry_bytes.bpf.c) | Cold readback for entry replacement experiments; never attached to a path. |
| field_range.bpf.c | [runtime/measure/field_range.bpf.c](../runtime/measure/field_range.bpf.c) | Contract consumers run only on newly allocated test objects. |
| field_range_native.c | [runtime/measure/field_range_native.c](../runtime/measure/field_range_native.c) | Implement field range native in measure. |
| field_range_source.bpf.c | [runtime/measure/field_range_source.bpf.c](../runtime/measure/field_range_source.bpf.c) | Implement field range source BPF in measure. |
| image_call_livepatch.c | [runtime/measure/image_call_livepatch.c](../runtime/measure/image_call_livepatch.c) | Original source body for the matched lcm livepatch measurement. |
| image_call_probe.c | [runtime/measure/image_call_probe.c](../runtime/measure/image_call_probe.c) | Identical native caller for a source member in the linked image. |
| image_workloads.md | [runtime/measure/image_workloads.md](../runtime/measure/image_workloads.md) | Documentation: Native and entry-linked workload comparison |
| instruction_budget_load.c | [runtime/measure/instruction_budget_load.c](../runtime/measure/instruction_budget_load.c) | A compact bounded loop exercises the processed-instruction budget. |
| low_level_link.cpp | [runtime/measure/low_level_link.cpp](../runtime/measure/low_level_link.cpp) | Drive real native program fds and entry links, with cold instruction readback. |
| low_level_workload.c | [runtime/measure/low_level_workload.c](../runtime/measure/low_level_workload.c) | Userspace reference workloads for live native entry replacement. |
| mandatory_readonly.bpf.c | [runtime/measure/mandatory_readonly.bpf.c](../runtime/measure/mandatory_readonly.bpf.c) | Implement mandatory readonly BPF in measure. |
| measurement.py | [runtime/measure/measurement.py](../runtime/measure/measurement.py) | Write and read bounded CSV result tables. |
| native_background.sh | [runtime/measure/native_background.sh](../runtime/measure/native_background.sh) | Build or invoke native background for measure. |
| native_coverage.py | [runtime/measure/native_coverage.py](../runtime/measure/native_coverage.py) | Separate native body-entry evidence from entries into containing callers. |
| native_keyboard.py | [runtime/measure/native_keyboard.py](../runtime/measure/native_keyboard.py) | Feed the guest's emulated keyboard when its userspace reader is ready. |
| native_module_open.sh | [runtime/measure/native_module_open.sh](../runtime/measure/native_module_open.sh) | Match logical initial generations to one archived fixture provider. |
| native_perf_bpf.py | [runtime/measure/native_perf_bpf.py](../runtime/measure/native_perf_bpf.py) | Read perf callback counts from the native and F1 fixture log channels. |
| native_pressure.c | [runtime/measure/native_pressure.c](../runtime/measure/native_pressure.c) | Userspace integrity workload held across native entry publications. |
| native_pressure.py | [runtime/measure/native_pressure.py](../runtime/measure/native_pressure.py) | Hold the integrity workload across one synchronous guest controller. |
| native_subsystems.c | [runtime/measure/native_subsystems.c](../runtime/measure/native_subsystems.c) | Shared userspace functional callers, including selectable BPF map/program controls reused by the kernel BPF test and configuration ladder. |
| native_trace.py | [runtime/measure/native_trace.py](../runtime/measure/native_trace.py) | Read retained stock function traces without retaining all their lines. |
| native_workload.sh | [runtime/measure/native_workload.sh](../runtime/measure/native_workload.sh) | Build or invoke native workload for measure. |
| null_result.bpf.c | [runtime/measure/null_result.bpf.c](../runtime/measure/null_result.bpf.c) | Implement null result BPF in measure. |
| null_result_body.h | [runtime/measure/null_result_body.h](../runtime/measure/null_result_body.h) | Shared null result body definitions for measure. |
| null_result_native.c | [runtime/measure/null_result_native.c](../runtime/measure/null_result_native.c) | Implement null result native in measure. |
| owned_native_load.cpp | [runtime/measure/owned_native_load.cpp](../runtime/measure/owned_native_load.cpp) | Load-only native object tests. Never attach or execute these task writers. |
| owned_native_source.bpf.c | [runtime/measure/owned_native_source.bpf.c](../runtime/measure/owned_native_source.bpf.c) | Use the actual configured source header, including its layout attributes. |
| owned_scalar.bpf.c | [runtime/measure/owned_scalar.bpf.c](../runtime/measure/owned_scalar.bpf.c) | Verifier tests on program allocations, never existing Linux objects. |
| owned_scalar_load.c | [runtime/measure/owned_scalar_load.c](../runtime/measure/owned_scalar_load.c) | Record independent load verdicts; optionally execute accepted test objects. |
| owned_type_source.bpf.c | [runtime/measure/owned_type_source.bpf.c](../runtime/measure/owned_type_source.bpf.c) | Source has an allocation contract, but no owned-type annotation. |
| readonly_argument.bpf.c | [runtime/measure/readonly_argument.bpf.c](../runtime/measure/readonly_argument.bpf.c) | Implement readonly argument BPF in measure. |
| readonly_chain.bpf.c | [runtime/measure/readonly_chain.bpf.c](../runtime/measure/readonly_chain.bpf.c) | Implement readonly chain BPF in measure. |
| readonly_entry.bpf.c | [runtime/measure/readonly_entry.bpf.c](../runtime/measure/readonly_entry.bpf.c) | Implement readonly entry BPF in measure. |
| readonly_entry_body.h | [runtime/measure/readonly_entry_body.h](../runtime/measure/readonly_entry_body.h) | Shared readonly entry body definitions for measure. |
| readonly_entry_native.c | [runtime/measure/readonly_entry_native.c](../runtime/measure/readonly_entry_native.c) | Implement readonly entry native in measure. |
| readonly_native.bpf.c | [runtime/measure/readonly_native.bpf.c](../runtime/measure/readonly_native.bpf.c) | Implement readonly native BPF in measure. |
| readonly_profile.bpf.c | [runtime/measure/readonly_profile.bpf.c](../runtime/measure/readonly_profile.bpf.c) | Implement readonly profile BPF in measure. |
| readonly_result.bpf.c | [runtime/measure/readonly_result.bpf.c](../runtime/measure/readonly_result.bpf.c) | Implement readonly result BPF in measure. |
| required_call.bpf.c | [runtime/measure/required_call.bpf.c](../runtime/measure/required_call.bpf.c) | Implement required call BPF in measure. |
| scalar_result.bpf.c | [runtime/measure/scalar_result.bpf.c](../runtime/measure/scalar_result.bpf.c) | Implement scalar result BPF in measure. |
| scalar_result_body.h | [runtime/measure/scalar_result_body.h](../runtime/measure/scalar_result_body.h) | Shared scalar result body definitions for measure. |
| scalar_result_native.c | [runtime/measure/scalar_result_native.c](../runtime/measure/scalar_result_native.c) | Implement scalar result native in measure. |
| state_budget_load.c | [runtime/measure/state_budget_load.c](../runtime/measure/state_budget_load.c) | Exercise existing verifier worklist budgets with valid finite loops and load-only unsafe/overflow controls. |
| type_authority.bpf.c | [runtime/measure/type_authority.bpf.c](../runtime/measure/type_authority.bpf.c) | These task-field writers are load-only tests, never attached or executed. |
| type_authority_load.cpp | [runtime/measure/type_authority_load.cpp](../runtime/measure/type_authority_load.cpp) | Exercise type authority with the original exact-field certificate unchanged. |
| typed_result.bpf.c | [runtime/measure/typed_result.bpf.c](../runtime/measure/typed_result.bpf.c) | Implement typed result BPF in measure. |
| typed_result_body.h | [runtime/measure/typed_result_body.h](../runtime/measure/typed_result_body.h) | Shared typed result body definitions for measure. |
| typed_result_native.c | [runtime/measure/typed_result_native.c](../runtime/measure/typed_result_native.c) | Implement typed result native in measure. |

</details>

## AOT export support

image_export.c includes runtime/link/image_link.c and exports the upstream JIT artifacts instead of publishing a live entry link. The remaining files are the export interface and focused controls. The image-building tools below consume the exported artifacts.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| a1-format.md | [runtime/aot/a1-format.md](../runtime/aot/a1-format.md) | Documentation: A1 object interface |
| cfg_control.c | [runtime/aot/cfg_control.c](../runtime/aot/cfg_control.c) | Exercise trusted CFG structure with raw instructions, before compiler DCE. |
| check_relocations.c | [runtime/aot/check_relocations.c](../runtime/aot/check_relocations.c) | Exercise symbolic-ID operands and reject a changed symbolic value in KVM. |
| export.c | [runtime/aot/export.c](../runtime/aot/export.c) | Run the image's own verifier/fixups and x86 JIT in the build guest. |
| export.h | [runtime/aot/export.h](../runtime/aot/export.h) | One JIT-object export implementation shared by image export and native-sequence controls. |
| image_export.c | [runtime/aot/image_export.c](../runtime/aot/image_export.c) | Reuse image_link.c contexts and JIT work to export build artifacts without publishing live links. |
| native_result_control.bpf.c | [runtime/aot/native_result_control.bpf.c](../runtime/aot/native_result_control.bpf.c) | Implement native result control BPF in aot. |
| native_result_control.c | [runtime/aot/native_result_control.c](../runtime/aot/native_result_control.c) | Use production verifier-first loading and compiler frame records. |
| native_result_control.h | [runtime/aot/native_result_control.h](../runtime/aot/native_result_control.h) | Shared native result control definitions for aot. |
| patch_probe.c | [runtime/aot/patch_probe.c](../runtime/aot/patch_probe.c) | Exercise native module patchers on actual A1 objects. Test module only. |
| run_control.c | [runtime/aot/run_control.c](../runtime/aot/run_control.c) | Execute purpose-built controls through production verifier-first loading. |
| runtime_capture_control.bpf.c | [runtime/aot/runtime_capture_control.bpf.c](../runtime/aot/runtime_capture_control.bpf.c) | Implement runtime capture control BPF in aot. |
| smoke.bpf.c | [runtime/aot/smoke.bpf.c](../runtime/aot/smoke.bpf.c) | Implement smoke BPF in aot. |
| source_extern_aot_control.c | [runtime/aot/source_extern_aot_control.c](../runtime/aot/source_extern_aot_control.c) | Link and execute the actual exported JIT objects with native ABI providers. |
| source_extern_control.bpf.c | [runtime/aot/source_extern_control.bpf.c](../runtime/aot/source_extern_control.bpf.c) | Implement source extern control BPF in aot. |
| source_extern_control.c | [runtime/aot/source_extern_control.c](../runtime/aot/source_extern_control.c) | Implement source extern control in aot. |
| symbols.bpf.c | [runtime/aot/symbols.bpf.c](../runtime/aot/symbols.bpf.c) | Implement symbols BPF in aot. |
| varargs_check.c | [runtime/aot/varargs_check.c](../runtime/aot/varargs_check.c) | Implement varargs check in aot. |
| varargs_fixture.c | [runtime/aot/varargs_fixture.c](../runtime/aot/varargs_fixture.c) | Test input for aot: varargs fixture. |
| vdso_control.c | [runtime/aot/vdso_control.c](../runtime/aot/vdso_control.c) | Implement vdso control in aot. |

</details>

## AOT image tools

The build and rung tools prepare native source images. Preparation uses the shared compiler, export uses the shared loader and upstream JIT, and the ELF/section/link modules place those emitted bodies into the normal Kbuild image. The evaluation image-workloads command compares separate native and AOT boots through its shared loop.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/aot/README.md](../tools/aot/README.md) | Documentation: Ahead-of-time image linking |
| alternatives.py | [tools/aot/alternatives.py](../tools/aot/alternatives.py) | Retire orphan native alternative, exception-fixup and anonymous side code with decoded live-reference closure. |
| bind_koperations.py | [tools/aot/bind_koperations.py](../tools/aot/bind_koperations.py) | Invoke the shared backend on retained LLVM with target-image KOperation bindings; never edit emitted executable bytes. |
| bisect_imports.py | [tools/aot/bisect_imports.py](../tools/aot/bisect_imports.py) | Describe unresolved imports in a JIT-exported bisection selection. |
| bisect_inputs.py | [tools/aot/bisect_inputs.py](../tools/aot/bisect_inputs.py) | Pin a small bisection input set independently of its exporting lane. |
| boot_bisect.py | [tools/aot/boot_bisect.py](../tools/aot/boot_bisect.py) | Bisect prepared AOT bodies using normal Kbuild and small KVM guests. Uses tools/kvm_guest.wait_for_guest_memory for the existing memory condition. |
| boot_scope.py | [tools/aot/boot_scope.py](../tools/aot/boot_scope.py) | Select boot milestones from Linux's sections and initcall relocations. |
| btf.py | [tools/aot/btf.py](../tools/aot/btf.py) | Bind materialized BTF IDs to the final image, never to the build guest. |
| btf_ids.c | [tools/aot/btf_ids.c](../tools/aot/btf_ids.c) | Resolve A1's symbolic scalar IDs with the image's ordinary libbpf reader. |
| build.py | [tools/aot/build.py](../tools/aot/build.py) | Build native and AOT images with recorded C ABI type metadata, retain original C inputs, and relink existing native objects through final Kbuild stages. |
| build_export.py | [tools/aot/build_export.py](../tools/aot/build_export.py) | Build the A1 guest drivers against the producer kernel's own userspace SDK. |
| capture_sites.py | [tools/aot/capture_sites.py](../tools/aot/capture_sites.py) | Bind runtime patch groups from actual JIT relocation records or compiler capture cells. |
| census.py | [tools/aot/census.py](../tools/aot/census.py) | Package shared compiler results with actual entry names and native source sections; supplied source callees rebuild retained packages before export. |
| census_export.py | [tools/aot/census_export.py](../tools/aot/census_export.py) | Admit and export a census in bounded build guests, then join its manifests. |
| census_report.py | [tools/aot/census_report.py](../tools/aot/census_report.py) | Rank all AOT census failures by the phase that actually refused a body. |
| census_unit.cpp | [tools/aot/census_unit.cpp](../tools/aot/census_unit.cpp) | Restore native ABI/sections; import original-entry address operands as exact native-symbol relocations and materialize native declaration metadata through shared writers. |
| constant_names.cpp | [tools/aot/constant_names.cpp](../tools/aot/constant_names.cpp) | Read source constant-copy permissions through the shared LLVM helpers. |
| constant_pools.py | [tools/aot/constant_pools.py](../tools/aot/constant_pools.py) | Link compiler-selected native ELF data pools and relocations; leave the entire BPF object and BTF unchanged. |
| elf.py | [tools/aot/elf.py](../tools/aot/elf.py) | Small ELF64 relocatable editor used by the AOT section linker. Uses tools/aot/elf.py for section decoding and preserves NOBITS filtering. |
| export.py | [tools/aot/export.py](../tools/aot/export.py) | Run source exports through the production loader and JIT; reuse unchanged object verdicts and relocatable JIT outputs through the shared content cache, preserving logs, settings, input transport and actual failures. |
| frames.py | [tools/aot/frames.py](../tools/aot/frames.py) | Read LLVM's ELF stack-size metadata without starting readelf per unit. |
| function_sections.cpp | [tools/aot/function_sections.cpp](../tools/aot/function_sections.cpp) | Clang -ffunction-sections does not split explicitly placed kernel bodies. |
| jit.py | [tools/aot/jit.py](../tools/aot/jit.py) | Finish objects emitted by the image's x86 BPF JIT with native patch tables. |
| koperation_ids.c | [tools/aot/koperation_ids.c](../tools/aot/koperation_ids.c) | Bind compiler KOperation names and declared payload ID fields to image BTF. |
| ld.py | [tools/aot/ld.py](../tools/aot/ld.py) | Kbuild LD wrapper: replace sections before the existing objtool invocation. |
| link.py | [tools/aot/link.py](../tools/aot/link.py) | Replace native function sections before the normal vmlinux link. |
| manifest.py | [tools/aot/manifest.py](../tools/aot/manifest.py) | Turn the build guest's A1 export records into linker input. |
| native_cursor_abi.h | [tools/aot/native_cursor_abi.h](../tools/aot/native_cursor_abi.h) | Shared native cursor abi definitions for aot. |
| native_functions.c | [tools/aot/native_functions.c](../tools/aot/native_functions.c) | Enumerate actual native BTF call targets for census source resolution. |
| native_result_abi.h | [tools/aot/native_result_abi.h](../tools/aot/native_result_abi.h) | Shared native result abi definitions for aot. |
| native_scope.py | [tools/aot/native_scope.py](../tools/aot/native_scope.py) | Keep emitted bodies eligible; their source origin does not change the JIT verdict. |
| native_sections.py | [tools/aot/native_sections.py](../tools/aot/native_sections.py) | Place unmatched allocated inputs inside Linux's existing memory ranges. |
| native_sequence.py | [tools/aot/native_sequence.py](../tools/aot/native_sequence.py) | Carry native-sequence ELF records from the shared JIT into an A1 object. |
| native_sequence_probe.py | [tools/aot/native_sequence_probe.py](../tools/aot/native_sequence_probe.py) | Run the native-sequence runtime/AOT controls using canonical export filenames and the existing AOT link modules. |
| native_symbol_abi.h | [tools/aot/native_symbol_abi.h](../tools/aot/native_symbol_abi.h) | Shared native symbol abi definitions for aot. |
| patch_probe.py | [tools/aot/patch_probe.py](../tools/aot/patch_probe.py) | Load A1 objects through Linux's real alternatives/static-key/static-call patchers. |
| place_sections.py | [tools/aot/place_sections.py](../tools/aot/place_sections.py) | Restore source section placement for AOT definitions and derived helpers. |
| prepare.py | [tools/aot/prepare.py](../tools/aot/prepare.py) | Prepare source export plans; normalize object-path constant-pool maps to entry labels and preserve per-entry sidecars through explicit batch selection. |
| prepare_constants.py | [tools/aot/prepare_constants.py](../tools/aot/prepare_constants.py) | Add source constant pools to already emitted census objects. |
| prepare_image_inputs.py | [tools/aot/prepare_image_inputs.py](../tools/aot/prepare_image_inputs.py) | Re-emit retained LLVM with target bindings and compiler-owned pool metadata before linking native data sidecars in the existing input directory. |
| prepare_imports.py | [tools/aot/prepare_imports.py](../tools/aot/prepare_imports.py) | Resolve compiled callees absent from the producer's native BTF namespace. |
| recover_constants.cpp | [tools/aot/recover_constants.cpp](../tools/aot/recover_constants.cpp) | Recover data still named by a census result codec after ordinary LLVM DCE. |
| reemit.py | [tools/aot/reemit.py](../tools/aot/reemit.py) | Re-emit prepared boot inputs with a repaired upstream BPF backend. |
| replace.py | [tools/aot/replace.py](../tools/aot/replace.py) | Replace native extents, preserve patch ownership and retire anonymous jump tables read only by displaced code; retain JIT entry metadata without inserting instructions. |
| rung.py | [tools/aot/rung.py](../tools/aot/rung.py) | Configure tinyconfig with ordered shared feature fragments in one KBuild directory, including [filesystems](../configs/aot-filesystems.config) and [cgroups/namespaces](../configs/aot-isolation.config). |
| sections.py | [tools/aot/sections.py](../tools/aot/sections.py) | Read compiler section/binding pair records and actual emitted component entry symbols. |
| source_imports.cpp | [tools/aot/source_imports.cpp](../tools/aot/source_imports.cpp) | Resolve absent native imports from the census's already compiled bodies. |
| source_imports.h | [tools/aot/source_imports.h](../tools/aot/source_imports.h) | Close retained source providers for absent native and compiler-private call interfaces, preserving ordinary native C imports and exact provider ABI checks. |
| source_sections.cpp | [tools/aot/source_sections.cpp](../tools/aot/source_sections.cpp) | Recover original section metadata before the BPF admission object repacks it. |
| test_alternatives.py | [tools/aot/test_alternatives.py](../tools/aot/test_alternatives.py) | Check orphan side-code retirement and preservation of shared entries, public symbols, data pointers and native branch closure. |
| test_bind_koperations.py | [tools/aot/test_bind_koperations.py](../tools/aot/test_bind_koperations.py) | Check compiler KOperation binding, payload codecs and unchanged scalar values; compare actual JIT/AOT and native execution in KVM. |
| test_bisect.py | [tools/aot/test_bisect.py](../tools/aot/test_bisect.py) | Controls for multiple boot defects and interacting replacement sets. |
| test_bisect_imports.py | [tools/aot/test_bisect_imports.py](../tools/aot/test_bisect_imports.py) | An open missing-callee defect retains complete native caller bodies. |
| test_bisect_inputs.py | [tools/aot/test_bisect_inputs.py](../tools/aot/test_bisect_inputs.py) | A bisection keeps its exported bytes when the exporting lane retires them. |
| test_boot_outputs.py | [tools/aot/test_boot_outputs.py](../tools/aot/test_boot_outputs.py) | Boot comparison reports workload outputs; MEASURE owns image coverage. |
| test_boot_scope.py | [tools/aot/test_boot_scope.py](../tools/aot/test_boot_scope.py) | Read the actual initcall table, including console and PREL32 entries. |
| test_build_flags.py | [tools/aot/test_build_flags.py](../tools/aot/test_build_flags.py) | Native capture uses the current producer; relinking reuses its compiler flags. |
| test_capture_ranges.py | [tools/aot/test_capture_ranges.py](../tools/aot/test_capture_ranges.py) | Runtime constants belong to the instruction's function, not its section. |
| test_captures.py | [tools/aot/test_captures.py](../tools/aot/test_captures.py) | A different source fallback cannot displace a patched native implementation. |
| test_census.py | [tools/aot/test_census.py](../tools/aot/test_census.py) | AOT packaging controls and the shared production-batch register-call fixture used by the existing KVM comparison. |
| test_compile_class.py | [tools/aot/test_compile_class.py](../tools/aot/test_compile_class.py) | Check configured source compilation, completed-unit checkpoints, independent modules after extractor exits, and complete-split cache reuse. |
| test_constant_pools.py | [tools/aot/test_constant_pools.py](../tools/aot/test_constant_pools.py) | Check compiler pool BTF, exact allocation extents, immutable BPF bytes, pointer relocations and native link semantics. |
| test_empty_relocations.py | [tools/aot/test_empty_relocations.py](../tools/aot/test_empty_relocations.py) | Whole-image IBT validation handles valid empty ELF relocation sections. |
| test_entry_instruction_formats.py | [tools/aot/test_entry_instruction_formats.py](../tools/aot/test_entry_instruction_formats.py) | The native reader and patch journal agree on both original NOP formats. |
| test_export.py | [tools/aot/test_export.py](../tools/aot/test_export.py) | Test source/image layout, export failures, CLI transport and per-object verdict caching, including real KVM cold/warm exports. |
| test_extable.py | [tools/aot/test_extable.py](../tools/aot/test_extable.py) | BPF exception fixups remain scalars through native objtool and sorting. |
| test_function_sections.py | [tools/aot/test_function_sections.py](../tools/aot/test_function_sections.py) | Upstream LTO gives each special kernel function its own original section. |
| test_jit.py | [tools/aot/test_jit.py](../tools/aot/test_jit.py) | Native ELF/objtool controls for the JIT object's patch-record interface. |
| test_link.py | [tools/aot/test_link.py](../tools/aot/test_link.py) | Check native replacement, patch ownership and private jump-table retirement while preserving live readers and named storage. |
| test_native_scope.py | [tools/aot/test_native_scope.py](../tools/aot/test_native_scope.py) | Assembly origin cannot undo successful emission; actual ELF bodies still link. |
| test_native_sections.py | [tools/aot/test_native_sections.py](../tools/aot/test_native_sections.py) | A real ELF link keeps unknown assembly storage within native boot ranges. |
| test_native_sequence.py | [tools/aot/test_native_sequence.py](../tools/aot/test_native_sequence.py) | ELF-link diagnostics for C6 metadata; execution is checked separately in KVM. |
| test_native_source.py | [tools/aot/test_native_source.py](../tools/aot/test_native_source.py) | Non-LTO inputs follow their native compilation and object namespaces. |
| test_optional_catalogue.py | [tools/aot/test_optional_catalogue.py](../tools/aot/test_optional_catalogue.py) | Run the upstream resolver on optional and required kfunc catalogues; retain real entries and leave required missing IDs unchanged. |
| test_pass_cache.py | [tools/aot/test_pass_cache.py](../tools/aot/test_pass_cache.py) | Identical compiler plugins must not invalidate every native Kbuild input. |
| test_recover_constants.py | [tools/aot/test_recover_constants.py](../tools/aot/test_recover_constants.py) | Result codecs keep copied bytes or the actual native allocation. |
| test_reemit.py | [tools/aot/test_reemit.py](../tools/aot/test_reemit.py) | Check retained IR/re-emission and runnable tool retention across backend publication, hardlinks and filesystem boundaries. |
| test_refusal_screens.py | [tools/aot/test_refusal_screens.py](../tools/aot/test_refusal_screens.py) | Use real ELF linking to check removal of AOT admission predictions. |
| test_report.py | [tools/aot/test_report.py](../tools/aot/test_report.py) | An intermediate tracing-model refusal must not hide the actual load error. |
| test_result_driver.cpp | [tools/aot/test_result_driver.cpp](../tools/aot/test_result_driver.cpp) | Check result driver in aot. |
| test_results.py | [tools/aot/test_results.py](../tools/aot/test_results.py) | Native callers and compiled callers share the original aggregate result ABI. |
| test_rung.py | [tools/aot/test_rung.py](../tools/aot/test_rung.py) | Separate per-rung production unit compile/KVM load checks from production AOT build/boot comparisons; keep both selected by function_check. |
| test_section_metadata.py | [tools/aot/test_section_metadata.py](../tools/aot/test_section_metadata.py) | Source sections survive extraction, BPF emission and JIT collection. |
| test_section_refusals.py | [tools/aot/test_section_refusals.py](../tools/aot/test_section_refusals.py) | An export placement failure must never publish a partial native fallback. |
| test_sections.py | [tools/aot/test_sections.py](../tools/aot/test_sections.py) | New init definitions keep their lifetime without freeing escaped helpers. |
| test_source_imports.py | [tools/aot/test_source_imports.py](../tools/aot/test_source_imports.py) | Check native imports and shared constants, exact address aliases and indexed libbpf extern resolution; optimized GCC retains fatal allocation-size checks with zero/negative count controls. |
| test_storage_symbols.py | [tools/aot/test_storage_symbols.py](../tools/aot/test_storage_symbols.py) | The AOT producer keeps original local allocation names after full LTO. |
| test_symbol_driver.cpp | [tools/aot/test_symbol_driver.cpp](../tools/aot/test_symbol_driver.cpp) | Check symbol driver in aot. |
| test_symbols.py | [tools/aot/test_symbols.py](../tools/aot/test_symbols.py) | Native callers receive pointers after real census finite-result lowering. |
| test_varargs.py | [tools/aot/test_varargs.py](../tools/aot/test_varargs.py) | Trusted native varargs preserve the source call; ordinary proof still refuses. |
| x86.py | [tools/aot/x86.py](../tools/aot/x86.py) | Decode PC-relative fields and relax native branches with the upstream kernel x86 decoder. |
| x86_length.c | [tools/aot/x86_length.c](../tools/aot/x86_length.c) | Use the kernel's instruction decoder for native PC-relative field lengths. |

</details>

## Evaluation command

python3 -m tools.eval enters cli.py and dispatches commands.py handlers. measure.py owns the specified measurement command. ptview modules extract focused view experiments, and refusals.py reads saved diagnostics. The whole_image and baselines libraries below supply the existing handlers.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tools/eval/README.md](../tools/eval/README.md) | Documentation: Evaluation tools |
| __main__.py | [tools/eval/__main__.py](../tools/eval/__main__.py) | Expose the single evaluation command, including measure and baseline subcommands. |
| cli.py | [tools/eval/cli.py](../tools/eval/cli.py) | Dispatch evaluation subcommands to their library handlers while preserving their execution context. |
| commands.py | [tools/eval/commands.py](../tools/eval/commands.py) | Register evaluation and baseline subcommands and their library handlers. |
| conftest.py | [tools/eval/conftest.py](../tools/eval/conftest.py) | Use the eval libraries' command-line module names in pytest too. |
| measure.py | [tools/eval/measure.py](../tools/eval/measure.py) | Reuse one build for sequential rung preparation, compilation and upstream admission; retire declared outputs after publication while retaining inventories and receipts; compare AOT and verifier-first runtime paths with native Linux through the shared tools; join LIVEAOT per-copy publication/restore evidence to matching boots and native outputs. |
| ptview.py | [tools/eval/ptview.py](../tools/eval/ptview.py) | Run and extract the focused L8 KVM comparison; raw output stays in results/. |
| ptview_pcid.py | [tools/eval/ptview_pcid.py](../tools/eval/ptview_pcid.py) | L8b capability-labelled microbenchmarks and concurrent read(2) controls. Uses the existing evaluation text reader through an import alias. |
| refusals.py | [tools/eval/refusals.py](../tools/eval/refusals.py) | Inventory refusal diagnostics and match them to retained function failures. Uses the existing evaluation text reader through an import alias. |
| test_cli.py | [tools/eval/test_cli.py](../tools/eval/test_cli.py) | Command controls for controller identity, arguments and exits. |
| test_measure.py | [tools/eval/test_measure.py](../tools/eval/test_measure.py) | Counts use original definitions and failed evidence stays unknown. |

</details>

## Whole-image evaluation libraries

run.py orchestrates compiler and guest work; it calls shared compiler and runtime modules. runtime/link/pipeline.py owns compiler commands, outcomes and saved recipes; run.py supplies its existing cache executor. The remaining modules handle inputs, cached offline results, scoped diagnostics, retained evidence and comparisons. image_workloads.py supplies the common workload script and comparison functions; the same loop now runs AOT boot comparisons. Only the measurement command supplies coverage.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| admission_losses.py | [tools/eval/whole_image/admission_losses.py](../tools/eval/whole_image/admission_losses.py) | Named loss triage from completed, comparable original-function tables. |
| admitted_sources.py | [tools/eval/whole_image/admitted_sources.py](../tools/eval/whole_image/admitted_sources.py) | Keep admitted typed IR as compressed runtime inputs, separate from build units. |
| benchmark_cache.py | [tools/eval/whole_image/benchmark_cache.py](../tools/eval/whole_image/benchmark_cache.py) | Real KVM cache controls; bounded timing, never a whole-image speed claim. |
| busybox_coverage.py | [tools/eval/whole_image/busybox_coverage.py](../tools/eval/whole_image/busybox_coverage.py) | Join canonical BusyBox trace names to measured whole-image closure flags. |
| cache.py | [tools/eval/whole_image/cache.py](../tools/eval/whole_image/cache.py) | Content-addressed experiment outputs, never a runtime/verifier code cache. Uses publication.digest for byte hashing; its standalone import needs no repository package path. |
| cache_budget.py | [tools/eval/whole_image/cache_budget.py](../tools/eval/whole_image/cache_budget.py) | Bound offline cache writes after the observed node-scratch eviction. |
| cache_input_links.py | [tools/eval/whole_image/cache_input_links.py](../tools/eval/whole_image/cache_input_links.py) | Share immutable compression only when the run keeps its own file reference. |
| call_free_closure.py | [tools/eval/whole_image/call_free_closure.py](../tools/eval/whole_image/call_free_closure.py) | Audit call-free source leaves against their actual admitted ELF and receipt. |
| checkpoint_delta.py | [tools/eval/whole_image/checkpoint_delta.py](../tools/eval/whole_image/checkpoint_delta.py) | Compare immutable named prefixes, preserving own and complete-load stops. Uses call_free_closure.complete_loaded for the diagnostic complete-load decision. |
| closed_status.py | [tools/eval/whole_image/closed_status.py](../tools/eval/whole_image/closed_status.py) | Short canonical census headline; counts and cause examples live in CSV. |
| closure_events.py | [tools/eval/whole_image/closure_events.py](../tools/eval/whole_image/closure_events.py) | Inventory declared exception-entry obligations without inferring reachability. |
| compile_queue_driver.cpp | [tools/eval/whole_image/compile_queue_driver.cpp](../tools/eval/whole_image/compile_queue_driver.cpp) | Implement compile queue driver in whole image. |
| compile_queue_fixture.c | [tools/eval/whole_image/compile_queue_fixture.c](../tools/eval/whole_image/compile_queue_fixture.c) | Test input for whole image: compile queue fixture. |
| compile_results.py | [tools/eval/whole_image/compile_results.py](../tools/eval/whole_image/compile_results.py) | Reuse terminal offline compilation outcomes in packed whole-image or raw source-unit layouts without restoring every stage. |
| compiled_calls.py | [tools/eval/whole_image/compiled_calls.py](../tools/eval/whole_image/compiled_calls.py) | Retain emitted call data for historical diagnostics without load screening. |
| compiler_checkpoint.py | [tools/eval/whole_image/compiler_checkpoint.py](../tools/eval/whole_image/compiler_checkpoint.py) | Publish joined compiler outcomes before load preparation, without new tools. |
| component_census.py | [tools/eval/whole_image/component_census.py](../tools/eval/whole_image/component_census.py) | Compile and measure the compiler's components in KVM. |
| component_load.c | [tools/eval/whole_image/component_load.c](../tools/eval/whole_image/component_load.c) | Measure a component through the production image loader, without publishing or executing it. The same object is tried separately in each requested tier. |
| component_replay.py | [tools/eval/whole_image/component_replay.py](../tools/eval/whole_image/component_replay.py) | Replace rebuilt component records and prepare one whole-image transaction. |
| context_admit.py | [tools/eval/whole_image/context_admit.py](../tools/eval/whole_image/context_admit.py) | Use the shared source pipeline to distinguish body admission from entry refusal. |
| context_finish.py | [tools/eval/whole_image/context_finish.py](../tools/eval/whole_image/context_finish.py) | Archive the scoped compiler inputs and replay body/entry reporting independently. |
| context_readmission.py | [tools/eval/whole_image/context_readmission.py](../tools/eval/whole_image/context_readmission.py) | Reprepare the measured context-repair cut through the ordinary shared compiler. |
| context_report.py | [tools/eval/whole_image/context_report.py](../tools/eval/whole_image/context_report.py) | Summarize actual host entry refusals and separately attributed KVM body loads. |
| context_retire.py | [tools/eval/whole_image/context_retire.py](../tools/eval/whole_image/context_retire.py) | Retire the scoped readmission build after its exact analysis and CSVs are pushed. |
| durable_inputs.py | [tools/eval/whole_image/durable_inputs.py](../tools/eval/whole_image/durable_inputs.py) | Retain reusable compiler inputs independently of the disposable node cache. |
| entry_tools.py | [tools/eval/whole_image/entry_tools.py](../tools/eval/whole_image/entry_tools.py) | Build the existing component entry tools; retain their small source closure. |
| epoch_status.py | [tools/eval/whole_image/epoch_status.py](../tools/eval/whole_image/epoch_status.py) | Keep the census sections of STATUS on one published measurement cohort. |
| evidence.py | [tools/eval/whole_image/evidence.py](../tools/eval/whole_image/evidence.py) | Publish the batch's measured analysis and small CSV before raw cleanup. |
| field_metadata.py | [tools/eval/whole_image/field_metadata.py](../tools/eval/whole_image/field_metadata.py) | Retain C++ source-write and field-invariant metadata in normal builds. |
| full_comparison.py | [tools/eval/whole_image/full_comparison.py](../tools/eval/whole_image/full_comparison.py) | Compare the completed epoch, without rerunning compilation or verification. |
| full_detail.py | [tools/eval/whole_image/full_detail.py](../tools/eval/whole_image/full_detail.py) | Extract completed-epoch closure, cache and link-gap tables from frozen data. Uses hub_checks.read for retained compressed JSON artifacts. |
| function_selection.py | [tools/eval/whole_image/function_selection.py](../tools/eval/whole_image/function_selection.py) | Select diagnostic roots with their real eBPF callee closure. |
| headline_attribution.py | [tools/eval/whole_image/headline_attribution.py](../tools/eval/whole_image/headline_attribution.py) | Freeze the coordinator's observed headline drop and subsequent checked gains. |
| headline_changes.py | [tools/eval/whole_image/headline_changes.py](../tools/eval/whole_image/headline_changes.py) | Explain named link and witness gains/losses against published headline values. |
| helper_closure.py | [tools/eval/whole_image/helper_closure.py](../tools/eval/whole_image/helper_closure.py) | Read-only closure audit of actual globally admitted roots and real helpers. |
| hint_triage.py | [tools/eval/whole_image/hint_triage.py](../tools/eval/whole_image/hint_triage.py) | Classify saved open-census stops; never assert facts or issue verifier loads. |
| hub_board.py | [tools/eval/whole_image/hub_board.py](../tools/eval/whole_image/hub_board.py) | Keep scoped hub measurements beside, and distinct from, full-run totals. |
| hub_checks.py | [tools/eval/whole_image/hub_checks.py](../tools/eval/whole_image/hub_checks.py) | Scoped, pushed-rule hub feedback; the separate full watcher stays running. |
| hub_sources.py | [tools/eval/whole_image/hub_sources.py](../tools/eval/whole_image/hub_sources.py) | Capture committed compiler sources, native backend recipes, aliases and matching fixtures; build with the existing recipes. |
| image_tiers.py | [tools/eval/whole_image/image_tiers.py](../tools/eval/whole_image/image_tiers.py) | Prepare a verifier-first image transaction in bounded component batches. |
| image_workloads.py | [tools/eval/whole_image/image_workloads.py](../tools/eval/whole_image/image_workloads.py) | Run native, AOT, entry-linked and baseline workload arms through one per-cycle comparison and timing loop; capture and compare declared null character streams as binary host output. Select the shared block-input transport for complete runtime inputs. |
| kernel_comparison.py | [tools/eval/whole_image/kernel_comparison.py](../tools/eval/whole_image/kernel_comparison.py) | Join audited stock/L1 measurements without reusing image-local bindings. |
| kernel_transition.py | [tools/eval/whole_image/kernel_transition.py](../tools/eval/whole_image/kernel_transition.py) | Switch the sole controller at a completed stock boundary, freezing that arm. |
| link_headline.py | [tools/eval/whole_image/link_headline.py](../tools/eval/whole_image/link_headline.py) | Keep the coordinator's link headline independent of application trial counts. |
| linked_authority.py | [tools/eval/whole_image/linked_authority.py](../tools/eval/whole_image/linked_authority.py) | Declare source writes after linking, scoped to the actual loaded object. |
| module_readiness.py | [tools/eval/whole_image/module_readiness.py](../tools/eval/whole_image/module_readiness.py) | Read saved KVM verdicts and a read-only canonical LLVM module census. |
| native_callers.py | [tools/eval/whole_image/native_callers.py](../tools/eval/whole_image/native_callers.py) | Cause-first feedback for original callers of compiler-marked kfunc imports. |
| native_dependencies.py | [tools/eval/whole_image/native_dependencies.py](../tools/eval/whole_image/native_dependencies.py) | Track native call boundaries separately from each definition's actual backend result. |
| object_closure.py | [tools/eval/whole_image/object_closure.py](../tools/eval/whole_image/object_closure.py) | Audit emitted call closures using exact P9 objects and actual kernel receipts. |
| open_image_frontier.py | [tools/eval/whole_image/open_image_frontier.py](../tools/eval/whole_image/open_image_frontier.py) | Reparse only published open-image batches; do not run a compiler or guest. Uses hub_checks.read for retained compressed JSON artifacts. |
| open_image_watch.py | [tools/eval/whole_image/open_image_watch.py](../tools/eval/whole_image/open_image_watch.py) | Own the sole image-wide open-boundary census and refresh committed rules. |
| owned_rows.py | [tools/eval/whole_image/owned_rows.py](../tools/eval/whole_image/owned_rows.py) | Commit explicit evidence paths and owned table rows without foreign hunks. |
| prefix_refresh.py | [tools/eval/whole_image/prefix_refresh.py](../tools/eval/whole_image/prefix_refresh.py) | Refresh named deltas and emitted closure using existing P9 artifacts only. |
| prefix_report.py | [tools/eval/whole_image/prefix_report.py](../tools/eval/whole_image/prefix_report.py) | Derive cause-first clusters and matched closure movement from frozen snapshots. |
| preparation_results.py | [tools/eval/whole_image/preparation_results.py](../tools/eval/whole_image/preparation_results.py) | Reuse finished offline load preparation without restoring intermediate IR. |
| prepare_l1_image.py | [tools/eval/whole_image/prepare_l1_image.py](../tools/eval/whole_image/prepare_l1_image.py) | Build a committed generic kernel; reuse the shared module file digest. |
| publication.py | [tools/eval/whole_image/publication.py](../tools/eval/whole_image/publication.py) | Share publication and upstream integration; merge incoming history with staged and unstaged drafts separately, refresh working files, and preserve true conflict refusals. |
| publish_step.py | [tools/eval/whole_image/publish_step.py](../tools/eval/whole_image/publish_step.py) | Publish an explicit verified WK selection through the shared Git workflow. |
| reachability.py | [tools/eval/whole_image/reachability.py](../tools/eval/whole_image/reachability.py) | Reuse source-graph closures across mutually recursive functions. |
| read_call_free_closure.py | [tools/eval/whole_image/read_call_free_closure.py](../tools/eval/whole_image/read_call_free_closure.py) | Replay closure claims from captured LLVM views, without cache or ELF parser. |
| read_helper_closure.py | [tools/eval/whole_image/read_helper_closure.py](../tools/eval/whole_image/read_helper_closure.py) | Replay real-helper closure evidence from LLVM output; no cache/ELF parser. |
| rebuild_snapshot.py | [tools/eval/whole_image/rebuild_snapshot.py](../tools/eval/whole_image/rebuild_snapshot.py) | Retain committed compiler assets, kernel headers in every directory and the tools SDK; repair missing cached inputs without replacing retained patches; rebuild tools from recorded commands. |
| regression_matrix.py | [tools/eval/whole_image/regression_matrix.py](../tools/eval/whole_image/regression_matrix.py) | Cross retained compiler snapshots with the historical and current recipes. Uses rebuild_snapshot.py for compressed JSON writing. |
| regression_sources.py | [tools/eval/whole_image/regression_sources.py](../tools/eval/whole_image/regression_sources.py) | Retain actual typed inputs for regressions before generated-unit retirement. |
| report.py | [tools/eval/whole_image/report.py](../tools/eval/whole_image/report.py) | Reports only: join M2 idiom candidates and derive current-batch closures. |
| restore_unit_inputs.py | [tools/eval/whole_image/restore_unit_inputs.py](../tools/eval/whole_image/restore_unit_inputs.py) | Recover exact archived source units and retain them outside the offline cache. Uses publication.digest for byte hashing; its standalone import needs no repository package path. |
| resume_open_image.py | [tools/eval/whole_image/resume_open_image.py](../tools/eval/whole_image/resume_open_image.py) | Resume a frozen census after a reporting failure, retaining compiled bytes. |
| retain_link_inputs.py | [tools/eval/whole_image/retain_link_inputs.py](../tools/eval/whole_image/retain_link_inputs.py) | Keep generated compressed phase inputs ahead of legacy source pruning. |
| retention.py | [tools/eval/whole_image/retention.py](../tools/eval/whole_image/retention.py) | Retain consumed comparison/cache inputs after published raw retirement. |
| retire_eval_raw.py | [tools/eval/whole_image/retire_eval_raw.py](../tools/eval/whole_image/retire_eval_raw.py) | Retire one explicitly named inactive WK raw corpus after exact evidence push. |
| retire_open_intermediates.py | [tools/eval/whole_image/retire_open_intermediates.py](../tools/eval/whole_image/retire_open_intermediates.py) | Remove completed, superseded open-census units after their data is pushed. |
| run.py | [tools/eval/whole_image/run.py](../tools/eval/whole_image/run.py) | Coordinate the shared compiler and cache, attempt source definitions before any native decision, and schedule diagnostic loads; send remaining assembly to the backend without a separate default lifting-report pass, while preserving explicit frozen recipes. |
| running_coverage.py | [tools/eval/whole_image/running_coverage.py](../tools/eval/whole_image/running_coverage.py) | Attribute recorded running-image tiers; never decide whether code may load. |
| runtime_scopes.py | [tools/eval/whole_image/runtime_scopes.py](../tools/eval/whole_image/runtime_scopes.py) | Attribute verifier-used options to named functions in each loaded program. |
| scheduler_current_gap.py | [tools/eval/whole_image/scheduler_current_gap.py](../tools/eval/whole_image/scheduler_current_gap.py) | Join the complete current scheduler verdict cut to checked historical link names. |
| scheduler_kinds.py | [tools/eval/whole_image/scheduler_kinds.py](../tools/eval/whole_image/scheduler_kinds.py) | Reporting categories for original scheduler functions, not verifier causes. |
| scope_affected.py | [tools/eval/whole_image/scope_affected.py](../tools/eval/whole_image/scope_affected.py) | Find changed load inputs from real ELF imports, retaining source closure. |
| scope_argument_records.py | [tools/eval/whole_image/scope_argument_records.py](../tools/eval/whole_image/scope_argument_records.py) | Report compiler-owned argument profiles over saved complete populations. |
| scope_arguments.py | [tools/eval/whole_image/scope_arguments.py](../tools/eval/whole_image/scope_arguments.py) | Scan every compiled original for experimental A/B argument contracts. Uses scope_failures.write for evaluation CSV output; compiler-side writers remain independent of evaluation imports. |
| scope_body_records.py | [tools/eval/whole_image/scope_body_records.py](../tools/eval/whole_image/scope_body_records.py) | Read emitted-body scope facts over complete, saved compiled populations. Uses scope_interval.py for compressed JSON and JSONL reading. |
| scope_btf_compare.py | [tools/eval/whole_image/scope_btf_compare.py](../tools/eval/whole_image/scope_btf_compare.py) | Compare emitted BTF graphs, retaining every type, name and annotation. |
| scope_btf_interfaces.py | [tools/eval/whole_image/scope_btf_interfaces.py](../tools/eval/whole_image/scope_btf_interfaces.py) | Read actual BTF function interfaces for compiler/import diagnostics. |
| scope_callx_replay.py | [tools/eval/whole_image/scope_callx_replay.py](../tools/eval/whole_image/scope_callx_replay.py) | Compile retained units with the register-call ABI and compare saved objects. |
| scope_callx_report.py | [tools/eval/whole_image/scope_callx_report.py](../tools/eval/whole_image/scope_callx_report.py) | Report the complete indirect-call class and retained compiler controls. |
| scope_class_compile.py | [tools/eval/whole_image/scope_class_compile.py](../tools/eval/whole_image/scope_class_compile.py) | Compare an entire selected compiler class with retained source preparation. |
| scope_class_load.py | [tools/eval/whole_image/scope_class_load.py](../tools/eval/whole_image/scope_class_load.py) | Load both compiler variants of a measured class using the saved WK recipe. |
| scope_codegen.py | [tools/eval/whole_image/scope_codegen.py](../tools/eval/whole_image/scope_codegen.py) | Compare scope-only variants with every original compiled ELF. Uses tools/aot/elf.py for section decoding and preserves NOBITS filtering. |
| scope_compile_failures.py | [tools/eval/whole_image/scope_compile_failures.py](../tools/eval/whole_image/scope_compile_failures.py) | Rank a completed compiler checkpoint separately from pending admission. Uses scope_interval.py for compressed JSON and JSONL reading. |
| scope_compiler_report.py | [tools/eval/whole_image/scope_compiler_report.py](../tools/eval/whole_image/scope_compiler_report.py) | Count scope compiler deltas over the complete baseline, not selected pairs. Uses scope_report.table and scope_class_load.save for shared report output. |
| scope_composition.py | [tools/eval/whole_image/scope_composition.py](../tools/eval/whole_image/scope_composition.py) | Measure source-contract retention across optional C and E preparation. |
| scope_context_inventory.py | [tools/eval/whole_image/scope_context_inventory.py](../tools/eval/whole_image/scope_context_inventory.py) | Measure positive CPU/context scope observations over all compiled functions. |
| scope_extract_variants.py | [tools/eval/whole_image/scope_extract_variants.py](../tools/eval/whole_image/scope_extract_variants.py) | Extract changed prepared functions with the baseline's real unit reader. |
| scope_failures.py | [tools/eval/whole_image/scope_failures.py](../tools/eval/whole_image/scope_failures.py) | Rank saved whole-image first failures; never infer an option's gain. |
| scope_field_bindings.c | [tools/eval/whole_image/scope_field_bindings.c](../tools/eval/whole_image/scope_field_bindings.c) | Host diagnostic: compare the existing C authority binder on actual ELF func_info, before and after removing common rows that cannot bind. |
| scope_fields.py | [tools/eval/whole_image/scope_fields.py](../tools/eval/whole_image/scope_fields.py) | Stage shared or smaller field tables with identical bound permissions. |
| scope_fixture.py | [tools/eval/whole_image/scope_fixture.py](../tools/eval/whole_image/scope_fixture.py) | Measure the experimental C field interface in one synthetic KVM fixture. |
| scope_follow.py | [tools/eval/whole_image/scope_follow.py](../tools/eval/whole_image/scope_follow.py) | Drain completed scope objects while the whole-image preparation continues. |
| scope_header_rebuild.py | [tools/eval/whole_image/scope_header_rebuild.py](../tools/eval/whole_image/scope_header_rebuild.py) | Rebuild a header's compiler consumers from retained commands and source trees. |
| scope_integer_record.py | [tools/eval/whole_image/scope_integer_record.py](../tools/eval/whole_image/scope_integer_record.py) | Build and compare single-register C record calls in real KVM guests. |
| scope_integer_record_report.py | [tools/eval/whole_image/scope_integer_record_report.py](../tools/eval/whole_image/scope_integer_record_report.py) | Extract compiler, tier and KVM results for the C record result class. |
| scope_interval.py | [tools/eval/whole_image/scope_interval.py](../tools/eval/whole_image/scope_interval.py) | Read finished scope intervals without changing workers, verdicts or tiers. |
| scope_load.py | [tools/eval/whole_image/scope_load.py](../tools/eval/whole_image/scope_load.py) | Load scope variants with the existing census loader in a shared KVM guest. |
| scope_log_storage.py | [tools/eval/whole_image/scope_log_storage.py](../tools/eval/whole_image/scope_log_storage.py) | Check cold-loader record storage, without loading an eBPF program. |
| scope_native_report.py | [tools/eval/whole_image/scope_native_report.py](../tools/eval/whole_image/scope_native_report.py) | Read whole-function native registration and compiler-class measurements. |
| scope_object_report.py | [tools/eval/whole_image/scope_object_report.py](../tools/eval/whole_image/scope_object_report.py) | Compare complete per-function compiler output; infer no verifier gain. |
| scope_rank.py | [tools/eval/whole_image/scope_rank.py](../tools/eval/whole_image/scope_rank.py) | Rank finished A-D comparisons; incomplete measurements have no gain order. |
| scope_ready.py | [tools/eval/whole_image/scope_ready.py](../tools/eval/whole_image/scope_ready.py) | Verify finished scope load objects while their preparation continues. |
| scope_records.py | [tools/eval/whole_image/scope_records.py](../tools/eval/whole_image/scope_records.py) | Read compiler scope metadata without assigning admission or final tiers. |
| scope_report.py | [tools/eval/whole_image/scope_report.py](../tools/eval/whole_image/scope_report.py) | Join scope candidates and frozen names without inventing final tiers. |
| scope_result_width.py | [tools/eval/whole_image/scope_result_width.py](../tools/eval/whole_image/scope_result_width.py) | Compare native-result normalization and regenerate changed compiled units. |
| scope_results.py | [tools/eval/whole_image/scope_results.py](../tools/eval/whole_image/scope_results.py) | Reuse compiler observations only across load retries of unchanged units. |
| scope_saved.py | [tools/eval/whole_image/scope_saved.py](../tools/eval/whole_image/scope_saved.py) | Recover complete records from an interrupted finite scope loader session. |
| scope_snapshot.py | [tools/eval/whole_image/scope_snapshot.py](../tools/eval/whole_image/scope_snapshot.py) | Snapshot finished, separate scope cohorts without assigning whole-image gains. Uses scope_interval.py for compressed JSON and JSONL reading. |
| scope_source_arguments.py | [tools/eval/whole_image/scope_source_arguments.py](../tools/eval/whole_image/scope_source_arguments.py) | Inspect A/B before preparation, retaining previously uncompiled originals. |
| scope_terminal_authority.py | [tools/eval/whole_image/scope_terminal_authority.py](../tools/eval/whole_image/scope_terminal_authority.py) | Compare source-authority collectors on a class of saved terminal units. Uses scope_report.table and scope_class_load.save for shared report output. |
| scratch.py | [tools/eval/whole_image/scratch.py](../tools/eval/whole_image/scratch.py) | Place regenerable compilation work beside an explicitly relocated cache. |
| scratch_space.py | [tools/eval/whole_image/scratch_space.py](../tools/eval/whole_image/scratch_space.py) | Place regenerable work on node disk under the authorized lane scratch budget. |
| seed_cache.py | [tools/eval/whole_image/seed_cache.py](../tools/eval/whole_image/seed_cache.py) | Import complete real KVM records while their measured objects still exist. |
| single_pass_benchmark.py | [tools/eval/whole_image/single_pass_benchmark.py](../tools/eval/whole_image/single_pass_benchmark.py) | Sequential full-image single-pass replay after the first cache bootstrap. |
| source_dependency_frontier.py | [tools/eval/whole_image/source_dependency_frontier.py](../tools/eval/whole_image/source_dependency_frontier.py) | Rank original-IR dependencies without changing open-boundary verdicts. |
| subprograms.py | [tools/eval/whole_image/subprograms.py](../tools/eval/whole_image/subprograms.py) | Attribute stock global-function checks separately from the whole load. |
| terminal_authority.py | [tools/eval/whole_image/terminal_authority.py](../tools/eval/whole_image/terminal_authority.py) | Supplement source write declarations with checked terminal-source footprints. |
| terminal_retention.py | [tools/eval/whole_image/terminal_retention.py](../tools/eval/whole_image/terminal_retention.py) | Publish and share closed compiler inputs while a frozen full run continues. |
| test_admission_losses.py | [tools/eval/whole_image/test_admission_losses.py](../tools/eval/whole_image/test_admission_losses.py) | Host reporting controls; no compilation or KVM verdict is generated. |
| test_admitted_sources.py | [tools/eval/whole_image/test_admitted_sources.py](../tools/eval/whole_image/test_admitted_sources.py) | Retirement must preserve real admitted input bytes and explicit missing units. |
| test_batch.py | [tools/eval/whole_image/test_batch.py](../tools/eval/whole_image/test_batch.py) | Observed batch hazards: closure propagation, diagnostic attribution, extraction. |
| test_blob_reuse.py | [tools/eval/whole_image/test_blob_reuse.py](../tools/eval/whole_image/test_blob_reuse.py) | Bounded reuse retains validated bytes and observes changed cache files. |
| test_busybox_coverage.py | [tools/eval/whole_image/test_busybox_coverage.py](../tools/eval/whole_image/test_busybox_coverage.py) | Check busybox coverage in whole image. |
| test_cache.py | [tools/eval/whole_image/test_cache.py](../tools/eval/whole_image/test_cache.py) | Cache invalidation and reuse must preserve real compiler/stock evidence. |
| test_cache_budget.py | [tools/eval/whole_image/test_cache_budget.py](../tools/eval/whole_image/test_cache_budget.py) | Controls for the observed unbounded and lost node cache backing. |
| test_cache_gc.py | [tools/eval/whole_image/test_cache_gc.py](../tools/eval/whole_image/test_cache_gc.py) | Live cache retention, LRU eviction and reference misses use real files. |
| test_cache_input_links.py | [tools/eval/whole_image/test_cache_input_links.py](../tools/eval/whole_image/test_cache_input_links.py) | Check cache input links in whole image. |
| test_call_free_closure.py | [tools/eval/whole_image/test_call_free_closure.py](../tools/eval/whole_image/test_call_free_closure.py) | Read actual LLVM ELF; reject outgoing edges without running fixture code. |
| test_callback_retained_parameters.py | [tools/eval/whole_image/test_callback_retained_parameters.py](../tools/eval/whole_image/test_callback_retained_parameters.py) | Replay saved whole-image emitter failures with a paired metadata repair. |
| test_canonical_watch_boundary.py | [tools/eval/whole_image/test_canonical_watch_boundary.py](../tools/eval/whole_image/test_canonical_watch_boundary.py) | Retired native-boundary requests must not redirect a completed census. |
| test_cause_reporting.py | [tools/eval/whole_image/test_cause_reporting.py](../tools/eval/whole_image/test_cause_reporting.py) | Keep linked compiler stops distinct from body verdicts, grouped by cause. |
| test_checkpoint_delta.py | [tools/eval/whole_image/test_checkpoint_delta.py](../tools/eval/whole_image/test_checkpoint_delta.py) | Real own-body positives must not erase a rejected helper/load stop. |
| test_closed_status.py | [tools/eval/whole_image/test_closed_status.py](../tools/eval/whole_image/test_closed_status.py) | Check closed status in whole image. |
| test_compile_failure.py | [tools/eval/whole_image/test_compile_failure.py](../tools/eval/whole_image/test_compile_failure.py) | Infrastructure failures stop this run's extraction, not Linux function bodies. |
| test_compile_materialization.py | [tools/eval/whole_image/test_compile_materialization.py](../tools/eval/whole_image/test_compile_materialization.py) | Warm terminal hits need no IR files; misses still compile the real unit. |
| test_compile_queue_guest.py | [tools/eval/whole_image/test_compile_queue_guest.py](../tools/eval/whole_image/test_compile_queue_guest.py) | Execute real compiler outputs from the existing queue and from an independent source module bracketed by real extraction failures. |
| test_compile_results.py | [tools/eval/whole_image/test_compile_results.py](../tools/eval/whole_image/test_compile_results.py) | Terminal reuse must retain real outputs and invalidate relevant passes. |
| test_compiler_checkpoint.py | [tools/eval/whole_image/test_compiler_checkpoint.py](../tools/eval/whole_image/test_compiler_checkpoint.py) | Joined compile feedback keeps source names and descriptor comparisons honest. |
| test_compiler_snapshot_tools.py | [tools/eval/whole_image/test_compiler_snapshot_tools.py](../tools/eval/whole_image/test_compiler_snapshot_tools.py) | Explicit compiler artifacts must survive a snapshot older than that tool. |
| test_completed_closure_watch.py | [tools/eval/whole_image/test_completed_closure_watch.py](../tools/eval/whole_image/test_completed_closure_watch.py) | Host controls for terminal-cohort reporting; these never execute a guest. |
| test_component_census.py | [tools/eval/whole_image/test_component_census.py](../tools/eval/whole_image/test_component_census.py) | Component failures, private copies and tier attribution use real products. |
| test_component_context_diagnostics.py | [tools/eval/whole_image/test_component_context_diagnostics.py](../tools/eval/whole_image/test_component_context_diagnostics.py) | A real W2 context-width rejection keeps its named member and class. |
| test_component_dispatch.py | [tools/eval/whole_image/test_component_dispatch.py](../tools/eval/whole_image/test_component_dispatch.py) | The main census command uses component packaging for fresh full runs. |
| test_deferred_cache.py | [tools/eval/whole_image/test_deferred_cache.py](../tools/eval/whole_image/test_deferred_cache.py) | Validated cached stages need disk input only when their successor executes. |
| test_durable_inputs.py | [tools/eval/whole_image/test_durable_inputs.py](../tools/eval/whole_image/test_durable_inputs.py) | Check durable inputs in whole image. |
| test_epoch_status.py | [tools/eval/whole_image/test_epoch_status.py](../tools/eval/whole_image/test_epoch_status.py) | Prevent the observed mixed-cohort STATUS counts and failure ranking. |
| test_evidence.py | [tools/eval/whole_image/test_evidence.py](../tools/eval/whole_image/test_evidence.py) | Cleanup must retain measured raw when its required publication fails. |
| test_field_authority_protocol.py | [tools/eval/whole_image/test_field_authority_protocol.py](../tools/eval/whole_image/test_field_authority_protocol.py) | Changed write permissions cannot reuse a previous verifier verdict. |
| test_field_metadata.py | [tools/eval/whole_image/test_field_metadata.py](../tools/eval/whole_image/test_field_metadata.py) | Retain complete generated records and preserve frozen tool interfaces. |
| test_frontier_phases.py | [tools/eval/whole_image/test_frontier_phases.py](../tools/eval/whole_image/test_frontier_phases.py) | The same measured first stop belongs to exactly one compilation phase. |
| test_frozen_source_tiers.py | [tools/eval/whole_image/test_frozen_source_tiers.py](../tools/eval/whole_image/test_frozen_source_tiers.py) | Check frozen source tiers in whole image. |
| test_function_selection.py | [tools/eval/whole_image/test_function_selection.py](../tools/eval/whole_image/test_function_selection.py) | Check whole-image function selection, frozen command dispatch and incomplete-cache asset repair. |
| test_guest_fields.py | [tools/eval/whole_image/test_guest_fields.py](../tools/eval/whole_image/test_guest_fields.py) | Exercise the real guest shell transport with distinct linked authorities. |
| test_headline_changes.py | [tools/eval/whole_image/test_headline_changes.py](../tools/eval/whole_image/test_headline_changes.py) | Named transitions preserve the observed withdrawal and concurrent gains. |
| test_hint_triage.py | [tools/eval/whole_image/test_hint_triage.py](../tools/eval/whole_image/test_hint_triage.py) | Host controls for observed stop scope and censored hint ceilings. |
| test_hub_board.py | [tools/eval/whole_image/test_hub_board.py](../tools/eval/whole_image/test_hub_board.py) | Check hub board in whole image. |
| test_hub_checks.py | [tools/eval/whole_image/test_hub_checks.py](../tools/eval/whole_image/test_hub_checks.py) | Check hub checks in whole image. |
| test_hub_sources.py | [tools/eval/whole_image/test_hub_sources.py](../tools/eval/whole_image/test_hub_sources.py) | Committed source capture and real offline cache recipe reuse (host controls). |
| test_image.py | [tools/eval/whole_image/test_image.py](../tools/eval/whole_image/test_image.py) | Matched descriptor BTF/image selection, with optional real WK KVM load. |
| test_image_tiers.py | [tools/eval/whole_image/test_image_tiers.py](../tools/eval/whole_image/test_image_tiers.py) | Check image tiers in whole image. |
| test_input_transitions.py | [tools/eval/whole_image/test_input_transitions.py](../tools/eval/whole_image/test_input_transitions.py) | Host reporting controls; these fixtures are not execution evidence. |
| test_inventory_cache.py | [tools/eval/whole_image/test_inventory_cache.py](../tools/eval/whole_image/test_inventory_cache.py) | Inventory reuse crosses output paths but never input or reader changes. |
| test_kernel_comparison.py | [tools/eval/whole_image/test_kernel_comparison.py](../tools/eval/whole_image/test_kernel_comparison.py) | Host-only controls for joining independently audited guest arms. |
| test_kernel_transition.py | [tools/eval/whole_image/test_kernel_transition.py](../tools/eval/whole_image/test_kernel_transition.py) | Check kernel transition in whole image. |
| test_leaf_symbols.py | [tools/eval/whole_image/test_leaf_symbols.py](../tools/eval/whole_image/test_leaf_symbols.py) | Leaf routing must retain real unresolved symbols across offline reuse. |
| test_libbpf_archive.py | [tools/eval/whole_image/test_libbpf_archive.py](../tools/eval/whole_image/test_libbpf_archive.py) | The refreshed L1 loader must transport pre-load field authority. |
| test_library_selection.py | [tools/eval/whole_image/test_library_selection.py](../tools/eval/whole_image/test_library_selection.py) | Check library selection in whole image. |
| test_link_headline.py | [tools/eval/whole_image/test_link_headline.py](../tools/eval/whole_image/test_link_headline.py) | Protect the observed headline confusion between trials and image coverage. |
| test_linked_authority.py | [tools/eval/whole_image/test_linked_authority.py](../tools/eval/whole_image/test_linked_authority.py) | Linked writes and same-named private helpers stay local to one load. |
| test_load_ownership.py | [tools/eval/whole_image/test_load_ownership.py](../tools/eval/whole_image/test_load_ownership.py) | Keep an observed L1 map-lease stop distinct from a body rejection. |
| test_loader_quiet_diagnostics.py | [tools/eval/whole_image/test_loader_quiet_diagnostics.py](../tools/eval/whole_image/test_loader_quiet_diagnostics.py) | Quiet loads retain only actual named independent-body evidence. |
| test_native_call_diagnostics.py | [tools/eval/whole_image/test_native_call_diagnostics.py](../tools/eval/whole_image/test_native_call_diagnostics.py) | Keep actual native call contract failures distinct from target permission. |
| test_native_callers.py | [tools/eval/whole_image/test_native_callers.py](../tools/eval/whole_image/test_native_callers.py) | Check native callers in whole image. |
| test_native_dependencies.py | [tools/eval/whole_image/test_native_dependencies.py](../tools/eval/whole_image/test_native_dependencies.py) | Check native dependencies in whole image. |
| test_native_rerun.py | [tools/eval/whole_image/test_native_rerun.py](../tools/eval/whole_image/test_native_rerun.py) | Rerun commands preserve the actual declared-call preparation mode. |
| test_object_closure_reuse.py | [tools/eval/whole_image/test_object_closure_reuse.py](../tools/eval/whole_image/test_object_closure_reuse.py) | Check object closure reuse in whole image. |
| test_open_image_watch.py | [tools/eval/whole_image/test_open_image_watch.py](../tools/eval/whole_image/test_open_image_watch.py) | Check open image watch in whole image. |
| test_open_resume.py | [tools/eval/whole_image/test_open_resume.py](../tools/eval/whole_image/test_open_resume.py) | Check open resume in whole image. |
| test_optimizer_cache.py | [tools/eval/whole_image/test_optimizer_cache.py](../tools/eval/whole_image/test_optimizer_cache.py) | Check default source-pipeline ordering without redundant assembly reporting, and retain late-rule invalidation and O2 callback dependencies. |
| test_owned_rows.py | [tools/eval/whole_image/test_owned_rows.py](../tools/eval/whole_image/test_owned_rows.py) | Real local-Git controls for the observed concurrent shared-row trap. |
| test_packed_scope_records.py | [tools/eval/whole_image/test_packed_scope_records.py](../tools/eval/whole_image/test_packed_scope_records.py) | Check packed scope records in whole image. |
| test_pipeline.py | [tools/eval/whole_image/test_pipeline.py](../tools/eval/whole_image/test_pipeline.py) | Recovery regression: changed pass wiring with unchanged saved binaries. |
| test_pipeline_outcomes.py | [tools/eval/whole_image/test_pipeline_outcomes.py](../tools/eval/whole_image/test_pipeline_outcomes.py) | Every evaluation lowering/link stage shares the production error boundary. |
| test_pointer_store_diagnostics.py | [tools/eval/whole_image/test_pointer_store_diagnostics.py](../tools/eval/whole_image/test_pointer_store_diagnostics.py) | Retained L1 diagnostics must survive named-body and completed-report parsing. |
| test_preparation_results.py | [tools/eval/whole_image/test_preparation_results.py](../tools/eval/whole_image/test_preparation_results.py) | Terminal preparation reuse retains exact loaded bodies and dependencies. |
| test_publication.py | [tools/eval/whole_image/test_publication.py](../tools/eval/whole_image/test_publication.py) | Check publication and real Git integration, including same-file incoming/staged/unstaged edits and conflict preservation. |
| test_publication_git.py | [tools/eval/whole_image/test_publication_git.py](../tools/eval/whole_image/test_publication_git.py) | Check real pull/rebase and dirty-divergence publication, retaining both histories and draft layers without publishing drafts; exercise stale locks. |
| test_publish_selection.py | [tools/eval/whole_image/test_publish_selection.py](../tools/eval/whole_image/test_publish_selection.py) | The observed foreign-row edit must not postpone a verified WK step. |
| test_reachability.py | [tools/eval/whole_image/test_reachability.py](../tools/eval/whole_image/test_reachability.py) | Check reachability in whole image. |
| test_register_contract_diagnostics.py | [tools/eval/whole_image/test_register_contract_diagnostics.py](../tools/eval/whole_image/test_register_contract_diagnostics.py) | Keep observed entry-pointer and destination refusals out of 'other'. |
| test_regression_sources.py | [tools/eval/whole_image/test_regression_sources.py](../tools/eval/whole_image/test_regression_sources.py) | Check regression sources in whole image. |
| test_restore_unit_inputs.py | [tools/eval/whole_image/test_restore_unit_inputs.py](../tools/eval/whole_image/test_restore_unit_inputs.py) | A removed cache blob cannot remove an archived compiler input. |
| test_result_codec.py | [tools/eval/whole_image/test_result_codec.py](../tools/eval/whole_image/test_result_codec.py) | Check result codec in whole image. |
| test_resume_verification.py | [tools/eval/whole_image/test_resume_verification.py](../tools/eval/whole_image/test_resume_verification.py) | A real serial tar can retain non-final log-capacity attempt records. |
| test_retained_body_verdicts.py | [tools/eval/whole_image/test_retained_body_verdicts.py](../tools/eval/whole_image/test_retained_body_verdicts.py) | Keep independent global successes, without promoting load membership. |
| test_retirement_extracts.py | [tools/eval/whole_image/test_retirement_extracts.py](../tools/eval/whole_image/test_retirement_extracts.py) | Actual Git readbacks must include nested CSVs before raw deletion. |
| test_running_coverage.py | [tools/eval/whole_image/test_running_coverage.py](../tools/eval/whole_image/test_running_coverage.py) | Check running coverage in whole image. |
| test_runtime_scopes.py | [tools/eval/whole_image/test_runtime_scopes.py](../tools/eval/whole_image/test_runtime_scopes.py) | Runtime scope use belongs to its named subprogram, including static callees. |
| test_scope_affected.py | [tools/eval/whole_image/test_scope_affected.py](../tools/eval/whole_image/test_scope_affected.py) | Check scope affected in whole image. |
| test_scope_arguments.py | [tools/eval/whole_image/test_scope_arguments.py](../tools/eval/whole_image/test_scope_arguments.py) | Check scope arguments in whole image. |
| test_scope_btf_compare.py | [tools/eval/whole_image/test_scope_btf_compare.py](../tools/eval/whole_image/test_scope_btf_compare.py) | BTF renumbering is harmless; annotations, offsets and targets are retained. |
| test_scope_class_compile.py | [tools/eval/whole_image/test_scope_class_compile.py](../tools/eval/whole_image/test_scope_class_compile.py) | Imported native definitions must not shift a class root to another ID. |
| test_scope_compile_failures.py | [tools/eval/whole_image/test_scope_compile_failures.py](../tools/eval/whole_image/test_scope_compile_failures.py) | Check scope compile failures in whole image. |
| test_scope_context_inventory.py | [tools/eval/whole_image/test_scope_context_inventory.py](../tools/eval/whole_image/test_scope_context_inventory.py) | Positive body observations must cover every already known scope option. |
| test_scope_failures.py | [tools/eval/whole_image/test_scope_failures.py](../tools/eval/whole_image/test_scope_failures.py) | Saved first stops do not establish unobserved E/F gains. |
| test_scope_fields.py | [tools/eval/whole_image/test_scope_fields.py](../tools/eval/whole_image/test_scope_fields.py) | Check scope fields in whole image. |
| test_scope_follow.py | [tools/eval/whole_image/test_scope_follow.py](../tools/eval/whole_image/test_scope_follow.py) | Batch scheduling retains saved selections and never consumes a small tail. |
| test_scope_interval.py | [tools/eval/whole_image/test_scope_interval.py](../tools/eval/whole_image/test_scope_interval.py) | Check scope interval in whole image. |
| test_scope_kernel_directory.py | [tools/eval/whole_image/test_scope_kernel_directory.py](../tools/eval/whole_image/test_scope_kernel_directory.py) | A retained vmlinux symlink must keep its actual kernel-build directory. |
| test_scope_rank.py | [tools/eval/whole_image/test_scope_rank.py](../tools/eval/whole_image/test_scope_rank.py) | Check scope rank in whole image. |
| test_scope_results.py | [tools/eval/whole_image/test_scope_results.py](../tools/eval/whole_image/test_scope_results.py) | Check scope results in whole image. |
| test_scope_snapshot.py | [tools/eval/whole_image/test_scope_snapshot.py](../tools/eval/whole_image/test_scope_snapshot.py) | Finite scope snapshots keep compiler stops, unknown loads and actual losses. |
| test_scope_source_effects.py | [tools/eval/whole_image/test_scope_source_effects.py](../tools/eval/whole_image/test_scope_source_effects.py) | Exercise source completion without hiding changed callee effects/contracts. |
| test_scratch.py | [tools/eval/whole_image/test_scratch.py](../tools/eval/whole_image/test_scratch.py) | Regression controls for workspace exhaustion by generated compiler work. |
| test_scratch_space.py | [tools/eval/whole_image/test_scratch_space.py](../tools/eval/whole_image/test_scratch_space.py) | Recoverable paths and stop behaviour after the workspace-full incident. |
| test_source_dependency_frontier.py | [tools/eval/whole_image/test_source_dependency_frontier.py](../tools/eval/whole_image/test_source_dependency_frontier.py) | Check source dependency frontier in whole image. |
| test_streamed_rows.py | [tools/eval/whole_image/test_streamed_rows.py](../tools/eval/whole_image/test_streamed_rows.py) | Large dependency rows must reach compression before requesting the next row. |
| test_terminal_authority.py | [tools/eval/whole_image/test_terminal_authority.py](../tools/eval/whole_image/test_terminal_authority.py) | Authority transport preserves original bytes and independent unit names. |
| test_terminal_retention.py | [tools/eval/whole_image/test_terminal_retention.py](../tools/eval/whole_image/test_terminal_retention.py) | Check terminal retention in whole image. |
| test_tiers.py | [tools/eval/whole_image/test_tiers.py](../tools/eval/whole_image/test_tiers.py) | Missing tier records and missing entry measurements cannot become proofs. |
| test_unreachable_diagnostics.py | [tools/eval/whole_image/test_unreachable_diagnostics.py](../tools/eval/whole_image/test_unreachable_diagnostics.py) | A structural exit failure precedes all instruction-budget accounting. |
| test_verdict_protocol.py | [tools/eval/whole_image/test_verdict_protocol.py](../tools/eval/whole_image/test_verdict_protocol.py) | Check verdict protocol in whole image. |
| test_work_pool.py | [tools/eval/whole_image/test_work_pool.py](../tools/eval/whole_image/test_work_pool.py) | A lost input must not leave a directory for every queued function. |
| tiers.py | [tools/eval/whole_image/tiers.py](../tools/eval/whole_image/tiers.py) | Project saved census outcomes by explicitly recorded verifier options A-F. |
| trusted.py | [tools/eval/whole_image/trusted.py](../tools/eval/whole_image/trusted.py) | Prepare trusted bytecode and compare optional LLVM frame metadata. |
| verdict_protocol.py | [tools/eval/whole_image/verdict_protocol.py](../tools/eval/whole_image/verdict_protocol.py) | Scope offline verdict receipts to authority rows named by the loaded ELF. |
| verifier_diagnostics.py | [tools/eval/whole_image/verifier_diagnostics.py](../tools/eval/whole_image/verifier_diagnostics.py) | Stateless classification of retained verifier diagnostics; no load policy. |
| whole_open.py | [tools/eval/whole_image/whole_open.py](../tools/eval/whole_image/whole_open.py) | Stream the independent-body census to real KVM and RT, using WK's P9 caches. |
| work_pool.py | [tools/eval/whole_image/work_pool.py](../tools/eval/whole_image/work_pool.py) | Bound unfinished work and retire intermediates even on input loss. |

</details>

## Evaluation baselines

The baseline subcommands build and run native, livepatch, tracing and sched_ext controls. They use tools/kvm_guest for guest execution and retain their own workload-specific result interpretation.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| call_probe.c | [tools/eval/baselines/call_probe.c](../tools/eval/baselines/call_probe.c) | A measurement caller, identical in every baseline arm. |
| calls.py | [tools/eval/baselines/calls.py](../tools/eval/baselines/calls.py) | Measure a real exported kernel function through native/livepatch/ftrace. |
| replay.py | [tools/eval/baselines/replay.py](../tools/eval/baselines/replay.py) | Replay an exact saved baseline once in a fresh KVM guest. |
| sched_ext.py | [tools/eval/baselines/sched_ext.py](../tools/eval/baselines/sched_ext.py) | Build and run the upstream scx_simple scheduler against native CFS/EEVDF. Uses baselines/tty.py for compressed bytes and JSON writing. |
| sched_ext_switch.cpp | [tools/eval/baselines/sched_ext_switch.cpp](../tools/eval/baselines/sched_ext_switch.cpp) | Observe upstream sched_ext attachment and retirement from user space. |
| sched_ext_switch.py | [tools/eval/baselines/sched_ext_switch.py](../tools/eval/baselines/sched_ext_switch.py) | Measure upstream sched_ext attach/detach intervals with saved inputs. |
| summary.py | [tools/eval/baselines/summary.py](../tools/eval/baselines/summary.py) | Summarize retained baseline windows without mixing their timing scopes. |
| tty.py | [tools/eval/baselines/tty.py](../tools/eval/baselines/tty.py) | Matched native, upstream livepatch and ftrace trampoline TTY workloads. |
| tty_trampoline.c | [tools/eval/baselines/tty_trampoline.c](../tools/eval/baselines/tty_trampoline.c) | Comparison fixture: ftrace IP redirection to the unchanged configured C. |

</details>

## Guest execution

All consumers can use GuestProcess for process lifetime control or guest() for staging, execution and output collection. __main__.py exposes that package command. memory.py and export.c supply its memory transport. run_test adapts pytest commands to the same staging, launch and output collection implementation.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| __init__.py | [tools/kvm_guest/__init__.py](../tools/kvm_guest/__init__.py) | Stage guest inputs in initramfs or a read-only virtio disk, launch QEMU, collect output and share pytest cleanup. Stream initramfs construction and preserve existing virtio drive order when adding an input disk. |
| __main__.py | [tools/kvm_guest/__main__.py](../tools/kvm_guest/__main__.py) | Launch a bounded guest: python3 -m tools.kvm_guest. |
| export.c | [tools/kvm_guest/export.c](../tools/kvm_guest/export.c) | Export the guest output archive through the shared memory transport. |
| memory.py | [tools/kvm_guest/memory.py](../tools/kvm_guest/memory.py) | Transport guest output through QEMU memory, retain shared serial framing after a RAM export failure, and supervise the existing guest process. |

</details>

## Kernel eBPFOS support

Kbuild selects these objects through Kconfig and Makefile. function_entries.c owns entry publication, generations and retirement; views, rules, operations and deferred bindings resolve version choices; native interfaces and existing KOperations supply the staged machine boundary. Header files share contracts between these pieces. Generated KOperation headers are compiler outputs, not independent generators. The upstream verifier, x86 JIT and libbpf live in their normal kernel trees outside this inventory. Cold text ownership stays in [ftrace.c](../kernel/kernel/trace/ftrace.c) and [kprobes.c](../kernel/kernel/kprobes.c), with shared readers and exclusive writers declared by [ftrace.h](../kernel/include/linux/ftrace.h) and [kprobes.h](../kernel/include/linux/kprobes.h); it installs no invocation handler.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| Kconfig | [kernel/kernel/ebpfos/Kconfig](../kernel/kernel/ebpfos/Kconfig) | Configure the eBPFOS kernel facilities and their Linux build dependencies. |
| Makefile | [kernel/kernel/ebpfos/Makefile](../kernel/kernel/ebpfos/Makefile) | Build the kernel eBPFOS objects. |
| buffer_mov.c | [kernel/kernel/ebpfos/buffer_mov.c](../kernel/kernel/ebpfos/buffer_mov.c) | Single MOV operands inside a checked byte-buffer window. |
| buffer_stos.c | [kernel/kernel/ebpfos/buffer_stos.c](../kernel/kernel/ebpfos/buffer_stos.c) | One REP STOSB with a checked byte-buffer operand window. |
| code_quiescence.c | [kernel/kernel/ebpfos/code_quiescence.c](../kernel/kernel/ebpfos/code_quiescence.c) | Kernel code quiescence support in the eBPFOS subsystem. |
| code_quiescence.h | [kernel/kernel/ebpfos/code_quiescence.h](../kernel/kernel/ebpfos/code_quiescence.h) | Shared code quiescence definitions for ebpfos. |
| component_context.h | [kernel/kernel/ebpfos/component_context.h](../kernel/kernel/ebpfos/component_context.h) | These instruction proofs preserve the original native caller's context. Ordinary observers do not acquire component instruction/write authority. |
| entry_slot_instruction.h | [kernel/kernel/ebpfos/entry_slot_instruction.h](../kernel/kernel/ebpfos/entry_slot_instruction.h) | LLVM's five-byte NOP differs from Linux's breakpoint-emulation NOP. Preserve the actual bytes on restoration; use the canonical equivalent only as the emulation instruction passed to the stock text patcher. |
| fault_call.c | [kernel/kernel/ebpfos/fault_call.c](../kernel/kernel/ebpfos/fault_call.c) | Single direct CALL with an ordinary, stock-verified exception continuation. |
| fault_loads.c | [kernel/kernel/ebpfos/fault_loads.c](../kernel/kernel/ebpfos/fault_loads.c) | One faulting MOV per descriptor; the records use Linux's own handler. |
| fault_movzx.c | [kernel/kernel/ebpfos/fault_movzx.c](../kernel/kernel/ebpfos/fault_movzx.c) | Exact MOVZX opcodes, typed source footprints and Linux uaccess recovery. |
| fault_prefetch.c | [kernel/kernel/ebpfos/fault_prefetch.c](../kernel/kernel/ebpfos/fault_prefetch.c) | A protected cache hint, including Linux's intentional unmapped addresses. |
| fault_prefetch.h | [kernel/kernel/ebpfos/fault_prefetch.h](../kernel/kernel/ebpfos/fault_prefetch.h) | Shared fault prefetch definitions for ebpfos. |
| fault_rep.c | [kernel/kernel/ebpfos/fault_rep.c](../kernel/kernel/ebpfos/fault_rep.c) | Single REP MOVS opcodes, retaining Linux's element progress on faults. |
| fault_stores.c | [kernel/kernel/ebpfos/fault_stores.c](../kernel/kernel/ebpfos/fault_stores.c) | One MOV/MOVNTI store; retain Linux's original exception handler. |
| function_arguments.h | [kernel/kernel/ebpfos/function_arguments.h](../kernel/kernel/ebpfos/function_arguments.h) | Bare native calls do not pass through the BPF call checker. Any additional argument requirement of the verified export must already belong to the native interface. This is cold metadata matching, not another verifier. |
| function_binding.h | [kernel/kernel/ebpfos/function_binding.h](../kernel/kernel/ebpfos/function_binding.h) | Share defining-provider BTF reference transfer for function and data bindings; own prepared replacement graphs and Native publication sources separately, retaining their resolved target identity. |
| function_context_requirements.h | [kernel/kernel/ebpfos/function_context_requirements.h](../kernel/kernel/ebpfos/function_context_requirements.h) | A register-compatible entry is not necessarily context-compatible. Retain the native interface's declared requirements and transfers at every cold binding, including name-resolved later generations and record transports. A replacement ma... |
| function_contract.h | [kernel/kernel/ebpfos/function_contract.h](../kernel/kernel/ebpfos/function_contract.h) | Check callable identity, native ABI, verification, argument and execution-context contracts; share storage layout comparison through function_layout.h. |
| function_entries.c | [kernel/kernel/ebpfos/function_entries.c](../kernel/kernel/ebpfos/function_entries.c) | Publish and restore entry replacements with native prototype and caller-context matching; share the cold ftrace/AOT/native entry lookup with task views and share graph retirement with operations maps while keeping Native publication leases separate. |
| function_entry_calls.h | [kernel/kernel/ebpfos/function_entry_calls.h](../kernel/kernel/ebpfos/function_entry_calls.h) | Shared function entry calls definitions for ebpfos. |
| function_entry_epoch.h | [kernel/kernel/ebpfos/function_entry_epoch.h](../kernel/kernel/ebpfos/function_entry_epoch.h) | Migration exports have int(unsigned int) native ABI. Verified and trusted eBPF exports use the same cold binding as component entries; the program fd retains their complete JIT graph. Staged native exports remain supported. APPLY saves c... |
| function_entry_side.h | [kernel/kernel/ebpfos/function_entry_side.h](../kernel/kernel/ebpfos/function_entry_side.h) | A side field is shared state of the original object. A same-layout update cannot silently replace it with a fresh initialized map. All work is cold; programs retain their ordinary direct map-value accesses. |
| function_entry_slots.h | [kernel/kernel/ebpfos/function_entry_slots.h](../kernel/kernel/ebpfos/function_entry_slots.h) | Recognize native reservations and original AOT JIT patch instructions for the shared entry journal. |
| native_abi.h | [kernel/kernel/bpf/native_abi.h](../kernel/kernel/bpf/native_abi.h) | Derive native INTEGER/MEMORY argument and result locations from BTF, including frontend record stack alignment, original compiler split-integer slots and proved scalar-tail locations. |
| function_layout.h | Share cold BTF layout, record alignment, fixed/ellipsis shape decoding, source scalar-tail decoding and cold typed/unused-tail compatibility. | Share cold BTF layout and concrete allocation comparison, including record ABI alignment decoding and by-value prototype compatibility. |
| function_lifetime.h | [kernel/kernel/ebpfos/function_lifetime.h](../kernel/kernel/ebpfos/function_lifetime.h) | Shared reliable stack drain and code-address retention; keep module-owned Native function-pointer results and address-taking BPF graphs beyond rollback. |
| function_native.h | [kernel/kernel/ebpfos/function_native.h](../kernel/kernel/ebpfos/function_native.h) | Resolve Native symbols in their owning image, accepting unique resident global/weak module definitions under the public ABI, and share stock ftrace-entry discovery across cold publishers. |
| function_native_context.h | [kernel/kernel/ebpfos/function_native_context.h](../kernel/kernel/ebpfos/function_native_context.h) | Shared function native context definitions for ebpfos. |
| function_register_prefix.h | [kernel/kernel/ebpfos/function_register_prefix.h](../kernel/kernel/ebpfos/function_register_prefix.h) | Cold register ABI matching. The omitted suffix creates no BPF inputs; surviving argument requirements and native-context checks remain separate. |
| function_scalar_record_abi.h | [kernel/kernel/ebpfos/function_scalar_record_abi.h](../kernel/kernel/ebpfos/function_scalar_record_abi.h) | x86-64 INTEGER input records occupying complete argument-register words. This is cold ABI matching, not a verifier or a pointer capability rule. |
| function_scalar_span.h | [kernel/kernel/ebpfos/function_scalar_span.h](../kernel/kernel/ebpfos/function_scalar_span.h) | Cold ABI subtyping only. Every byte of native storage must be scalar; pointer-bearing,qualified,tagged or undersized storage cannot supply a writable byte view. Loaded-program and argument requirements stay separate. |
| function_untrusted_address.h | [kernel/kernel/ebpfos/function_untrusted_address.h](../kernel/kernel/ebpfos/function_untrusted_address.h) | Native pointer bits can satisfy an independently verified, zero-extent untrusted void address. This grants no object, writable bytes or lifetime. Qualified addresses must retain their distinct address-space contract. |
| invalid_opcode.c | [kernel/kernel/ebpfos/invalid_opcode.c](../kernel/kernel/ebpfos/invalid_opcode.c) | Exact terminal UD2. Linux's exception entry and handler are separate code. Returning BUG/WARN/CFI traps require their source tables and continuation. |
| irq_restore_if.c | [kernel/kernel/ebpfos/irq_restore_if.c](../kernel/kernel/ebpfos/irq_restore_if.c) | Source local_irq_restore: enable IF only when the saved word had IF set. |
| kernel_rule.c | [kernel/kernel/ebpfos/kernel_rule.c](../kernel/kernel/ebpfos/kernel_rule.c) | Resolve scoped rules once and compose binding-data/function views; allow shared targets in disjoint cgroup subtrees while preserving conflicting-scope exclusion. |
| koperation.c | [kernel/kernel/ebpfos/koperation.c](../kernel/kernel/ebpfos/koperation.c) | Register the existing machine-instruction operations and their verifier contracts. |
| koperation_atomic32.generated.h | [kernel/kernel/ebpfos/koperation_atomic32.generated.h](../kernel/kernel/ebpfos/koperation_atomic32.generated.h) | Generated koperation atomic32 definitions consumed by the kernel. |
| koperation_atomic64.generated.h | [kernel/kernel/ebpfos/koperation_atomic64.generated.h](../kernel/kernel/ebpfos/koperation_atomic64.generated.h) | Generated koperation atomic64 definitions consumed by the kernel. |
| koperation_bit64.generated.h | [kernel/kernel/ebpfos/koperation_bit64.generated.h](../kernel/kernel/ebpfos/koperation_bit64.generated.h) | Generated koperation bit64 definitions consumed by the kernel. |
| koperation_buffer_mov.generated.h | [kernel/kernel/ebpfos/koperation_buffer_mov.generated.h](../kernel/kernel/ebpfos/koperation_buffer_mov.generated.h) | Generated koperation buffer mov definitions consumed by the kernel. |
| koperation_buffer_stos.generated.h | [kernel/kernel/ebpfos/koperation_buffer_stos.generated.h](../kernel/kernel/ebpfos/koperation_buffer_stos.generated.h) | Generated koperation buffer stos definitions consumed by the kernel. |
| koperation_cache_control.h | [kernel/kernel/ebpfos/koperation_cache_control.h](../kernel/kernel/ebpfos/koperation_cache_control.h) | Architectural cache instructions; the source compiler owns their ordering. |
| koperation_cmp_mask.generated.h | [kernel/kernel/ebpfos/koperation_cmp_mask.generated.h](../kernel/kernel/ebpfos/koperation_cmp_mask.generated.h) | Generated koperation cmp mask definitions consumed by the kernel. |
| koperation_compiler_barrier.generated.h | [kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h](../kernel/kernel/ebpfos/koperation_compiler_barrier.generated.h) | Generated koperation compiler barrier definitions consumed by the kernel. |
| koperation_control_write.h | [kernel/kernel/ebpfos/koperation_control_write.h](../kernel/kernel/ebpfos/koperation_control_write.h) | Raw architectural writes. Linux pinning/retry policy stays compiled code. |
| koperation_current_task.generated.h | [kernel/kernel/ebpfos/koperation_current_task.generated.h](../kernel/kernel/ebpfos/koperation_current_task.generated.h) | Generated koperation current task definitions consumed by the kernel. |
| koperation_fault_load.generated.h | [kernel/kernel/ebpfos/koperation_fault_load.generated.h](../kernel/kernel/ebpfos/koperation_fault_load.generated.h) | Generated koperation fault load definitions consumed by the kernel. |
| koperation_fault_prefetch.generated.h | [kernel/kernel/ebpfos/koperation_fault_prefetch.generated.h](../kernel/kernel/ebpfos/koperation_fault_prefetch.generated.h) | Generated koperation fault prefetch definitions consumed by the kernel. |
| koperation_fault_rep.generated.h | [kernel/kernel/ebpfos/koperation_fault_rep.generated.h](../kernel/kernel/ebpfos/koperation_fault_rep.generated.h) | Generated koperation fault rep definitions consumed by the kernel. |
| koperation_fault_store.generated.h | [kernel/kernel/ebpfos/koperation_fault_store.generated.h](../kernel/kernel/ebpfos/koperation_fault_store.generated.h) | Generated koperation fault store definitions consumed by the kernel. |
| koperation_frame_addresses.generated.h | [kernel/kernel/ebpfos/koperation_frame_addresses.generated.h](../kernel/kernel/ebpfos/koperation_frame_addresses.generated.h) | Generated koperation frame addresses definitions consumed by the kernel. |
| koperation_frame_addresses.h | [kernel/kernel/ebpfos/koperation_frame_addresses.h](../kernel/kernel/ebpfos/koperation_frame_addresses.h) | Shared koperation frame addresses definitions for ebpfos. |
| koperation_fsbase_read.h | [kernel/kernel/ebpfos/koperation_fsbase_read.h](../kernel/kernel/ebpfos/koperation_fsbase_read.h) | Read-only machine instructions. These values grant no pointer authority. |
| koperation_idtr.h | [kernel/kernel/ebpfos/koperation_idtr.h](../kernel/kernel/ebpfos/koperation_idtr.h) | Architectural transfers only. Linux constructs and owns the descriptor tables. |
| koperation_irq_restore_if.generated.h | [kernel/kernel/ebpfos/koperation_irq_restore_if.generated.h](../kernel/kernel/ebpfos/koperation_irq_restore_if.generated.h) | Generated koperation irq restore if definitions consumed by the kernel. |
| koperation_load32.generated.h | [kernel/kernel/ebpfos/koperation_load32.generated.h](../kernel/kernel/ebpfos/koperation_load32.generated.h) | Generated koperation load32 definitions consumed by the kernel. |
| koperation_local_add32.generated.h | [kernel/kernel/ebpfos/koperation_local_add32.generated.h](../kernel/kernel/ebpfos/koperation_local_add32.generated.h) | Generated koperation local add32 definitions consumed by the kernel. |
| koperation_local_add64.generated.h | [kernel/kernel/ebpfos/koperation_local_add64.generated.h](../kernel/kernel/ebpfos/koperation_local_add64.generated.h) | Generated koperation local add64 definitions consumed by the kernel. |
| koperation_local_bits.generated.h | [kernel/kernel/ebpfos/koperation_local_bits.generated.h](../kernel/kernel/ebpfos/koperation_local_bits.generated.h) | Generated koperation local bits definitions consumed by the kernel. |
| koperation_local_bits.h | [kernel/kernel/ebpfos/koperation_local_bits.h](../kernel/kernel/ebpfos/koperation_local_bits.h) | Shared koperation local bits definitions for ebpfos. |
| koperation_local_cmpxchg.h | [kernel/kernel/ebpfos/koperation_local_cmpxchg.h](../kernel/kernel/ebpfos/koperation_local_cmpxchg.h) | Always store, including a failed comparison: x86 CMPXCHG needs write authority even on failure. The stock proof checks both spans and preserves the old word in R0. Only the emitted unlocked instruction is indivisible with respect to loca... |
| koperation_local_cmpxchg32.generated.h | [kernel/kernel/ebpfos/koperation_local_cmpxchg32.generated.h](../kernel/kernel/ebpfos/koperation_local_cmpxchg32.generated.h) | Generated koperation local cmpxchg32 definitions consumed by the kernel. |
| koperation_local_cmpxchg64.generated.h | [kernel/kernel/ebpfos/koperation_local_cmpxchg64.generated.h](../kernel/kernel/ebpfos/koperation_local_cmpxchg64.generated.h) | Generated koperation local cmpxchg64 definitions consumed by the kernel. |
| koperation_locked_bits.generated.h | [kernel/kernel/ebpfos/koperation_locked_bits.generated.h](../kernel/kernel/ebpfos/koperation_locked_bits.generated.h) | Generated koperation locked bits definitions consumed by the kernel. |
| koperation_locked_xchg.generated.h | [kernel/kernel/ebpfos/koperation_locked_xchg.generated.h](../kernel/kernel/ebpfos/koperation_locked_xchg.generated.h) | Generated koperation locked xchg definitions consumed by the kernel. |
| koperation_native_arguments.generated.h | [kernel/kernel/ebpfos/koperation_native_arguments.generated.h](../kernel/kernel/ebpfos/koperation_native_arguments.generated.h) | Generated koperation native arguments definitions consumed by the kernel. |
| koperation_native_arguments.h | [kernel/kernel/ebpfos/koperation_native_arguments.h](../kernel/kernel/ebpfos/koperation_native_arguments.h) | Shared koperation native arguments definitions for ebpfos. |
| koperation_native_results.generated.h | [kernel/kernel/ebpfos/koperation_native_results.generated.h](../kernel/kernel/ebpfos/koperation_native_results.generated.h) | Generated koperation native results definitions consumed by the kernel. |
| koperation_native_results.h | [kernel/kernel/ebpfos/koperation_native_results.h](../kernel/kernel/ebpfos/koperation_native_results.h) | Shared koperation native results definitions for ebpfos. |
| koperation_opcode.generated.h | [kernel/kernel/ebpfos/koperation_opcode.generated.h](../kernel/kernel/ebpfos/koperation_opcode.generated.h) | Generated koperation opcode definitions consumed by the kernel. |
| koperation_percpu_reads.h | [kernel/kernel/ebpfos/koperation_percpu_reads.h](../kernel/kernel/ebpfos/koperation_percpu_reads.h) | Shared koperation percpu reads definitions for ebpfos. |
| koperation_rdmsr.generated.h | [kernel/kernel/ebpfos/koperation_rdmsr.generated.h](../kernel/kernel/ebpfos/koperation_rdmsr.generated.h) | Generated koperation rdmsr definitions consumed by the kernel. |
| koperation_rdmsr_unchecked.generated.h | [kernel/kernel/ebpfos/koperation_rdmsr_unchecked.generated.h](../kernel/kernel/ebpfos/koperation_rdmsr_unchecked.generated.h) | Generated koperation rdmsr unchecked definitions consumed by the kernel. |
| koperation_selector_read.h | [kernel/kernel/ebpfos/koperation_selector_read.h](../kernel/kernel/ebpfos/koperation_selector_read.h) | Read visible selectors; these scalar values convey no address authority. |
| koperation_sfence.generated.h | [kernel/kernel/ebpfos/koperation_sfence.generated.h](../kernel/kernel/ebpfos/koperation_sfence.generated.h) | Generated koperation sfence definitions consumed by the kernel. |
| koperation_tzcnt64.generated.h | [kernel/kernel/ebpfos/koperation_tzcnt64.generated.h](../kernel/kernel/ebpfos/koperation_tzcnt64.generated.h) | Generated koperation tzcnt64 definitions consumed by the kernel. |
| koperation_ud2_terminal.generated.h | [kernel/kernel/ebpfos/koperation_ud2_terminal.generated.h](../kernel/kernel/ebpfos/koperation_ud2_terminal.generated.h) | Generated koperation ud2 terminal definitions consumed by the kernel. |
| koperation_user_window.generated.h | [kernel/kernel/ebpfos/koperation_user_window.generated.h](../kernel/kernel/ebpfos/koperation_user_window.generated.h) | Generated koperation user window definitions consumed by the kernel. |
| koperation_wrmsr.generated.h | [kernel/kernel/ebpfos/koperation_wrmsr.generated.h](../kernel/kernel/ebpfos/koperation_wrmsr.generated.h) | Generated koperation wrmsr definitions consumed by the kernel. |
| koperation_wrmsr_unchecked.generated.h | [kernel/kernel/ebpfos/koperation_wrmsr_unchecked.generated.h](../kernel/kernel/ebpfos/koperation_wrmsr_unchecked.generated.h) | Generated koperation wrmsr unchecked definitions consumed by the kernel. |
| koperation_xadd64.generated.h | [kernel/kernel/ebpfos/koperation_xadd64.generated.h](../kernel/kernel/ebpfos/koperation_xadd64.generated.h) | Generated koperation xadd64 definitions consumed by the kernel. |
| locked_bits.c | [kernel/kernel/ebpfos/locked_bits.c](../kernel/kernel/ebpfos/locked_bits.c) | Exact subword locked AND/OR/XOR. Ordinary proof loads/stores check the actual destination, stored scalar and current function's field authority. Native emission retains the single remotely atomic source operation and flags. |
| locked_xchg.c | [kernel/kernel/ebpfos/locked_xchg.c](../kernel/kernel/ebpfos/locked_xchg.c) | Memory XCHG is implicitly locked at its exact source width. The ordinary proof load/store checks bounds, scalar storage and source write authority; native emission supplies the indivisible exchange. Register MOV scaffolding preserves R1-... |
| native_inline.c | [kernel/kernel/ebpfos/native_inline.c](../kernel/kernel/ebpfos/native_inline.c) | Handle native instruction sequences carried by trusted eBPF programs. |
| native_result_abi.h | [kernel/kernel/ebpfos/native_result_abi.h](../kernel/kernel/ebpfos/native_result_abi.h) | Shared native result abi definitions for ebpfos. |
| native_result_returns.h | [kernel/kernel/ebpfos/native_result_returns.h](../kernel/kernel/ebpfos/native_result_returns.h) | The second result lives in native RDX, which is caller-clobbered in BPF. Keep its writer in every straight-line return block, followed only by first-result moves/loads and EXIT. No jump may bypass that writer. This checks the native call... |
| native_set.c | [kernel/kernel/ebpfos/native_set.c](../kernel/kernel/ebpfos/native_set.c) | Supply the staged source-native interfaces used by compiled kernel functions. |
| operations.c | [kernel/kernel/ebpfos/operations.c](../kernel/kernel/ebpfos/operations.c) | BTF-generated operations objects; retain concrete allocation spans and flexible-tail boundaries, resolve actual storage, and expose callback changes and escaped code to shared data views and the entry journal. |
| percpu_arithmetic.c | [kernel/kernel/ebpfos/percpu_arithmetic.c](../kernel/kernel/ebpfos/percpu_arithmetic.c) | One GS arithmetic instruction; stock object selection and the identical read/modify/write are the proof. Neither scalar storage nor a pointer field acquires write permission from this descriptor. |
| percpu_cmpxchg.c | [kernel/kernel/ebpfos/percpu_cmpxchg.c](../kernel/kernel/ebpfos/percpu_cmpxchg.c) | One unlocked GS CMPXCHG. Stock CPU selection and exact-width ordinary loads/stores check the destination, including a failed comparison. |
| percpu_stores.c | [kernel/kernel/ebpfos/percpu_stores.c](../kernel/kernel/ebpfos/percpu_stores.c) | An immediate GS store: stock selection and the same field store prove the access. The returned scalar is ABI bookkeeping, never a pointer producer. |
| percpu_xadd.c | [kernel/kernel/ebpfos/percpu_xadd.c](../kernel/kernel/ebpfos/percpu_xadd.c) | Unlocked GS XADD, including its old-value result. Stock selection and load/add/store checks retain the source field's type and write authority. |
| pointer_tag.c | [kernel/kernel/ebpfos/pointer_tag.c](../kernel/kernel/ebpfos/pointer_tag.c) | Preserve pointer provenance while masking the separate scalar tag half. |
| pointer_tag.generated.h | [kernel/kernel/ebpfos/pointer_tag.generated.h](../kernel/kernel/ebpfos/pointer_tag.generated.h) | Generated pointer tag definitions consumed by the kernel. |
| ptview.c | [kernel/kernel/ebpfos/ptview.c](../kernel/kernel/ebpfos/ptview.c) | Prepare and compose binding pages at original addresses; cold reads use the original kernel. The existing x86 text patcher mirrors Native backing updates into unselected regions of prepared/composed views, with cold lifetime synchronization. |
| rdmsr.c | [kernel/kernel/ebpfos/rdmsr.c](../kernel/kernel/ebpfos/rdmsr.c) | Single RDMSR opcodes with their original Linux exception-table types. |
| rule_context.c | [kernel/kernel/ebpfos/rule_context.c](../kernel/kernel/ebpfos/rule_context.c) | Read-only relations of the operation's context. These run only while a rule resolves; queued work inherits its existing decision instead. |
| rule_tasks.c | [kernel/kernel/ebpfos/rule_tasks.c](../kernel/kernel/ebpfos/rule_tasks.c) | Only notification, first use, fork and retirement touch rule state. The existing x64 syscall dispatch still performs its single table lookup. |
| sfence.c | [kernel/kernel/ebpfos/sfence.c](../kernel/kernel/ebpfos/sfence.c) | Single source SFENCE, including ordering of non-temporal stores. |
| syscall_kfuncs.h | [kernel/kernel/ebpfos/syscall_kfuncs.h](../kernel/kernel/ebpfos/syscall_kfuncs.h) | Existing machine operations and their actual native proof services are frame-independent. Permit their verification in the checked, non-sleepable native-replacement domain too. Unrelated syscall services keep their original policy. The o... |
| user_access_window.c | [kernel/kernel/ebpfos/user_access_window.c](../kernel/kernel/ebpfos/user_access_window.c) | AC transitions. The reference tracks an owed CLAC, not memory authority. No fields, destructor or transfer API: this object cannot be dereferenced. |
| views.c | [kernel/kernel/ebpfos/views.c](../kernel/kernel/ebpfos/views.c) | Prepare syscall and ordinary-function bindings against Native data using the shared L1 entry lookup, reserve only real ftrace entries, and forward text changes to existing page composition. Preserve syscall-only sleepable authority and independent graph leases. |
| wrmsr.c | [kernel/kernel/ebpfos/wrmsr.c](../kernel/kernel/ebpfos/wrmsr.c) | One WRMSR, retaining the selected original Linux exception handler. |

</details>

## Runtime tests

Pytest host controls exercise the runtime libraries; guest-marked controls load or invoke their fixtures in real KVM. The C, C++, BPF and shell files here are their prepared inputs and controllers. They call the production compiler, libbpf runtime and shared guest package; pytest commands use the shared guest package through run_test().

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| autobind_check.c | [runtime/tests/autobind_check.c](../runtime/tests/autobind_check.c) | Exercise real shared Linux objects under independent namespace/cgroup rules; combine Source table and public work-entry paths, compare selected bodies and Linux worker traces, and check independent rollback. |
| autobind_fixture.c | [runtime/tests/autobind_fixture.c](../runtime/tests/autobind_fixture.c) | Inspect shared Linux objects and method addresses without owner adoption; invoke the public work_on_cpu API and retain the Native diagnostic/deferred controls. |
| autobind_fixture.h | [runtime/tests/autobind_fixture.h](../runtime/tests/autobind_fixture.h) | Shared autobind diagnostic inputs and ioctl definitions, including the public Linux work operation. |
| binding_source.c | [runtime/tests/binding_source.c](../runtime/tests/binding_source.c) | Test input for tests: binding source. |
| btf_shared_base.c | [runtime/tests/btf_shared_base.c](../runtime/tests/btf_shared_base.c) | Keep the parsed base raw until a split copy builds its string index. Large raw storage makes the observed borrowed-string lifetime bug visible. |
| call_site_check.c | [runtime/tests/call_site_check.c](../runtime/tests/call_site_check.c) | Implement call site check in tests. |
| call_site_fixture.c | [runtime/tests/call_site_fixture.c](../runtime/tests/call_site_fixture.c) | Test input for tests: call site fixture. |
| call_site_versions.bpf.c | [runtime/tests/call_site_versions.bpf.c](../runtime/tests/call_site_versions.bpf.c) | Implement call site versions BPF in tests. |
| capture_epoch_fixture.h | [runtime/tests/capture_epoch_fixture.h](../runtime/tests/capture_epoch_fixture.h) | Test input for tests: capture epoch fixture. |
| component_cgroup_guest.py | [runtime/tests/component_cgroup_guest.py](../runtime/tests/component_cgroup_guest.py) | Real cgroup component-library and command controls, plus pipe workers. |
| component_cgroup_versions.bpf.c | [runtime/tests/component_cgroup_versions.bpf.c](../runtime/tests/component_cgroup_versions.bpf.c) | Diagnostic syscall versions; no authority to dereference the register frame. |
| component_entries.bpf.c | [runtime/tests/component_entries.bpf.c](../runtime/tests/component_entries.bpf.c) | Implement component entries BPF in tests. |
| component_entries_guest.py | [runtime/tests/component_entries_guest.py](../runtime/tests/component_entries_guest.py) | Entry programs call private global or static members in a real guest. |
| component_epoch_guest.py | [runtime/tests/component_epoch_guest.py](../runtime/tests/component_epoch_guest.py) | Component API/command epochs over the existing native scalar fixture. |
| component_epoch_options.c | [runtime/tests/component_epoch_options.c](../runtime/tests/component_epoch_options.c) | Host transport diagnostics: execute libbpf, intercept only its syscall. |
| component_epoch_versions.bpf.c | [runtime/tests/component_epoch_versions.bpf.c](../runtime/tests/component_epoch_versions.bpf.c) | Native descriptors use the real resident functions and their BTF; these placeholder bytecode roots are never executed as adapters. |
| component_fixture.c | [runtime/tests/component_fixture.c](../runtime/tests/component_fixture.c) | Test input for tests: component fixture. |
| component_functions.h | [runtime/tests/component_functions.h](../runtime/tests/component_functions.h) | Shared component functions definitions for tests. |
| component_guest.py | [runtime/tests/component_guest.py](../runtime/tests/component_guest.py) | KVM control for the component library and its single RT command. |
| component_inode_fixture.c | [runtime/tests/component_inode_fixture.c](../runtime/tests/component_inode_fixture.c) | Test input for tests: component inode fixture. |
| component_inode_versions.bpf.c | [runtime/tests/component_inode_versions.bpf.c](../runtime/tests/component_inode_versions.bpf.c) | Implement component inode versions BPF in tests. |
| component_native_fixture.c | [runtime/tests/component_native_fixture.c](../runtime/tests/component_native_fixture.c) | Test input for tests: component native fixture. |
| component_native_guest.py | [runtime/tests/component_native_guest.py](../runtime/tests/component_native_guest.py) | Native and verified members share one component object and entry link. |
| component_native_versions.bpf.c | [runtime/tests/component_native_versions.bpf.c](../runtime/tests/component_native_versions.bpf.c) | Descriptor roots: their bytecode is never the native implementation. |
| component_object_fixture.c | [runtime/tests/component_object_fixture.c](../runtime/tests/component_object_fixture.c) | Test input for tests: component object fixture. |
| component_object_guest.py | [runtime/tests/component_object_guest.py](../runtime/tests/component_object_guest.py) | Real component-table object creation and retained-file controls. |
| component_object_versions.bpf.c | [runtime/tests/component_object_versions.bpf.c](../runtime/tests/component_object_versions.bpf.c) | Implement component object versions BPF in tests. |
| component_open_fixture.c | [runtime/tests/component_open_fixture.c](../runtime/tests/component_open_fixture.c) | Test input for tests: component open fixture. |
| component_open_guest.py | [runtime/tests/component_open_guest.py](../runtime/tests/component_open_guest.py) | File creation callbacks must use the table chosen for that creation. |
| component_open_versions.bpf.c | [runtime/tests/component_open_versions.bpf.c](../runtime/tests/component_open_versions.bpf.c) | Implement component open versions BPF in tests. |
| component_socket_fixture.c | [runtime/tests/component_socket_fixture.c](../runtime/tests/component_socket_fixture.c) | Test input for tests: component socket fixture. |
| component_socket_versions.bpf.c | [runtime/tests/component_socket_versions.bpf.c](../runtime/tests/component_socket_versions.bpf.c) | Implement component socket versions BPF in tests. |
| component_source_guest.py | [runtime/tests/component_source_guest.py](../runtime/tests/component_source_guest.py) | Source-built native component installation and object lifetime in KVM. |
| component_source_versions.c | [runtime/tests/component_source_versions.c](../runtime/tests/component_source_versions.c) | Changed native test versions with distinct results and real socket cleanup. |
| component_trace.bpf.c | [runtime/tests/component_trace.bpf.c](../runtime/tests/component_trace.bpf.c) | Stock diagnostic fentry observer, outside every replacement version. |
| component_trace.c | [runtime/tests/component_trace.c](../runtime/tests/component_trace.c) | Measurement only: ordinary libbpf fentry links onto the JIT global methods. |
| component_versions.bpf.c | [runtime/tests/component_versions.bpf.c](../runtime/tests/component_versions.bpf.c) | Implement component versions BPF in tests. |
| context_contract_check.c | [runtime/tests/context_contract_check.c](../runtime/tests/context_contract_check.c) | Implement context contract check in tests. |
| context_contract_entry.bpf.c | [runtime/tests/context_contract_entry.bpf.c](../runtime/tests/context_contract_entry.bpf.c) | Implement context contract entry BPF in tests. |
| context_contract_fixture.c | [runtime/tests/context_contract_fixture.c](../runtime/tests/context_contract_fixture.c) | Test input for tests: context contract fixture. |
| context_contract_fixture.h | [runtime/tests/context_contract_fixture.h](../runtime/tests/context_contract_fixture.h) | Test input for tests: context contract fixture. |
| context_contract_methods.c | [runtime/tests/context_contract_methods.c](../runtime/tests/context_contract_methods.c) | Implement context contract methods in tests. |
| core_fields_check.c | [runtime/tests/core_fields_check.c](../runtime/tests/core_fields_check.c) | Implement core fields check in tests. |
| dynamic_epoch_check.c | [runtime/tests/dynamic_epoch_check.c](../runtime/tests/dynamic_epoch_check.c) | Implement dynamic epoch check in tests. |
| dynamic_epoch_fixture.c | [runtime/tests/dynamic_epoch_fixture.c](../runtime/tests/dynamic_epoch_fixture.c) | Test input for tests: dynamic epoch fixture. |
| entry_link_check.c | [runtime/tests/entry_link_check.c](../runtime/tests/entry_link_check.c) | Implement entry link check in tests. |
| entry_link_fixture.c | [runtime/tests/entry_link_fixture.c](../runtime/tests/entry_link_fixture.c) | Test input for tests: entry link fixture. |
| entry_link_pointer_versions.bpf.c | [runtime/tests/entry_link_pointer_versions.bpf.c](../runtime/tests/entry_link_pointer_versions.bpf.c) | The source body and C pointer ABI match the native fixture. This tier trusts that source; it does not manufacture a verified pointer result. |
| entry_link_versions.bpf.c | [runtime/tests/entry_link_versions.bpf.c](../runtime/tests/entry_link_versions.bpf.c) | Implement entry link versions BPF in tests. |
| enum_epoch_check.c | [runtime/tests/enum_epoch_check.c](../runtime/tests/enum_epoch_check.c) | Implement enum epoch check in tests. |
| enum_epoch_fixture.c | [runtime/tests/enum_epoch_fixture.c](../runtime/tests/enum_epoch_fixture.c) | Test input for tests: enum epoch fixture. |
| enum_epoch_types.h | [runtime/tests/enum_epoch_types.h](../runtime/tests/enum_epoch_types.h) | Shared enum epoch types definitions for tests. |
| epoch_capture_check.c | [runtime/tests/epoch_capture_check.c](../runtime/tests/epoch_capture_check.c) | Implement epoch capture check in tests. |
| epoch_words.bpf.c | [runtime/tests/epoch_words.bpf.c](../runtime/tests/epoch_words.bpf.c) | Test anchors only. Every leaf uses ordinary BTF-sized memory/arg:nonnull; no verifier-scope option or added check runs in an original leaf body. |
| epoch_words_check.c | [runtime/tests/epoch_words_check.c](../runtime/tests/epoch_words_check.c) | Implement epoch words check in tests. |
| field_readers.bpf.c | [runtime/tests/field_readers.bpf.c](../runtime/tests/field_readers.bpf.c) | Ordinary verified subprograms. No bounds, version or permission test is inserted into any field-access body. Load anchors are test drivers only. field_key32, field_key64 and field_private32 rely on ordinary BTF-sized global argument memo... |
| field_readers_check.c | [runtime/tests/field_readers_check.c](../runtime/tests/field_readers_check.c) | Implement field readers check in tests. |
| fixture_driver.h | [runtime/tests/fixture_driver.h](../runtime/tests/fixture_driver.h) | Test input for tests: fixture driver. |
| asmjit.py | [runtime/tests/fixtures/asmjit.py](../runtime/tests/fixtures/asmjit.py) | Small C6 JIT/ELF fixtures; no production instruction selection. |
| inlineasm_alignstack.ll | [runtime/tests/fixtures/inlineasm_alignstack.ll](../runtime/tests/fixtures/inlineasm_alignstack.ll) | Shared LLVM alignment-request body compiled natively and by the BPF backend. |
| inlineasm_cases.h | [runtime/tests/fixtures/inlineasm_cases.h](../runtime/tests/fixtures/inlineasm_cases.h) | Test input for fixtures: inlineasm cases. |
| inlineasm_retarget.cpp | [runtime/tests/fixtures/inlineasm_retarget.cpp](../runtime/tests/fixtures/inlineasm_retarget.cpp) | Test input for fixtures: inlineasm retarget. |
| memory_move.h | [runtime/tests/fixtures/memory_move.h](../runtime/tests/fixtures/memory_move.h) | Shared native/BPF memory-transfer fixture, including volatile C aggregate copying. |
| native-sequence-v1.bpf.elf | [runtime/tests/fixtures/native-sequence-v1.bpf.elf](../runtime/tests/fixtures/native-sequence-v1.bpf.elf) | Test input for fixtures: native sequence v1 BPF. |
| native_sequence_object.py | [runtime/tests/fixtures/native_sequence_object.py](../runtime/tests/fixtures/native_sequence_object.py) | Reproduce the small C6 wire-format fixture; no product code generation. |
| native_sequence_x86.s | [runtime/tests/fixtures/native_sequence_x86.s](../runtime/tests/fixtures/native_sequence_x86.s) | Test input for fixtures: native sequence x86. |
| generated_operations.bpf.c | [runtime/tests/generated_operations.bpf.c](../runtime/tests/generated_operations.bpf.c) | Implement generated operations BPF in tests. |
| generated_operations_check.c | [runtime/tests/generated_operations_check.c](../runtime/tests/generated_operations_check.c) | Exercise generated tables, scoped rules and retained callbacks; prove Native returned-code lifetime separately from scalar retirement and share Linux workqueue tracing. |
| workqueue_trace.h | [runtime/tests/workqueue_trace.h](../runtime/tests/workqueue_trace.h) | Shared Linux workqueue trace setup and callback-identity diagnostics for the existing real-object and generated-operation controllers. |
| global_writes_check.c | [runtime/tests/global_writes_check.c](../runtime/tests/global_writes_check.c) | Implement global writes check in tests. |
| global_writes_entry.bpf.c | [runtime/tests/global_writes_entry.bpf.c](../runtime/tests/global_writes_entry.bpf.c) | Implement global writes entry BPF in tests. |
| group_epoch_fixture.h | [runtime/tests/group_epoch_fixture.h](../runtime/tests/group_epoch_fixture.h) | Test input for tests: group epoch fixture. |
| handle_binding_check.c | [runtime/tests/handle_binding_check.c](../runtime/tests/handle_binding_check.c) | Implement handle binding check in tests. |
| handle_binding_fixture.c | [runtime/tests/handle_binding_fixture.c](../runtime/tests/handle_binding_fixture.c) | Test input for tests: handle binding fixture. |
| handle_binding_fixture.h | [runtime/tests/handle_binding_fixture.h](../runtime/tests/handle_binding_fixture.h) | Test input for tests: handle binding fixture. |
| image_canary_probe.c | [runtime/tests/image_canary_probe.c](../runtime/tests/image_canary_probe.c) | Exercise syscall canaries, concurrent container overlay versions, and paired UC1 ordinary file/RPC operations over shared pages, with scoped publication, restoration and descriptor transfer through the existing image-link owner. |
| image_link_versions.bpf.c | [runtime/tests/image_link_versions.bpf.c](../runtime/tests/image_link_versions.bpf.c) | A real nonzero frame is needed to test the compiler frame-size handoff. |
| image_source_probe.c | [runtime/tests/image_source_probe.c](../runtime/tests/image_source_probe.c) | Observe Linux-source entry calls and restoration off the source call path. |
| inlineasm_codegen_check.c | [runtime/tests/inlineasm_codegen_check.c](../runtime/tests/inlineasm_codegen_check.c) | Load actual compiler BTF, compare native/JIT or AOT results and export through the shared AOT helper. |
| inlineasm_codegen_control.c | [runtime/tests/inlineasm_codegen_control.c](../runtime/tests/inlineasm_codegen_control.c) | One shared native/JIT/AOT comparison implementation, with the original source oracle and complete memory/caller-state checks. |
| kernel_rule.bpf.c | [runtime/tests/kernel_rule.bpf.c](../runtime/tests/kernel_rule.bpf.c) | Implement kernel rule BPF in tests. |
| kernel_rule_callbacks_check.h | [runtime/tests/kernel_rule_callbacks_check.h](../runtime/tests/kernel_rule_callbacks_check.h) | Both Linux callback prototypes share the admitted table/member cache rule. |
| kernel_rule_check.c | [runtime/tests/kernel_rule_check.c](../runtime/tests/kernel_rule_check.c) | Implement kernel rule check in tests. |
| kernel_rule_context_check.h | [runtime/tests/kernel_rule_context_check.h](../runtime/tests/kernel_rule_context_check.h) | Included after the common rule-controller helpers. |
| kernel_rule_fixture.c | [runtime/tests/kernel_rule_fixture.c](../runtime/tests/kernel_rule_fixture.c) | Test input for tests: kernel rule fixture. |
| kernel_rule_fixture.h | [runtime/tests/kernel_rule_fixture.h](../runtime/tests/kernel_rule_fixture.h) | Test input for tests: kernel rule fixture. |
| layout_callback_check.c | [runtime/tests/layout_callback_check.c](../runtime/tests/layout_callback_check.c) | Implement layout callback check in tests. |
| layout_callback_fixture.c | [runtime/tests/layout_callback_fixture.c](../runtime/tests/layout_callback_fixture.c) | Test input for tests: layout callback fixture. |
| layout_callback_source.h | [runtime/tests/layout_callback_source.h](../runtime/tests/layout_callback_source.h) | Test input for tests: layout callback source. |
| layout_population_source.h | [runtime/tests/layout_population_source.h](../runtime/tests/layout_population_source.h) | Test input for tests: layout population source. |
| liveness_depth_check.c | [runtime/tests/liveness_depth_check.c](../runtime/tests/liveness_depth_check.c) | Follow one ancestor stack pointer through the maximum static call depth. |
| liveness_masks_check.c | [runtime/tests/liveness_masks_check.c](../runtime/tests/liveness_masks_check.c) | Focused verifier tests: deep ancestor reads and reused liveness instances. |
| memory_move_check.c | [runtime/tests/memory_move_check.c](../runtime/tests/memory_move_check.c) | Compare trusted JIT and native memory-transfer results and complete buffers in the existing KVM control. |
| memory_move_control.c | [runtime/tests/memory_move_control.c](../runtime/tests/memory_move_control.c) | Implement memory move control in tests. |
| minimal_components.bpf.c | [runtime/tests/minimal_components.bpf.c](../runtime/tests/minimal_components.bpf.c) | Implement minimal components BPF in tests. |
| minimal_components_check.c | [runtime/tests/minimal_components_check.c](../runtime/tests/minimal_components_check.c) | Implement minimal components check in tests. |
| minimal_components_fixture.c | [runtime/tests/minimal_components_fixture.c](../runtime/tests/minimal_components_fixture.c) | Test input for tests: minimal components fixture. |
| minimal_components_source.c | [runtime/tests/minimal_components_source.c](../runtime/tests/minimal_components_source.c) | Test input for tests: minimal components source. |
| minimal_functions.h | [runtime/tests/minimal_functions.h](../runtime/tests/minimal_functions.h) | Shared minimal functions definitions for tests. |
| mixed_entry_check.c | [runtime/tests/mixed_entry_check.c](../runtime/tests/mixed_entry_check.c) | Implement mixed entry check in tests. |
| module_arguments.bpf.c | [runtime/tests/module_arguments.bpf.c](../runtime/tests/module_arguments.bpf.c) | Implement module arguments BPF in tests. |
| module_arguments_check.c | [runtime/tests/module_arguments_check.c](../runtime/tests/module_arguments_check.c) | Implement module arguments check in tests. |
| native_call_check.c | [runtime/tests/native_call_check.c](../runtime/tests/native_call_check.c) | Load actual objects; execute only the explicitly requested fixture objects. |
| native_call_entry.c | [runtime/tests/native_call_entry.c](../runtime/tests/native_call_entry.c) | Test input for tests: native call entry. |
| native_call_fixture.c | [runtime/tests/native_call_fixture.c](../runtime/tests/native_call_fixture.c) | Test input for tests: native call fixture. |
| native_call_types.c | [runtime/tests/native_call_types.c](../runtime/tests/native_call_types.c) | Implement native call types in tests. |
| native_memory_entry.c | [runtime/tests/native_memory_entry.c](../runtime/tests/native_memory_entry.c) | Test input for tests: native memory entry. |
| native_memory_other.c | [runtime/tests/native_memory_other.c](../runtime/tests/native_memory_other.c) | Implement native memory other in tests. |
| native_memory_provider.c | [runtime/tests/native_memory_provider.c](../runtime/tests/native_memory_provider.c) | No function below declares a native memory-interface tag. The ordinary native compiler derives it from each complete eligible definition. |
| native_sequence_aot_control.c | [runtime/tests/native_sequence_aot_control.c](../runtime/tests/native_sequence_aot_control.c) | The functions below are the shared JIT's exported bodies, linked as ELF. |
| native_sequence_boot.c | [runtime/tests/native_sequence_boot.c](../runtime/tests/native_sequence_boot.c) | A small built-in control for native boot-time section processing. |
| native_sequence_check.c | [runtime/tests/native_sequence_check.c](../runtime/tests/native_sequence_check.c) | Compare native/trusted sequences, reuse the shared AOT exporter and exercise actual JIT rejection without an execution device. |
| native_sequence_control.c | [runtime/tests/native_sequence_control.c](../runtime/tests/native_sequence_control.c) | Native differential controls for the C6 JIT test. |
| nested_epoch_fixture.h | [runtime/tests/nested_epoch_fixture.h](../runtime/tests/nested_epoch_fixture.h) | Test input for tests: nested epoch fixture. |
| object_epoch_check.c | [runtime/tests/object_epoch_check.c](../runtime/tests/object_epoch_check.c) | Implement object epoch check in tests. |
| object_epoch_fixture.c | [runtime/tests/object_epoch_fixture.c](../runtime/tests/object_epoch_fixture.c) | Test input for tests: object epoch fixture. |
| object_factory_check.c | [runtime/tests/object_factory_check.c](../runtime/tests/object_factory_check.c) | Implement object factory check in tests. |
| object_fields_check.c | [runtime/tests/object_fields_check.c](../runtime/tests/object_fields_check.c) | Implement object fields check in tests. |
| object_fields_entry.c | [runtime/tests/object_fields_entry.c](../runtime/tests/object_fields_entry.c) | Test input for tests: object fields entry. |
| object_fields_fixture.c | [runtime/tests/object_fields_fixture.c](../runtime/tests/object_fields_fixture.c) | Test input for tests: object fields fixture. |
| object_fields_source.h | [runtime/tests/object_fields_source.h](../runtime/tests/object_fields_source.h) | Test input for tests: object fields source. |
| object_side_fixture.c | [runtime/tests/object_side_fixture.c](../runtime/tests/object_side_fixture.c) | Test input for tests: object side fixture. |
| operations_composition_check.c | [runtime/tests/operations_composition_check.c](../runtime/tests/operations_composition_check.c) | Implement operations composition check in tests. |
| operations_entry_check.c | [runtime/tests/operations_entry_check.c](../runtime/tests/operations_entry_check.c) | Implement operations entry check in tests. |
| operations_entry_fixture.c | [runtime/tests/operations_entry_fixture.c](../runtime/tests/operations_entry_fixture.c) | Source-built callback holders and stock/weak entries, private argument callers, Native code-result lifetime, text ownership and flexible/zero-length views. |
| operations_storage_fixture.h | [runtime/tests/operations_storage_fixture.h](../runtime/tests/operations_storage_fixture.h) | Shared callback-storage input with repeated local table/function names and distinct configured replacement bodies in separate source units. |
| operations_storage_left.c | [runtime/tests/operations_storage_left.c](../runtime/tests/operations_storage_left.c) | Instantiate the left storage fixture through the shared header. |
| operations_storage_right.c | [runtime/tests/operations_storage_right.c](../runtime/tests/operations_storage_right.c) | Instantiate the right storage fixture and its distinct private replacement body through the shared header. |
| operations_entry_versions.bpf.c | [runtime/tests/operations_entry_versions.bpf.c](../runtime/tests/operations_entry_versions.bpf.c) | Exports use scalar register bits and never dereference the native file. |
| operations_metadata_check.cpp | [runtime/tests/operations_metadata_check.cpp](../runtime/tests/operations_metadata_check.cpp) | Compare metadata availability and real frozen-name interface retention. |
| owned_epoch_callbacks.bpf.c | [runtime/tests/owned_epoch_callbacks.bpf.c](../runtime/tests/owned_epoch_callbacks.bpf.c) | The conversion remains a declared native boundary in this fixture. The callback's own scalar argument contract and JIT body are statically checked. |
| owned_epoch_check.c | [runtime/tests/owned_epoch_check.c](../runtime/tests/owned_epoch_check.c) | Implement owned epoch check in tests. |
| owned_epoch_conversion.bpf.c | [runtime/tests/owned_epoch_conversion.bpf.c](../runtime/tests/owned_epoch_conversion.bpf.c) | Implement owned epoch conversion BPF in tests. |
| owned_epoch_fixture.c | [runtime/tests/owned_epoch_fixture.c](../runtime/tests/owned_epoch_fixture.c) | Test input for tests: owned epoch fixture. |
| owned_epoch_types.h | [runtime/tests/owned_epoch_types.h](../runtime/tests/owned_epoch_types.h) | Shared owned epoch types definitions for tests. |
| owned_heap_fixture.c | [runtime/tests/owned_heap_fixture.c](../runtime/tests/owned_heap_fixture.c) | Test input for tests: owned heap fixture. |
| owned_heap_functions.h | [runtime/tests/owned_heap_functions.h](../runtime/tests/owned_heap_functions.h) | Original portable C body; native adapters supply allocation and list life. |
| pointer_core.bpf.c | [runtime/tests/pointer_core.bpf.c](../runtime/tests/pointer_core.bpf.c) | Implement pointer core BPF in tests. |
| pointer_core_check.c | [runtime/tests/pointer_core_check.c](../runtime/tests/pointer_core_check.c) | Implement pointer core check in tests. |
| pointer_core_fixture.c | [runtime/tests/pointer_core_fixture.c](../runtime/tests/pointer_core_fixture.c) | Test input for tests: pointer core fixture. |
| pointer_core_functions.h | [runtime/tests/pointer_core_functions.h](../runtime/tests/pointer_core_functions.h) | Shared pointer core functions definitions for tests. |
| pointer_globals.bpf.c | [runtime/tests/pointer_globals.bpf.c](../runtime/tests/pointer_globals.bpf.c) | Exercise native pointer-cell reads and unsafe capability uses. |
| pointer_globals_check.c | [runtime/tests/pointer_globals_check.c](../runtime/tests/pointer_globals_check.c) | Load pointer-cell controls through the actual verifier and execute only the safe cases. |
| pointer_globals_fixture.c | [runtime/tests/pointer_globals_fixture.c](../runtime/tests/pointer_globals_fixture.c) | Provide live module globals, arrays, callbacks and per-CPU pointer cells for KVM. |
| pointer_globals_types.c | [runtime/tests/pointer_globals_types.c](../runtime/tests/pointer_globals_types.c) | Exercise actual kernel BTF pointer decoding with real metadata. |
| population_spans_check.c | [runtime/tests/population_spans_check.c](../runtime/tests/population_spans_check.c) | Host diagnostic of the same stopped-epoch adapter used by the KVM case. |
| prepare_autobind.sh | [runtime/tests/prepare_autobind.sh](../runtime/tests/prepare_autobind.sh) | Reuse one kernel build for automatic-binding controls without source instrumentation; compile typed scheduler observations against the existing internal header. |
| prepare_context_contract.sh | [runtime/tests/prepare_context_contract.sh](../runtime/tests/prepare_context_contract.sh) | Build or invoke prepare context contract for tests. |
| prepare_handle_binding.sh | [runtime/tests/prepare_handle_binding.sh](../runtime/tests/prepare_handle_binding.sh) | Prepare L7 against an already built kernel with overlayfs and namespaces. |
| prepare_state_contract.sh | [runtime/tests/prepare_state_contract.sh](../runtime/tests/prepare_state_contract.sh) | Reuse a matched L7/L8 kernel; one F7 module build, never another kernel link. |
| prepare_static_roots.py | [runtime/tests/prepare_static_roots.py](../runtime/tests/prepare_static_roots.py) | Prepare the source-derived static-population epoch KVM control. |
| preserved_epoch_fixture.h | [runtime/tests/preserved_epoch_fixture.h](../runtime/tests/preserved_epoch_fixture.h) | Test input for tests: preserved epoch fixture. |
| preserved_epoch_types.h | [runtime/tests/preserved_epoch_types.h](../runtime/tests/preserved_epoch_types.h) | Shared preserved epoch types definitions for tests. |
| preserved_snapshot_check.c | [runtime/tests/preserved_snapshot_check.c](../runtime/tests/preserved_snapshot_check.c) | Host diagnostic: the excluded region is inaccessible throughout the epoch. |
| primitive_readers.bpf.c | [runtime/tests/primitive_readers.bpf.c](../runtime/tests/primitive_readers.bpf.c) | Implement primitive readers BPF in tests. |
| primitive_readers_check.c | [runtime/tests/primitive_readers_check.c](../runtime/tests/primitive_readers_check.c) | Implement primitive readers check in tests. |
| program_context.bpf.c | [runtime/tests/program_context.bpf.c](../runtime/tests/program_context.bpf.c) | Declare original program contexts, socket scratch writes, syscall frame restrictions and unsafe packet/native controls. |
| program_context_check.c | [runtime/tests/program_context_check.c](../runtime/tests/program_context_check.c) | Compare stock/individual/bundled contracts and clones; execute original syscall and packet-context interfaces with scratch write/read checks. |
| ptview_check.c | [runtime/tests/ptview_check.c](../runtime/tests/ptview_check.c) | Implement ptview check in tests. |
| ptview_fixture.c | [runtime/tests/ptview_fixture.c](../runtime/tests/ptview_fixture.c) | Test input for tests: ptview fixture. |
| ptview_fixture.h | [runtime/tests/ptview_fixture.h](../runtime/tests/ptview_fixture.h) | Test input for tests: ptview fixture. |
| ptview_read_check.h | [runtime/tests/ptview_read_check.h](../runtime/tests/ptview_read_check.h) | End-to-end read(2) control, shared by the L8 controller's native/view boots. |
| ptview_target.c | [runtime/tests/ptview_target.c](../runtime/tests/ptview_target.c) | Separate TU and page: the caller really executes a direct call, and its timing code cannot prefetch the changed entry page by sharing that page. |
| record_readers.bpf.c | [runtime/tests/record_readers.bpf.c](../runtime/tests/record_readers.bpf.c) | Implement record readers BPF in tests. |
| record_readers_check.c | [runtime/tests/record_readers_check.c](../runtime/tests/record_readers_check.c) | Implement record readers check in tests. |
| resized_snapshot_check.c | [runtime/tests/resized_snapshot_check.c](../runtime/tests/resized_snapshot_check.c) | Implement resized snapshot check in tests. |
| runtime_constant_fixture.c | [runtime/tests/runtime_constant_fixture.c](../runtime/tests/runtime_constant_fixture.c) | Test input for tests: runtime constant fixture. |
| scalar_context_check.c | [runtime/tests/scalar_context_check.c](../runtime/tests/scalar_context_check.c) | Implement scalar context check in tests. |
| scalar_context_entry.bpf.c | [runtime/tests/scalar_context_entry.bpf.c](../runtime/tests/scalar_context_entry.bpf.c) | Implement scalar context entry BPF in tests. |
| scalar_context_fixture.c | [runtime/tests/scalar_context_fixture.c](../runtime/tests/scalar_context_fixture.c) | Test input for tests: scalar context fixture. |
| scalar_leaf.bpf.c | [runtime/tests/scalar_leaf.bpf.c](../runtime/tests/scalar_leaf.bpf.c) | Whole native-callable leaves, compiled by the ordinary LLVM backend. |
| scalar_leaf_entry.bpf.c | [runtime/tests/scalar_leaf_entry.bpf.c](../runtime/tests/scalar_leaf_entry.bpf.c) | Verification/load anchors; the entry link targets the named subprograms. |
| side_fields.bpf.c | [runtime/tests/side_fields.bpf.c](../runtime/tests/side_fields.bpf.c) | Implement side fields BPF in tests. |
| side_fields_check.c | [runtime/tests/side_fields_check.c](../runtime/tests/side_fields_check.c) | Implement side fields check in tests. |
| side_fields_fixture.c | [runtime/tests/side_fields_fixture.c](../runtime/tests/side_fields_fixture.c) | Test input for tests: side fields fixture. |
| side_fields_functions.h | [runtime/tests/side_fields_functions.h](../runtime/tests/side_fields_functions.h) | Shared side fields functions definitions for tests. |
| state_contract_check.c | [runtime/tests/state_contract_check.c](../runtime/tests/state_contract_check.c) | Implement state contract check in tests. |
| state_contract_fixture.c | [runtime/tests/state_contract_fixture.c](../runtime/tests/state_contract_fixture.c) | Test input for tests: state contract fixture. |
| state_contract_fixture.h | [runtime/tests/state_contract_fixture.h](../runtime/tests/state_contract_fixture.h) | Test input for tests: state contract fixture. |
| state_contract_methods.c | [runtime/tests/state_contract_methods.c](../runtime/tests/state_contract_methods.c) | Original source methods. The owner already holds the inode/socket lock. No version checks an invariant or performs an admission operation here. |
| storage_symbols_address.c | [runtime/tests/storage_symbols_address.c](../runtime/tests/storage_symbols_address.c) | Implement storage symbols address in tests. |
| storage_symbols_body.h | [runtime/tests/storage_symbols_body.h](../runtime/tests/storage_symbols_body.h) | The same source is compiled natively and as eBPF. |
| storage_symbols_check.cpp | [runtime/tests/storage_symbols_check.cpp](../runtime/tests/storage_symbols_check.cpp) | Implement storage symbols check in tests. |
| storage_symbols_fixture.c | [runtime/tests/storage_symbols_fixture.c](../runtime/tests/storage_symbols_fixture.c) | Test input for tests: storage symbols fixture. |
| storage_symbols_program.c | [runtime/tests/storage_symbols_program.c](../runtime/tests/storage_symbols_program.c) | Implement storage symbols program in tests. |
| test_aot_jit_kvm.py | [runtime/tests/test_aot_jit_kvm.py](../runtime/tests/test_aot_jit_kvm.py) | Drive the image's real verifier/JIT and inspect its relocatable ELF export. |
| test_aot_live_kvm.py | [runtime/tests/test_aot_live_kvm.py](../runtime/tests/test_aot_live_kvm.py) | Check boot-program admission plus resident runtime/AOT replacement and rollback with continuing workers, original entry restoration and matching rung workloads; selected by function_check. |
| test_autobind_kvm.py | [runtime/tests/test_autobind_kvm.py](../runtime/tests/test_autobind_kvm.py) | Exercise shared real objects and deferred origin; combine public work entries and readonly Source holders under independent namespace/cgroup rules, checking callback identity, shared Native text and rollback. |
| test_binding_points.py | [runtime/tests/test_binding_points.py](../runtime/tests/test_binding_points.py) | Binding discovery follows types rather than a list of Linux interfaces, retaining incomplete-array geometry and allocation-tail facts. |
| test_binding_points_kvm.py | [runtime/tests/test_binding_points_kvm.py](../runtime/tests/test_binding_points_kvm.py) | Discover the real guest's binding shapes through its own BTF. |
| test_bounded_readonly_kvm.py | [runtime/tests/test_bounded_readonly_kvm.py](../runtime/tests/test_bounded_readonly_kvm.py) | Finite source offsets keep original indexed reads within checked regions. |
| test_btf_method_slots.py | [runtime/tests/test_btf_method_slots.py](../runtime/tests/test_btf_method_slots.py) | Test BTF storage paths and the kernel callback walk, including actual flexible allocations, split providers and embedded-member boundaries. |
| test_btf_shared_base.py | [runtime/tests/test_btf_shared_base.py](../runtime/tests/test_btf_shared_base.py) | Regression for the resolver crash while cloning split BTF with a shared base. |
| test_busybox_guest.py | [runtime/tests/test_busybox_guest.py](../runtime/tests/test_busybox_guest.py) | BusyBox pipeline and file access in the selected real guest kernel. Uses run_test() in tools/kvm_guest for pytest adaptation and the same guest staging and launch implementation. |
| test_call_site_kvm.py | [runtime/tests/test_call_site_kvm.py](../runtime/tests/test_call_site_kvm.py) | Direct caller switching of unpadded module entries, in real KVM. |
| test_compatibility_batch.py | [runtime/tests/test_compatibility_batch.py](../runtime/tests/test_compatibility_batch.py) | Exercise real source containment, complete batches and resident conflicts. |
| test_component_cgroup_kvm.py | [runtime/tests/test_component_cgroup_kvm.py](../runtime/tests/test_component_cgroup_kvm.py) | The component library and single command select complete cgroup versions. |
| test_component_entries.py | [runtime/tests/test_component_entries.py](../runtime/tests/test_component_entries.py) | Programs are entries; actual BTF linkage accounts for internal members. |
| test_component_entries_kvm.py | [runtime/tests/test_component_entries_kvm.py](../runtime/tests/test_component_entries_kvm.py) | Real KVM entry-only object load, update, metadata reopen and retirement. |
| test_component_epoch.py | [runtime/tests/test_component_epoch.py](../runtime/tests/test_component_epoch.py) | Real ELF/library compatibility; live migration is covered in KVM. |
| test_component_epoch_kvm.py | [runtime/tests/test_component_epoch_kvm.py](../runtime/tests/test_component_epoch_kvm.py) | Owned-layout epochs through the shared component library and command. |
| test_component_inode_kvm.py | [runtime/tests/test_component_inode_kvm.py](../runtime/tests/test_component_inode_kvm.py) | Real inode_operations bindings through the component library and command. |
| test_component_native.py | [runtime/tests/test_component_native.py](../runtime/tests/test_component_native.py) | Actual ELF descriptor parsing; resident execution is checked in KVM. |
| test_component_native_kvm.py | [runtime/tests/test_component_native_kvm.py](../runtime/tests/test_component_native_kvm.py) | Real component object/skeleton load and one-transaction global links. |
| test_component_open_kvm.py | [runtime/tests/test_component_open_kvm.py](../runtime/tests/test_component_open_kvm.py) | Real Linux file table plus direct and delegated creation callbacks. |
| test_component_socket_kvm.py | [runtime/tests/test_component_socket_kvm.py](../runtime/tests/test_component_socket_kvm.py) | Real socket operations with verified scalar members and native cleanup. |
| test_component_source_kvm.py | [runtime/tests/test_component_source_kvm.py](../runtime/tests/test_component_source_kvm.py) | Real source-built component module installation, binding and retirement. |
| test_component_tables.py | [runtime/tests/test_component_tables.py](../runtime/tests/test_component_tables.py) | Real ELF controls for complete component table markers and member bindings. |
| test_component_tables_kvm.py | [runtime/tests/test_component_tables_kvm.py](../runtime/tests/test_component_tables_kvm.py) | Real component object/skeleton load and one-transaction global links. |
| test_component_version.py | [runtime/tests/test_component_version.py](../runtime/tests/test_component_version.py) | Real ELF/skeleton controls; kernel execution is in the KVM companion. |
| test_component_version_kvm.py | [runtime/tests/test_component_version_kvm.py](../runtime/tests/test_component_version_kvm.py) | Real component object/skeleton load and one-transaction global links. |
| test_context_contract.py | [runtime/tests/test_context_contract.py](../runtime/tests/test_context_contract.py) | F8 context calls use the same admission checker for Native and eBPF code. |
| test_context_contract_kvm.py | [runtime/tests/test_context_contract_kvm.py](../runtime/tests/test_context_contract_kvm.py) | Exercise source-derived entry kinds and generated state contracts with the existing KVM checkers. |
| test_context_slot_kvm.py | [runtime/tests/test_context_slot_kvm.py](../runtime/tests/test_context_slot_kvm.py) | Aligned native context loads retain pointer identity and native byte values. Reuse the slot fixture for sleepable modify-return/session and syscall-rooted live tracing; retain load-only multi-argument and unsafe access controls. |
| test_core_fields.py | [runtime/tests/test_core_fields.py](../runtime/tests/test_core_fields.py) | The compiler emits standard relocations and refuses escaping layouts. |
| test_core_fields_kvm.py | [runtime/tests/test_core_fields_kvm.py](../runtime/tests/test_core_fields_kvm.py) | Standard CO-RE relocates changed source offsets against live module BTF. |
| test_default_scope_compiler_kvm.py | [runtime/tests/test_default_scope_compiler_kvm.py](../runtime/tests/test_default_scope_compiler_kvm.py) | The production compiler selects E; native and BPF wait for the same producer. |
| test_derived_source_obligations.py | [runtime/tests/test_derived_source_obligations.py](../runtime/tests/test_derived_source_obligations.py) | Check source graph, resource and scalar-user derivation, including renamed private writer copies. |
| test_dynamic_epoch_kvm.py | [runtime/tests/test_dynamic_epoch_kvm.py](../runtime/tests/test_dynamic_epoch_kvm.py) | Dynamic live populations migrate through verified and native callbacks. |
| test_entry_link_kvm.py | [runtime/tests/test_entry_link_kvm.py](../runtime/tests/test_entry_link_kvm.py) | Real BPF entry transactions and focused symbol/ABI, cold JIT symbol cursor, text ownership and Native code-result lifetime controls using the upstream BTF resolver. |
| test_enum_epoch_kvm.py | [runtime/tests/test_enum_epoch_kvm.py](../runtime/tests/test_enum_epoch_kvm.py) | BTF enum conversions execute in entry-link epochs, with a separate Native oracle. |
| test_enum_migration.py | [runtime/tests/test_enum_migration.py](../runtime/tests/test_enum_migration.py) | Declared enum meanings translate by BTF values, with a current-value inverse. |
| test_epoch_capture.py | [runtime/tests/test_epoch_capture.py](../runtime/tests/test_epoch_capture.py) | Snapshot data buffers must not overwrite live data or another undo log. |
| test_epoch_equivalence.py | [runtime/tests/test_epoch_equivalence.py](../runtime/tests/test_epoch_equivalence.py) | A field permutation cannot hide changed algorithms or shared state. |
| test_field_range_compiler_kvm.py | [runtime/tests/test_field_range_compiler_kvm.py](../runtime/tests/test_field_range_compiler_kvm.py) | Check whole-source range emission before adding its verifier consumer. |
| test_field_range_kvm.py | [runtime/tests/test_field_range_kvm.py](../runtime/tests/test_field_range_kvm.py) | Check range reads and preservation at scalar, nested and opaque writes. |
| test_field_range_native_kvm.py | [runtime/tests/test_field_range_native_kvm.py](../runtime/tests/test_field_range_native_kvm.py) | Use a production-emitted field fact on an actual native module object. |
| test_generated_operations_kvm.py | [runtime/tests/test_generated_operations_kvm.py](../runtime/tests/test_generated_operations_kvm.py) | Exercise scoped rules, private and complete shared-member holders, and Native returned-code lifetime; retain actual verifier/trusted verdicts and rollback without claiming queue-origin inheritance. |
| test_global_scalar_layout.py | [runtime/tests/test_global_scalar_layout.py](../runtime/tests/test_global_scalar_layout.py) | Native byte stores cannot erase record field or pointer obligations. |
| test_global_writes_kvm.py | [runtime/tests/test_global_writes_kvm.py](../runtime/tests/test_global_writes_kvm.py) | Verified source stores retain native storage, bounds and function authority. |
| test_guest_consumers.py | [runtime/tests/test_guest_consumers.py](../runtime/tests/test_guest_consumers.py) | Exercise consumer completion after a guest exits before the first poll. |
| test_guest_pool.py | [runtime/tests/test_guest_pool.py](../runtime/tests/test_guest_pool.py) | Independent guest scheduling keeps failures and waits for every export. |
| test_handle_binding_kvm.py | [runtime/tests/test_handle_binding_kvm.py](../runtime/tests/test_handle_binding_kvm.py) | L7: real overlay files and accepted sockets in separate containers. |
| test_image_canary_kvm.py | [runtime/tests/test_image_canary_kvm.py](../runtime/tests/test_image_canary_kvm.py) | Test cgroup syscall canaries and per-scope versions of an AOT component, requiring its linked entry record and retaining verifier/publication receipts, shared-page evidence, switch timings and BPF-object cleanup. |
| test_image_contracts.py | [runtime/tests/test_image_contracts.py](../runtime/tests/test_image_contracts.py) | The component scope reader retains every member's own assumptions. |
| test_image_link.py | [runtime/tests/test_image_link.py](../runtime/tests/test_image_link.py) | Compiler metadata for trusted image transactions, without kernel execution. |
| test_image_link_kvm.py | [runtime/tests/test_image_link_kvm.py](../runtime/tests/test_image_link_kvm.py) | One real image-link owner across multiple objects, with guaranteed restore. |
| test_image_native.py | [runtime/tests/test_image_native.py](../runtime/tests/test_image_native.py) | Check image native in tests. |
| test_image_native_retention.py | [runtime/tests/test_image_native_retention.py](../runtime/tests/test_image_native_retention.py) | Only observed JIT failure selects native; other failures are pipeline bugs. |
| test_image_rebuild.py | [runtime/tests/test_image_rebuild.py](../runtime/tests/test_image_rebuild.py) | Check image rebuild in tests. |
| test_image_source.py | [runtime/tests/test_image_source.py](../runtime/tests/test_image_source.py) | Backend refusal is native; preparation failures are raised pipeline bugs. |
| test_image_source_kvm.py | [runtime/tests/test_image_source_kvm.py](../runtime/tests/test_image_source_kvm.py) | Trusted native entry calls execute an unmodified Linux function's BPF body. |
| test_image_tiers_kvm.py | [runtime/tests/test_image_tiers_kvm.py](../runtime/tests/test_image_tiers_kvm.py) | Normal verifier acceptance and privileged retry in one entry transaction; live JIT symbol enumeration and empty production export in KVM. |
| test_image_workloads.py | [runtime/tests/test_image_workloads.py](../runtime/tests/test_image_workloads.py) | Keep workload comparisons separate from timing columns and compare binary character streams by port and cycle. |
| test_image_workloads_kvm.py | [runtime/tests/test_image_workloads_kvm.py](../runtime/tests/test_image_workloads_kvm.py) | The W3 runner on a partial entry-link fixture, not a whole eBPF kernel. |
| test_imports.py | [runtime/tests/test_imports.py](../runtime/tests/test_imports.py) | Observed missing imports may select checked declarations, never invent them. |
| test_inline_inputs.py | [runtime/tests/test_inline_inputs.py](../runtime/tests/test_inline_inputs.py) | Keep every plausible compiler input when copied records lose filenames. |
| test_inlineasm_codegen_kvm.py | [runtime/tests/test_inlineasm_codegen_kvm.py](../runtime/tests/test_inlineasm_codegen_kvm.py) | Real KVM comparisons of the shared source with compiler-produced native sequences and linked AOT bodies. |
| test_inlining_records.py | [runtime/tests/test_inlining_records.py](../runtime/tests/test_inlining_records.py) | Real Clang and opt inlining records retain the emitted bitcode bytes. |
| test_instruction_budget_kvm.py | [runtime/tests/test_instruction_budget_kvm.py](../runtime/tests/test_instruction_budget_kvm.py) | Verify and execute a bounded loop that exceeds the former work budget. |
| test_kernel_bpf.py | [runtime/tests/test_kernel_bpf.py](../runtime/tests/test_kernel_bpf.py) | Build the shared native subsystem controller; check syscall-error handling on the host and real map/program/JIT, verifier rejection and Unix descriptor operations through tools/kvm_guest. |
| test_kernel_rule_kvm.py | [runtime/tests/test_kernel_rule_kvm.py](../runtime/tests/test_kernel_rule_kvm.py) | Focused rule decisions and NET_RX callbacks, plus actual scope/conflict/resolution host controls. |
| test_kvm_guest.py | [runtime/tests/test_kvm_guest.py](../runtime/tests/test_kvm_guest.py) | Host diagnostics for guest timeout, parent death, group cleanup and result transport. |
| test_kvm_guest_kvm.py | [runtime/tests/test_kvm_guest_kvm.py](../runtime/tests/test_kvm_guest_kvm.py) | Scoped KVM lifecycle controls; reads an existing image in place. |
| test_layout_callbacks_kvm.py | [runtime/tests/test_layout_callbacks_kvm.py](../runtime/tests/test_layout_callbacks_kvm.py) | Source-derived callback users publish together, preserving an unrelated type. |
| test_layout_flow.py | [runtime/tests/test_layout_flow.py](../runtime/tests/test_layout_flow.py) | All nominal records and call-local opaque lifetime flow, without type lists. |
| test_layout_meaning.py | [runtime/tests/test_layout_meaning.py](../runtime/tests/test_layout_meaning.py) | Unchanged BTF layouts do not discharge a declared meaning conversion. |
| test_layout_populations.py | [runtime/tests/test_layout_populations.py](../runtime/tests/test_layout_populations.py) | All source record storage gets symbolic geometry, without a type list. |
| test_layout_populations_kvm.py | [runtime/tests/test_layout_populations_kvm.py](../runtime/tests/test_layout_populations_kvm.py) | Source storage geometry agrees with typed native addresses in KVM. |
| test_layout_sources.py | [runtime/tests/test_layout_sources.py](../runtime/tests/test_layout_sources.py) | Configured archive intake retains every TU and cannot publish partial users. |
| test_layout_type_intake.py | [runtime/tests/test_layout_type_intake.py](../runtime/tests/test_layout_type_intake.py) | Infer retained named layout changes from source IR and matching BTF. |
| test_layout_unchanged.py | [runtime/tests/test_layout_unchanged.py](../runtime/tests/test_layout_unchanged.py) | Unchanged source layouts do not need BPF-only field transformations. |
| test_layout_update.py | [runtime/tests/test_layout_update.py](../runtime/tests/test_layout_update.py) | Ordered layout preparation keeps migration and old-layout offsets exclusive. |
| test_layout_users.py | [runtime/tests/test_layout_users.py](../runtime/tests/test_layout_users.py) | Source users and inline copies form a complete component publication. |
| test_layout_users_kvm.py | [runtime/tests/test_layout_users_kvm.py](../runtime/tests/test_layout_users_kvm.py) | Distinct source-user component objects publish through one layout epoch. |
| test_link_unit_census.py | [runtime/tests/test_link_unit_census.py](../runtime/tests/test_link_unit_census.py) | Whole-unit loss accounting, including names that cannot be resolved. |
| test_liveness_depth_kvm.py | [runtime/tests/test_liveness_depth_kvm.py](../runtime/tests/test_liveness_depth_kvm.py) | A deep verifier walk must preserve ancestor stack bounds checks. |
| test_liveness_masks_kvm.py | [runtime/tests/test_liveness_masks_kvm.py](../runtime/tests/test_liveness_masks_kvm.py) | Focused execution and bounds checks for heap-backed liveness masks. |
| test_mandatory_readonly_kvm.py | [runtime/tests/test_mandatory_readonly_kvm.py](../runtime/tests/test_mandatory_readonly_kvm.py) | Unannotated mandatory source reads impose checked read-only entry regions. |
| test_memory_move_kvm.py | [runtime/tests/test_memory_move_kvm.py](../runtime/tests/test_memory_move_kvm.py) | Compare the shared constant/dynamic overlap lowering with native memmove. |
| test_migration_program.py | [runtime/tests/test_migration_program.py](../runtime/tests/test_migration_program.py) | The public builder compiles generated conversion IR through the BPF backend. |
| test_minimal_components.py | [runtime/tests/test_minimal_components.py](../runtime/tests/test_minimal_components.py) | Test private membership, ambiguous Native names and configured header instances before and after LLVM extraction, promoted static-table coordinates, private conventions, caller/table republication, ftrace records and typed storage boundaries. |
| test_minimal_components_kvm.py | [runtime/tests/test_minimal_components_kvm.py](../runtime/tests/test_minimal_components_kvm.py) | A discovered component replaces its unpatchable internal chain together. |
| test_mixed_entry_kvm.py | [runtime/tests/test_mixed_entry_kvm.py](../runtime/tests/test_mixed_entry_kvm.py) | Global publication of direct entries and operations tables in real KVM. |
| test_module_arguments_kvm.py | [runtime/tests/test_module_arguments_kvm.py](../runtime/tests/test_module_arguments_kvm.py) | Module type contracts retain namespaces and hold the type provider alive. |
| test_native_array_storage.py | [runtime/tests/test_native_array_storage.py](../runtime/tests/test_native_array_storage.py) | Native array binding accepts flattened dimensions, preserving storage types. |
| test_native_build.py | [runtime/tests/test_native_build.py](../runtime/tests/test_native_build.py) | Real Clang/LLVM controls for native source entry extraction (host diagnostics). |
| test_native_call_kvm.py | [runtime/tests/test_native_call_kvm.py](../runtime/tests/test_native_call_kvm.py) | Direct native calls share checked prototype contracts with typed callbacks. |
| test_native_call_linux_kvm.py | [runtime/tests/test_native_call_linux_kvm.py](../runtime/tests/test_native_call_linux_kvm.py) | Run an unchanged Linux RCU wrapper through its verified source entry. |
| test_native_call_types.py | [runtime/tests/test_native_call_types.py](../runtime/tests/test_native_call_types.py) | Native imports keep the complete scalar C ABI, including hidden arguments. |
| test_native_component.py | [runtime/tests/test_native_component.py](../runtime/tests/test_native_component.py) | Real LLVM/libbpf controls for source receipt to component object packaging. |
| test_native_coverage.py | [runtime/tests/test_native_coverage.py](../runtime/tests/test_native_coverage.py) | An observed containing caller does not establish an inlined helper's entry. |
| test_native_entries.py | [runtime/tests/test_native_entries.py](../runtime/tests/test_native_entries.py) | Native entry aggregation preserves replacement and initcall membership. |
| test_native_entry_bodies.py | [runtime/tests/test_native_entry_bodies.py](../runtime/tests/test_native_entry_bodies.py) | Actual ELF body aliases preserve C calls and include all provider entries. |
| test_native_field_offsets.py | [runtime/tests/test_native_field_offsets.py](../runtime/tests/test_native_field_offsets.py) | Native layout rebuilding preserves original global and argument aliases. |
| test_native_image_versions.py | [runtime/tests/test_native_image_versions.py](../runtime/tests/test_native_image_versions.py) | Real LLVM/native checks of resident versions and their shared source data. |
| test_native_import_plan.py | [runtime/tests/test_native_import_plan.py](../runtime/tests/test_native_import_plan.py) | Real configured-source import discovery; no effects or verification claims. |
| test_native_imports.py | [runtime/tests/test_native_imports.py](../runtime/tests/test_native_imports.py) | Native public exports use ordinary C declarations and original storage. |
| test_native_keyboard.py | [runtime/tests/test_native_keyboard.py](../runtime/tests/test_native_keyboard.py) | Retain keyboard readiness across serial fragments and large export batches. |
| test_native_kfunc_proto.py | [runtime/tests/test_native_kfunc_proto.py](../runtime/tests/test_native_kfunc_proto.py) | Native helper calls and entry replacement use the retained C prototype. |
| test_native_memory_contracts_kvm.py | [runtime/tests/test_native_memory_contracts_kvm.py](../runtime/tests/test_native_memory_contracts_kvm.py) | Native provider verifier controls and execution of the production reference inference and registration-flag application compilers in KVM; compiler execution alone is not admission. Compose the production source-context phase before applying flags in the same guest; no endpoint admission claim. |
| test_native_perf_bpf.py | [runtime/tests/test_native_perf_bpf.py](../runtime/tests/test_native_perf_bpf.py) | Check native perf bpf in tests. |
| test_native_prandom.py | [runtime/tests/test_native_prandom.py](../runtime/tests/test_native_prandom.py) | Known-answer, version-marker and state-corruption controls for native runs. |
| test_native_sequence_format.py | [runtime/tests/test_native_sequence_format.py](../runtime/tests/test_native_sequence_format.py) | Check exact x86 bytes, Linux patch records, native-entry context restrictions and the shared cold ftrace/AOT/module entry lookup. |
| test_native_sequence_kvm.py | [runtime/tests/test_native_sequence_kvm.py](../runtime/tests/test_native_sequence_kvm.py) | Compare the trusted native-sequence JIT with native x86 code in KVM. |
| test_native_source_names.py | [runtime/tests/test_native_source_names.py](../runtime/tests/test_native_source_names.py) | Real Clang/archive controls for static definitions with the same C name. |
| test_native_source_types.py | [runtime/tests/test_native_source_types.py](../runtime/tests/test_native_source_types.py) | Actual Clang C types and native ELF pointers; host compiler diagnostics. |
| test_native_storage_image.py | [runtime/tests/test_native_storage_image.py](../runtime/tests/test_native_storage_image.py) | Detached Native storage keeps symbol relocations until actual loading. |
| test_native_trace.py | [runtime/tests/test_native_trace.py](../runtime/tests/test_native_trace.py) | Streaming retains exact aliases, duplicate counts and incomplete-input errors. |
| test_native_type_witnesses.py | [runtime/tests/test_native_type_witnesses.py](../runtime/tests/test_native_type_witnesses.py) | Actual C declaration/ABI comparisons for a data-only type object. |
| test_nested_migration.py | [runtime/tests/test_nested_migration.py](../runtime/tests/test_nested_migration.py) | Nested BTF migration converts leaves and excludes preserved live state. |
| test_null_result_kvm.py | [runtime/tests/test_null_result_kvm.py](../runtime/tests/test_null_result_kvm.py) | Checked NULL results cross native entries without granting memory access. |
| test_object_epoch.py | [runtime/tests/test_object_epoch.py](../runtime/tests/test_object_epoch.py) | Per-object migration runs only at first access and preserves failure tags. |
| test_object_epoch_kvm.py | [runtime/tests/test_object_epoch_kvm.py](../runtime/tests/test_object_epoch_kvm.py) | First-access migration has bounded one-object workspaces and Native owner lifetime. |
| test_object_fields.py | [runtime/tests/test_object_fields.py](../runtime/tests/test_object_fields.py) | Cached side fields retain original aliases; host checks are diagnostics. |
| test_object_fields_kvm.py | [runtime/tests/test_object_fields_kvm.py](../runtime/tests/test_object_fields_kvm.py) | Generated cached-side accesses execute as Native L1 program versions. |
| test_object_side_kvm.py | [runtime/tests/test_object_side_kvm.py](../runtime/tests/test_object_side_kvm.py) | Real livepatch side storage, under a supplied Native owner lifetime. |
| test_opaque_field_offsets.py | [runtime/tests/test_opaque_field_offsets.py](../runtime/tests/test_opaque_field_offsets.py) | Opaque owner field offsets preserve original storage without side state. |
| test_operations_composition_kvm.py | [runtime/tests/test_operations_composition_kvm.py](../runtime/tests/test_operations_composition_kvm.py) | Independent global operations links compose in the kernel, in real KVM. |
| test_operations_entry_kvm.py | [runtime/tests/test_operations_entry_kvm.py](../runtime/tests/test_operations_entry_kvm.py) | BTF-generated operation objects and creation-time bindings in real KVM. |
| test_owned_epoch_bpf_kvm.py | [runtime/tests/test_owned_epoch_bpf_kvm.py](../runtime/tests/test_owned_epoch_bpf_kvm.py) | Verified JIT epoch callbacks retain a declared native conversion boundary. |
| test_owned_epoch_kvm.py | [runtime/tests/test_owned_epoch_kvm.py](../runtime/tests/test_owned_epoch_kvm.py) | Owned-layout migration through entry-link update in real KVM. |
| test_owned_epoch_preparation.py | [runtime/tests/test_owned_epoch_preparation.py](../runtime/tests/test_owned_epoch_preparation.py) | Original-source ownership and complete publication drive epoch preparation. |
| test_owned_native_compiler_kvm.py | [runtime/tests/test_owned_native_compiler_kvm.py](../runtime/tests/test_owned_native_compiler_kvm.py) | Load compiler-tagged scalar writes through actual kernel-BTF pointers. |
| test_owned_scalar_kvm.py | [runtime/tests/test_owned_scalar_kvm.py](../runtime/tests/test_owned_scalar_kvm.py) | Exercise the upstream owned-scalar rule and its unchanged typed accesses. |
| test_owned_type_compiler_kvm.py | [runtime/tests/test_owned_type_compiler_kvm.py](../runtime/tests/test_owned_type_compiler_kvm.py) | Compile ownership from source, then verify and execute with its emitted tag. |
| test_owner_field_discovery.py | [runtime/tests/test_owner_field_discovery.py](../runtime/tests/test_owner_field_discovery.py) | Offset-only owner fields need no handwritten slot descriptor or side view. |
| test_pipeline_decisions.py | [runtime/tests/test_pipeline_decisions.py](../runtime/tests/test_pipeline_decisions.py) | Exercise the outcome boundary with real LLVM and real subprocess failures. |
| test_pointer_core.py | [runtime/tests/test_pointer_core.py](../runtime/tests/test_pointer_core.py) | CO-RE retains native argument layouts, qualifiers and existing NULL tests. |
| test_pointer_core_kvm.py | [runtime/tests/test_pointer_core_kvm.py](../runtime/tests/test_pointer_core_kvm.py) | Relocated record arguments use the original native pointer interface. |
| test_pointer_globals_kvm.py | [runtime/tests/test_pointer_globals_kvm.py](../runtime/tests/test_pointer_globals_kvm.py) | Check pointer-cell execution and rejected capability uses in KVM. |
| test_pointer_globals_types.py | [runtime/tests/test_pointer_globals_types.py](../runtime/tests/test_pointer_globals_types.py) | Compile and exercise the actual native pointer-cell type decoder. |
| test_population_spans.py | [runtime/tests/test_population_spans.py](../runtime/tests/test_population_spans.py) | Allocation spans must be disjoint before migration can write live objects. |
| test_population_users.py | [runtime/tests/test_population_users.py](../runtime/tests/test_population_users.py) | Opaque lifetime functions join the same complete source publication. |
| test_preserved_migration.py | [runtime/tests/test_preserved_migration.py](../runtime/tests/test_preserved_migration.py) | BTF unchanged-field policy and inaccessible native snapshot regions. |
| test_primitive_readers_kvm.py | [runtime/tests/test_primitive_readers_kvm.py](../runtime/tests/test_primitive_readers_kvm.py) | Original scalar readers gain only upstream fault-safe read permission. |
| test_private_layout_users.py | [runtime/tests/test_private_layout_users.py](../runtime/tests/test_private_layout_users.py) | Layout changes publish all private holders without patching the member. |
| test_private_owned_types.py | [runtime/tests/test_private_owned_types.py](../runtime/tests/test_private_owned_types.py) | A private source allocator keeps its facts in every component object. |
| test_private_parameter_abi.py | [runtime/tests/test_private_parameter_abi.py](../runtime/tests/test_private_parameter_abi.py) | Extraction preserves IPO's physical arguments and the logical source ABI. |
| test_program_context.py | [runtime/tests/test_program_context.py](../runtime/tests/test_program_context.py) | Match explicit fixture contracts by program identity and check callback installation preserves original section-defined contracts. |
| test_program_context_kvm.py | [runtime/tests/test_program_context_kvm.py](../runtime/tests/test_program_context_kvm.py) | Check original load/clone/component/AOT contexts, socket scratch execution and retained syscall-frame, packet, native and metadata safety rejections in KVM. |
| test_ptview_kvm.py | [runtime/tests/test_ptview_kvm.py](../runtime/tests/test_ptview_kvm.py) | L8: actual mm mappings, ext4/overlay sharing, inherited work and rollback. |
| test_readonly_argument_kvm.py | [runtime/tests/test_readonly_argument_kvm.py](../runtime/tests/test_readonly_argument_kvm.py) | Fixed read-only global contracts retain bounds and caller provenance. |
| test_readonly_chain_kvm.py | [runtime/tests/test_readonly_chain_kvm.py](../runtime/tests/test_readonly_chain_kvm.py) | Preserve checked result lifetimes without promoting borrowed arguments. |
| test_readonly_entry_kvm.py | [runtime/tests/test_readonly_entry_kvm.py](../runtime/tests/test_readonly_entry_kvm.py) | Permanent read-only results cross real native entries without map lifetimes. |
| test_readonly_native_kvm.py | [runtime/tests/test_readonly_native_kvm.py](../runtime/tests/test_readonly_native_kvm.py) | Checked results retain in-place permanent kernel data, never init storage. |
| test_readonly_profile_kvm.py | [runtime/tests/test_readonly_profile_kvm.py](../runtime/tests/test_readonly_profile_kvm.py) | A single production emission checks read-only scalar byte profiles. |
| test_readonly_result_kvm.py | [runtime/tests/test_readonly_result_kvm.py](../runtime/tests/test_readonly_result_kvm.py) | Checked buffer results retain bounds, read-only rights and stable storage. |
| test_record_readers_kvm.py | [runtime/tests/test_record_readers_kvm.py](../runtime/tests/test_record_readers_kvm.py) | Read-only record interfaces keep typed fields and reject write/trust escalation. |
| test_relink_standalone.py | [runtime/tests/test_relink_standalone.py](../runtime/tests/test_relink_standalone.py) | Unchanged aggregate mode cannot replace any member of that aggregate. |
| test_required_call_kvm.py | [runtime/tests/test_required_call_kvm.py](../runtime/tests/test_required_call_kvm.py) | Forward mandatory source memory requirements without changing instructions. |
| test_required_declaration_kvm.py | [runtime/tests/test_required_declaration_kvm.py](../runtime/tests/test_required_declaration_kvm.py) | Retained source requirements compose across separately compiled members. |
| test_required_explicit_kvm.py | [runtime/tests/test_required_explicit_kvm.py](../runtime/tests/test_required_explicit_kvm.py) | Forward checked source BTF preconditions without optimizer assumptions. |
| test_resource_lock.py | [runtime/tests/test_resource_lock.py](../runtime/tests/test_resource_lock.py) | Host diagnostic: only writers to the same output directory serialize. |
| test_retained_layout_fields.py | [runtime/tests/test_retained_layout_fields.py](../runtime/tests/test_retained_layout_fields.py) | Scalar field policies leave retained pointer/aggregate storage in place. |
| test_retained_pointer_loads.py | [runtime/tests/test_retained_pointer_loads.py](../runtime/tests/test_retained_pointer_loads.py) | Pointer loads keep their original provenance across field relocation. |
| test_scalar_context_kvm.py | [runtime/tests/test_scalar_context_kvm.py](../runtime/tests/test_scalar_context_kvm.py) | Native scalar context assumptions keep one checked object and its bounds. |
| test_scalar_result_kvm.py | [runtime/tests/test_scalar_result_kvm.py](../runtime/tests/test_scalar_result_kvm.py) | Complete scalar result objects retain native bounds, lifetime and layout. |
| test_section_metadata_kvm.py | [runtime/tests/test_section_metadata_kvm.py](../runtime/tests/test_section_metadata_kvm.py) | Export source metadata through the real JIT and final link; select the emitted component entry for direct/legacy fixtures and compare native/AOT execution. |
| test_side_fields.py | [runtime/tests/test_side_fields.py](../runtime/tests/test_side_fields.py) | Added fields keep native aliases and the original atomic memory operations. |
| test_side_fields_kvm.py | [runtime/tests/test_side_fields_kvm.py](../runtime/tests/test_side_fields_kvm.py) | Static side fields preserve native aliases and state across a real update. |
| test_source_names.py | [runtime/tests/test_source_names.py](../runtime/tests/test_source_names.py) | Host controls for archive definition/user selection, scoped equal static names, local and weak identities, and configured source availability. |
| test_source_population.py | [runtime/tests/test_source_population.py](../runtime/tests/test_source_population.py) | Nominal C identity must survive equal LLVM shapes and hidden record uses. |
| test_state_budget_driver.py | [runtime/tests/test_state_budget_driver.py](../runtime/tests/test_state_budget_driver.py) | Check budget-driver construction and ensure unsafe inputs never reach execution. |
| test_state_budget_kvm.py | [runtime/tests/test_state_budget_kvm.py](../runtime/tests/test_state_budget_kvm.py) | Compare preceding and candidate verifier worklist budgets on identical BPF instructions in KVM. |
| test_state_contract.py | [runtime/tests/test_state_contract.py](../runtime/tests/test_state_contract.py) | F7: derive stores from real IR/BTF and check peer admission before effects. |
| test_state_contract_kvm.py | [runtime/tests/test_state_contract_kvm.py](../runtime/tests/test_state_contract_kvm.py) | F7 admission: real shared ext4 inode and sock across L6, L7 and L8. |
| test_static_population.py | [runtime/tests/test_static_population.py](../runtime/tests/test_static_population.py) | Population candidates must keep object escapes and nominal types explicit. |
| test_static_roots.py | [runtime/tests/test_static_roots.py](../runtime/tests/test_static_roots.py) | The compiler binds all static record spans without a type or object list. |
| test_static_roots_kvm.py | [runtime/tests/test_static_roots_kvm.py](../runtime/tests/test_static_roots_kvm.py) | Compiler-derived original static populations use the existing live epoch. |
| test_storage_symbols_kvm.py | [runtime/tests/test_storage_symbols_kvm.py](../runtime/tests/test_storage_symbols_kvm.py) | Original kernel storage through runtime binding and AOT object linking. |
| test_task_routes.py | [runtime/tests/test_task_routes.py](../runtime/tests/test_task_routes.py) | Native private routes keep helper bodies and the original shared storage. |
| test_tier_abi_kvm.py | [runtime/tests/test_tier_abi_kvm.py](../runtime/tests/test_tier_abi_kvm.py) | Trusted source pointer refinements keep the native value calling convention. |
| test_trusted_load_kvm.py | [runtime/tests/test_trusted_load_kvm.py](../runtime/tests/test_trusted_load_kvm.py) | W1: privileged preparation and execution without a verifier safety claim. |
| test_type_authority_kvm.py | [runtime/tests/test_type_authority_kvm.py](../runtime/tests/test_type_authority_kvm.py) | Verify F's default type permission without executing any task-field writer. |
| test_typed_result_kvm.py | [runtime/tests/test_typed_result_kvm.py](../runtime/tests/test_typed_result_kvm.py) | Core read-only result records keep typed pointer fields and native lifetime. |
| test_unused_arguments.py | [runtime/tests/test_unused_arguments.py](../runtime/tests/test_unused_arguments.py) | Exercise the actual verifier predicates for unused arguments and the distinct FUNC/provider versus FUNC_PROTO/callback representations. |
| test_unused_arguments_kvm.py | [runtime/tests/test_unused_arguments_kvm.py](../runtime/tests/test_unused_arguments_kvm.py) | Unread pointer formals grant no capability and keep explicit roles checked. |
| test_verifier_stack_masks.py | [runtime/tests/test_verifier_stack_masks.py](../runtime/tests/test_verifier_stack_masks.py) | Real liveness bitmap code preserves byte ranges without large C frames. |
| tier_abi_fixture.c | [runtime/tests/tier_abi_fixture.c](../runtime/tests/tier_abi_fixture.c) | Test input for tests: tier abi fixture. |
| trusted_load_check.c | [runtime/tests/trusted_load_check.c](../runtime/tests/trusted_load_check.c) | Implement trusted load check in tests. |
| trusted_load_fixture.c | [runtime/tests/trusted_load_fixture.c](../runtime/tests/trusted_load_fixture.c) | Test input for tests: trusted load fixture. |
| type_user_check.c | [runtime/tests/type_user_check.c](../runtime/tests/type_user_check.c) | Implement type user check in tests. |
| type_user_fixture.c | [runtime/tests/type_user_fixture.c](../runtime/tests/type_user_fixture.c) | Test input for tests: type user fixture. |
| type_user_functions.c | [runtime/tests/type_user_functions.c](../runtime/tests/type_user_functions.c) | Implement type user functions in tests. |
| type_user_host.c | [runtime/tests/type_user_host.c](../runtime/tests/type_user_host.c) | Implement type user host in tests. |
| type_user_layout.h | [runtime/tests/type_user_layout.h](../runtime/tests/type_user_layout.h) | Shared type user layout definitions for tests. |
| type_user_offset.c | [runtime/tests/type_user_offset.c](../runtime/tests/type_user_offset.c) | Implement type user offset in tests. |
| type_user_storage.c | [runtime/tests/type_user_storage.c](../runtime/tests/type_user_storage.c) | Real typed storage, shared by the original functions and both generations. |
| unused_arguments.bpf.c | [runtime/tests/unused_arguments.bpf.c](../runtime/tests/unused_arguments.bpf.c) | Implement unused arguments BPF in tests. |
| unused_arguments_attach.bpf.c | [runtime/tests/unused_arguments_attach.bpf.c](../runtime/tests/unused_arguments_attach.bpf.c) | Implement unused arguments attach BPF in tests. |
| unused_arguments_attach_check.c | [runtime/tests/unused_arguments_attach_check.c](../runtime/tests/unused_arguments_attach_check.c) | Implement unused arguments attach check in tests. |
| unused_arguments_unit.c | [runtime/tests/unused_arguments_unit.c](../runtime/tests/unused_arguments_unit.c) | Exercise the actual ABI/liveness eligibility predicate, not BPF acceptance. |
| verifier_stack_masks.c | [runtime/tests/verifier_stack_masks.c](../runtime/tests/verifier_stack_masks.c) | Exercise the kernel's actual bitmap and range functions against byte ranges. |

</details>

## Shared tests: __init__.py

These shared __init__.py controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| __init__.py | [tests/__init__.py](../tests/__init__.py) | Host and LLVM compiler tests. |

</details>

## Shared tests: arena-pointer-storage

These shared arena pointer storage controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/arena-pointer-storage/README.md](../tests/arena-pointer-storage/README.md) | Documentation: Stored pointer execution diagnostic |
| operation.bpf.c | [tests/arena-pointer-storage/operation.bpf.c](../tests/arena-pointer-storage/operation.bpf.c) | Typed source for the upstream arena storage experiment, not Linux lowering. |
| probe.c | [tests/arena-pointer-storage/probe.c](../tests/arena-pointer-storage/probe.c) | Upstream storage-contract experiment; never used as an eBPFOS compiler. |
| test_guest.py | [tests/arena-pointer-storage/test_guest.py](../tests/arena-pointer-storage/test_guest.py) | Run the upstream arena storage probe with a prepared BPF instruction file. Uses run_test() in tools/kvm_guest for pytest adaptation and the same guest staging and launch implementation. |

</details>

## Shared tests: atomic-memory-source-views

These shared atomic memory source views controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| entry.cpp | [tests/atomic-memory-source-views/entry.cpp](../tests/atomic-memory-source-views/entry.cpp) | Private-buffer body fixture; never an original kernel entry or ABI proof. |
| execute.cpp | [tests/atomic-memory-source-views/execute.cpp](../tests/atomic-memory-source-views/execute.cpp) | Separate-guest byte comparison, not execution at the original kernel entry. |

</details>

## Shared tests: compiler

tests/toolchain.py supplies the compiler and libbpf build inputs. LLVM lit uses compiler/cases.json and run_case.py to invoke the registered source controls.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| bounded-reader-contracts.test | [tests/compiler/bounded-reader-contracts.test](../tests/compiler/bounded-reader-contracts.test) | LLVM lit control: bounded reader contracts. |
| btf.py | [tests/compiler/btf.py](../tests/compiler/btf.py) | BTF storage extents used by compiler fixture assertions. |
| callx-default.ll | [tests/compiler/callx-default.ll](../tests/compiler/callx-default.ll) | LLVM IR input for compiler: callx default. |
| cases.json | [tests/compiler/cases.json](../tests/compiler/cases.json) | Map compiler controls to their source tests for LLVM lit and pytest discovery. |
| tools__componentizer__btf__test_btf_c_enums.test | [tests/compiler/cases/tools__componentizer__btf__test_btf_c_enums.test](../tests/compiler/cases/tools__componentizer__btf__test_btf_c_enums.test) | LLVM lit control: tools componentizer btf test btf c enums. |
| tools__componentizer__btf__test_btf_c_layouts.test | [tests/compiler/cases/tools__componentizer__btf__test_btf_c_layouts.test](../tests/compiler/cases/tools__componentizer__btf__test_btf_c_layouts.test) | LLVM lit control: tools componentizer btf test btf c layouts. |
| tools__componentizer__btf__test_btf_cpp.test | [tests/compiler/cases/tools__componentizer__btf__test_btf_cpp.test](../tests/compiler/cases/tools__componentizer__btf__test_btf_cpp.test) | LLVM lit control: tools componentizer btf test btf cpp. |
| tools__componentizer__component_link__test-caller-context.test | [tests/compiler/cases/tools__componentizer__component_link__test-caller-context.test](../tests/compiler/cases/tools__componentizer__component_link__test-caller-context.test) | LLVM lit control: tools componentizer component link test caller context. |
| tools__componentizer__component_link__test-data-aliases.test | [tests/compiler/cases/tools__componentizer__component_link__test-data-aliases.test](../tests/compiler/cases/tools__componentizer__component_link__test-data-aliases.test) | LLVM lit control: tools componentizer component link test data aliases. |
| tools__componentizer__component_link__test-import-debug.test | [tests/compiler/cases/tools__componentizer__component_link__test-import-debug.test](../tests/compiler/cases/tools__componentizer__component_link__test-import-debug.test) | LLVM lit control: tools componentizer component link test import debug. |
| tools__componentizer__component_link__test-plan.test | [tests/compiler/cases/tools__componentizer__component_link__test-plan.test](../tests/compiler/cases/tools__componentizer__component_link__test-plan.test) | LLVM lit control: tools componentizer component link test plan. |
| tools__componentizer__component_link__test-private-subprograms.test | [tests/compiler/cases/tools__componentizer__component_link__test-private-subprograms.test](../tests/compiler/cases/tools__componentizer__component_link__test-private-subprograms.test) | LLVM lit control: tools componentizer component link test private subprograms. |
| tools__componentizer__component_link__test-scope-effects.test | [tests/compiler/cases/tools__componentizer__component_link__test-scope-effects.test](../tests/compiler/cases/tools__componentizer__component_link__test-scope-effects.test) | LLVM lit control: tools componentizer component link test scope effects. |
| tools__componentizer__component_link__test-unit-constants.test | [tests/compiler/cases/tools__componentizer__component_link__test-unit-constants.test](../tests/compiler/cases/tools__componentizer__component_link__test-unit-constants.test) | LLVM lit control: tools componentizer component link test unit constants. |
| tools__componentizer__component_link__test-unit-pointees.test | [tests/compiler/cases/tools__componentizer__component_link__test-unit-pointees.test](../tests/compiler/cases/tools__componentizer__component_link__test-unit-pointees.test) | LLVM lit control: tools componentizer component link test unit pointees. |
| tools__componentizer__component_link__test-unit-types.test | [tests/compiler/cases/tools__componentizer__component_link__test-unit-types.test](../tests/compiler/cases/tools__componentizer__component_link__test-unit-types.test) | LLVM lit control: tools componentizer component link test unit types. |
| tools__componentizer__component_link__test_argument_extensions.test | [tests/compiler/cases/tools__componentizer__component_link__test_argument_extensions.test](../tests/compiler/cases/tools__componentizer__component_link__test_argument_extensions.test) | LLVM lit control: tools componentizer component link test argument extensions. |
| tools__componentizer__component_link__test_atomic_success_branches.test | [tests/compiler/cases/tools__componentizer__component_link__test_atomic_success_branches.test](../tests/compiler/cases/tools__componentizer__component_link__test_atomic_success_branches.test) | LLVM lit control: tools componentizer component link test atomic success branches. |
| tools__componentizer__component_link__test_binary_call_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_binary_call_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_binary_call_results.test) | LLVM lit control: tools componentizer component link test binary call results. |
| tools__componentizer__component_link__test_bound_native_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_bound_native_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_bound_native_imports.test) | LLVM lit control: tools componentizer component link test bound native imports. |
| tools__componentizer__component_link__test_c_argument_extensions.test | [tests/compiler/cases/tools__componentizer__component_link__test_c_argument_extensions.test](../tests/compiler/cases/tools__componentizer__component_link__test_c_argument_extensions.test) | LLVM lit control: tools componentizer component link test c argument extensions. |
| tools__componentizer__component_link__test_c_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_c_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_c_imports.test) | LLVM lit control: tools componentizer component link test c imports. |
| tools__componentizer__component_link__test_call_argument_policy.test | [tests/compiler/cases/tools__componentizer__component_link__test_call_argument_policy.test](../tests/compiler/cases/tools__componentizer__component_link__test_call_argument_policy.test) | LLVM lit control: tools componentizer component link test call argument policy. |
| tools__componentizer__component_link__test_callback_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_callback_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_callback_imports.test) | LLVM lit control: tools componentizer component link test callback imports. |
| tools__componentizer__component_link__test_callsite_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_callsite_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_callsite_contracts.test) | LLVM lit control: tools componentizer component link test callsite contracts. |
| tools__componentizer__component_link__test_code_address_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_code_address_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_code_address_arguments.test) | LLVM lit control: tools componentizer component link test code address arguments. |
| tools__componentizer__component_link__test_compiled_argument_extensions.test | [tests/compiler/cases/tools__componentizer__component_link__test_compiled_argument_extensions.test](../tests/compiler/cases/tools__componentizer__component_link__test_compiled_argument_extensions.test) | LLVM lit control: tools componentizer component link test compiled argument extensions. |
| tools__componentizer__component_link__test_compiled_unit_helpers.test | [tests/compiler/cases/tools__componentizer__component_link__test_compiled_unit_helpers.test](../tests/compiler/cases/tools__componentizer__component_link__test_compiled_unit_helpers.test) | LLVM lit control: tools componentizer component link test compiled unit helpers. |
| tools__componentizer__component_link__test_component_diagnostics.test | [tests/compiler/cases/tools__componentizer__component_link__test_component_diagnostics.test](../tests/compiler/cases/tools__componentizer__component_link__test_component_diagnostics.test) | LLVM lit control: tools componentizer component link test component diagnostics. |
| tools__componentizer__component_link__test_composed_finite_state_loops.test | [tests/compiler/cases/tools__componentizer__component_link__test_composed_finite_state_loops.test](../tests/compiler/cases/tools__componentizer__component_link__test_composed_finite_state_loops.test) | LLVM lit control: tools componentizer component link test composed finite state loops. |
| tools__componentizer__component_link__test_composed_source_loops.test | [tests/compiler/cases/tools__componentizer__component_link__test_composed_source_loops.test](../tests/compiler/cases/tools__componentizer__component_link__test_composed_source_loops.test) | LLVM lit control: tools componentizer component link test composed source loops. |
| tools__componentizer__component_link__test_composed_symbol_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_composed_symbol_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_composed_symbol_results.test) | LLVM lit control: tools componentizer component link test composed symbol results. |
| tools__componentizer__component_link__test_compound_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_compound_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_compound_imports.test) | LLVM lit control: tools componentizer component link test compound imports. |
| tools__componentizer__component_link__test_constant_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_constant_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_constant_imports.test) | LLVM lit control: tools componentizer component link test constant imports. |
| tools__componentizer__component_link__test_constant_text_variants.test | [tests/compiler/cases/tools__componentizer__component_link__test_constant_text_variants.test](../tests/compiler/cases/tools__componentizer__component_link__test_constant_text_variants.test) | LLVM lit control: tools componentizer component link test constant text variants. |
| tools__componentizer__component_link__test_context_object.test | [tests/compiler/cases/tools__componentizer__component_link__test_context_object.test](../tests/compiler/cases/tools__componentizer__component_link__test_context_object.test) | LLVM lit control: tools componentizer component link test context object. |
| tools__componentizer__component_link__test_contextual_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_contextual_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_contextual_arguments.test) | LLVM lit control: tools componentizer component link test contextual arguments. |
| tools__componentizer__component_link__test_derived_cursor_copies.test | [tests/compiler/cases/tools__componentizer__component_link__test_derived_cursor_copies.test](../tests/compiler/cases/tools__componentizer__component_link__test_derived_cursor_copies.test) | LLVM lit control: tools componentizer component link test derived cursor copies. |
| tools__componentizer__component_link__test_discarded_result.test | [tests/compiler/cases/tools__componentizer__component_link__test_discarded_result.test](../tests/compiler/cases/tools__componentizer__component_link__test_discarded_result.test) | LLVM lit control: tools componentizer component link test discarded result. |
| tools__componentizer__component_link__test_elf_unwind.test | [tests/compiler/cases/tools__componentizer__component_link__test_elf_unwind.test](../tests/compiler/cases/tools__componentizer__component_link__test_elf_unwind.test) | LLVM lit control: tools componentizer component link test elf unwind. |
| tools__componentizer__component_link__test_emitted_entry_abi.test | [tests/compiler/cases/tools__componentizer__component_link__test_emitted_entry_abi.test](../tests/compiler/cases/tools__componentizer__component_link__test_emitted_entry_abi.test) | LLVM lit control: tools componentizer component link test emitted entry abi. |
| tools__componentizer__component_link__test_entry_plan.test | [tests/compiler/cases/tools__componentizer__component_link__test_entry_plan.test](../tests/compiler/cases/tools__componentizer__component_link__test_entry_plan.test) | LLVM lit control: tools componentizer component link test entry plan. |
| tools__componentizer__component_link__test_entry_unused_object.test | [tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_object.test](../tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_object.test) | LLVM lit control: tools componentizer component link test entry unused object. |
| tools__componentizer__component_link__test_entry_unused_opaque.test | [tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_opaque.test](../tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_opaque.test) | LLVM lit control: tools componentizer component link test entry unused opaque. |
| tools__componentizer__component_link__test_entry_unused_variant.test | [tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_variant.test](../tests/compiler/cases/tools__componentizer__component_link__test_entry_unused_variant.test) | LLVM lit control: tools componentizer component link test entry unused variant. |
| tools__componentizer__component_link__test_export_abi.test | [tests/compiler/cases/tools__componentizer__component_link__test_export_abi.test](../tests/compiler/cases/tools__componentizer__component_link__test_export_abi.test) | LLVM lit control: tools componentizer component link test export abi. |
| tools__componentizer__component_link__test_finite_argument_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_finite_argument_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_finite_argument_results.test) | LLVM lit control: tools componentizer component link test finite argument results. |
| tools__componentizer__component_link__test_function_address_linkage.test | [tests/compiler/cases/tools__componentizer__component_link__test_function_address_linkage.test](../tests/compiler/cases/tools__componentizer__component_link__test_function_address_linkage.test) | LLVM lit control: tools componentizer component link test function address linkage. |
| tools__componentizer__component_link__test_inferred_object_consumers.test | [tests/compiler/cases/tools__componentizer__component_link__test_inferred_object_consumers.test](../tests/compiler/cases/tools__componentizer__component_link__test_inferred_object_consumers.test) | LLVM lit control: tools componentizer component link test inferred object consumers. |
| tools__componentizer__component_link__test_inferred_object_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_inferred_object_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_inferred_object_contracts.test) | LLVM lit control: tools componentizer component link test inferred object contracts. |
| tools__componentizer__component_link__test_interior_object_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_interior_object_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_interior_object_arguments.test) | LLVM lit control: tools componentizer component link test interior object arguments. |
| tools__componentizer__component_link__test_ksym_unit_namespace.test | [tests/compiler/cases/tools__componentizer__component_link__test_ksym_unit_namespace.test](../tests/compiler/cases/tools__componentizer__component_link__test_ksym_unit_namespace.test) | LLVM lit control: tools componentizer component link test ksym unit namespace. |
| tools__componentizer__component_link__test_lazy_input.test | [tests/compiler/cases/tools__componentizer__component_link__test_lazy_input.test](../tests/compiler/cases/tools__componentizer__component_link__test_lazy_input.test) | LLVM lit control: tools componentizer component link test lazy input. |
| tools__componentizer__component_link__test_library_call_abi.test | [tests/compiler/cases/tools__componentizer__component_link__test_library_call_abi.test](../tests/compiler/cases/tools__componentizer__component_link__test_library_call_abi.test) | LLVM lit control: tools componentizer component link test library call abi. |
| tools__componentizer__component_link__test_library_entry_context.test | [tests/compiler/cases/tools__componentizer__component_link__test_library_entry_context.test](../tests/compiler/cases/tools__componentizer__component_link__test_library_entry_context.test) | LLVM lit control: tools componentizer component link test library entry context. |
| tools__componentizer__component_link__test_literal_native_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_literal_native_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_literal_native_imports.test) | LLVM lit control: tools componentizer component link test literal native imports. |
| tools__componentizer__component_link__test_loaded_memory_inlining.test | [tests/compiler/cases/tools__componentizer__component_link__test_loaded_memory_inlining.test](../tests/compiler/cases/tools__componentizer__component_link__test_loaded_memory_inlining.test) | LLVM lit control: tools componentizer component link test loaded memory inlining. |
| tools__componentizer__component_link__test_memory_call_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_memory_call_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_memory_call_contracts.test) | LLVM lit control: tools componentizer component link test memory call contracts. |
| tools__componentizer__component_link__test_memory_call_views.test | [tests/compiler/cases/tools__componentizer__component_link__test_memory_call_views.test](../tests/compiler/cases/tools__componentizer__component_link__test_memory_call_views.test) | LLVM lit control: tools componentizer component link test memory call views. |
| tools__componentizer__component_link__test_memory_inline_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_memory_inline_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_memory_inline_contracts.test) | LLVM lit control: tools componentizer component link test memory inline contracts. |
| tools__componentizer__component_link__test_memory_inline_guards.test | [tests/compiler/cases/tools__componentizer__component_link__test_memory_inline_guards.test](../tests/compiler/cases/tools__componentizer__component_link__test_memory_inline_guards.test) | LLVM lit control: tools componentizer component link test memory inline guards. |
| tools__componentizer__component_link__test_module_scope.test | [tests/compiler/cases/tools__componentizer__component_link__test_module_scope.test](../tests/compiler/cases/tools__componentizer__component_link__test_module_scope.test) | LLVM lit control: tools componentizer component link test module scope. |
| tools__componentizer__component_link__test_native_array_shapes.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_array_shapes.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_array_shapes.test) | LLVM lit control: tools componentizer component link test native array shapes. |
| tools__componentizer__component_link__test_native_entry_addresses.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_entry_addresses.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_entry_addresses.test) | LLVM lit control: tools componentizer component link test native entry addresses. |
| tools__componentizer__component_link__test_native_entry_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_entry_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_entry_contracts.test) | LLVM lit control: tools componentizer component link test native entry contracts. |
| tools__componentizer__component_link__test_native_inlined_objects.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_inlined_objects.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_inlined_objects.test) | LLVM lit control: tools componentizer component link test native inlined objects. |
| tools__componentizer__component_link__test_native_pointer_forwarding.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_pointer_forwarding.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_pointer_forwarding.test) | LLVM lit control: tools componentizer component link test native pointer forwarding. |
| tools__componentizer__component_link__test_native_pointer_transport.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_pointer_transport.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_pointer_transport.test) | LLVM lit control: tools componentizer component link test native pointer transport. |
| tools__componentizer__component_link__test_native_readonly_bodies.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_readonly_bodies.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_readonly_bodies.test) | LLVM lit control: tools componentizer component link test native readonly bodies. |
| tools__componentizer__component_link__test_native_used_fields.test | [tests/compiler/cases/tools__componentizer__component_link__test_native_used_fields.test](../tests/compiler/cases/tools__componentizer__component_link__test_native_used_fields.test) | LLVM lit control: tools componentizer component link test native used fields. |
| tools__componentizer__component_link__test_nested_memory_inlining.test | [tests/compiler/cases/tools__componentizer__component_link__test_nested_memory_inlining.test](../tests/compiler/cases/tools__componentizer__component_link__test_nested_memory_inlining.test) | LLVM lit control: tools componentizer component link test nested memory inlining. |
| tools__componentizer__component_link__test_object_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_object_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_object_arguments.test) | LLVM lit control: tools componentizer component link test object arguments. |
| tools__componentizer__component_link__test_object_context.test | [tests/compiler/cases/tools__componentizer__component_link__test_object_context.test](../tests/compiler/cases/tools__componentizer__component_link__test_object_context.test) | LLVM lit control: tools componentizer component link test object context. |
| tools__componentizer__component_link__test_optional_writer_context.test | [tests/compiler/cases/tools__componentizer__component_link__test_optional_writer_context.test](../tests/compiler/cases/tools__componentizer__component_link__test_optional_writer_context.test) | LLVM lit control: tools componentizer component link test optional writer context. |
| tools__componentizer__component_link__test_ordinary_import_extensions.test | [tests/compiler/cases/tools__componentizer__component_link__test_ordinary_import_extensions.test](../tests/compiler/cases/tools__componentizer__component_link__test_ordinary_import_extensions.test) | LLVM lit control: tools componentizer component link test ordinary import extensions. |
| tools__componentizer__component_link__test_overflow_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_overflow_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_overflow_results.test) | LLVM lit control: tools componentizer component link test overflow results. |
| tools__componentizer__component_link__test_parallel_pointer_selects.test | [tests/compiler/cases/tools__componentizer__component_link__test_parallel_pointer_selects.test](../tests/compiler/cases/tools__componentizer__component_link__test_parallel_pointer_selects.test) | LLVM lit control: tools componentizer component link test parallel pointer selects. |
| tools__componentizer__component_link__test_partial_effect_loops.test | [tests/compiler/cases/tools__componentizer__component_link__test_partial_effect_loops.test](../tests/compiler/cases/tools__componentizer__component_link__test_partial_effect_loops.test) | LLVM lit control: tools componentizer component link test partial effect loops. |
| tools__componentizer__component_link__test_physical_type_representatives.test | [tests/compiler/cases/tools__componentizer__component_link__test_physical_type_representatives.test](../tests/compiler/cases/tools__componentizer__component_link__test_physical_type_representatives.test) | LLVM lit control: tools componentizer component link test physical type representatives. |
| tools__componentizer__component_link__test_pointer_result_contracts.test | [tests/compiler/cases/tools__componentizer__component_link__test_pointer_result_contracts.test](../tests/compiler/cases/tools__componentizer__component_link__test_pointer_result_contracts.test) | LLVM lit control: tools componentizer component link test pointer result contracts. |
| tools__componentizer__component_link__test_pointer_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_pointer_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_pointer_results.test) | LLVM lit control: tools componentizer component link test pointer results. |
| tools__componentizer__component_link__test_private_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_private_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_private_arguments.test) | LLVM lit control: tools componentizer component link test private arguments. |
| tools__componentizer__component_link__test_projected_record_arguments.test | [tests/compiler/cases/tools__componentizer__component_link__test_projected_record_arguments.test](../tests/compiler/cases/tools__componentizer__component_link__test_projected_record_arguments.test) | LLVM lit control: tools componentizer component link test projected record arguments. |
| tools__componentizer__component_link__test_promoted_pointer_debug.test | [tests/compiler/cases/tools__componentizer__component_link__test_promoted_pointer_debug.test](../tests/compiler/cases/tools__componentizer__component_link__test_promoted_pointer_debug.test) | LLVM lit control: tools componentizer component link test promoted pointer debug. |
| tools__componentizer__component_link__test_rcu_query_duties.test | [tests/compiler/cases/tools__componentizer__component_link__test_rcu_query_duties.test](../tests/compiler/cases/tools__componentizer__component_link__test_rcu_query_duties.test) | LLVM lit control: tools componentizer component link test rcu query duties. |
| tools__componentizer__component_link__test_reader_joins.test | [tests/compiler/cases/tools__componentizer__component_link__test_reader_joins.test](../tests/compiler/cases/tools__componentizer__component_link__test_reader_joins.test) | LLVM lit control: tools componentizer component link test reader joins. |
| tools__componentizer__component_link__test_register_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_register_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_register_results.test) | LLVM lit control: tools componentizer component link test register results. |
| tools__componentizer__component_link__test_required_memory_inlining.test | [tests/compiler/cases/tools__componentizer__component_link__test_required_memory_inlining.test](../tests/compiler/cases/tools__componentizer__component_link__test_required_memory_inlining.test) | LLVM lit control: tools componentizer component link test required memory inlining. |
| tools__componentizer__component_link__test_scalar_object_writers.test | [tests/compiler/cases/tools__componentizer__component_link__test_scalar_object_writers.test](../tests/compiler/cases/tools__componentizer__component_link__test_scalar_object_writers.test) | LLVM lit control: tools componentizer component link test scalar object writers. |
| tools__componentizer__component_link__test_source_closure_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_source_closure_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_source_closure_imports.test) | LLVM lit control: tools componentizer component link test source closure imports. |
| tools__componentizer__component_link__test_source_data_linkage.test | [tests/compiler/cases/tools__componentizer__component_link__test_source_data_linkage.test](../tests/compiler/cases/tools__componentizer__component_link__test_source_data_linkage.test) | LLVM lit control: tools componentizer component link test source data linkage. |
| tools__componentizer__component_link__test_source_opaque_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_source_opaque_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_source_opaque_imports.test) | LLVM lit control: tools componentizer component link test source opaque imports. |
| tools__componentizer__component_link__test_source_result_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_source_result_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_source_result_imports.test) | LLVM lit control: tools componentizer component link test source result imports. |
| tools__componentizer__component_link__test_stack_borrows.test | [tests/compiler/cases/tools__componentizer__component_link__test_stack_borrows.test](../tests/compiler/cases/tools__componentizer__component_link__test_stack_borrows.test) | LLVM lit control: tools componentizer component link test stack borrows. |
| tools__componentizer__component_link__test_static_symbol_results.test | [tests/compiler/cases/tools__componentizer__component_link__test_static_symbol_results.test](../tests/compiler/cases/tools__componentizer__component_link__test_static_symbol_results.test) | LLVM lit control: tools componentizer component link test static symbol results. |
| tools__componentizer__component_link__test_storage_joins.test | [tests/compiler/cases/tools__componentizer__component_link__test_storage_joins.test](../tests/compiler/cases/tools__componentizer__component_link__test_storage_joins.test) | LLVM lit control: tools componentizer component link test storage joins. |
| tools__componentizer__component_link__test_typed_memory_writers.test | [tests/compiler/cases/tools__componentizer__component_link__test_typed_memory_writers.test](../tests/compiler/cases/tools__componentizer__component_link__test_typed_memory_writers.test) | LLVM lit control: tools componentizer component link test typed memory writers. |
| tools__componentizer__component_link__test_unit_array_bounds.test | [tests/compiler/cases/tools__componentizer__component_link__test_unit_array_bounds.test](../tests/compiler/cases/tools__componentizer__component_link__test_unit_array_bounds.test) | LLVM lit control: tools componentizer component link test unit array bounds. |
| tools__componentizer__component_link__test_unreachable_exits.test | [tests/compiler/cases/tools__componentizer__component_link__test_unreachable_exits.test](../tests/compiler/cases/tools__componentizer__component_link__test_unreachable_exits.test) | LLVM lit control: tools componentizer component link test unreachable exits. |
| tools__componentizer__component_link__test_unused_entry_layout.test | [tests/compiler/cases/tools__componentizer__component_link__test_unused_entry_layout.test](../tests/compiler/cases/tools__componentizer__component_link__test_unused_entry_layout.test) | LLVM lit control: tools componentizer component link test unused entry layout. |
| tools__componentizer__component_link__test_unused_pointer_chain.test | [tests/compiler/cases/tools__componentizer__component_link__test_unused_pointer_chain.test](../tests/compiler/cases/tools__componentizer__component_link__test_unused_pointer_chain.test) | LLVM lit control: tools componentizer component link test unused pointer chain. |
| tools__componentizer__component_link__test_unused_pointer_imports.test | [tests/compiler/cases/tools__componentizer__component_link__test_unused_pointer_imports.test](../tests/compiler/cases/tools__componentizer__component_link__test_unused_pointer_imports.test) | LLVM lit control: tools componentizer component link test unused pointer imports. |
| tools__componentizer__component_link__test_unused_register_entry.test | [tests/compiler/cases/tools__componentizer__component_link__test_unused_register_entry.test](../tests/compiler/cases/tools__componentizer__component_link__test_unused_register_entry.test) | LLVM lit control: tools componentizer component link test unused register entry. |
| tools__componentizer__effects__test_address_conversions.test | [tests/compiler/cases/tools__componentizer__effects__test_address_conversions.test](../tests/compiler/cases/tools__componentizer__effects__test_address_conversions.test) | LLVM lit control: tools componentizer effects test address conversions. |
| tools__componentizer__effects__test_address_graphs.test | [tests/compiler/cases/tools__componentizer__effects__test_address_graphs.test](../tests/compiler/cases/tools__componentizer__effects__test_address_graphs.test) | LLVM lit control: tools componentizer effects test address graphs. |
| tools__componentizer__effects__test_array_records.test | [tests/compiler/cases/tools__componentizer__effects__test_array_records.test](../tests/compiler/cases/tools__componentizer__effects__test_array_records.test) | LLVM lit control: tools componentizer effects test array records. |
| tools__componentizer__effects__test_assembly.test | [tests/compiler/cases/tools__componentizer__effects__test_assembly.test](../tests/compiler/cases/tools__componentizer__effects__test_assembly.test) | LLVM lit control: tools componentizer effects test assembly. |
| tools__componentizer__effects__test_assumptions.test | [tests/compiler/cases/tools__componentizer__effects__test_assumptions.test](../tests/compiler/cases/tools__componentizer__effects__test_assumptions.test) | LLVM lit control: tools componentizer effects test assumptions. |
| tools__componentizer__effects__test_atomic_writers.test | [tests/compiler/cases/tools__componentizer__effects__test_atomic_writers.test](../tests/compiler/cases/tools__componentizer__effects__test_atomic_writers.test) | LLVM lit control: tools componentizer effects test atomic writers. |
| tools__componentizer__effects__test_bulk_stack_writers.test | [tests/compiler/cases/tools__componentizer__effects__test_bulk_stack_writers.test](../tests/compiler/cases/tools__componentizer__effects__test_bulk_stack_writers.test) | LLVM lit control: tools componentizer effects test bulk stack writers. |
| tools__componentizer__effects__test_byte_operations.test | [tests/compiler/cases/tools__componentizer__effects__test_byte_operations.test](../tests/compiler/cases/tools__componentizer__effects__test_byte_operations.test) | LLVM lit control: tools componentizer effects test byte operations. |
| tools__componentizer__effects__test_closed_syscalls.test | [tests/compiler/cases/tools__componentizer__effects__test_closed_syscalls.test](../tests/compiler/cases/tools__componentizer__effects__test_closed_syscalls.test) | LLVM lit control: tools componentizer effects test closed syscalls. |
| tools__componentizer__effects__test_complete_source.test | [tests/compiler/cases/tools__componentizer__effects__test_complete_source.test](../tests/compiler/cases/tools__componentizer__effects__test_complete_source.test) | LLVM lit control: tools componentizer effects test complete source. |
| tools__componentizer__effects__test_contracts.test | [tests/compiler/cases/tools__componentizer__effects__test_contracts.test](../tests/compiler/cases/tools__componentizer__effects__test_contracts.test) | LLVM lit control: tools componentizer effects test contracts. |
| tools__componentizer__effects__test_differential.test | [tests/compiler/cases/tools__componentizer__effects__test_differential.test](../tests/compiler/cases/tools__componentizer__effects__test_differential.test) | LLVM lit control: tools componentizer effects test differential. |
| tools__componentizer__effects__test_entry_returns.test | [tests/compiler/cases/tools__componentizer__effects__test_entry_returns.test](../tests/compiler/cases/tools__componentizer__effects__test_entry_returns.test) | LLVM lit control: tools componentizer effects test entry returns. |
| tools__componentizer__effects__test_enum_layouts.test | [tests/compiler/cases/tools__componentizer__effects__test_enum_layouts.test](../tests/compiler/cases/tools__componentizer__effects__test_enum_layouts.test) | LLVM lit control: tools componentizer effects test enum layouts. |
| tools__componentizer__effects__test_exact_write_identity.test | [tests/compiler/cases/tools__componentizer__effects__test_exact_write_identity.test](../tests/compiler/cases/tools__componentizer__effects__test_exact_write_identity.test) | LLVM lit control: tools componentizer effects test exact write identity. |
| tools__componentizer__effects__test_flexible_fields.test | [tests/compiler/cases/tools__componentizer__effects__test_flexible_fields.test](../tests/compiler/cases/tools__componentizer__effects__test_flexible_fields.test) | LLVM lit control: tools componentizer effects test flexible fields. |
| tools__componentizer__effects__test_function_addresses.test | [tests/compiler/cases/tools__componentizer__effects__test_function_addresses.test](../tests/compiler/cases/tools__componentizer__effects__test_function_addresses.test) | LLVM lit control: tools componentizer effects test function addresses. |
| tools__componentizer__effects__test_global_storage.test | [tests/compiler/cases/tools__componentizer__effects__test_global_storage.test](../tests/compiler/cases/tools__componentizer__effects__test_global_storage.test) | LLVM lit control: tools componentizer effects test global storage. |
| tools__componentizer__effects__test_guarded_source.test | [tests/compiler/cases/tools__componentizer__effects__test_guarded_source.test](../tests/compiler/cases/tools__componentizer__effects__test_guarded_source.test) | LLVM lit control: tools componentizer effects test guarded source. |
| tools__componentizer__effects__test_hints.test | [tests/compiler/cases/tools__componentizer__effects__test_hints.test](../tests/compiler/cases/tools__componentizer__effects__test_hints.test) | LLVM lit control: tools componentizer effects test hints. |
| tools__componentizer__effects__test_image.test | [tests/compiler/cases/tools__componentizer__effects__test_image.test](../tests/compiler/cases/tools__componentizer__effects__test_image.test) | LLVM lit control: tools componentizer effects test image. |
| tools__componentizer__effects__test_linux_primitives.test | [tests/compiler/cases/tools__componentizer__effects__test_linux_primitives.test](../tests/compiler/cases/tools__componentizer__effects__test_linux_primitives.test) | LLVM lit control: tools componentizer effects test linux primitives. |
| tools__componentizer__effects__test_loaded_records.test | [tests/compiler/cases/tools__componentizer__effects__test_loaded_records.test](../tests/compiler/cases/tools__componentizer__effects__test_loaded_records.test) | LLVM lit control: tools componentizer effects test loaded records. |
| tools__componentizer__effects__test_local_storage.test | [tests/compiler/cases/tools__componentizer__effects__test_local_storage.test](../tests/compiler/cases/tools__componentizer__effects__test_local_storage.test) | LLVM lit control: tools componentizer effects test local storage. |
| tools__componentizer__effects__test_pointer_cells.test | [tests/compiler/cases/tools__componentizer__effects__test_pointer_cells.test](../tests/compiler/cases/tools__componentizer__effects__test_pointer_cells.test) | LLVM lit control: tools componentizer effects test pointer cells. |
| tools__componentizer__effects__test_protocol_inventory.test | [tests/compiler/cases/tools__componentizer__effects__test_protocol_inventory.test](../tests/compiler/cases/tools__componentizer__effects__test_protocol_inventory.test) | LLVM lit control: tools componentizer effects test protocol inventory. |
| tools__componentizer__effects__test_protocol_records.test | [tests/compiler/cases/tools__componentizer__effects__test_protocol_records.test](../tests/compiler/cases/tools__componentizer__effects__test_protocol_records.test) | LLVM lit control: tools componentizer effects test protocol records. |
| tools__componentizer__effects__test_qualified_pointers.test | [tests/compiler/cases/tools__componentizer__effects__test_qualified_pointers.test](../tests/compiler/cases/tools__componentizer__effects__test_qualified_pointers.test) | LLVM lit control: tools componentizer effects test qualified pointers. |
| tools__componentizer__effects__test_read_bindings.test | [tests/compiler/cases/tools__componentizer__effects__test_read_bindings.test](../tests/compiler/cases/tools__componentizer__effects__test_read_bindings.test) | LLVM lit control: tools componentizer effects test read bindings. |
| tools__componentizer__effects__test_record_choices.test | [tests/compiler/cases/tools__componentizer__effects__test_record_choices.test](../tests/compiler/cases/tools__componentizer__effects__test_record_choices.test) | LLVM lit control: tools componentizer effects test record choices. |
| tools__componentizer__effects__test_record_member_identity.test | [tests/compiler/cases/tools__componentizer__effects__test_record_member_identity.test](../tests/compiler/cases/tools__componentizer__effects__test_record_member_identity.test) | LLVM lit control: tools componentizer effects test record member identity. |
| tools__componentizer__effects__test_retained_reports.test | [tests/compiler/cases/tools__componentizer__effects__test_retained_reports.test](../tests/compiler/cases/tools__componentizer__effects__test_retained_reports.test) | LLVM lit control: tools componentizer effects test retained reports. |
| tools__componentizer__effects__test_scalar_bytes.test | [tests/compiler/cases/tools__componentizer__effects__test_scalar_bytes.test](../tests/compiler/cases/tools__componentizer__effects__test_scalar_bytes.test) | LLVM lit control: tools componentizer effects test scalar bytes. |
| tools__componentizer__effects__test_shared_storage.test | [tests/compiler/cases/tools__componentizer__effects__test_shared_storage.test](../tests/compiler/cases/tools__componentizer__effects__test_shared_storage.test) | LLVM lit control: tools componentizer effects test shared storage. |
| tools__componentizer__effects__test_source_pointers.test | [tests/compiler/cases/tools__componentizer__effects__test_source_pointers.test](../tests/compiler/cases/tools__componentizer__effects__test_source_pointers.test) | LLVM lit control: tools componentizer effects test source pointers. |
| tools__componentizer__effects__test_stack_writers.test | [tests/compiler/cases/tools__componentizer__effects__test_stack_writers.test](../tests/compiler/cases/tools__componentizer__effects__test_stack_writers.test) | LLVM lit control: tools componentizer effects test stack writers. |
| tools__componentizer__effects__test_type_authority_cli.test | [tests/compiler/cases/tools__componentizer__effects__test_type_authority_cli.test](../tests/compiler/cases/tools__componentizer__effects__test_type_authority_cli.test) | LLVM lit control: tools componentizer effects test type authority cli. |
| tools__componentizer__effects__test_type_authority_source.test | [tests/compiler/cases/tools__componentizer__effects__test_type_authority_source.test](../tests/compiler/cases/tools__componentizer__effects__test_type_authority_source.test) | LLVM lit control: tools componentizer effects test type authority source. |
| tools__componentizer__effects__test_type_authority_subobject_effects.test | [tests/compiler/cases/tools__componentizer__effects__test_type_authority_subobject_effects.test](../tests/compiler/cases/tools__componentizer__effects__test_type_authority_subobject_effects.test) | LLVM lit control: tools componentizer effects test type authority subobject effects. |
| tools__componentizer__effects__test_type_authority_subobjects.test | [tests/compiler/cases/tools__componentizer__effects__test_type_authority_subobjects.test](../tests/compiler/cases/tools__componentizer__effects__test_type_authority_subobjects.test) | LLVM lit control: tools componentizer effects test type authority subobjects. |
| tools__componentizer__effects__test_union_effects.test | [tests/compiler/cases/tools__componentizer__effects__test_union_effects.test](../tests/compiler/cases/tools__componentizer__effects__test_union_effects.test) | LLVM lit control: tools componentizer effects test union effects. |
| tools__componentizer__effects__test_write_type_identity.test | [tests/compiler/cases/tools__componentizer__effects__test_write_type_identity.test](../tests/compiler/cases/tools__componentizer__effects__test_write_type_identity.test) | LLVM lit control: tools componentizer effects test write type identity. |
| tools__componentizer__effects__test_write_types.test | [tests/compiler/cases/tools__componentizer__effects__test_write_types.test](../tests/compiler/cases/tools__componentizer__effects__test_write_types.test) | LLVM lit control: tools componentizer effects test write types. |
| tools__componentizer__idioms__test_address_scalar_calls.test | [tests/compiler/cases/tools__componentizer__idioms__test_address_scalar_calls.test](../tests/compiler/cases/tools__componentizer__idioms__test_address_scalar_calls.test) | LLVM lit control: tools componentizer idioms test address scalar calls. |
| tools__componentizer__idioms__test_affine_control_dependencies.test | [tests/compiler/cases/tools__componentizer__idioms__test_affine_control_dependencies.test](../tests/compiler/cases/tools__componentizer__idioms__test_affine_control_dependencies.test) | LLVM lit control: tools componentizer idioms test affine control dependencies. |
| tools__componentizer__idioms__test_assembly_calls.test | [tests/compiler/cases/tools__componentizer__idioms__test_assembly_calls.test](../tests/compiler/cases/tools__componentizer__idioms__test_assembly_calls.test) | LLVM lit control: tools componentizer idioms test assembly calls. |
| tools__componentizer__idioms__test_assembly_value_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_assembly_value_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_assembly_value_writers.test) | LLVM lit control: tools componentizer idioms test assembly value writers. |
| tools__componentizer__idioms__test_atomic_retry_updates.test | [tests/compiler/cases/tools__componentizer__idioms__test_atomic_retry_updates.test](../tests/compiler/cases/tools__componentizer__idioms__test_atomic_retry_updates.test) | LLVM lit control: tools componentizer idioms test atomic retry updates. |
| tools__componentizer__idioms__test_bitfield_storage_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_bitfield_storage_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_bitfield_storage_arguments.test) | LLVM lit control: tools componentizer idioms test bitfield storage arguments. |
| tools__componentizer__idioms__test_bitfield_writes.test | [tests/compiler/cases/tools__componentizer__idioms__test_bitfield_writes.test](../tests/compiler/cases/tools__componentizer__idioms__test_bitfield_writes.test) | LLVM lit control: tools componentizer idioms test bitfield writes. |
| tools__componentizer__idioms__test_bitmap_scan_bounds.test | [tests/compiler/cases/tools__componentizer__idioms__test_bitmap_scan_bounds.test](../tests/compiler/cases/tools__componentizer__idioms__test_bitmap_scan_bounds.test) | LLVM lit control: tools componentizer idioms test bitmap scan bounds. |
| tools__componentizer__idioms__test_bitmap_word_progress.test | [tests/compiler/cases/tools__componentizer__idioms__test_bitmap_word_progress.test](../tests/compiler/cases/tools__componentizer__idioms__test_bitmap_word_progress.test) | LLVM lit control: tools componentizer idioms test bitmap word progress. |
| tools__componentizer__idioms__test_borrowed_bytes.test | [tests/compiler/cases/tools__componentizer__idioms__test_borrowed_bytes.test](../tests/compiler/cases/tools__componentizer__idioms__test_borrowed_bytes.test) | LLVM lit control: tools componentizer idioms test borrowed bytes. |
| tools__componentizer__idioms__test_bounded_pointer_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_bounded_pointer_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_bounded_pointer_writers.test) | LLVM lit control: tools componentizer idioms test bounded pointer writers. |
| tools__componentizer__idioms__test_buffer_cursor_windows.test | [tests/compiler/cases/tools__componentizer__idioms__test_buffer_cursor_windows.test](../tests/compiler/cases/tools__componentizer__idioms__test_buffer_cursor_windows.test) | LLVM lit control: tools componentizer idioms test buffer cursor windows. |
| tools__componentizer__idioms__test_buffer_size_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_buffer_size_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_buffer_size_arguments.test) | LLVM lit control: tools componentizer idioms test buffer size arguments. |
| tools__componentizer__idioms__test_buffer_suffix_sets.test | [tests/compiler/cases/tools__componentizer__idioms__test_buffer_suffix_sets.test](../tests/compiler/cases/tools__componentizer__idioms__test_buffer_suffix_sets.test) | LLVM lit control: tools componentizer idioms test buffer suffix sets. |
| tools__componentizer__idioms__test_bulk_copy_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_bulk_copy_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_bulk_copy_write_table.test) | LLVM lit control: tools componentizer idioms test bulk copy write table. |
| tools__componentizer__idioms__test_bulk_writer_effects.test | [tests/compiler/cases/tools__componentizer__idioms__test_bulk_writer_effects.test](../tests/compiler/cases/tools__componentizer__idioms__test_bulk_writer_effects.test) | LLVM lit control: tools componentizer idioms test bulk writer effects. |
| tools__componentizer__idioms__test_census.test | [tests/compiler/cases/tools__componentizer__idioms__test_census.test](../tests/compiler/cases/tools__componentizer__idioms__test_census.test) | LLVM lit control: tools componentizer idioms test census. |
| tools__componentizer__idioms__test_coalesced_record_contracts.test | [tests/compiler/cases/tools__componentizer__idioms__test_coalesced_record_contracts.test](../tests/compiler/cases/tools__componentizer__idioms__test_coalesced_record_contracts.test) | LLVM lit control: tools componentizer idioms test coalesced record contracts. |
| tools__componentizer__idioms__test_coalesced_scalar_stores.test | [tests/compiler/cases/tools__componentizer__idioms__test_coalesced_scalar_stores.test](../tests/compiler/cases/tools__componentizer__idioms__test_coalesced_scalar_stores.test) | LLVM lit control: tools componentizer idioms test coalesced scalar stores. |
| tools__componentizer__idioms__test_common_union_spans.test | [tests/compiler/cases/tools__componentizer__idioms__test_common_union_spans.test](../tests/compiler/cases/tools__componentizer__idioms__test_common_union_spans.test) | LLVM lit control: tools componentizer idioms test common union spans. |
| tools__componentizer__idioms__test_constant_copy_bytes.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_copy_bytes.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_copy_bytes.test) | LLVM lit control: tools componentizer idioms test constant copy bytes. |
| tools__componentizer__idioms__test_constant_field_tables.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_field_tables.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_field_tables.test) | LLVM lit control: tools componentizer idioms test constant field tables. |
| tools__componentizer__idioms__test_constant_pointer_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_arguments.test) | LLVM lit control: tools componentizer idioms test constant pointer arguments. |
| tools__componentizer__idioms__test_constant_pointer_fields.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_fields.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_fields.test) | LLVM lit control: tools componentizer idioms test constant pointer fields. |
| tools__componentizer__idioms__test_constant_pointer_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_pointer_storage.test) | LLVM lit control: tools componentizer idioms test constant pointer storage. |
| tools__componentizer__idioms__test_constant_record_inputs.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_record_inputs.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_record_inputs.test) | LLVM lit control: tools componentizer idioms test constant record inputs. |
| tools__componentizer__idioms__test_constant_record_tables.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_record_tables.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_record_tables.test) | LLVM lit control: tools componentizer idioms test constant record tables. |
| tools__componentizer__idioms__test_constant_storage_tables.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_storage_tables.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_storage_tables.test) | LLVM lit control: tools componentizer idioms test constant storage tables. |
| tools__componentizer__idioms__test_constant_table_loads.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_table_loads.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_table_loads.test) | LLVM lit control: tools componentizer idioms test constant table loads. |
| tools__componentizer__idioms__test_constant_table_pool.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_table_pool.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_table_pool.test) | LLVM lit control: tools componentizer idioms test constant table pool. |
| tools__componentizer__idioms__test_constant_word_division.test | [tests/compiler/cases/tools__componentizer__idioms__test_constant_word_division.test](../tests/compiler/cases/tools__componentizer__idioms__test_constant_word_division.test) | LLVM lit control: tools componentizer idioms test constant word division. |
| tools__componentizer__idioms__test_container_argument_contracts.test | [tests/compiler/cases/tools__componentizer__idioms__test_container_argument_contracts.test](../tests/compiler/cases/tools__componentizer__idioms__test_container_argument_contracts.test) | LLVM lit control: tools componentizer idioms test container argument contracts. |
| tools__componentizer__idioms__test_container_vocabulary.test | [tests/compiler/cases/tools__componentizer__idioms__test_container_vocabulary.test](../tests/compiler/cases/tools__componentizer__idioms__test_container_vocabulary.test) | LLVM lit control: tools componentizer idioms test container vocabulary. |
| tools__componentizer__idioms__test_coupled_bounds.test | [tests/compiler/cases/tools__componentizer__idioms__test_coupled_bounds.test](../tests/compiler/cases/tools__componentizer__idioms__test_coupled_bounds.test) | LLVM lit control: tools componentizer idioms test coupled bounds. |
| tools__componentizer__idioms__test_cpu_pointer_writer_sources.test | [tests/compiler/cases/tools__componentizer__idioms__test_cpu_pointer_writer_sources.test](../tests/compiler/cases/tools__componentizer__idioms__test_cpu_pointer_writer_sources.test) | LLVM lit control: tools componentizer idioms test cpu pointer writer sources. |
| tools__componentizer__idioms__test_cursor_reload_graphs.test | [tests/compiler/cases/tools__componentizer__idioms__test_cursor_reload_graphs.test](../tests/compiler/cases/tools__componentizer__idioms__test_cursor_reload_graphs.test) | LLVM lit control: tools componentizer idioms test cursor reload graphs. |
| tools__componentizer__idioms__test_cursor_result_offsets.test | [tests/compiler/cases/tools__componentizer__idioms__test_cursor_result_offsets.test](../tests/compiler/cases/tools__componentizer__idioms__test_cursor_result_offsets.test) | LLVM lit control: tools componentizer idioms test cursor result offsets. |
| tools__componentizer__idioms__test_debug_parameters.test | [tests/compiler/cases/tools__componentizer__idioms__test_debug_parameters.test](../tests/compiler/cases/tools__componentizer__idioms__test_debug_parameters.test) | LLVM lit control: tools componentizer idioms test debug parameters. |
| tools__componentizer__idioms__test_embedded_writer_fields.test | [tests/compiler/cases/tools__componentizer__idioms__test_embedded_writer_fields.test](../tests/compiler/cases/tools__componentizer__idioms__test_embedded_writer_fields.test) | LLVM lit control: tools componentizer idioms test embedded writer fields. |
| tools__componentizer__idioms__test_empty_record_clear.test | [tests/compiler/cases/tools__componentizer__idioms__test_empty_record_clear.test](../tests/compiler/cases/tools__componentizer__idioms__test_empty_record_clear.test) | LLVM lit control: tools componentizer idioms test empty record clear. |
| tools__componentizer__idioms__test_enclosing_record_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_enclosing_record_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_enclosing_record_writers.test) | LLVM lit control: tools componentizer idioms test enclosing record writers. |
| tools__componentizer__idioms__test_field_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_field_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_field_write_table.test) | LLVM lit control: tools componentizer idioms test field write table. |
| tools__componentizer__idioms__test_finite_global_loads.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_global_loads.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_global_loads.test) | LLVM lit control: tools componentizer idioms test finite global loads. |
| tools__componentizer__idioms__test_finite_loop_calls.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_loop_calls.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_loop_calls.test) | LLVM lit control: tools componentizer idioms test finite loop calls. |
| tools__componentizer__idioms__test_finite_record_loads.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_record_loads.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_record_loads.test) | LLVM lit control: tools componentizer idioms test finite record loads. |
| tools__componentizer__idioms__test_finite_recursion.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_recursion.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_recursion.test) | LLVM lit control: tools componentizer idioms test finite recursion. |
| tools__componentizer__idioms__test_finite_recursion_units.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_recursion_units.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_recursion_units.test) | LLVM lit control: tools componentizer idioms test finite recursion units. |
| tools__componentizer__idioms__test_finite_scalar_domains.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_scalar_domains.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_scalar_domains.test) | LLVM lit control: tools componentizer idioms test finite scalar domains. |
| tools__componentizer__idioms__test_finite_symbol_results.test | [tests/compiler/cases/tools__componentizer__idioms__test_finite_symbol_results.test](../tests/compiler/cases/tools__componentizer__idioms__test_finite_symbol_results.test) | LLVM lit control: tools componentizer idioms test finite symbol results. |
| tools__componentizer__idioms__test_fixed_global_array_indices.test | [tests/compiler/cases/tools__componentizer__idioms__test_fixed_global_array_indices.test](../tests/compiler/cases/tools__componentizer__idioms__test_fixed_global_array_indices.test) | LLVM lit control: tools componentizer idioms test fixed global array indices. |
| tools__componentizer__idioms__test_fixed_memory_equality.test | [tests/compiler/cases/tools__componentizer__idioms__test_fixed_memory_equality.test](../tests/compiler/cases/tools__componentizer__idioms__test_fixed_memory_equality.test) | LLVM lit control: tools componentizer idioms test fixed memory equality. |
| tools__componentizer__idioms__test_forwarded_buffer_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_forwarded_buffer_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_forwarded_buffer_arguments.test) | LLVM lit control: tools componentizer idioms test forwarded buffer arguments. |
| tools__componentizer__idioms__test_forwarded_cursor_reads.test | [tests/compiler/cases/tools__componentizer__idioms__test_forwarded_cursor_reads.test](../tests/compiler/cases/tools__componentizer__idioms__test_forwarded_cursor_reads.test) | LLVM lit control: tools componentizer idioms test forwarded cursor reads. |
| tools__componentizer__idioms__test_function_names.test | [tests/compiler/cases/tools__componentizer__idioms__test_function_names.test](../tests/compiler/cases/tools__componentizer__idioms__test_function_names.test) | LLVM lit control: tools componentizer idioms test function names. |
| tools__componentizer__idioms__test_generated_field_hints.test | [tests/compiler/cases/tools__componentizer__idioms__test_generated_field_hints.test](../tests/compiler/cases/tools__componentizer__idioms__test_generated_field_hints.test) | LLVM lit control: tools componentizer idioms test generated field hints. |
| tools__componentizer__idioms__test_global_record_field_reads.test | [tests/compiler/cases/tools__componentizer__idioms__test_global_record_field_reads.test](../tests/compiler/cases/tools__componentizer__idioms__test_global_record_field_reads.test) | LLVM lit control: tools componentizer idioms test global record field reads. |
| tools__componentizer__idioms__test_global_write_contract.test | [tests/compiler/cases/tools__componentizer__idioms__test_global_write_contract.test](../tests/compiler/cases/tools__componentizer__idioms__test_global_write_contract.test) | LLVM lit control: tools componentizer idioms test global write contract. |
| tools__componentizer__idioms__test_global_write_identity.test | [tests/compiler/cases/tools__componentizer__idioms__test_global_write_identity.test](../tests/compiler/cases/tools__componentizer__idioms__test_global_write_identity.test) | LLVM lit control: tools componentizer idioms test global write identity. |
| tools__componentizer__idioms__test_hardware_fences.test | [tests/compiler/cases/tools__componentizer__idioms__test_hardware_fences.test](../tests/compiler/cases/tools__componentizer__idioms__test_hardware_fences.test) | LLVM lit control: tools componentizer idioms test hardware fences. |
| tools__componentizer__idioms__test_image_bound_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_image_bound_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_image_bound_writers.test) | LLVM lit control: tools componentizer idioms test image bound writers. |
| tools__componentizer__idioms__test_image_field_construction.test | [tests/compiler/cases/tools__componentizer__idioms__test_image_field_construction.test](../tests/compiler/cases/tools__componentizer__idioms__test_image_field_construction.test) | LLVM lit control: tools componentizer idioms test image field construction. |
| tools__componentizer__idioms__test_image_integer_contracts.test | [tests/compiler/cases/tools__componentizer__idioms__test_image_integer_contracts.test](../tests/compiler/cases/tools__componentizer__idioms__test_image_integer_contracts.test) | LLVM lit control: tools componentizer idioms test image integer contracts. |
| tools__componentizer__idioms__test_incoming_address_copies.test | [tests/compiler/cases/tools__componentizer__idioms__test_incoming_address_copies.test](../tests/compiler/cases/tools__componentizer__idioms__test_incoming_address_copies.test) | LLVM lit control: tools componentizer idioms test incoming address copies. |
| tools__componentizer__idioms__test_induction_writer_slots.test | [tests/compiler/cases/tools__componentizer__idioms__test_induction_writer_slots.test](../tests/compiler/cases/tools__componentizer__idioms__test_induction_writer_slots.test) | LLVM lit control: tools componentizer idioms test induction writer slots. |
| tools__componentizer__idioms__test_inferred_read_roles.test | [tests/compiler/cases/tools__componentizer__idioms__test_inferred_read_roles.test](../tests/compiler/cases/tools__componentizer__idioms__test_inferred_read_roles.test) | LLVM lit control: tools componentizer idioms test inferred read roles. |
| tools__componentizer__idioms__test_inlined_scalar_outputs.test | [tests/compiler/cases/tools__componentizer__idioms__test_inlined_scalar_outputs.test](../tests/compiler/cases/tools__componentizer__idioms__test_inlined_scalar_outputs.test) | LLVM lit control: tools componentizer idioms test inlined scalar outputs. |
| tools__componentizer__idioms__test_instruction_pointer_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_instruction_pointer_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_instruction_pointer_writers.test) | LLVM lit control: tools componentizer idioms test instruction pointer writers. |
| tools__componentizer__idioms__test_integer_sret_abi.test | [tests/compiler/cases/tools__componentizer__idioms__test_integer_sret_abi.test](../tests/compiler/cases/tools__componentizer__idioms__test_integer_sret_abi.test) | LLVM lit control: tools componentizer idioms test integer sret abi. |
| tools__componentizer__idioms__test_iterator_induction.test | [tests/compiler/cases/tools__componentizer__idioms__test_iterator_induction.test](../tests/compiler/cases/tools__componentizer__idioms__test_iterator_induction.test) | LLVM lit control: tools componentizer idioms test iterator induction. |
| tools__componentizer__idioms__test_joined_source_access_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_joined_source_access_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_joined_source_access_storage.test) | LLVM lit control: tools componentizer idioms test joined source access storage. |
| tools__componentizer__idioms__test_joined_write_destinations.test | [tests/compiler/cases/tools__componentizer__idioms__test_joined_write_destinations.test](../tests/compiler/cases/tools__componentizer__idioms__test_joined_write_destinations.test) | LLVM lit control: tools componentizer idioms test joined write destinations. |
| tools__componentizer__idioms__test_large_constant_fields.test | [tests/compiler/cases/tools__componentizer__idioms__test_large_constant_fields.test](../tests/compiler/cases/tools__componentizer__idioms__test_large_constant_fields.test) | LLVM lit control: tools componentizer idioms test large constant fields. |
| tools__componentizer__idioms__test_linker_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_linker_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_linker_storage.test) | LLVM lit control: tools componentizer idioms test linker storage. |
| tools__componentizer__idioms__test_literal_pointer_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_literal_pointer_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_literal_pointer_storage.test) | LLVM lit control: tools componentizer idioms test literal pointer storage. |
| tools__componentizer__idioms__test_local_suffix_sets.test | [tests/compiler/cases/tools__componentizer__idioms__test_local_suffix_sets.test](../tests/compiler/cases/tools__componentizer__idioms__test_local_suffix_sets.test) | LLVM lit control: tools componentizer idioms test local suffix sets. |
| tools__componentizer__idioms__test_locked_bits.test | [tests/compiler/cases/tools__componentizer__idioms__test_locked_bits.test](../tests/compiler/cases/tools__componentizer__idioms__test_locked_bits.test) | LLVM lit control: tools componentizer idioms test locked bits. |
| tools__componentizer__idioms__test_locked_write_contract.test | [tests/compiler/cases/tools__componentizer__idioms__test_locked_write_contract.test](../tests/compiler/cases/tools__componentizer__idioms__test_locked_write_contract.test) | LLVM lit control: tools componentizer idioms test locked write contract. |
| tools__componentizer__idioms__test_lowered_bit_authority.test | [tests/compiler/cases/tools__componentizer__idioms__test_lowered_bit_authority.test](../tests/compiler/cases/tools__componentizer__idioms__test_lowered_bit_authority.test) | LLVM lit control: tools componentizer idioms test lowered bit authority. |
| tools__componentizer__idioms__test_memory_call_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_memory_call_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_memory_call_arguments.test) | LLVM lit control: tools componentizer idioms test memory call arguments. |
| tools__componentizer__idioms__test_memory_loops.test | [tests/compiler/cases/tools__componentizer__idioms__test_memory_loops.test](../tests/compiler/cases/tools__componentizer__idioms__test_memory_loops.test) | LLVM lit control: tools componentizer idioms test memory loops. |
| tools__componentizer__idioms__test_minimum_distance.test | [tests/compiler/cases/tools__componentizer__idioms__test_minimum_distance.test](../tests/compiler/cases/tools__componentizer__idioms__test_minimum_distance.test) | LLVM lit control: tools componentizer idioms test minimum distance. |
| tools__componentizer__idioms__test_mixed_subtraction_loops.test | [tests/compiler/cases/tools__componentizer__idioms__test_mixed_subtraction_loops.test](../tests/compiler/cases/tools__componentizer__idioms__test_mixed_subtraction_loops.test) | LLVM lit control: tools componentizer idioms test mixed subtraction loops. |
| tools__componentizer__idioms__test_mutable_address_copies.test | [tests/compiler/cases/tools__componentizer__idioms__test_mutable_address_copies.test](../tests/compiler/cases/tools__componentizer__idioms__test_mutable_address_copies.test) | LLVM lit control: tools componentizer idioms test mutable address copies. |
| tools__componentizer__idioms__test_native_atomic_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_native_atomic_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_native_atomic_arguments.test) | LLVM lit control: tools componentizer idioms test native atomic arguments. |
| tools__componentizer__idioms__test_nested_constant_tables.test | [tests/compiler/cases/tools__componentizer__idioms__test_nested_constant_tables.test](../tests/compiler/cases/tools__componentizer__idioms__test_nested_constant_tables.test) | LLVM lit control: tools componentizer idioms test nested constant tables. |
| tools__componentizer__idioms__test_nominal_enclosing_windows.test | [tests/compiler/cases/tools__componentizer__idioms__test_nominal_enclosing_windows.test](../tests/compiler/cases/tools__componentizer__idioms__test_nominal_enclosing_windows.test) | LLVM lit control: tools componentizer idioms test nominal enclosing windows. |
| tools__componentizer__idioms__test_numeric_call_observations.test | [tests/compiler/cases/tools__componentizer__idioms__test_numeric_call_observations.test](../tests/compiler/cases/tools__componentizer__idioms__test_numeric_call_observations.test) | LLVM lit control: tools componentizer idioms test numeric call observations. |
| tools__componentizer__idioms__test_numeric_record_addresses.test | [tests/compiler/cases/tools__componentizer__idioms__test_numeric_record_addresses.test](../tests/compiler/cases/tools__componentizer__idioms__test_numeric_record_addresses.test) | LLVM lit control: tools componentizer idioms test numeric record addresses. |
| tools__componentizer__idioms__test_numeric_record_sequences.test | [tests/compiler/cases/tools__componentizer__idioms__test_numeric_record_sequences.test](../tests/compiler/cases/tools__componentizer__idioms__test_numeric_record_sequences.test) | LLVM lit control: tools componentizer idioms test numeric record sequences. |
| tools__componentizer__idioms__test_opaque_record_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_opaque_record_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_opaque_record_arguments.test) | LLVM lit control: tools componentizer idioms test opaque record arguments. |
| tools__componentizer__idioms__test_opaque_writer_effects.test | [tests/compiler/cases/tools__componentizer__idioms__test_opaque_writer_effects.test](../tests/compiler/cases/tools__componentizer__idioms__test_opaque_writer_effects.test) | LLVM lit control: tools componentizer idioms test opaque writer effects. |
| tools__componentizer__idioms__test_optional_record_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_optional_record_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_optional_record_writers.test) | LLVM lit control: tools componentizer idioms test optional record writers. |
| tools__componentizer__idioms__test_percpu_arithmetic.test | [tests/compiler/cases/tools__componentizer__idioms__test_percpu_arithmetic.test](../tests/compiler/cases/tools__componentizer__idioms__test_percpu_arithmetic.test) | LLVM lit control: tools componentizer idioms test percpu arithmetic. |
| tools__componentizer__idioms__test_percpu_initializers.test | [tests/compiler/cases/tools__componentizer__idioms__test_percpu_initializers.test](../tests/compiler/cases/tools__componentizer__idioms__test_percpu_initializers.test) | LLVM lit control: tools componentizer idioms test percpu initializers. |
| tools__componentizer__idioms__test_percpu_instance_joins.test | [tests/compiler/cases/tools__componentizer__idioms__test_percpu_instance_joins.test](../tests/compiler/cases/tools__componentizer__idioms__test_percpu_instance_joins.test) | LLVM lit control: tools componentizer idioms test percpu instance joins. |
| tools__componentizer__idioms__test_percpu_symbols.test | [tests/compiler/cases/tools__componentizer__idioms__test_percpu_symbols.test](../tests/compiler/cases/tools__componentizer__idioms__test_percpu_symbols.test) | LLVM lit control: tools componentizer idioms test percpu symbols. |
| tools__componentizer__idioms__test_percpu_table_deferral.test | [tests/compiler/cases/tools__componentizer__idioms__test_percpu_table_deferral.test](../tests/compiler/cases/tools__componentizer__idioms__test_percpu_table_deferral.test) | LLVM lit control: tools componentizer idioms test percpu table deferral. |
| tools__componentizer__idioms__test_pointer_field_facts.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_facts.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_facts.test) | LLVM lit control: tools componentizer idioms test pointer field facts. |
| tools__componentizer__idioms__test_pointer_field_identity.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_identity.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_identity.test) | LLVM lit control: tools componentizer idioms test pointer field identity. |
| tools__componentizer__idioms__test_pointer_field_postconditions.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_postconditions.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_field_postconditions.test) | LLVM lit control: tools componentizer idioms test pointer field postconditions. |
| tools__componentizer__idioms__test_pointer_low_bits.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_low_bits.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_low_bits.test) | LLVM lit control: tools componentizer idioms test pointer low bits. |
| tools__componentizer__idioms__test_pointer_predicates.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_predicates.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_predicates.test) | LLVM lit control: tools componentizer idioms test pointer predicates. |
| tools__componentizer__idioms__test_pointer_representation_stores.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_representation_stores.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_representation_stores.test) | LLVM lit control: tools componentizer idioms test pointer representation stores. |
| tools__componentizer__idioms__test_pointer_union_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_pointer_union_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_pointer_union_write_table.test) | LLVM lit control: tools componentizer idioms test pointer union write table. |
| tools__componentizer__idioms__test_private_argument_equalities.test | [tests/compiler/cases/tools__componentizer__idioms__test_private_argument_equalities.test](../tests/compiler/cases/tools__componentizer__idioms__test_private_argument_equalities.test) | LLVM lit control: tools componentizer idioms test private argument equalities. |
| tools__componentizer__idioms__test_private_global_facts.test | [tests/compiler/cases/tools__componentizer__idioms__test_private_global_facts.test](../tests/compiler/cases/tools__componentizer__idioms__test_private_global_facts.test) | LLVM lit control: tools componentizer idioms test private global facts. |
| tools__componentizer__idioms__test_private_loop_progress.test | [tests/compiler/cases/tools__componentizer__idioms__test_private_loop_progress.test](../tests/compiler/cases/tools__componentizer__idioms__test_private_loop_progress.test) | LLVM lit control: tools componentizer idioms test private loop progress. |
| tools__componentizer__idioms__test_private_scalar_ranges.test | [tests/compiler/cases/tools__componentizer__idioms__test_private_scalar_ranges.test](../tests/compiler/cases/tools__componentizer__idioms__test_private_scalar_ranges.test) | LLVM lit control: tools componentizer idioms test private scalar ranges. |
| tools__componentizer__idioms__test_private_tag_facts.test | [tests/compiler/cases/tools__componentizer__idioms__test_private_tag_facts.test](../tests/compiler/cases/tools__componentizer__idioms__test_private_tag_facts.test) | LLVM lit control: tools componentizer idioms test private tag facts. |
| tools__componentizer__idioms__test_rcu_null_slots.test | [tests/compiler/cases/tools__componentizer__idioms__test_rcu_null_slots.test](../tests/compiler/cases/tools__componentizer__idioms__test_rcu_null_slots.test) | LLVM lit control: tools componentizer idioms test rcu null slots. |
| tools__componentizer__idioms__test_record_fills.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_fills.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_fills.test) | LLVM lit control: tools componentizer idioms test record fills. |
| tools__componentizer__idioms__test_record_pointer_choices.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_pointer_choices.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_pointer_choices.test) | LLVM lit control: tools componentizer idioms test record pointer choices. |
| tools__componentizer__idioms__test_record_sentinel_exits.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_sentinel_exits.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_sentinel_exits.test) | LLVM lit control: tools componentizer idioms test record sentinel exits. |
| tools__componentizer__idioms__test_record_transfers.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_transfers.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_transfers.test) | LLVM lit control: tools componentizer idioms test record transfers. |
| tools__componentizer__idioms__test_record_writer_joins.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_writer_joins.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_writer_joins.test) | LLVM lit control: tools componentizer idioms test record writer joins. |
| tools__componentizer__idioms__test_record_zero_sentinels.test | [tests/compiler/cases/tools__componentizer__idioms__test_record_zero_sentinels.test](../tests/compiler/cases/tools__componentizer__idioms__test_record_zero_sentinels.test) | LLVM lit control: tools componentizer idioms test record zero sentinels. |
| tools__componentizer__idioms__test_remote_cpu_field_writes.test | [tests/compiler/cases/tools__componentizer__idioms__test_remote_cpu_field_writes.test](../tests/compiler/cases/tools__componentizer__idioms__test_remote_cpu_field_writes.test) | LLVM lit control: tools componentizer idioms test remote cpu field writes. |
| tools__componentizer__idioms__test_required_writer_declarations.test | [tests/compiler/cases/tools__componentizer__idioms__test_required_writer_declarations.test](../tests/compiler/cases/tools__componentizer__idioms__test_required_writer_declarations.test) | LLVM lit control: tools componentizer idioms test required writer declarations. |
| tools__componentizer__idioms__test_returned_object_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_returned_object_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_returned_object_writers.test) | LLVM lit control: tools componentizer idioms test returned object writers. |
| tools__componentizer__idioms__test_rounded_indices.test | [tests/compiler/cases/tools__componentizer__idioms__test_rounded_indices.test](../tests/compiler/cases/tools__componentizer__idioms__test_rounded_indices.test) | LLVM lit control: tools componentizer idioms test rounded indices. |
| tools__componentizer__idioms__test_same_object_pointer_differences.test | [tests/compiler/cases/tools__componentizer__idioms__test_same_object_pointer_differences.test](../tests/compiler/cases/tools__componentizer__idioms__test_same_object_pointer_differences.test) | LLVM lit control: tools componentizer idioms test same object pointer differences. |
| tools__componentizer__idioms__test_saved_read_cursors.test | [tests/compiler/cases/tools__componentizer__idioms__test_saved_read_cursors.test](../tests/compiler/cases/tools__componentizer__idioms__test_saved_read_cursors.test) | LLVM lit control: tools componentizer idioms test saved read cursors. |
| tools__componentizer__idioms__test_scalar_array_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_array_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_array_write_table.test) | LLVM lit control: tools componentizer idioms test scalar array write table. |
| tools__componentizer__idioms__test_scalar_data_results.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_data_results.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_data_results.test) | LLVM lit control: tools componentizer idioms test scalar data results. |
| tools__componentizer__idioms__test_scalar_member_calls.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_member_calls.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_member_calls.test) | LLVM lit control: tools componentizer idioms test scalar member calls. |
| tools__componentizer__idioms__test_scalar_storage_authority.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_storage_authority.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_storage_authority.test) | LLVM lit control: tools componentizer idioms test scalar storage authority. |
| tools__componentizer__idioms__test_scalar_storage_indices.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_storage_indices.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_storage_indices.test) | LLVM lit control: tools componentizer idioms test scalar storage indices. |
| tools__componentizer__idioms__test_scalar_union_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_scalar_union_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_scalar_union_write_table.test) | LLVM lit control: tools componentizer idioms test scalar union write table. |
| tools__componentizer__idioms__test_selected_constant_tables.test | [tests/compiler/cases/tools__componentizer__idioms__test_selected_constant_tables.test](../tests/compiler/cases/tools__componentizer__idioms__test_selected_constant_tables.test) | LLVM lit control: tools componentizer idioms test selected constant tables. |
| tools__componentizer__idioms__test_self_record_links.test | [tests/compiler/cases/tools__componentizer__idioms__test_self_record_links.test](../tests/compiler/cases/tools__componentizer__idioms__test_self_record_links.test) | LLVM lit control: tools componentizer idioms test self record links. |
| tools__componentizer__idioms__test_shared_scalar_calls.test | [tests/compiler/cases/tools__componentizer__idioms__test_shared_scalar_calls.test](../tests/compiler/cases/tools__componentizer__idioms__test_shared_scalar_calls.test) | LLVM lit control: tools componentizer idioms test shared scalar calls. |
| tools__componentizer__idioms__test_shift_iterator_induction.test | [tests/compiler/cases/tools__componentizer__idioms__test_shift_iterator_induction.test](../tests/compiler/cases/tools__componentizer__idioms__test_shift_iterator_induction.test) | LLVM lit control: tools componentizer idioms test shift iterator induction. |
| tools__componentizer__idioms__test_source_access_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_access_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_access_storage.test) | LLVM lit control: tools componentizer idioms test source access storage. |
| tools__componentizer__idioms__test_source_alias_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_alias_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_alias_writers.test) | LLVM lit control: tools componentizer idioms test source alias writers. |
| tools__componentizer__idioms__test_source_argument_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_argument_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_argument_storage.test) | LLVM lit control: tools componentizer idioms test source argument storage. |
| tools__componentizer__idioms__test_source_array_writes.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_array_writes.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_array_writes.test) | LLVM lit control: tools componentizer idioms test source array writes. |
| tools__componentizer__idioms__test_source_bit_writes.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_bit_writes.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_bit_writes.test) | LLVM lit control: tools componentizer idioms test source bit writes. |
| tools__componentizer__idioms__test_source_cpu_store_authority.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_store_authority.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_store_authority.test) | LLVM lit control: tools componentizer idioms test source cpu store authority. |
| tools__componentizer__idioms__test_source_cpu_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_write_table.test) | LLVM lit control: tools componentizer idioms test source cpu write table. |
| tools__componentizer__idioms__test_source_cpu_writer_roots.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_writer_roots.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_cpu_writer_roots.test) | LLVM lit control: tools componentizer idioms test source cpu writer roots. |
| tools__componentizer__idioms__test_source_loop_forest.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_loop_forest.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_loop_forest.test) | LLVM lit control: tools componentizer idioms test source loop forest. |
| tools__componentizer__idioms__test_source_loop_progress.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_loop_progress.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_loop_progress.test) | LLVM lit control: tools componentizer idioms test source loop progress. |
| tools__componentizer__idioms__test_source_pointer_slots.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_pointer_slots.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_pointer_slots.test) | LLVM lit control: tools componentizer idioms test source pointer slots. |
| tools__componentizer__idioms__test_source_pointer_words.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_pointer_words.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_pointer_words.test) | LLVM lit control: tools componentizer idioms test source pointer words. |
| tools__componentizer__idioms__test_source_return_storage.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_return_storage.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_return_storage.test) | LLVM lit control: tools componentizer idioms test source return storage. |
| tools__componentizer__idioms__test_source_storage_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_source_storage_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_source_storage_writers.test) | LLVM lit control: tools componentizer idioms test source storage writers. |
| tools__componentizer__idioms__test_stack_aggregate_reads.test | [tests/compiler/cases/tools__componentizer__idioms__test_stack_aggregate_reads.test](../tests/compiler/cases/tools__componentizer__idioms__test_stack_aggregate_reads.test) | LLVM lit control: tools componentizer idioms test stack aggregate reads. |
| tools__componentizer__idioms__test_stack_array_reads.test | [tests/compiler/cases/tools__componentizer__idioms__test_stack_array_reads.test](../tests/compiler/cases/tools__componentizer__idioms__test_stack_array_reads.test) | LLVM lit control: tools componentizer idioms test stack array reads. |
| tools__componentizer__idioms__test_stack_field_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_stack_field_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_stack_field_writers.test) | LLVM lit control: tools componentizer idioms test stack field writers. |
| tools__componentizer__idioms__test_stack_record_choices.test | [tests/compiler/cases/tools__componentizer__idioms__test_stack_record_choices.test](../tests/compiler/cases/tools__componentizer__idioms__test_stack_record_choices.test) | LLVM lit control: tools componentizer idioms test stack record choices. |
| tools__componentizer__idioms__test_stored_value_bounds.test | [tests/compiler/cases/tools__componentizer__idioms__test_stored_value_bounds.test](../tests/compiler/cases/tools__componentizer__idioms__test_stored_value_bounds.test) | LLVM lit control: tools componentizer idioms test stored value bounds. |
| tools__componentizer__idioms__test_strided_record_writers.test | [tests/compiler/cases/tools__componentizer__idioms__test_strided_record_writers.test](../tests/compiler/cases/tools__componentizer__idioms__test_strided_record_writers.test) | LLVM lit control: tools componentizer idioms test strided record writers. |
| tools__componentizer__idioms__test_typed_bulk_sets.test | [tests/compiler/cases/tools__componentizer__idioms__test_typed_bulk_sets.test](../tests/compiler/cases/tools__componentizer__idioms__test_typed_bulk_sets.test) | LLVM lit control: tools componentizer idioms test typed bulk sets. |
| tools__componentizer__idioms__test_typed_cpu_store_widths.test | [tests/compiler/cases/tools__componentizer__idioms__test_typed_cpu_store_widths.test](../tests/compiler/cases/tools__componentizer__idioms__test_typed_cpu_store_widths.test) | LLVM lit control: tools componentizer idioms test typed cpu store widths. |
| tools__componentizer__idioms__test_typed_memory_fields.test | [tests/compiler/cases/tools__componentizer__idioms__test_typed_memory_fields.test](../tests/compiler/cases/tools__componentizer__idioms__test_typed_memory_fields.test) | LLVM lit control: tools componentizer idioms test typed memory fields. |
| tools__componentizer__idioms__test_typed_scalar_store_widths.test | [tests/compiler/cases/tools__componentizer__idioms__test_typed_scalar_store_widths.test](../tests/compiler/cases/tools__componentizer__idioms__test_typed_scalar_store_widths.test) | LLVM lit control: tools componentizer idioms test typed scalar store widths. |
| tools__componentizer__idioms__test_union_pointer_slots.test | [tests/compiler/cases/tools__componentizer__idioms__test_union_pointer_slots.test](../tests/compiler/cases/tools__componentizer__idioms__test_union_pointer_slots.test) | LLVM lit control: tools componentizer idioms test union pointer slots. |
| tools__componentizer__idioms__test_unsigned_remaining_count.test | [tests/compiler/cases/tools__componentizer__idioms__test_unsigned_remaining_count.test](../tests/compiler/cases/tools__componentizer__idioms__test_unsigned_remaining_count.test) | LLVM lit control: tools componentizer idioms test unsigned remaining count. |
| tools__componentizer__idioms__test_unsigned_result_bounds.test | [tests/compiler/cases/tools__componentizer__idioms__test_unsigned_result_bounds.test](../tests/compiler/cases/tools__componentizer__idioms__test_unsigned_result_bounds.test) | LLVM lit control: tools componentizer idioms test unsigned result bounds. |
| tools__componentizer__idioms__test_user_pointer_clamp.test | [tests/compiler/cases/tools__componentizer__idioms__test_user_pointer_clamp.test](../tests/compiler/cases/tools__componentizer__idioms__test_user_pointer_clamp.test) | LLVM lit control: tools componentizer idioms test user pointer clamp. |
| tools__componentizer__idioms__test_wide_integer.test | [tests/compiler/cases/tools__componentizer__idioms__test_wide_integer.test](../tests/compiler/cases/tools__componentizer__idioms__test_wide_integer.test) | LLVM lit control: tools componentizer idioms test wide integer. |
| tools__componentizer__idioms__test_writable_byte_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_writable_byte_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_writable_byte_arguments.test) | LLVM lit control: tools componentizer idioms test writable byte arguments. |
| tools__componentizer__idioms__test_writable_record_arguments.test | [tests/compiler/cases/tools__componentizer__idioms__test_writable_record_arguments.test](../tests/compiler/cases/tools__componentizer__idioms__test_writable_record_arguments.test) | LLVM lit control: tools componentizer idioms test writable record arguments. |
| tools__componentizer__idioms__test_write_contract.test | [tests/compiler/cases/tools__componentizer__idioms__test_write_contract.test](../tests/compiler/cases/tools__componentizer__idioms__test_write_contract.test) | LLVM lit control: tools componentizer idioms test write contract. |
| tools__componentizer__idioms__test_write_subobjects.test | [tests/compiler/cases/tools__componentizer__idioms__test_write_subobjects.test](../tests/compiler/cases/tools__componentizer__idioms__test_write_subobjects.test) | LLVM lit control: tools componentizer idioms test write subobjects. |
| tools__componentizer__idioms__test_writer_bound_evidence.test | [tests/compiler/cases/tools__componentizer__idioms__test_writer_bound_evidence.test](../tests/compiler/cases/tools__componentizer__idioms__test_writer_bound_evidence.test) | LLVM lit control: tools componentizer idioms test writer bound evidence. |
| tools__componentizer__idioms__test_x86_locked_effects.test | [tests/compiler/cases/tools__componentizer__idioms__test_x86_locked_effects.test](../tests/compiler/cases/tools__componentizer__idioms__test_x86_locked_effects.test) | LLVM lit control: tools componentizer idioms test x86 locked effects. |
| tools__componentizer__idioms__test_zero_fill_write_table.test | [tests/compiler/cases/tools__componentizer__idioms__test_zero_fill_write_table.test](../tests/compiler/cases/tools__componentizer__idioms__test_zero_fill_write_table.test) | LLVM lit control: tools componentizer idioms test zero fill write table. |
| tools__componentizer__idioms__test_zero_pointer_fills.test | [tests/compiler/cases/tools__componentizer__idioms__test_zero_pointer_fills.test](../tests/compiler/cases/tools__componentizer__idioms__test_zero_pointer_fills.test) | LLVM lit control: tools componentizer idioms test zero pointer fills. |
| tools__componentizer__imports__test_entry_context.test | [tests/compiler/cases/tools__componentizer__imports__test_entry_context.test](../tests/compiler/cases/tools__componentizer__imports__test_entry_context.test) | LLVM lit control: tools componentizer imports test entry context. |
| tools__componentizer__indirect__test-module-asm.test | [tests/compiler/cases/tools__componentizer__indirect__test-module-asm.test](../tests/compiler/cases/tools__componentizer__indirect__test-module-asm.test) | LLVM lit control: tools componentizer indirect test module asm. |
| tools__componentizer__indirect__test-runtime-constants.test | [tests/compiler/cases/tools__componentizer__indirect__test-runtime-constants.test](../tests/compiler/cases/tools__componentizer__indirect__test-runtime-constants.test) | LLVM lit control: tools componentizer indirect test runtime constants. |
| tools__componentizer__indirect__test-stack-calls.test | [tests/compiler/cases/tools__componentizer__indirect__test-stack-calls.test](../tests/compiler/cases/tools__componentizer__indirect__test-stack-calls.test) | LLVM lit control: tools componentizer indirect test stack calls. |
| tools__componentizer__migrate__test_bitfield_graph.test | [tests/compiler/cases/tools__componentizer__migrate__test_bitfield_graph.test](../tests/compiler/cases/tools__componentizer__migrate__test_bitfield_graph.test) | LLVM lit control: tools componentizer migrate test bitfield graph. |
| tools__componentizer__migrate__test_contained_graph.test | [tests/compiler/cases/tools__componentizer__migrate__test_contained_graph.test](../tests/compiler/cases/tools__componentizer__migrate__test_contained_graph.test) | LLVM lit control: tools componentizer migrate test contained graph. |
| tools__componentizer__migrate__test_empty_union_graph.test | [tests/compiler/cases/tools__componentizer__migrate__test_empty_union_graph.test](../tests/compiler/cases/tools__componentizer__migrate__test_empty_union_graph.test) | LLVM lit control: tools componentizer migrate test empty union graph. |
| tools__componentizer__migrate__test_layout_metadata.test | [tests/compiler/cases/tools__componentizer__migrate__test_layout_metadata.test](../tests/compiler/cases/tools__componentizer__migrate__test_layout_metadata.test) | LLVM lit control: tools componentizer migrate test layout metadata. |
| tools__componentizer__migrate__test_mutable_union_graph.test | [tests/compiler/cases/tools__componentizer__migrate__test_mutable_union_graph.test](../tests/compiler/cases/tools__componentizer__migrate__test_mutable_union_graph.test) | LLVM lit control: tools componentizer migrate test mutable union graph. |
| tools__componentizer__migrate__test_owned_void_graph.test | [tests/compiler/cases/tools__componentizer__migrate__test_owned_void_graph.test](../tests/compiler/cases/tools__componentizer__migrate__test_owned_void_graph.test) | LLVM lit control: tools componentizer migrate test owned void graph. |
| tools__componentizer__migrate__test_version_pass.test | [tests/compiler/cases/tools__componentizer__migrate__test_version_pass.test](../tests/compiler/cases/tools__componentizer__migrate__test_version_pass.test) | LLVM lit control: tools componentizer migrate test version pass. |
| tools__componentizer__native_set__test_aggregate_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_aggregate_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_aggregate_storage.test) | LLVM lit control: tools componentizer native set test aggregate storage. |
| tools__componentizer__native_set__test_anchored_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_anchored_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_anchored_storage.test) | LLVM lit control: tools componentizer native set test anchored storage. |
| tools__componentizer__native_set__test_anonymous_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_anonymous_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_anonymous_storage.test) | LLVM lit control: tools componentizer native set test anonymous storage. |
| tools__componentizer__native_set__test_append_function_types.test | [tests/compiler/cases/tools__componentizer__native_set__test_append_function_types.test](../tests/compiler/cases/tools__componentizer__native_set__test_append_function_types.test) | LLVM lit control: tools componentizer native set test append function types. |
| tools__componentizer__native_set__test_append_static_vars.test | [tests/compiler/cases/tools__componentizer__native_set__test_append_static_vars.test](../tests/compiler/cases/tools__componentizer__native_set__test_append_static_vars.test) | LLVM lit control: tools componentizer native set test append static vars. |
| tools__componentizer__native_set__test_append_variable_types.test | [tests/compiler/cases/tools__componentizer__native_set__test_append_variable_types.test](../tests/compiler/cases/tools__componentizer__native_set__test_append_variable_types.test) | LLVM lit control: tools componentizer native set test append variable types. |
| tools__componentizer__native_set__test_bitfield_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_bitfield_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_bitfield_storage.test) | LLVM lit control: tools componentizer native set test bitfield storage. |
| tools__componentizer__native_set__test_boolean_frames.test | [tests/compiler/cases/tools__componentizer__native_set__test_boolean_frames.test](../tests/compiler/cases/tools__componentizer__native_set__test_boolean_frames.test) | LLVM lit control: tools componentizer native set test boolean frames. |
| tools__componentizer__native_set__test_bound_object_consumers.test | [tests/compiler/cases/tools__componentizer__native_set__test_bound_object_consumers.test](../tests/compiler/cases/tools__componentizer__native_set__test_bound_object_consumers.test) | LLVM lit control: tools componentizer native set test bound object consumers. |
| tools__componentizer__native_set__test_boundary_selection.test | [tests/compiler/cases/tools__componentizer__native_set__test_boundary_selection.test](../tests/compiler/cases/tools__componentizer__native_set__test_boundary_selection.test) | LLVM lit control: tools componentizer native set test boundary selection. |
| tools__componentizer__native_set__test_computed_scalar_vars.test | [tests/compiler/cases/tools__componentizer__native_set__test_computed_scalar_vars.test](../tests/compiler/cases/tools__componentizer__native_set__test_computed_scalar_vars.test) | LLVM lit control: tools componentizer native set test computed scalar vars. |
| tools__componentizer__native_set__test_constant_local_initializers.test | [tests/compiler/cases/tools__componentizer__native_set__test_constant_local_initializers.test](../tests/compiler/cases/tools__componentizer__native_set__test_constant_local_initializers.test) | LLVM lit control: tools componentizer native set test constant local initializers. |
| tools__componentizer__native_set__test_data_descriptions.test | [tests/compiler/cases/tools__componentizer__native_set__test_data_descriptions.test](../tests/compiler/cases/tools__componentizer__native_set__test_data_descriptions.test) | LLVM lit control: tools componentizer native set test data descriptions. |
| tools__componentizer__native_set__test_declared_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_declared_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_declared_storage.test) | LLVM lit control: tools componentizer native set test declared storage. |
| tools__componentizer__native_set__test_deferred_pointer_frames.test | [tests/compiler/cases/tools__componentizer__native_set__test_deferred_pointer_frames.test](../tests/compiler/cases/tools__componentizer__native_set__test_deferred_pointer_frames.test) | LLVM lit control: tools componentizer native set test deferred pointer frames. |
| tools__componentizer__native_set__test_direct_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_direct_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_direct_storage.test) | LLVM lit control: tools componentizer native set test direct storage. |
| tools__componentizer__native_set__test_discarded_addressability.test | [tests/compiler/cases/tools__componentizer__native_set__test_discarded_addressability.test](../tests/compiler/cases/tools__componentizer__native_set__test_discarded_addressability.test) | LLVM lit control: tools componentizer native set test discarded addressability. |
| tools__componentizer__native_set__test_encoded_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_encoded_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_encoded_storage.test) | LLVM lit control: tools componentizer native set test encoded storage. |
| tools__componentizer__native_set__test_encoded_values.test | [tests/compiler/cases/tools__componentizer__native_set__test_encoded_values.test](../tests/compiler/cases/tools__componentizer__native_set__test_encoded_values.test) | LLVM lit control: tools componentizer native set test encoded values. |
| tools__componentizer__native_set__test_equality_kernel_globals.test | [tests/compiler/cases/tools__componentizer__native_set__test_equality_kernel_globals.test](../tests/compiler/cases/tools__componentizer__native_set__test_equality_kernel_globals.test) | LLVM lit control: tools componentizer native set test equality kernel globals. |
| tools__componentizer__native_set__test_equivalent_aliases.test | [tests/compiler/cases/tools__componentizer__native_set__test_equivalent_aliases.test](../tests/compiler/cases/tools__componentizer__native_set__test_equivalent_aliases.test) | LLVM lit control: tools componentizer native set test equivalent aliases. |
| tools__componentizer__native_set__test_export_catalog_composition.test | [tests/compiler/cases/tools__componentizer__native_set__test_export_catalog_composition.test](../tests/compiler/cases/tools__componentizer__native_set__test_export_catalog_composition.test) | LLVM lit control: tools componentizer native set test export catalog composition. |
| tools__componentizer__native_set__test_extend_registrations.test | [tests/compiler/cases/tools__componentizer__native_set__test_extend_registrations.test](../tests/compiler/cases/tools__componentizer__native_set__test_extend_registrations.test) | LLVM lit control: tools componentizer native set test extend registrations. |
| tools__componentizer__native_set__test_external_encoded_values.test | [tests/compiler/cases/tools__componentizer__native_set__test_external_encoded_values.test](../tests/compiler/cases/tools__componentizer__native_set__test_external_encoded_values.test) | LLVM lit control: tools componentizer native set test external encoded values. |
| tools__componentizer__native_set__test_extracted_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_extracted_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_extracted_declarations.test) | LLVM lit control: tools componentizer native set test extracted declarations. |
| tools__componentizer__native_set__test_final_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_final_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_final_storage.test) | LLVM lit control: tools componentizer native set test final storage. |
| tools__componentizer__native_set__test_finalize_linked_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_finalize_linked_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_finalize_linked_storage.test) | LLVM lit control: tools componentizer native set test finalize linked storage. |
| tools__componentizer__native_set__test_flexible_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_flexible_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_flexible_storage.test) | LLVM lit control: tools componentizer native set test flexible storage. |
| tools__componentizer__native_set__test_forwarded_call_witness.test | [tests/compiler/cases/tools__componentizer__native_set__test_forwarded_call_witness.test](../tests/compiler/cases/tools__componentizer__native_set__test_forwarded_call_witness.test) | LLVM lit control: tools componentizer native set test forwarded call witness. |
| tools__componentizer__native_set__test_forwarded_trusted_arguments.test | [tests/compiler/cases/tools__componentizer__native_set__test_forwarded_trusted_arguments.test](../tests/compiler/cases/tools__componentizer__native_set__test_forwarded_trusted_arguments.test) | LLVM lit control: tools componentizer native set test forwarded trusted arguments. |
| tools__componentizer__native_set__test_fresh_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_fresh_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_fresh_storage.test) | LLVM lit control: tools componentizer native set test fresh storage. |
| tools__componentizer__native_set__test_function_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_function_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_function_storage.test) | LLVM lit control: tools componentizer native set test function storage. |
| tools__componentizer__native_set__test_global_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_global_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_global_declarations.test) | LLVM lit control: tools componentizer native set test global declarations. |
| tools__componentizer__native_set__test_global_identities.test | [tests/compiler/cases/tools__componentizer__native_set__test_global_identities.test](../tests/compiler/cases/tools__componentizer__native_set__test_global_identities.test) | LLVM lit control: tools componentizer native set test global identities. |
| tools__componentizer__native_set__test_global_object_uses.test | [tests/compiler/cases/tools__componentizer__native_set__test_global_object_uses.test](../tests/compiler/cases/tools__componentizer__native_set__test_global_object_uses.test) | LLVM lit control: tools componentizer native set test global object uses. |
| tools__componentizer__native_set__test_graph_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_graph_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_graph_storage.test) | LLVM lit control: tools componentizer native set test graph storage. |
| tools__componentizer__native_set__test_inert_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_inert_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_inert_storage.test) | LLVM lit control: tools componentizer native set test inert storage. |
| tools__componentizer__native_set__test_initcall_archive.test | [tests/compiler/cases/tools__componentizer__native_set__test_initcall_archive.test](../tests/compiler/cases/tools__componentizer__native_set__test_initcall_archive.test) | LLVM lit control: tools componentizer native set test initcall archive. |
| tools__componentizer__native_set__test_initializer_references.test | [tests/compiler/cases/tools__componentizer__native_set__test_initializer_references.test](../tests/compiler/cases/tools__componentizer__native_set__test_initializer_references.test) | LLVM lit control: tools componentizer native set test initializer references. |
| tools__componentizer__native_set__test_jit_calls.test | [tests/compiler/cases/tools__componentizer__native_set__test_jit_calls.test](../tests/compiler/cases/tools__componentizer__native_set__test_jit_calls.test) | LLVM lit control: tools componentizer native set test jit calls. |
| tools__componentizer__native_set__test_kernel_linker_arrays.test | [tests/compiler/cases/tools__componentizer__native_set__test_kernel_linker_arrays.test](../tests/compiler/cases/tools__componentizer__native_set__test_kernel_linker_arrays.test) | LLVM lit control: tools componentizer native set test kernel linker arrays. |
| tools__componentizer__native_set__test_kernel_percpu_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_kernel_percpu_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_kernel_percpu_storage.test) | LLVM lit control: tools componentizer native set test kernel percpu storage. |
| tools__componentizer__native_set__test_kernel_symbol_addresses.test | [tests/compiler/cases/tools__componentizer__native_set__test_kernel_symbol_addresses.test](../tests/compiler/cases/tools__componentizer__native_set__test_kernel_symbol_addresses.test) | LLVM lit control: tools componentizer native set test kernel symbol addresses. |
| tools__componentizer__native_set__test_merge_exports.test | [tests/compiler/cases/tools__componentizer__native_set__test_merge_exports.test](../tests/compiler/cases/tools__componentizer__native_set__test_merge_exports.test) | LLVM lit control: tools componentizer native set test merge exports. |
| tools__componentizer__native_set__test_merge_provider_exports.test | [tests/compiler/cases/tools__componentizer__native_set__test_merge_provider_exports.test](../tests/compiler/cases/tools__componentizer__native_set__test_merge_provider_exports.test) | LLVM lit control: tools componentizer native set test merge provider exports. |
| tools__componentizer__native_set__test_missing_inline_boundaries.test | [tests/compiler/cases/tools__componentizer__native_set__test_missing_inline_boundaries.test](../tests/compiler/cases/tools__componentizer__native_set__test_missing_inline_boundaries.test) | LLVM lit control: tools componentizer native set test missing inline boundaries. |
| tools__componentizer__native_set__test_native_aliases.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_aliases.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_aliases.test) | LLVM lit control: tools componentizer native set test native aliases. |
| tools__componentizer__native_set__test_native_context_contracts.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_context_contracts.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_context_contracts.test) | LLVM lit control: tools componentizer native set test native context contracts. |
| tools__componentizer__native_set__test_native_entry_convention.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_entry_convention.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_entry_convention.test) | LLVM lit control: tools componentizer native set test native entry convention. |
| tools__componentizer__native_set__test_native_enum_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_enum_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_enum_storage.test) | LLVM lit control: tools componentizer native set test native enum storage. |
| tools__componentizer__native_set__test_native_reference_contracts.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_reference_contracts.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_reference_contracts.test) | LLVM lit control: tools componentizer native set test native reference contracts. |
| tools__componentizer__native_set__test_native_set.test | [tests/compiler/cases/tools__componentizer__native_set__test_native_set.test](../tests/compiler/cases/tools__componentizer__native_set__test_native_set.test) | LLVM lit control: tools componentizer native set test native set. |
| tools__componentizer__native_set__test_object_argument_fixed_point.test | [tests/compiler/cases/tools__componentizer__native_set__test_object_argument_fixed_point.test](../tests/compiler/cases/tools__componentizer__native_set__test_object_argument_fixed_point.test) | LLVM lit control: tools componentizer native set test object argument fixed point. |
| tools__componentizer__native_set__test_object_arguments.test | [tests/compiler/cases/tools__componentizer__native_set__test_object_arguments.test](../tests/compiler/cases/tools__componentizer__native_set__test_object_arguments.test) | LLVM lit control: tools componentizer native set test object arguments. |
| tools__componentizer__native_set__test_opaque_global_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_opaque_global_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_opaque_global_storage.test) | LLVM lit control: tools componentizer native set test opaque global storage. |
| tools__componentizer__native_set__test_prepare_flexible_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_prepare_flexible_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_prepare_flexible_storage.test) | LLVM lit control: tools componentizer native set test prepare flexible storage. |
| tools__componentizer__native_set__test_private_source_origins.test | [tests/compiler/cases/tools__componentizer__native_set__test_private_source_origins.test](../tests/compiler/cases/tools__componentizer__native_set__test_private_source_origins.test) | LLVM lit control: tools componentizer native set test private source origins. |
| tools__componentizer__native_set__test_promoted_pointer_fields.test | [tests/compiler/cases/tools__componentizer__native_set__test_promoted_pointer_fields.test](../tests/compiler/cases/tools__componentizer__native_set__test_promoted_pointer_fields.test) | LLVM lit control: tools componentizer native set test promoted pointer fields. |
| tools__componentizer__native_set__test_promoted_scalar_fields.test | [tests/compiler/cases/tools__componentizer__native_set__test_promoted_scalar_fields.test](../tests/compiler/cases/tools__componentizer__native_set__test_promoted_scalar_fields.test) | LLVM lit control: tools componentizer native set test promoted scalar fields. |
| tools__componentizer__native_set__test_read_globals.test | [tests/compiler/cases/tools__componentizer__native_set__test_read_globals.test](../tests/compiler/cases/tools__componentizer__native_set__test_read_globals.test) | LLVM lit control: tools componentizer native set test read globals. |
| tools__componentizer__native_set__test_record_adapters.test | [tests/compiler/cases/tools__componentizer__native_set__test_record_adapters.test](../tests/compiler/cases/tools__componentizer__native_set__test_record_adapters.test) | LLVM lit control: tools componentizer native set test record adapters. |
| tools__componentizer__native_set__test_refresh_functions.test | [tests/compiler/cases/tools__componentizer__native_set__test_refresh_functions.test](../tests/compiler/cases/tools__componentizer__native_set__test_refresh_functions.test) | LLVM lit control: tools componentizer native set test refresh functions. |
| tools__componentizer__native_set__test_refresh_internal_unit.test | [tests/compiler/cases/tools__componentizer__native_set__test_refresh_internal_unit.test](../tests/compiler/cases/tools__componentizer__native_set__test_refresh_internal_unit.test) | LLVM lit control: tools componentizer native set test refresh internal unit. |
| tools__componentizer__native_set__test_refresh_opaque_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_refresh_opaque_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_refresh_opaque_declarations.test) | LLVM lit control: tools componentizer native set test refresh opaque declarations. |
| tools__componentizer__native_set__test_registration_capacity.test | [tests/compiler/cases/tools__componentizer__native_set__test_registration_capacity.test](../tests/compiler/cases/tools__componentizer__native_set__test_registration_capacity.test) | LLVM lit control: tools componentizer native set test registration capacity. |
| tools__componentizer__native_set__test_resolver_btf_finalization.test | [tests/compiler/cases/tools__componentizer__native_set__test_resolver_btf_finalization.test](../tests/compiler/cases/tools__componentizer__native_set__test_resolver_btf_finalization.test) | LLVM lit control: tools componentizer native set test resolver btf finalization. |
| tools__componentizer__native_set__test_retained_code.test | [tests/compiler/cases/tools__componentizer__native_set__test_retained_code.test](../tests/compiler/cases/tools__componentizer__native_set__test_retained_code.test) | LLVM lit control: tools componentizer native set test retained code. |
| tools__componentizer__native_set__test_retained_initcalls.test | [tests/compiler/cases/tools__componentizer__native_set__test_retained_initcalls.test](../tests/compiler/cases/tools__componentizer__native_set__test_retained_initcalls.test) | LLVM lit control: tools componentizer native set test retained initcalls. |
| tools__componentizer__native_set__test_retained_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_retained_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_retained_storage.test) | LLVM lit control: tools componentizer native set test retained storage. |
| tools__componentizer__native_set__test_retained_storage_wrapper.test | [tests/compiler/cases/tools__componentizer__native_set__test_retained_storage_wrapper.test](../tests/compiler/cases/tools__componentizer__native_set__test_retained_storage_wrapper.test) | LLVM lit control: tools componentizer native set test retained storage wrapper. |
| tools__componentizer__native_set__test_runtime_capture_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_runtime_capture_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_runtime_capture_storage.test) | LLVM lit control: tools componentizer native set test runtime capture storage. |
| tools__componentizer__native_set__test_scalar_alias_header_abi.test | [tests/compiler/cases/tools__componentizer__native_set__test_scalar_alias_header_abi.test](../tests/compiler/cases/tools__componentizer__native_set__test_scalar_alias_header_abi.test) | LLVM lit control: tools componentizer native set test scalar alias header abi. |
| tools__componentizer__native_set__test_scalar_global_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_scalar_global_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_scalar_global_declarations.test) | LLVM lit control: tools componentizer native set test scalar global declarations. |
| tools__componentizer__native_set__test_scalar_linker_aliases.test | [tests/compiler/cases/tools__componentizer__native_set__test_scalar_linker_aliases.test](../tests/compiler/cases/tools__componentizer__native_set__test_scalar_linker_aliases.test) | LLVM lit control: tools componentizer native set test scalar linker aliases. |
| tools__componentizer__native_set__test_scalar_loads.test | [tests/compiler/cases/tools__componentizer__native_set__test_scalar_loads.test](../tests/compiler/cases/tools__componentizer__native_set__test_scalar_loads.test) | LLVM lit control: tools componentizer native set test scalar loads. |
| tools__componentizer__native_set__test_select_compiler_catalog.test | [tests/compiler/cases/tools__componentizer__native_set__test_select_compiler_catalog.test](../tests/compiler/cases/tools__componentizer__native_set__test_select_compiler_catalog.test) | LLVM lit control: tools componentizer native set test select compiler catalog. |
| tools__componentizer__native_set__test_sized_object_arguments.test | [tests/compiler/cases/tools__componentizer__native_set__test_sized_object_arguments.test](../tests/compiler/cases/tools__componentizer__native_set__test_sized_object_arguments.test) | LLVM lit control: tools componentizer native set test sized object arguments. |
| tools__componentizer__native_set__test_source_boundary_opacity.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_boundary_opacity.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_boundary_opacity.test) | LLVM lit control: tools componentizer native set test source boundary opacity. |
| tools__componentizer__native_set__test_source_context_requirements.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_context_requirements.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_context_requirements.test) | LLVM lit control: tools componentizer native set test source context requirements. |
| tools__componentizer__native_set__test_source_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_declarations.test) | LLVM lit control: tools componentizer native set test source declarations. |
| tools__componentizer__native_set__test_source_prototypes.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_prototypes.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_prototypes.test) | LLVM lit control: tools componentizer native set test source prototypes. |
| tools__componentizer__native_set__test_source_registers.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_registers.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_registers.test) | LLVM lit control: tools componentizer native set test source registers. |
| tools__componentizer__native_set__test_source_retention.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_retention.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_retention.test) | LLVM lit control: tools componentizer native set test source retention. |
| tools__componentizer__native_set__test_source_scalar_vars.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_scalar_vars.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_scalar_vars.test) | LLVM lit control: tools componentizer native set test source scalar vars. |
| tools__componentizer__native_set__test_source_static_variables.test | [tests/compiler/cases/tools__componentizer__native_set__test_source_static_variables.test](../tests/compiler/cases/tools__componentizer__native_set__test_source_static_variables.test) | LLVM lit control: tools componentizer native set test source static variables. |
| tools__componentizer__native_set__test_stack_identity_calls.test | [tests/compiler/cases/tools__componentizer__native_set__test_stack_identity_calls.test](../tests/compiler/cases/tools__componentizer__native_set__test_stack_identity_calls.test) | LLVM lit control: tools componentizer native set test stack identity calls. |
| tools__componentizer__native_set__test_static_storage_encoding.test | [tests/compiler/cases/tools__componentizer__native_set__test_static_storage_encoding.test](../tests/compiler/cases/tools__componentizer__native_set__test_static_storage_encoding.test) | LLVM lit control: tools componentizer native set test static storage encoding. |
| tools__componentizer__native_set__test_stock_current_task_reads.test | [tests/compiler/cases/tools__componentizer__native_set__test_stock_current_task_reads.test](../tests/compiler/cases/tools__componentizer__native_set__test_stock_current_task_reads.test) | LLVM lit control: tools componentizer native set test stock current task reads. |
| tools__componentizer__native_set__test_stock_helper_reads.test | [tests/compiler/cases/tools__componentizer__native_set__test_stock_helper_reads.test](../tests/compiler/cases/tools__componentizer__native_set__test_stock_helper_reads.test) | LLVM lit control: tools componentizer native set test stock helper reads. |
| tools__componentizer__native_set__test_stock_macro_scopes.test | [tests/compiler/cases/tools__componentizer__native_set__test_stock_macro_scopes.test](../tests/compiler/cases/tools__componentizer__native_set__test_stock_macro_scopes.test) | LLVM lit control: tools componentizer native set test stock macro scopes. |
| tools__componentizer__native_set__test_stock_source_scopes.test | [tests/compiler/cases/tools__componentizer__native_set__test_stock_source_scopes.test](../tests/compiler/cases/tools__componentizer__native_set__test_stock_source_scopes.test) | LLVM lit control: tools componentizer native set test stock source scopes. |
| tools__componentizer__native_set__test_storage_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_storage_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_storage_declarations.test) | LLVM lit control: tools componentizer native set test storage declarations. |
| tools__componentizer__native_set__test_storage_variables.test | [tests/compiler/cases/tools__componentizer__native_set__test_storage_variables.test](../tests/compiler/cases/tools__componentizer__native_set__test_storage_variables.test) | LLVM lit control: tools componentizer native set test storage variables. |
| tools__componentizer__native_set__test_tagged_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_tagged_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_tagged_storage.test) | LLVM lit control: tools componentizer native set test tagged storage. |
| tools__componentizer__native_set__test_typed_kernel_globals.test | [tests/compiler/cases/tools__componentizer__native_set__test_typed_kernel_globals.test](../tests/compiler/cases/tools__componentizer__native_set__test_typed_kernel_globals.test) | LLVM lit control: tools componentizer native set test typed kernel globals. |
| tools__componentizer__native_set__test_unavailable_inline_frames.test | [tests/compiler/cases/tools__componentizer__native_set__test_unavailable_inline_frames.test](../tests/compiler/cases/tools__componentizer__native_set__test_unavailable_inline_frames.test) | LLVM lit control: tools componentizer native set test unavailable inline frames. |
| tools__componentizer__native_set__test_unsized_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_unsized_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_unsized_storage.test) | LLVM lit control: tools componentizer native set test unsized storage. |
| tools__componentizer__native_set__test_unused_declarations.test | [tests/compiler/cases/tools__componentizer__native_set__test_unused_declarations.test](../tests/compiler/cases/tools__componentizer__native_set__test_unused_declarations.test) | LLVM lit control: tools componentizer native set test unused declarations. |
| tools__componentizer__native_set__test_user_contract_image.test | [tests/compiler/cases/tools__componentizer__native_set__test_user_contract_image.test](../tests/compiler/cases/tools__componentizer__native_set__test_user_contract_image.test) | LLVM lit control: tools componentizer native set test user contract image. |
| tools__componentizer__native_set__test_user_contracts.test | [tests/compiler/cases/tools__componentizer__native_set__test_user_contracts.test](../tests/compiler/cases/tools__componentizer__native_set__test_user_contracts.test) | LLVM lit control: tools componentizer native set test user contracts. |
| tools__componentizer__native_set__test_void_storage.test | [tests/compiler/cases/tools__componentizer__native_set__test_void_storage.test](../tests/compiler/cases/tools__componentizer__native_set__test_void_storage.test) | LLVM lit control: tools componentizer native set test void storage. |
| tools__componentizer__plan__test_asm_adc.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_adc.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_adc.test) | LLVM lit control: tools componentizer plan test asm adc. |
| tools__componentizer__plan__test_asm_bit_test.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_bit_test.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_bit_test.test) | LLVM lit control: tools componentizer plan test asm bit test. |
| tools__componentizer__plan__test_asm_calls.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_calls.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_calls.test) | LLVM lit control: tools componentizer plan test asm calls. |
| tools__componentizer__plan__test_asm_cmpxchg.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_cmpxchg.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_cmpxchg.test) | LLVM lit control: tools componentizer plan test asm cmpxchg. |
| tools__componentizer__plan__test_asm_control_writes.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_control_writes.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_control_writes.test) | LLVM lit control: tools componentizer plan test asm control writes. |
| tools__componentizer__plan__test_asm_dead_lea.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_dead_lea.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_dead_lea.test) | LLVM lit control: tools componentizer plan test asm dead lea. |
| tools__componentizer__plan__test_asm_direction_extraction.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_direction_extraction.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_direction_extraction.test) | LLVM lit control: tools componentizer plan test asm direction extraction. |
| tools__componentizer__plan__test_asm_direction_flag.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_direction_flag.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_direction_flag.test) | LLVM lit control: tools componentizer plan test asm direction flag. |
| tools__componentizer__plan__test_asm_div64.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_div64.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_div64.test) | LLVM lit control: tools componentizer plan test asm div64. |
| tools__componentizer__plan__test_asm_file_user_windows.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_file_user_windows.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_file_user_windows.test) | LLVM lit control: tools componentizer plan test asm file user windows. |
| tools__componentizer__plan__test_asm_frozen_stack.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_frozen_stack.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_frozen_stack.test) | LLVM lit control: tools componentizer plan test asm frozen stack. |
| tools__componentizer__plan__test_asm_idtr.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_idtr.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_idtr.test) | LLVM lit control: tools componentizer plan test asm idtr. |
| tools__componentizer__plan__test_asm_irq_exports.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_irq_exports.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_irq_exports.test) | LLVM lit control: tools componentizer plan test asm irq exports. |
| tools__componentizer__plan__test_asm_irq_koperations.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_irq_koperations.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_irq_koperations.test) | LLVM lit control: tools componentizer plan test asm irq koperations. |
| tools__componentizer__plan__test_asm_irq_regions.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_irq_regions.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_irq_regions.test) | LLVM lit control: tools componentizer plan test asm irq regions. |
| tools__componentizer__plan__test_asm_lifter.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_lifter.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_lifter.test) | LLVM lit control: tools componentizer plan test asm lifter. |
| tools__componentizer__plan__test_asm_locked_rmw.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_locked_rmw.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_locked_rmw.test) | LLVM lit control: tools componentizer plan test asm locked rmw. |
| tools__componentizer__plan__test_asm_memory_move.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_memory_move.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_memory_move.test) | LLVM lit control: tools componentizer plan test asm memory move. |
| tools__componentizer__plan__test_asm_mul64.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_mul64.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_mul64.test) | LLVM lit control: tools componentizer plan test asm mul64. |
| tools__componentizer__plan__test_asm_pause.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_pause.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_pause.test) | LLVM lit control: tools componentizer plan test asm pause. |
| tools__componentizer__plan__test_asm_protected_calls.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_protected_calls.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_protected_calls.test) | LLVM lit control: tools componentizer plan test asm protected calls. |
| tools__componentizer__plan__test_asm_rdmsr_unchecked.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_rdmsr_unchecked.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_rdmsr_unchecked.test) | LLVM lit control: tools componentizer plan test asm rdmsr unchecked. |
| tools__componentizer__plan__test_asm_source_direction.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_source_direction.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_source_direction.test) | LLVM lit control: tools componentizer plan test asm source direction. |
| tools__componentizer__plan__test_asm_string_store.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_string_store.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_string_store.test) | LLVM lit control: tools componentizer plan test asm string store. |
| tools__componentizer__plan__test_asm_trap_extraction.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_trap_extraction.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_trap_extraction.test) | LLVM lit control: tools componentizer plan test asm trap extraction. |
| tools__componentizer__plan__test_asm_unsigned_multiply.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_unsigned_multiply.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_unsigned_multiply.test) | LLVM lit control: tools componentizer plan test asm unsigned multiply. |
| tools__componentizer__plan__test_asm_user_windows.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_user_windows.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_user_windows.test) | LLVM lit control: tools componentizer plan test asm user windows. |
| tools__componentizer__plan__test_asm_volatile_move.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_volatile_move.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_volatile_move.test) | LLVM lit control: tools componentizer plan test asm volatile move. |
| tools__componentizer__plan__test_asm_wrmsr_unchecked.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_wrmsr_unchecked.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_wrmsr_unchecked.test) | LLVM lit control: tools componentizer plan test asm wrmsr unchecked. |
| tools__componentizer__plan__test_asm_xadd.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_xadd.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_xadd.test) | LLVM lit control: tools componentizer plan test asm xadd. |
| tools__componentizer__plan__test_asm_xchg.test | [tests/compiler/cases/tools__componentizer__plan__test_asm_xchg.test](../tests/compiler/cases/tools__componentizer__plan__test_asm_xchg.test) | LLVM lit control: tools componentizer plan test asm xchg. |
| tools__componentizer__plan__test_call_abi_pack.test | [tests/compiler/cases/tools__componentizer__plan__test_call_abi_pack.test](../tests/compiler/cases/tools__componentizer__plan__test_call_abi_pack.test) | LLVM lit control: tools componentizer plan test call abi pack. |
| tools__componentizer__plan__test_dead_stackframes.test | [tests/compiler/cases/tools__componentizer__plan__test_dead_stackframes.test](../tests/compiler/cases/tools__componentizer__plan__test_dead_stackframes.test) | LLVM lit control: tools componentizer plan test dead stackframes. |
| tools__componentizer__plan__test_memcpy_loops.test | [tests/compiler/cases/tools__componentizer__plan__test_memcpy_loops.test](../tests/compiler/cases/tools__componentizer__plan__test_memcpy_loops.test) | LLVM lit control: tools componentizer plan test memcpy loops. |
| tools__componentizer__plan__test_memset_loops.test | [tests/compiler/cases/tools__componentizer__plan__test_memset_loops.test](../tests/compiler/cases/tools__componentizer__plan__test_memset_loops.test) | LLVM lit control: tools componentizer plan test memset loops. |
| tools__componentizer__plan__test_no_native_effect_fallback.test | [tests/compiler/cases/tools__componentizer__plan__test_no_native_effect_fallback.test](../tests/compiler/cases/tools__componentizer__plan__test_no_native_effect_fallback.test) | LLVM lit control: tools componentizer plan test no native effect fallback. |
| tools__componentizer__plan__test_ops_bindings.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_bindings.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_bindings.test) | LLVM lit control: tools componentizer plan test ops bindings. |
| tools__componentizer__plan__test_ops_constructor.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_constructor.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_constructor.test) | LLVM lit control: tools componentizer plan test ops constructor. |
| tools__componentizer__plan__test_ops_owned.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_owned.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_owned.test) | LLVM lit control: tools componentizer plan test ops owned. |
| tools__componentizer__plan__test_ops_owner.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_owner.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_owner.test) | LLVM lit control: tools componentizer plan test ops owner. |
| tools__componentizer__plan__test_ops_projection.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_projection.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_projection.test) | LLVM lit control: tools componentizer plan test ops projection. |
| tools__componentizer__plan__test_ops_publication.test | [tests/compiler/cases/tools__componentizer__plan__test_ops_publication.test](../tests/compiler/cases/tools__componentizer__plan__test_ops_publication.test) | LLVM lit control: tools componentizer plan test ops publication. |
| tools__componentizer__plan__test_runtime_capture.test | [tests/compiler/cases/tools__componentizer__plan__test_runtime_capture.test](../tests/compiler/cases/tools__componentizer__plan__test_runtime_capture.test) | LLVM lit control: tools componentizer plan test runtime capture. |
| tools__componentizer__scope__test_abi_metadata.test | [tests/compiler/cases/tools__componentizer__scope__test_abi_metadata.test](../tests/compiler/cases/tools__componentizer__scope__test_abi_metadata.test) | LLVM lit control: tools componentizer scope test abi metadata. |
| tools__componentizer__scope__test_argument_observations.test | [tests/compiler/cases/tools__componentizer__scope__test_argument_observations.test](../tests/compiler/cases/tools__componentizer__scope__test_argument_observations.test) | LLVM lit control: tools componentizer scope test argument observations. |
| tools__componentizer__scope__test_arguments.test | [tests/compiler/cases/tools__componentizer__scope__test_arguments.test](../tests/compiler/cases/tools__componentizer__scope__test_arguments.test) | LLVM lit control: tools componentizer scope test arguments. |
| tools__componentizer__scope__test_body_scope.test | [tests/compiler/cases/tools__componentizer__scope__test_body_scope.test](../tests/compiler/cases/tools__componentizer__scope__test_body_scope.test) | LLVM lit control: tools componentizer scope test body scope. |
| tools__componentizer__scope__test_loop_effects.test | [tests/compiler/cases/tools__componentizer__scope__test_loop_effects.test](../tests/compiler/cases/tools__componentizer__scope__test_loop_effects.test) | LLVM lit control: tools componentizer scope test loop effects. |
| tools__componentizer__scope__test_loop_inputs.test | [tests/compiler/cases/tools__componentizer__scope__test_loop_inputs.test](../tests/compiler/cases/tools__componentizer__scope__test_loop_inputs.test) | LLVM lit control: tools componentizer scope test loop inputs. |
| tools__componentizer__scope__test_loops.test | [tests/compiler/cases/tools__componentizer__scope__test_loops.test](../tests/compiler/cases/tools__componentizer__scope__test_loops.test) | LLVM lit control: tools componentizer scope test loops. |
| tools__componentizer__scope__test_read_contracts.test | [tests/compiler/cases/tools__componentizer__scope__test_read_contracts.test](../tests/compiler/cases/tools__componentizer__scope__test_read_contracts.test) | LLVM lit control: tools componentizer scope test read contracts. |
| tools__componentizer__scope__test_read_uses.test | [tests/compiler/cases/tools__componentizer__scope__test_read_uses.test](../tests/compiler/cases/tools__componentizer__scope__test_read_uses.test) | LLVM lit control: tools componentizer scope test read uses. |
| tools__componentizer__scope__test_records.test | [tests/compiler/cases/tools__componentizer__scope__test_records.test](../tests/compiler/cases/tools__componentizer__scope__test_records.test) | LLVM lit control: tools componentizer scope test records. |
| tools__componentizer__scope__test_roundtrip.test | [tests/compiler/cases/tools__componentizer__scope__test_roundtrip.test](../tests/compiler/cases/tools__componentizer__scope__test_roundtrip.test) | LLVM lit control: tools componentizer scope test roundtrip. |
| tools__componentizer__scope__test_source_context.test | [tests/compiler/cases/tools__componentizer__scope__test_source_context.test](../tests/compiler/cases/tools__componentizer__scope__test_source_context.test) | LLVM lit control: tools componentizer scope test source context. |
| tools__componentizer__scope__test_write_type_aliases.test | [tests/compiler/cases/tools__componentizer__scope__test_write_type_aliases.test](../tests/compiler/cases/tools__componentizer__scope__test_write_type_aliases.test) | LLVM lit control: tools componentizer scope test write type aliases. |
| tools__componentizer__sections__test.test | [tests/compiler/cases/tools__componentizer__sections__test.test](../tests/compiler/cases/tools__componentizer__sections__test.test) | LLVM lit control: tools componentizer sections test. |
| tools__componentizer__sections__test_alternative.test | [tests/compiler/cases/tools__componentizer__sections__test_alternative.test](../tests/compiler/cases/tools__componentizer__sections__test_alternative.test) | LLVM lit control: tools componentizer sections test alternative. |
| tools__componentizer__tests__test_abi_debug.test | [tests/compiler/cases/tools__componentizer__tests__test_abi_debug.test](../tests/compiler/cases/tools__componentizer__tests__test_abi_debug.test) | LLVM lit control: tools componentizer tests test abi debug. |
| tools__componentizer__tests__test_argument_field_publication.test | [tests/compiler/cases/tools__componentizer__tests__test_argument_field_publication.test](../tests/compiler/cases/tools__componentizer__tests__test_argument_field_publication.test) | LLVM lit control: tools componentizer tests test argument field publication. |
| tools__componentizer__tests__test_binding_domains.test | [tests/compiler/cases/tools__componentizer__tests__test_binding_domains.test](../tests/compiler/cases/tools__componentizer__tests__test_binding_domains.test) | LLVM lit control: tools componentizer tests test binding domains. |
| tools__componentizer__tests__test_btf_definition_parameters.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_definition_parameters.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_definition_parameters.test) | LLVM lit control: tools componentizer tests test btf definition parameters. |
| tools__componentizer__tests__test_btf_forward_enums.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_forward_enums.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_forward_enums.test) | LLVM lit control: tools componentizer tests test btf forward enums. |
| tools__componentizer__tests__test_btf_kfunc_marker.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_kfunc_marker.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_kfunc_marker.test) | LLVM lit control: tools componentizer tests test btf kfunc marker. |
| tools__componentizer__tests__test_btf_koperation_readers.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_koperation_readers.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_koperation_readers.test) | LLVM lit control: tools componentizer tests test btf koperation readers. |
| tools__componentizer__tests__test_btf_readonly_memory.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_readonly_memory.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_readonly_memory.test) | LLVM lit control: tools componentizer tests test btf readonly memory. |
| tools__componentizer__tests__test_btf_readonly_records.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_readonly_records.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_readonly_records.test) | LLVM lit control: tools componentizer tests test btf readonly records. |
| tools__componentizer__tests__test_btf_renamed_functions.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_renamed_functions.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_renamed_functions.test) | LLVM lit control: tools componentizer tests test btf renamed functions. |
| tools__componentizer__tests__test_btf_source_records.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_source_records.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_source_records.test) | LLVM lit control: tools componentizer tests test btf source records. |
| tools__componentizer__tests__test_btf_storage.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_storage.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_storage.test) | LLVM lit control: tools componentizer tests test btf storage. |
| tools__componentizer__tests__test_btf_storage_tails.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_storage_tails.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_storage_tails.test) | LLVM lit control: tools componentizer tests test btf storage tails. |
| tools__componentizer__tests__test_btf_types.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_types.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_types.test) | LLVM lit control: tools componentizer tests test btf types. |
| tools__componentizer__tests__test_btf_unobserved_arguments.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_unobserved_arguments.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_unobserved_arguments.test) | LLVM lit control: tools componentizer tests test btf unobserved arguments. |
| tools__componentizer__tests__test_btf_unobserved_pointees.test | [tests/compiler/cases/tools__componentizer__tests__test_btf_unobserved_pointees.test](../tests/compiler/cases/tools__componentizer__tests__test_btf_unobserved_pointees.test) | LLVM lit control: tools componentizer tests test btf unobserved pointees. |
| tools__componentizer__tests__test_fragment_unused_parameters.test | [tests/compiler/cases/tools__componentizer__tests__test_fragment_unused_parameters.test](../tests/compiler/cases/tools__componentizer__tests__test_fragment_unused_parameters.test) | LLVM lit control: tools componentizer tests test fragment unused parameters. |
| tools__componentizer__tests__test_global_fragment_debug.test | [tests/compiler/cases/tools__componentizer__tests__test_global_fragment_debug.test](../tests/compiler/cases/tools__componentizer__tests__test_global_fragment_debug.test) | LLVM lit control: tools componentizer tests test global fragment debug. |
| tools__componentizer__tests__test_global_publication_arguments.test | [tests/compiler/cases/tools__componentizer__tests__test_global_publication_arguments.test](../tests/compiler/cases/tools__componentizer__tests__test_global_publication_arguments.test) | LLVM lit control: tools componentizer tests test global publication arguments. |
| tools__componentizer__tests__test_halving_loop_bounds.test | [tests/compiler/cases/tools__componentizer__tests__test_halving_loop_bounds.test](../tests/compiler/cases/tools__componentizer__tests__test_halving_loop_bounds.test) | LLVM lit control: tools componentizer tests test halving loop bounds. |
| tools__componentizer__tests__test_implicit_integer_results.test | [tests/compiler/cases/tools__componentizer__tests__test_implicit_integer_results.test](../tests/compiler/cases/tools__componentizer__tests__test_implicit_integer_results.test) | LLVM lit control: tools componentizer tests test implicit integer results. |
| tools__componentizer__tests__test_koperation_types.test | [tests/compiler/cases/tools__componentizer__tests__test_koperation_types.test](../tests/compiler/cases/tools__componentizer__tests__test_koperation_types.test) | LLVM lit control: tools componentizer tests test koperation types. |
| tools__componentizer__tests__test_pointer_result_abi.test | [tests/compiler/cases/tools__componentizer__tests__test_pointer_result_abi.test](../tests/compiler/cases/tools__componentizer__tests__test_pointer_result_abi.test) | LLVM lit control: tools componentizer tests test pointer result abi. |
| tools__componentizer__tests__test_pruned_integer_result.test | [tests/compiler/cases/tools__componentizer__tests__test_pruned_integer_result.test](../tests/compiler/cases/tools__componentizer__tests__test_pruned_integer_result.test) | LLVM lit control: tools componentizer tests test pruned integer result. |
| tools__componentizer__tests__test_required_object_inputs.test | [tests/compiler/cases/tools__componentizer__tests__test_required_object_inputs.test](../tests/compiler/cases/tools__componentizer__tests__test_required_object_inputs.test) | LLVM lit control: tools componentizer tests test required object inputs. |
| tools__componentizer__tests__test_scalar_register_records.test | [tests/compiler/cases/tools__componentizer__tests__test_scalar_register_records.test](../tests/compiler/cases/tools__componentizer__tests__test_scalar_register_records.test) | LLVM lit control: tools componentizer tests test scalar register records. |
| tools__componentizer__tests__test_shift_threshold_bounds.test | [tests/compiler/cases/tools__componentizer__tests__test_shift_threshold_bounds.test](../tests/compiler/cases/tools__componentizer__tests__test_shift_threshold_bounds.test) | LLVM lit control: tools componentizer tests test shift threshold bounds. |
| tools__componentizer__tests__test_source_return_types.test | [tests/compiler/cases/tools__componentizer__tests__test_source_return_types.test](../tests/compiler/cases/tools__componentizer__tests__test_source_return_types.test) | LLVM lit control: tools componentizer tests test source return types. |
| tools__componentizer__tests__test_stored_pointer_arrays.test | [tests/compiler/cases/tools__componentizer__tests__test_stored_pointer_arrays.test](../tests/compiler/cases/tools__componentizer__tests__test_stored_pointer_arrays.test) | LLVM lit control: tools componentizer tests test stored pointer arrays. |
| tools__componentizer__tests__test_undefined_scalar_calls.test | [tests/compiler/cases/tools__componentizer__tests__test_undefined_scalar_calls.test](../tests/compiler/cases/tools__componentizer__tests__test_undefined_scalar_calls.test) | LLVM lit control: tools componentizer tests test undefined scalar calls. |
| tools__componentizer__whole_kernel__test-function-units.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test-function-units.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test-function-units.test) | LLVM lit control: tools componentizer whole kernel test function units. |
| tools__componentizer__whole_kernel__test_assembly_declarations.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_assembly_declarations.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_assembly_declarations.test) | LLVM lit control: tools componentizer whole kernel test assembly declarations. |
| tools__componentizer__whole_kernel__test_component_driver.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_component_driver.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_component_driver.test) | LLVM lit control: tools componentizer whole kernel test component driver. |
| tools__componentizer__whole_kernel__test_cttz.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_cttz.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_cttz.test) | LLVM lit control: tools componentizer whole kernel test cttz. |
| tools__componentizer__whole_kernel__test_cttz_instruction.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_cttz_instruction.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_cttz_instruction.test) | LLVM lit control: tools componentizer whole kernel test cttz instruction. |
| tools__componentizer__whole_kernel__test_lazy_units.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_lazy_units.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_lazy_units.test) | LLVM lit control: tools componentizer whole kernel test lazy units. |
| tools__componentizer__whole_kernel__test_linker_data_aliases.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_linker_data_aliases.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_linker_data_aliases.test) | LLVM lit control: tools componentizer whole kernel test linker data aliases. |
| tools__componentizer__whole_kernel__test_load_driver_buffers.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_buffers.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_buffers.test) | LLVM lit control: tools componentizer whole kernel test load driver buffers. |
| tools__componentizer__whole_kernel__test_load_driver_lowered_containers.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_lowered_containers.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_lowered_containers.test) | LLVM lit control: tools componentizer whole kernel test load driver lowered containers. |
| tools__componentizer__whole_kernel__test_load_driver_native_objects.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_native_objects.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_native_objects.test) | LLVM lit control: tools componentizer whole kernel test load driver native objects. |
| tools__componentizer__whole_kernel__test_load_driver_nominal_capabilities.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_nominal_capabilities.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_nominal_capabilities.test) | LLVM lit control: tools componentizer whole kernel test load driver nominal capabilities. |
| tools__componentizer__whole_kernel__test_load_driver_nominal_outputs.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_nominal_outputs.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_nominal_outputs.test) | LLVM lit control: tools componentizer whole kernel test load driver nominal outputs. |
| tools__componentizer__whole_kernel__test_load_driver_percpu.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_percpu.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_percpu.test) | LLVM lit control: tools componentizer whole kernel test load driver percpu. |
| tools__componentizer__whole_kernel__test_load_driver_published_addresses.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_published_addresses.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_published_addresses.test) | LLVM lit control: tools componentizer whole kernel test load driver published addresses. |
| tools__componentizer__whole_kernel__test_load_driver_sret.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_sret.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_sret.test) | LLVM lit control: tools componentizer whole kernel test load driver sret. |
| tools__componentizer__whole_kernel__test_load_driver_storage_reuse.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_storage_reuse.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_load_driver_storage_reuse.test) | LLVM lit control: tools componentizer whole kernel test load driver storage reuse. |
| tools__componentizer__whole_kernel__test_native_export_linkage.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_native_export_linkage.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_native_export_linkage.test) | LLVM lit control: tools componentizer whole kernel test native export linkage. |
| tools__componentizer__whole_kernel__test_native_inventory.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_native_inventory.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_native_inventory.test) | LLVM lit control: tools componentizer whole kernel test native inventory. |
| tools__componentizer__whole_kernel__test_optional_object_inputs.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_optional_object_inputs.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_optional_object_inputs.test) | LLVM lit control: tools componentizer whole kernel test optional object inputs. |
| tools__componentizer__whole_kernel__test_published_inputs.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_published_inputs.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_published_inputs.test) | LLVM lit control: tools componentizer whole kernel test published inputs. |
| tools__componentizer__whole_kernel__test_scalar_result_driver.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_scalar_result_driver.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_scalar_result_driver.test) | LLVM lit control: tools componentizer whole kernel test scalar result driver. |
| tools__componentizer__whole_kernel__test_source_call_prototypes.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_source_call_prototypes.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_source_call_prototypes.test) | LLVM lit control: tools componentizer whole kernel test source call prototypes. |
| tools__componentizer__whole_kernel__test_source_control.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_source_control.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_source_control.test) | LLVM lit control: tools componentizer whole kernel test source control. |
| tools__componentizer__whole_kernel__test_source_ownership.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_source_ownership.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_source_ownership.test) | LLVM lit control: tools componentizer whole kernel test source ownership. |
| tools__componentizer__whole_kernel__test_typed_argument_inputs.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_typed_argument_inputs.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_typed_argument_inputs.test) | LLVM lit control: tools componentizer whole kernel test typed argument inputs. |
| tools__componentizer__whole_kernel__test_unit_context.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_unit_context.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_unit_context.test) | LLVM lit control: tools componentizer whole kernel test unit context. |
| tools__componentizer__whole_kernel__test_writer_observations.test | [tests/compiler/cases/tools__componentizer__whole_kernel__test_writer_observations.test](../tests/compiler/cases/tools__componentizer__whole_kernel__test_writer_observations.test) | LLVM lit control: tools componentizer whole kernel test writer observations. |
| tools__eval__whole_image__test_callback_retained_parameters.test | [tests/compiler/cases/tools__eval__whole_image__test_callback_retained_parameters.test](../tests/compiler/cases/tools__eval__whole_image__test_callback_retained_parameters.test) | LLVM lit control: tools eval whole image test callback retained parameters. |
| tools__eval__whole_image__test_scope_source_effects.test | [tests/compiler/cases/tools__eval__whole_image__test_scope_source_effects.test](../tests/compiler/cases/tools__eval__whole_image__test_scope_source_effects.test) | LLVM lit control: tools eval whole image test scope source effects. |
| unreachable.cpp | [tests/compiler/fixtures/unreachable.cpp](../tests/compiler/fixtures/unreachable.cpp) | Test input for fixtures: unreachable. |
| forwarded-reader-profile.test | [tests/compiler/forwarded-reader-profile.test](../tests/compiler/forwarded-reader-profile.test) | LLVM lit control: forwarded reader profile. |
| integer-record-result.test | [tests/compiler/integer-record-result.test](../tests/compiler/integer-record-result.test) | LLVM lit control: integer record result. |
| ir.py | [tests/compiler/ir.py](../tests/compiler/ir.py) | Small LLVM text helpers shared by compiler regression cases. |
| kernel-global-writes.test | [tests/compiler/kernel-global-writes.test](../tests/compiler/kernel-global-writes.test) | LLVM lit control: kernel global writes. |
| lit.cfg.py | [tests/compiler/lit.cfg.py](../tests/compiler/lit.cfg.py) | LLVM pass tests run by make test. |
| native-context-alignment.test | [tests/compiler/native-context-alignment.test](../tests/compiler/native-context-alignment.test) | LLVM lit control: native context alignment. |
| nonnull-reader-profile.test | [tests/compiler/nonnull-reader-profile.test](../tests/compiler/nonnull-reader-profile.test) | LLVM lit control: nonnull reader profile. |
| null-results.test | [tests/compiler/null-results.test](../tests/compiler/null-results.test) | LLVM lit control: null results. |
| primitive-readers.test | [tests/compiler/primitive-readers.test](../tests/compiler/primitive-readers.test) | LLVM lit control: primitive readers. |
| qualified-reader-profile.test | [tests/compiler/qualified-reader-profile.test](../tests/compiler/qualified-reader-profile.test) | LLVM lit control: qualified reader profile. |
| readonly-kernel-results.test | [tests/compiler/readonly-kernel-results.test](../tests/compiler/readonly-kernel-results.test) | LLVM lit control: readonly kernel results. |
| readonly-profile-fixedpoint.test | [tests/compiler/readonly-profile-fixedpoint.test](../tests/compiler/readonly-profile-fixedpoint.test) | LLVM lit control: readonly profile fixedpoint. |
| record-readers.test | [tests/compiler/record-readers.test](../tests/compiler/record-readers.test) | LLVM lit control: record readers. |
| required-memory-contracts.test | [tests/compiler/required-memory-contracts.test](../tests/compiler/required-memory-contracts.test) | LLVM lit control: required memory contracts. |
| run_case.py | [tests/compiler/run_case.py](../tests/compiler/run_case.py) | Call compiler regression helpers from lit, with explicit test inputs. |
| scalar-context.test | [tests/compiler/scalar-context.test](../tests/compiler/scalar-context.test) | LLVM lit control: scalar context. |
| subtraction-loops.ll | [tests/compiler/subtraction-loops.ll](../tests/compiler/subtraction-loops.ll) | LLVM IR input for compiler: subtraction loops. |
| subtraction_semantics.py | [tests/compiler/subtraction_semantics.py](../tests/compiler/subtraction_semantics.py) | LLVM host checks for subtraction underflow, effects, and zero-divisor loops. |
| typed-readonly-results.test | [tests/compiler/typed-readonly-results.test](../tests/compiler/typed-readonly-results.test) | LLVM lit control: typed readonly results. |

</details>

## Shared tests: component-call-execution

These shared component call execution controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| guest-debug-exit.c | [tests/component-call-execution/guest-debug-exit.c](../tests/component-call-execution/guest-debug-exit.c) | Implement guest debug exit in component call execution. |

</details>

## Shared tests: component-provider-hints

These shared component provider hints controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| current.c | [tests/component-provider-hints/current.c](../tests/component-provider-hints/current.c) | Host-only splitter diagnostic; this is not a kernel replacement. |
| driver.c | [tests/component-provider-hints/driver.c](../tests/component-provider-hints/driver.c) | Current-source callee semantics, independently checked after the cut. |

</details>

## Shared tests: component-provider-oracle

These shared component provider oracle controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/component-provider-oracle/README.md](../tests/component-provider-oracle/README.md) | Documentation: Component provider frame oracle |
| probe_component_provider.c | [tests/component-provider-oracle/probe_component_provider.c](../tests/component-provider-oracle/probe_component_provider.c) | The call-semantics oracle over the real 304-byte component frame. A component-marked sleepable syscall program runs through privileged BPF_PROG_TEST_RUN. Published handle routing is covered separately by tests/component-call-execution an... |

</details>

## Shared tests: constant-scalar-switches

These shared constant scalar switches controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| control.cpp | [tests/constant-scalar-switches/control.cpp](../tests/constant-scalar-switches/control.cpp) | Implement control in constant scalar switches. |
| test_guest.py | [tests/constant-scalar-switches/test_guest.py](../tests/constant-scalar-switches/test_guest.py) | Scoped scalar-mux differential; never a whole-image runner. |

</details>

## Shared tests: field-storage-layout

These shared field storage layout controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| execute.cpp | [tests/field-storage-layout/execute.cpp](../tests/field-storage-layout/execute.cpp) | Implement execute in field storage layout. |
| replay.cpp | [tests/field-storage-layout/replay.cpp](../tests/field-storage-layout/replay.cpp) | Retain an actual Linux scalar-field reader/writer on private replay storage. |

</details>

## Shared tests: image-integer-contracts

These shared image integer contracts controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| execute.cpp | [tests/image-integer-contracts/execute.cpp](../tests/image-integer-contracts/execute.cpp) | Implement execute in image integer contracts. |
| fixture.c | [tests/image-integer-contracts/fixture.c](../tests/image-integer-contracts/fixture.c) | Test input for image integer contracts: fixture. |
| linux_entry.cpp | [tests/image-integer-contracts/linux_entry.cpp](../tests/image-integer-contracts/linux_entry.cpp) | Test input for image integer contracts: linux entry. |

</details>

## Shared tests: koperation-frame-image.cpp

These shared koperation frame image.cpp controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| koperation-frame-image.cpp | [tests/koperation-frame-image.cpp](../tests/koperation-frame-image.cpp) | Matching-image diagnostic. Frame addresses remain scalar observations. |

</details>

## Shared tests: may-goto-loop-bound

These shared may goto loop bound controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/may-goto-loop-bound/README.md](../tests/may-goto-loop-bound/README.md) | Documentation: may_goto loop bound (upstream verifier diagnostic) |
| probe_arena_echo.c | [tests/may-goto-loop-bound/probe_arena_echo.c](../tests/may-goto-loop-bound/probe_arena_echo.c) | Does a BPF program's arena load/store see the user-space mmap of the same arena (and vice versa)? Two trivial one-shot programs (no loops, no may_goto): P1 user->kernel: user writes SENT1 to word 0; BPF loads *(arena+0), stores it back t... |
| probe_may_goto.c | [tests/may-goto-loop-bound/probe_may_goto.c](../tests/may-goto-loop-bound/probe_may_goto.c) | Does a may_goto-bounded list-walk loop verify and execute upstream? The frontier loop (wake_up_var) is a pointer-chasing walk whose trip count the verifier cannot prove, and it dies with "infinite loop detected" because two iterated stat... |
| probe_may_goto_loop.c | [tests/may-goto-loop-bound/probe_may_goto_loop.c](../tests/may-goto-loop-bound/probe_may_goto_loop.c) | Minimal: does a may_goto loop iterate at all on this kernel? |
| probe_may_goto_walk.c | [tests/may-goto-loop-bound/probe_may_goto_walk.c](../tests/may-goto-loop-bound/probe_may_goto_walk.c) | Does a may_goto-bounded pointer-chasing walk preserve a *long* list traversal, and what does the time-slice exit do to a walk that has no natural terminator? probe_may_goto.c established the verifier half (case A ordinary backedge REJECT... |
| test_guest.py | [tests/may-goto-loop-bound/test_guest.py](../tests/may-goto-loop-bound/test_guest.py) | Upstream may_goto verifier and JIT tests in the selected guest kernel. Uses run_test() in tools/kvm_guest for pytest adaptation and the same guest staging and launch implementation. |

</details>

## Shared tests: percpu-section-base

These shared percpu section base controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| control.cpp | [tests/percpu-section-base/control.cpp](../tests/percpu-section-base/control.cpp) | Diagnostic only: test the original per-CPU DATASEC as a pointer pointee. No program is executed and no native storage binding is a product export. |
| test_guest.py | [tests/percpu-section-base/test_guest.py](../tests/percpu-section-base/test_guest.py) | One canonical stock KVM control, not a whole-image runner. |

</details>

## Shared tests: record-copy-regression

These shared record copy regression controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/record-copy-regression/README.md](../tests/record-copy-regression/README.md) | Documentation: Complete-record copy regression |
| control.cpp | [tests/record-copy-regression/control.cpp](../tests/record-copy-regression/control.cpp) | Stock admission of one real source body, then private-object execution. |
| native.c | [tests/record-copy-regression/native.c](../tests/record-copy-regression/native.c) | Link the original canonical IR function; this file supplies private inputs. |
| null-entry.cpp | [tests/record-copy-regression/null-entry.cpp](../tests/record-copy-regression/null-entry.cpp) | Diagnostic caller only: preserve the independently verified Linux body. |
| test_guest.py | [tests/record-copy-regression/test_guest.py](../tests/record-copy-regression/test_guest.py) | Run only the copy_irq_alloc_info regression and its separate native oracle. |

</details>

## Shared tests: scalar-switches

These shared scalar switches controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| sha_control.cpp | [tests/scalar-switches/sha_control.cpp](../tests/scalar-switches/sha_control.cpp) | Implement sha control in scalar switches. |
| sha_guests.py | [tests/scalar-switches/sha_guests.py](../tests/scalar-switches/sha_guests.py) | Scoped SHA execution diagnostic; expects the C++-prepared binaries/objects. |
| sha_prepare.cpp | [tests/scalar-switches/sha_prepare.cpp](../tests/scalar-switches/sha_prepare.cpp) | Scoped diagnostic: wrap canonical SHA IR; never rewrite its source body. |

</details>

## Shared tests: subtraction-loops

These shared subtraction loops controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| control.cpp | [tests/subtraction-loops/control.cpp](../tests/subtraction-loops/control.cpp) | Implement control in subtraction loops. |
| division_entry.c | [tests/subtraction-loops/division_entry.c](../tests/subtraction-loops/division_entry.c) | Test input for subtraction loops: division entry. |
| division_execute.cpp | [tests/subtraction-loops/division_execute.cpp](../tests/subtraction-loops/division_execute.cpp) | Implement division execute in subtraction loops. |
| guards.ll | [tests/subtraction-loops/guards.ll](../tests/subtraction-loops/guards.ll) | LLVM IR input for subtraction loops: guards. |
| prepare.cpp | [tests/subtraction-loops/prepare.cpp](../tests/subtraction-loops/prepare.cpp) | Diagnostic wrapper around the real canonical tk_xtime_add, never a body rewrite. |
| test_guest.py | [tests/subtraction-loops/test_guest.py](../tests/subtraction-loops/test_guest.py) | Only tk_xtime_add: stock admission and a separate native-state oracle. |

</details>

## Shared tests: test_runtime_measurement_tables.py

These shared test_runtime_measurement_tables.py controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| test_runtime_measurement_tables.py | [tests/test_runtime_measurement_tables.py](../tests/test_runtime_measurement_tables.py) | Check runtime measurement tables in tests. |

</details>

## Shared tests: toolchain.py

These shared toolchain.py controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| toolchain.py | [tests/toolchain.py](../tests/toolchain.py) | Build shared compiler test helpers at immutable paths keyed by captured preprocessor input, compiler, options and library contents; reuse unchanged inputs. |
| test_toolchain.py | [tests/test_toolchain.py](../tests/test_toolchain.py) | Exercise nested-header edits with unchanged timestamps, edits during compilation, options, prior-helper retention and independent KVM execution. |

</details>

## Shared tests: typed-kernel-memory

These shared typed kernel memory controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/typed-kernel-memory/README.md](../tests/typed-kernel-memory/README.md) | Documentation: Typed kernel memory control |
| bitmap_scan_execute.cpp | [tests/typed-kernel-memory/bitmap_scan_execute.cpp](../tests/typed-kernel-memory/bitmap_scan_execute.cpp) | Same scalar packet interface in separate native and BPF guests. |
| bitmap_scan_source.c | [tests/typed-kernel-memory/bitmap_scan_source.c](../tests/typed-kernel-memory/bitmap_scan_source.c) | Test input for typed kernel memory: bitmap scan source. |
| bitmap_word_source.c | [tests/typed-kernel-memory/bitmap_word_source.c](../tests/typed-kernel-memory/bitmap_word_source.c) | Test input for typed kernel memory: bitmap word source. |
| bounded_writer_execute.cpp | [tests/typed-kernel-memory/bounded_writer_execute.cpp](../tests/typed-kernel-memory/bounded_writer_execute.cpp) | Implement bounded writer execute in typed kernel memory. |
| bounded_writer_source.c | [tests/typed-kernel-memory/bounded_writer_source.c](../tests/typed-kernel-memory/bounded_writer_source.c) | Test input for typed kernel memory: bounded writer source. |
| buffer_registration_check.cpp | [tests/typed-kernel-memory/buffer_registration_check.cpp](../tests/typed-kernel-memory/buffer_registration_check.cpp) | Implement buffer registration check in typed kernel memory. |
| buffer_registration_entry.c | [tests/typed-kernel-memory/buffer_registration_entry.c](../tests/typed-kernel-memory/buffer_registration_entry.c) | Test input for typed kernel memory: buffer registration entry. |
| callback_debug_entry.c | [tests/typed-kernel-memory/callback_debug_entry.c](../tests/typed-kernel-memory/callback_debug_entry.c) | Test input for typed kernel memory: callback debug entry. |
| callback_debug_execute.cpp | [tests/typed-kernel-memory/callback_debug_execute.cpp](../tests/typed-kernel-memory/callback_debug_execute.cpp) | Implement callback debug execute in typed kernel memory. |
| callback_debug_observe.c | [tests/typed-kernel-memory/callback_debug_observe.c](../tests/typed-kernel-memory/callback_debug_observe.c) | Implement callback debug observe in typed kernel memory. |
| callback_debug_source.c | [tests/typed-kernel-memory/callback_debug_source.c](../tests/typed-kernel-memory/callback_debug_source.c) | Test input for typed kernel memory: callback debug source. |
| constructed_field_calls_entry.c | [tests/typed-kernel-memory/constructed_field_calls_entry.c](../tests/typed-kernel-memory/constructed_field_calls_entry.c) | Test input for typed kernel memory: constructed field calls entry. |
| constructor_writer_source.c | [tests/typed-kernel-memory/constructor_writer_source.c](../tests/typed-kernel-memory/constructor_writer_source.c) | Test input for typed kernel memory: constructor writer source. |
| control.cpp | [tests/typed-kernel-memory/control.cpp](../tests/typed-kernel-memory/control.cpp) | Load diagnostics, and execution only of the private-object read case. |
| current_task.cpp | [tests/typed-kernel-memory/current_task.cpp](../tests/typed-kernel-memory/current_task.cpp) | Read-only current-task KOperation control; stock syscall program type. |
| cyclic_pointer_source.c | [tests/typed-kernel-memory/cyclic_pointer_source.c](../tests/typed-kernel-memory/cyclic_pointer_source.c) | Test input for typed kernel memory: cyclic pointer source. |
| field_nonnull_source.c | [tests/typed-kernel-memory/field_nonnull_source.c](../tests/typed-kernel-memory/field_nonnull_source.c) | Test input for typed kernel memory: field nonnull source. |
| finite_loop_call_entry.c | [tests/typed-kernel-memory/finite_loop_call_entry.c](../tests/typed-kernel-memory/finite_loop_call_entry.c) | Test input for typed kernel memory: finite loop call entry. |
| finite_loop_call_execute.cpp | [tests/typed-kernel-memory/finite_loop_call_execute.cpp](../tests/typed-kernel-memory/finite_loop_call_execute.cpp) | Implement finite loop call execute in typed kernel memory. |
| finite_reader_entry.c | [tests/typed-kernel-memory/finite_reader_entry.c](../tests/typed-kernel-memory/finite_reader_entry.c) | Test input for typed kernel memory: finite reader entry. |
| global_buffers.cpp | [tests/typed-kernel-memory/global_buffers.cpp](../tests/typed-kernel-memory/global_buffers.cpp) | Global pointer/count ABI controls. Rejected programs are never executed. |
| global_lifetimes.cpp | [tests/typed-kernel-memory/global_lifetimes.cpp](../tests/typed-kernel-memory/global_lifetimes.cpp) | Load-only RCU/reference publication and read-only borrowing controls. No program in this file is executed. |
| global_untrusted_nonnull.cpp | [tests/typed-kernel-memory/global_untrusted_nonnull.cpp](../tests/typed-kernel-memory/global_untrusted_nonnull.cpp) | Load-only controls for checked, read-only, untrusted non-NULL globals. No program in this matrix is executed. |
| guarded_writer_source.c | [tests/typed-kernel-memory/guarded_writer_source.c](../tests/typed-kernel-memory/guarded_writer_source.c) | Test input for typed kernel memory: guarded writer source. |
| image_address_equality_source.c | [tests/typed-kernel-memory/image_address_equality_source.c](../tests/typed-kernel-memory/image_address_equality_source.c) | Test input for typed kernel memory: image address equality source. |
| image_global_cell_source.c | [tests/typed-kernel-memory/image_global_cell_source.c](../tests/typed-kernel-memory/image_global_cell_source.c) | Test input for typed kernel memory: image global cell source. |
| image_nonnull_execute.cpp | [tests/typed-kernel-memory/image_nonnull_execute.cpp](../tests/typed-kernel-memory/image_nonnull_execute.cpp) | Implement image nonnull execute in typed kernel memory. |
| image_nonnull_prepare.cpp | [tests/typed-kernel-memory/image_nonnull_prepare.cpp](../tests/typed-kernel-memory/image_nonnull_prepare.cpp) | Implement image nonnull prepare in typed kernel memory. |
| image_nonnull_source.c | [tests/typed-kernel-memory/image_nonnull_source.c](../tests/typed-kernel-memory/image_nonnull_source.c) | Test input for typed kernel memory: image nonnull source. |
| init_file_effect_entry.cpp | [tests/typed-kernel-memory/init_file_effect_entry.cpp](../tests/typed-kernel-memory/init_file_effect_entry.cpp) | Test input for typed kernel memory: init file effect entry. |
| init_file_effect_execute.cpp | [tests/typed-kernel-memory/init_file_effect_execute.cpp](../tests/typed-kernel-memory/init_file_effect_execute.cpp) | Separate-guest byte comparison, not execution at the original kernel entry. |
| initializer_field_effects_entry.c | [tests/typed-kernel-memory/initializer_field_effects_entry.c](../tests/typed-kernel-memory/initializer_field_effects_entry.c) | Test input for typed kernel memory: initializer field effects entry. |
| initializer_witness_execute.cpp | [tests/typed-kernel-memory/initializer_witness_execute.cpp](../tests/typed-kernel-memory/initializer_witness_execute.cpp) | Private compiler-control data: the opaque instruction references object without an LLVM operand; object in turn points to the restored word. |
| instruction_writer_execute.cpp | [tests/typed-kernel-memory/instruction_writer_execute.cpp](../tests/typed-kernel-memory/instruction_writer_execute.cpp) | Separate native Linux and L1 guests execute the same source function. |
| instruction_writer_producer.cpp | [tests/typed-kernel-memory/instruction_writer_producer.cpp](../tests/typed-kernel-memory/instruction_writer_producer.cpp) | Test fixture: reuse the actual emitted GS producer from the selected Linux body. No field rights or pointer assumptions are manufactured here. |
| instruction_writer_source.c | [tests/typed-kernel-memory/instruction_writer_source.c](../tests/typed-kernel-memory/instruction_writer_source.c) | Test input for typed kernel memory: instruction writer source. |
| link_source_calling_conventions.cpp | [tests/typed-kernel-memory/link_source_calling_conventions.cpp](../tests/typed-kernel-memory/link_source_calling_conventions.cpp) | Test adapter: C entry declarations must call an optimized LLVM definition with its actual convention. Linux LTO can prune its original C interface. |
| live_bitmap_entry.c | [tests/typed-kernel-memory/live_bitmap_entry.c](../tests/typed-kernel-memory/live_bitmap_entry.c) | Test input for typed kernel memory: live bitmap entry. |
| live_bitmap_execute.cpp | [tests/typed-kernel-memory/live_bitmap_execute.cpp](../tests/typed-kernel-memory/live_bitmap_execute.cpp) | Implement live bitmap execute in typed kernel memory. |
| locked_bits.cpp | [tests/typed-kernel-memory/locked_bits.cpp](../tests/typed-kernel-memory/locked_bits.cpp) | Load-only controls. No negative case executes a kernel write. |
| map_state_execute.cpp | [tests/typed-kernel-memory/map_state_execute.cpp](../tests/typed-kernel-memory/map_state_execute.cpp) | Native Linux and component guests execute the same private-global source. |
| map_state_source.c | [tests/typed-kernel-memory/map_state_source.c](../tests/typed-kernel-memory/map_state_source.c) | Test input for typed kernel memory: map state source. |
| module_writer_execute.cpp | [tests/typed-kernel-memory/module_writer_execute.cpp](../tests/typed-kernel-memory/module_writer_execute.cpp) | Native witness for a writer whose body exists only in module assembly. Link with test_pointer_field_facts.py's module-asm-writer.c. |
| narrow_atomic_bits_source.c | [tests/typed-kernel-memory/narrow_atomic_bits_source.c](../tests/typed-kernel-memory/narrow_atomic_bits_source.c) | Test input for typed kernel memory: narrow atomic bits source. |
| null_join_source.c | [tests/typed-kernel-memory/null_join_source.c](../tests/typed-kernel-memory/null_join_source.c) | Test input for typed kernel memory: null join source. |
| null_select_source.c | [tests/typed-kernel-memory/null_select_source.c](../tests/typed-kernel-memory/null_select_source.c) | Test input for typed kernel memory: null select source. |
| nullable_forward_entry.c | [tests/typed-kernel-memory/nullable_forward_entry.c](../tests/typed-kernel-memory/nullable_forward_entry.c) | Test input for typed kernel memory: nullable forward entry. |
| numeric_effect_entry.c | [tests/typed-kernel-memory/numeric_effect_entry.c](../tests/typed-kernel-memory/numeric_effect_entry.c) | Test input for typed kernel memory: numeric effect entry. |
| numeric_effect_load.cpp | [tests/typed-kernel-memory/numeric_effect_load.cpp](../tests/typed-kernel-memory/numeric_effect_load.cpp) | Compact diagnostic arm of the same libbpf/field-authority loader. The verbose arm separately retains the named global-function verdict. |
| percpu.cpp | [tests/typed-kernel-memory/percpu.cpp](../tests/typed-kernel-memory/percpu.cpp) | One original-storage CPU producer control. Negative/writer cases load only. |
| percpu_arithmetic.cpp | [tests/typed-kernel-memory/percpu_arithmetic.cpp](../tests/typed-kernel-memory/percpu_arithmetic.cpp) | Load-only controls for single-instruction GS arithmetic and ordinary field authority. |
| percpu_compare.cpp | [tests/typed-kernel-memory/percpu_compare.cpp](../tests/typed-kernel-memory/percpu_compare.cpp) | Load-only controls; failed comparisons still need write permission. |
| percpu_compare_load_only.cpp | [tests/typed-kernel-memory/percpu_compare_load_only.cpp](../tests/typed-kernel-memory/percpu_compare_load_only.cpp) | Fixture-free descriptor admissions only. These counter writes never execute. |
| percpu_compare_values.cpp | [tests/typed-kernel-memory/percpu_compare_values.cpp](../tests/typed-kernel-memory/percpu_compare_values.cpp) | Old values, both scratch registers and failed/successful GS comparisons. Native Linux uses private GS storage. The BPF guest uses the private CPU carrier outside the kernel gitlink. No rejected program is executed. |
| percpu_global_stores.cpp | [tests/typed-kernel-memory/percpu_global_stores.cpp](../tests/typed-kernel-memory/percpu_global_stores.cpp) | Load-only qualified global pointer stores. Never changes current_task. |
| percpu_number_execute.cpp | [tests/typed-kernel-memory/percpu_number_execute.cpp](../tests/typed-kernel-memory/percpu_number_execute.cpp) | Each record selects one CPU. Native Linux executes the identical GS read against a private template whose selected value is that CPU's number. |
| percpu_number_source.c | [tests/typed-kernel-memory/percpu_number_source.c](../tests/typed-kernel-memory/percpu_number_source.c) | Test input for typed kernel memory: percpu number source. |
| percpu_operands.c | [tests/typed-kernel-memory/percpu_operands.c](../tests/typed-kernel-memory/percpu_operands.c) | Instruction-family control, using the same IR in the BPF and native arms. |
| percpu_operands.cpp | [tests/typed-kernel-memory/percpu_operands.cpp](../tests/typed-kernel-memory/percpu_operands.cpp) | Correct-BTF global contracts around actual compiler-emitted GS operations. Only admitted reads execute. Writer and negative controls are load-only. |
| percpu_pointer_stores.c | [tests/typed-kernel-memory/percpu_pointer_stores.c](../tests/typed-kernel-memory/percpu_pointer_stores.c) | Identical IR for a formal template pointer in the native and BPF arms. |
| percpu_pointer_stores.cpp | [tests/typed-kernel-memory/percpu_pointer_stores.cpp](../tests/typed-kernel-memory/percpu_pointer_stores.cpp) | Private per-CPU storage only; rejected controls are never executed. |
| percpu_store_driver.cpp | [tests/typed-kernel-memory/percpu_store_driver.cpp](../tests/typed-kernel-memory/percpu_store_driver.cpp) | Diagnostic caller only: retain the independently checked source global. |
| percpu_store_execute.cpp | [tests/typed-kernel-memory/percpu_store_execute.cpp](../tests/typed-kernel-memory/percpu_store_execute.cpp) | Same original source body; separate Linux/native-GS and L1/BPF guests. |
| percpu_store_source.c | [tests/typed-kernel-memory/percpu_store_source.c](../tests/typed-kernel-memory/percpu_store_source.c) | Test input for typed kernel memory: percpu store source. |
| percpu_store_storage.c | [tests/typed-kernel-memory/percpu_store_storage.c](../tests/typed-kernel-memory/percpu_store_storage.c) | Private storage for the instruction-family control, outside the gitlink. |
| percpu_stores.cpp | [tests/typed-kernel-memory/percpu_stores.cpp](../tests/typed-kernel-memory/percpu_stores.cpp) | Load-only controls for the generic immediate GS store family. |
| percpu_variable_number_execute.cpp | [tests/typed-kernel-memory/percpu_variable_number_execute.cpp](../tests/typed-kernel-memory/percpu_variable_number_execute.cpp) | The source's zero-index branch must precede selection. Native GS names a private word; the BPF arm reads the original, read-only Linux CPU-number slot. |
| percpu_variable_number_source.cpp | [tests/typed-kernel-memory/percpu_variable_number_source.cpp](../tests/typed-kernel-memory/percpu_variable_number_source.cpp) | Test input for typed kernel memory: percpu variable number source. |
| percpu_xadd_load_only.cpp | [tests/typed-kernel-memory/percpu_xadd_load_only.cpp](../tests/typed-kernel-memory/percpu_xadd_load_only.cpp) | Fixture-free descriptor admissions only. These counter writes never execute. |
| percpu_xadd_values.cpp | [tests/typed-kernel-memory/percpu_xadd_values.cpp](../tests/typed-kernel-memory/percpu_xadd_values.cpp) | Exact old-value extension and proof scratch for the GS instruction family. Native Linux uses private GS storage. The BPF guest uses the private CPU carrier outside the kernel gitlink. No rejected program is executed. |
| periodic_bitmap_entry.c | [tests/typed-kernel-memory/periodic_bitmap_entry.c](../tests/typed-kernel-memory/periodic_bitmap_entry.c) | Test input for typed kernel memory: periodic bitmap entry. |
| periodic_bitmap_execute.cpp | [tests/typed-kernel-memory/periodic_bitmap_execute.cpp](../tests/typed-kernel-memory/periodic_bitmap_execute.cpp) | Implement periodic bitmap execute in typed kernel memory. |
| pointer_store_offsets.cpp | [tests/typed-kernel-memory/pointer_store_offsets.cpp](../tests/typed-kernel-memory/pointer_store_offsets.cpp) | Load-only pointer-store displacement controls. Never execute these stores. |
| prepare.cpp | [tests/typed-kernel-memory/prepare.cpp](../tests/typed-kernel-memory/prepare.cpp) | Diagnostic wrappers around original canonical IR; no product contracts. |
| private_construction_entry.c | [tests/typed-kernel-memory/private_construction_entry.c](../tests/typed-kernel-memory/private_construction_entry.c) | Test input for typed kernel memory: private construction entry. |
| qualified_arguments.cpp | [tests/typed-kernel-memory/qualified_arguments.cpp](../tests/typed-kernel-memory/qualified_arguments.cpp) | Load-only global-contract controls; no rejected or counterexample program runs. |
| qualified_loads.cpp | [tests/typed-kernel-memory/qualified_loads.cpp](../tests/typed-kernel-memory/qualified_loads.cpp) | Generic BTF field-qualification controls. All programs load only. |
| qualified_primitives.cpp | [tests/typed-kernel-memory/qualified_primitives.cpp](../tests/typed-kernel-memory/qualified_primitives.cpp) | Qualified primitive/void pointees from actual canonical fields. All programs load only. |
| returned_field_calls_entry.c | [tests/typed-kernel-memory/returned_field_calls_entry.c](../tests/typed-kernel-memory/returned_field_calls_entry.c) | Test input for typed kernel memory: returned field calls entry. |
| returned_object_entry.c | [tests/typed-kernel-memory/returned_object_entry.c](../tests/typed-kernel-memory/returned_object_entry.c) | Test input for typed kernel memory: returned object entry. |
| returned_object_execute.cpp | [tests/typed-kernel-memory/returned_object_execute.cpp](../tests/typed-kernel-memory/returned_object_execute.cpp) | Implement returned object execute in typed kernel memory. |
| returning_call_entry.c | [tests/typed-kernel-memory/returning_call_entry.c](../tests/typed-kernel-memory/returning_call_entry.c) | Test input for typed kernel memory: returning call entry. |
| returning_loop_entry.c | [tests/typed-kernel-memory/returning_loop_entry.c](../tests/typed-kernel-memory/returning_loop_entry.c) | Test input for typed kernel memory: returning loop entry. |
| returning_loop_execute.cpp | [tests/typed-kernel-memory/returning_loop_execute.cpp](../tests/typed-kernel-memory/returning_loop_execute.cpp) | Implement returning loop execute in typed kernel memory. |
| run_current_task.py | [tests/typed-kernel-memory/run_current_task.py](../tests/typed-kernel-memory/run_current_task.py) | Two read-only four-vCPU canonical KVM guests; never a whole-image run. |
| scalar_computation_entry.c | [tests/typed-kernel-memory/scalar_computation_entry.c](../tests/typed-kernel-memory/scalar_computation_entry.c) | Test input for typed kernel memory: scalar computation entry. |
| scalar_computation_execute.cpp | [tests/typed-kernel-memory/scalar_computation_execute.cpp](../tests/typed-kernel-memory/scalar_computation_execute.cpp) | Implement scalar computation execute in typed kernel memory. |
| scalar_computation_source.c | [tests/typed-kernel-memory/scalar_computation_source.c](../tests/typed-kernel-memory/scalar_computation_source.c) | Test input for typed kernel memory: scalar computation source. |
| selected_pointer_source.c | [tests/typed-kernel-memory/selected_pointer_source.c](../tests/typed-kernel-memory/selected_pointer_source.c) | Test input for typed kernel memory: selected pointer source. |
| sequential_state_entry.c | [tests/typed-kernel-memory/sequential_state_entry.c](../tests/typed-kernel-memory/sequential_state_entry.c) | Test input for typed kernel memory: sequential state entry. |
| short_loop_entry.c | [tests/typed-kernel-memory/short_loop_entry.c](../tests/typed-kernel-memory/short_loop_entry.c) | Test input for typed kernel memory: short loop entry. |
| short_loop_execute.cpp | [tests/typed-kernel-memory/short_loop_execute.cpp](../tests/typed-kernel-memory/short_loop_execute.cpp) | Implement short loop execute in typed kernel memory. |
| step_packet_entry.c | [tests/typed-kernel-memory/step_packet_entry.c](../tests/typed-kernel-memory/step_packet_entry.c) | Test input for typed kernel memory: step packet entry. |
| step_packet_execute.cpp | [tests/typed-kernel-memory/step_packet_execute.cpp](../tests/typed-kernel-memory/step_packet_execute.cpp) | Implement step packet execute in typed kernel memory. |
| subtraction_driver.cpp | [tests/typed-kernel-memory/subtraction_driver.cpp](../tests/typed-kernel-memory/subtraction_driver.cpp) | Diagnostic entry ABI; retain the original body with explicit test linkage. |
| subtraction_execute.cpp | [tests/typed-kernel-memory/subtraction_execute.cpp](../tests/typed-kernel-memory/subtraction_execute.cpp) | Implement subtraction execute in typed kernel memory. |
| test_guest.py | [tests/typed-kernel-memory/test_guest.py](../tests/typed-kernel-memory/test_guest.py) | One typed-memory KVM control; never a whole-image batch. |
| tnum_callback_entry.c | [tests/typed-kernel-memory/tnum_callback_entry.c](../tests/typed-kernel-memory/tnum_callback_entry.c) | Test input for typed kernel memory: tnum callback entry. |
| tnum_callback_execute.cpp | [tests/typed-kernel-memory/tnum_callback_execute.cpp](../tests/typed-kernel-memory/tnum_callback_execute.cpp) | Implement tnum callback execute in typed kernel memory. |
| trusted_forward_entry.c | [tests/typed-kernel-memory/trusted_forward_entry.c](../tests/typed-kernel-memory/trusted_forward_entry.c) | Test input for typed kernel memory: trusted forward entry. |
| trusted_forward_execute.cpp | [tests/typed-kernel-memory/trusted_forward_execute.cpp](../tests/typed-kernel-memory/trusted_forward_execute.cpp) | Implement trusted forward execute in typed kernel memory. |
| union_representation_safety.cpp | [tests/typed-kernel-memory/union_representation_safety.cpp](../tests/typed-kernel-memory/union_representation_safety.cpp) | Load-only real-field controls. No stores in this file are executed. |
| zone_loop_entry.c | [tests/typed-kernel-memory/zone_loop_entry.c](../tests/typed-kernel-memory/zone_loop_entry.c) | Test input for typed kernel memory: zone loop entry. |
| zone_loop_execute.cpp | [tests/typed-kernel-memory/zone_loop_execute.cpp](../tests/typed-kernel-memory/zone_loop_execute.cpp) | Implement zone loop execute in typed kernel memory. |
| zone_loop_layout.cpp | [tests/typed-kernel-memory/zone_loop_layout.cpp](../tests/typed-kernel-memory/zone_loop_layout.cpp) | Test fixture layout, taken from the selected Linux definition itself. |

</details>

## Shared tests: typed-pointer-stores

These shared typed pointer stores controls and inputs exercise the existing compiler/runtime interfaces; guest-marked Python tests use KVM.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| README.md | [tests/typed-pointer-stores/README.md](../tests/typed-pointer-stores/README.md) | Documentation: Generic typed-store diagnostic |
| constant_field_indices.h | [tests/typed-pointer-stores/constant_field_indices.h](../tests/typed-pointer-stores/constant_field_indices.h) | Diagnostic IR legalization: branch to constant slots of a small record array. Keep the original dynamic block as fallback: no bounds are invented, masked, clamped or made undefined. The verifier must prove that fallback unreachable. |
| control.cpp | [tests/typed-pointer-stores/control.cpp](../tests/typed-pointer-stores/control.cpp) | Load diagnostics; execute valid private-object reads/insertion only after negatives. |
| native_lists.c | [tests/typed-pointer-stores/native_lists.c](../tests/typed-pointer-stores/native_lists.c) | Separate native guest: original canonical LRU IR, source list insertion. Layouts below match canonical BTF inspected with pahole; assertions follow. |
| report.py | [tests/typed-pointer-stores/report.py](../tests/typed-pointer-stores/report.py) | Extract decisive verifier messages, without promoting load checks to proofs. |
| test_guest.py | [tests/typed-pointer-stores/test_guest.py](../tests/typed-pointer-stores/test_guest.py) | One typed-memory KVM control; never a whole-image batch. |
| typed_subobject_views.h | [tests/typed-pointer-stores/typed_subobject_views.h](../tests/typed-pointer-stores/typed_subobject_views.h) | Diagnostic physical arguments for source-selected zero-offset subobjects. The caller passes the same address; stock BTF global-call checks validate it. This grants no cast, storage, read trust waiver or function-specific exception. |

</details>

## Other support inputs

Existing support inputs consumed by the modules above.

<details>
<summary>Modules</summary>

| Module | Path | Job |
|---|---|---|
| MEASUREMENT.md | [runtime/MEASUREMENT.md](../runtime/MEASUREMENT.md) | Documentation: Measure work through the named link interface |
| README.md | [runtime/README.md](../runtime/README.md) | Documentation: Component runtime |
| SOURCE.md | [runtime/SOURCE.md](../runtime/SOURCE.md) | Documentation: Original-source lists on the common runtime pipeline |

</details>
