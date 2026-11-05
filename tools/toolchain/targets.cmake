set(KERNEL_SOURCE "${PROJECT_ROOT}/kernel" CACHE PATH "Pinned kernel source used by host tools")
# Host tools share LLVM's installed SDK and the pinned kernel's libbpf.
# Per-target options retain the existing production and test recipes.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
find_program(KERNEL_MAKE make REQUIRED)
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/libbpf")
file(GLOB libbpf_sources "${KERNEL_SOURCE}/tools/lib/bpf/*.[ch]"
                           "${KERNEL_SOURCE}/tools/lib/bpf/*.map")
set(exported_headers)
foreach(header linux/bpf.h linux/byteorder/big_endian.h linux/byteorder/little_endian.h)
  set(output "${CMAKE_BINARY_DIR}/uapi/${header}")
  get_filename_component(parent "${output}" DIRECTORY)
  add_custom_command(OUTPUT "${output}"
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${parent}"
    COMMAND sh "${KERNEL_SOURCE}/scripts/headers_install.sh"
            "${KERNEL_SOURCE}/include/uapi/${header}" "${output}"
    WORKING_DIRECTORY "${KERNEL_SOURCE}"
    DEPENDS "${KERNEL_SOURCE}/include/uapi/${header}"
            "${KERNEL_SOURCE}/scripts/headers_install.sh" VERBATIM)
  list(APPEND exported_headers "${output}")
endforeach()
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/libbpf/libbpf.a"
  COMMAND "${KERNEL_MAKE}" -s -C "${KERNEL_SOURCE}/tools/lib/bpf"
          "OUTPUT=${CMAKE_BINARY_DIR}/libbpf/" "EXTRA_CFLAGS=-fPIC -I${CMAKE_BINARY_DIR}/uapi"
          "${CMAKE_BINARY_DIR}/libbpf/libbpf.a"
  DEPENDS ${libbpf_sources} ${exported_headers} VERBATIM)
add_custom_target(libbpf DEPENDS "${CMAKE_BINARY_DIR}/libbpf/libbpf.a")
add_custom_target(uapi DEPENDS ${exported_headers})
# CMake captures source contents before Ninja sees them. configure_file only
# changes a captured file when its bytes change, including restored timestamps.
set(TOOL_SOURCE "${CMAKE_BINARY_DIR}/source")
file(GLOB_RECURSE tool_inputs CONFIGURE_DEPENDS
  "${PROJECT_ROOT}/tools/componentizer/*.cpp" "${PROJECT_ROOT}/tools/componentizer/*.h"
  "${PROJECT_ROOT}/tools/componentizer/*.c" "${PROJECT_ROOT}/tools/componentizer/*.inc"
  "${PROJECT_ROOT}/tools/componentizer/*.def" "${PROJECT_ROOT}/tools/aot/*.cpp"
  "${PROJECT_ROOT}/tools/aot/*.c" "${PROJECT_ROOT}/tools/aot/*.h"
  "${PROJECT_ROOT}/runtime/tests/fixtures/*.cpp" "${PROJECT_ROOT}/runtime/tests/fixtures/*.h"
  "${PROJECT_ROOT}/tests/typed-kernel-memory/*.cpp" "${PROJECT_ROOT}/tests/typed-pointer-stores/*.cpp")
foreach(input IN LISTS tool_inputs)
  file(RELATIVE_PATH relative "${PROJECT_ROOT}" "${input}")
  configure_file("${input}" "${TOOL_SOURCE}/${relative}" COPYONLY)
endforeach()
function(tool name)
  cmake_parse_arguments(T "PLUGIN;EXCEPTIONS;STATIC;NO_LLVM;SHARED_BPF;NO_BPF" "OPT" "SOURCES;OPTIONS;DEFINES;LIBRARIES;INCLUDES" ${ARGN})
  set(sources)
  foreach(source IN LISTS T_SOURCES)
    get_filename_component(input "${PROJECT_ROOT}/${source}" ABSOLUTE)
    file(RELATIVE_PATH relative "${PROJECT_ROOT}" "${input}")
    list(APPEND sources "${TOOL_SOURCE}/${relative}")
  endforeach()
  if(T_PLUGIN)
    add_library("${name}" SHARED EXCLUDE_FROM_ALL ${sources})
    set_target_properties("${name}" PROPERTIES PREFIX "" SUFFIX "" NO_SONAME ON DEFINE_SYMBOL "")
  else()
    add_executable("${name}" EXCLUDE_FROM_ALL ${sources})
  endif()
  add_dependencies("${name}" uapi)
  target_include_directories("${name}" SYSTEM PRIVATE ${LLVM_INCLUDE_DIRS})
  target_include_directories("${name}" PRIVATE "${KERNEL_SOURCE}/tools/lib"
    "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/tools/include/uapi" ${T_INCLUDES})
  target_compile_definitions("${name}" PRIVATE ${LLVM_DEFINITIONS} ${T_DEFINES})
  target_compile_options("${name}" PRIVATE "-fmacro-prefix-map=${TOOL_SOURCE}=${PROJECT_ROOT}" -funwind-tables "-O${T_OPT}")
  if(NOT T_NO_LLVM)
    target_compile_options("${name}" PRIVATE -fno-exceptions)
    target_link_libraries("${name}" PRIVATE LLVM)
  endif()
  if(T_EXCEPTIONS)
    target_compile_options("${name}" PRIVATE -fexceptions)
  endif()
  target_compile_options("${name}" PRIVATE ${T_OPTIONS})
  if(T_STATIC)
    target_link_options("${name}" PRIVATE -static)
  endif()
  if(T_SHARED_BPF)
    target_link_libraries("${name}" PRIVATE -l:libbpf.so.1 elf z)
  elseif(NOT T_NO_BPF)
    add_dependencies("${name}" libbpf)
    target_link_libraries("${name}" PRIVATE "${CMAKE_BINARY_DIR}/libbpf/libbpf.a" elf z zstd)
  endif()
  target_link_libraries("${name}" PRIVATE ${T_LIBRARIES})
  set_target_properties("${name}" PROPERTIES SKIP_BUILD_RPATH ON)
  if(NOT name MATCHES "^test-")
    set_property(GLOBAL APPEND PROPERTY EBPFOS_TOOLCHAIN_TARGETS "${name}")
  endif()
endfunction()

# Existing host-test recipes retain O0 and exceptions.
tool(test-aot-census_unit OPT 0 EXCEPTIONS
  SOURCES tools/aot/census_unit.cpp)
tool(test-aot-constant_names OPT 0 EXCEPTIONS
  SOURCES tools/aot/constant_names.cpp)
tool(test-aot-function_sections-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/aot/function_sections.cpp)
tool(test-aot-source_imports OPT 0 EXCEPTIONS
  SOURCES tools/aot/source_imports.cpp)
tool(test-btf-binding_points OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/btf/binding_points.cpp)
tool(test-btf-btf_versions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/btf/btf_versions.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-btf_type_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/btf_type_pass.cpp)
tool(test-component_link-compiled_imports OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/compiled_imports.cpp)
tool(test-component_link-link OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/link.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-component_link-link_units OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/link_units.cpp)
tool(test-component_link-native_component OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/native_component.cpp)
tool(test-component_link-subprograms-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/component_link/subprograms.cpp)
tool(test-idioms-constant_loop_counts-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/constant_loop_counts.cpp)
tool(test-idioms-effect_field_writes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/effect_field_writes.cpp)
tool(test-idioms-field_write_table OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/field_write_table.cpp)
tool(test-idioms-koperation_bindings-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/koperation_bindings.cpp)
tool(test-idioms-test_container_vocabulary OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_container_vocabulary.cpp)
tool(test-idioms-test_image_integer_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_integer_contracts.cpp)
tool(test-idioms-test_incoming_address_copies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_incoming_address_copies.cpp)
tool(test-idioms-test_mutable_address_copies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_mutable_address_copies.cpp)
tool(test-idioms-test_user_address_values OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_user_address_values.cpp)
tool(test-idioms-write_contract OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/write_contract.cpp)
tool(test-idioms-writer_unit_test OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/writer_unit_test.cpp)
tool(test-indirect-module_asm-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/indirect/module_asm.cpp)
tool(test-indirect-test-module-asm OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/indirect/test-module-asm.cpp)
tool(test-indirect-test-stack-calls OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/indirect/test-stack-calls.cpp)
tool(test-migrate-append_layout OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/append_layout.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-migrate-contained_graph OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/contained_graph.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-migrate-core_fields OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/core_fields.cpp)
tool(test-migrate-layout_users-plugin OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1"
  SOURCES tools/componentizer/migrate/layout_users.cpp)
tool(test-migrate-value_relayout OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/value_relayout.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-migrate-version_pass OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/version_pass.cpp tools/componentizer/btf/btf_model.cpp)
tool(test-native_set-append_static_vars OPT 0 EXCEPTIONS LIBRARIES dw
  SOURCES tools/componentizer/native_set/append_static_vars.cpp)
tool(test-native_set-append_storage_views OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/append_storage_views.cpp)
tool(test-native_set-kernel_global_storage_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/native_set/kernel_global_storage_pass.cpp)
tool(test-native_set-namespace_private_bodies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/namespace_private_bodies.cpp)
tool(test-native_set-native_memory_contracts-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/native_set/native_memory_contracts.cpp)
tool(test-native_set-native_retention-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/native_set/native_retention.cpp)
tool(test-native_set-prepare_global_vars OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/prepare_global_vars.cpp)
tool(test-native_set-source_boundaries-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/native_set/source_boundaries.cpp)
tool(test-native_set-source_declarations-plugin OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1"
  SOURCES tools/componentizer/native_set/source_declarations.cpp)
tool(test-native_set-test_array_private_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_array_private_storage.cpp)
tool(test-native_set-test_compiler_imports OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_compiler_imports.cpp)
tool(test-native_set-test_encoded_private_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_encoded_private_storage.cpp)
tool(test-native_set-test_encoded_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_encoded_storage.cpp)
tool(test-native_set-test_flexible_native_input OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_flexible_native_input.cpp)
tool(test-native_set-test_function_static_input OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_function_static_input.cpp)
tool(test-native_set-test_merged_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_merged_storage.cpp)
tool(test-native_set-test_source_static_functions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_source_static_functions.cpp)
tool(test-native_set-typed_kernel_globals OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/typed_kernel_globals.cpp)
tool(test-plan-asm_file_batch-plugin-EBPFOS_ASM_BATCH_PLUGIN OPT 0 EXCEPTIONS PLUGIN DEFINES EBPFOS_ASM_BATCH_PLUGIN
  SOURCES tools/componentizer/plan/asm_file_batch.cpp)
tool(test-plan-asm_file_lift OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/asm_file_lift.cpp)
tool(test-plan-call_abi_pack-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/plan/call_abi_pack.cpp)
tool(test-plan-test_asm_source_direction OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/test_asm_source_direction.cpp)
tool(test-plan-x86_ir_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/plan/x86_ir_pass.cpp)
tool(test-scope-arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/arguments.cpp)
tool(test-scope-loops OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/loops.cpp)
tool(test-scope-write_type_aliases OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/write_type_aliases.cpp)
tool(test-sections-pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/sections/pass.cpp)
tool(test-tests-default_scope_entry OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/default_scope_entry.cpp)
tool(test-tests-field_native_entry OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/field_native_entry.cpp)
tool(test-tests-owned_native_entry OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/owned_native_entry.cpp)
tool(test-whole_kernel-batch_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/batch_driver.cpp)
tool(test-whole_kernel-batch_units OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/batch_units.cpp)
tool(test-whole_kernel-bpf_codegen OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/bpf_codegen.cpp)
tool(test-whole_kernel-compiled_calls OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/compiled_calls.cpp)
tool(test-whole_kernel-lower_cttz-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/whole_kernel/lower_cttz.cpp)
tool(test-whole_kernel-native_linkage_names-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/whole_kernel/native_linkage_names.cpp)
tool(test-whole_kernel-scalar_test_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/scalar_test_driver.cpp)
tool(test-whole_kernel-source_control-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/whole_kernel/source_control.cpp)
tool(test-whole_kernel-source_ownership OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/source_ownership.cpp)
tool(test-whole_kernel-split OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/split.cpp)
tool(test-whole_kernel-test_global_writes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_global_writes.cpp)
tool(test-whole_kernel-test_null_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_null_results.cpp)
tool(test-whole_kernel-test_primitive_readers OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_primitive_readers.cpp)
tool(test-whole_kernel-test_readonly_kernel_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_readonly_kernel_results.cpp)
tool(test-whole_kernel-test_record_readers OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_record_readers.cpp)
tool(test-whole_kernel-test_scalar_context OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_scalar_context.cpp)
tool(test-whole_kernel-test_typed_readonly_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_typed_readonly_results.cpp)
tool(test-whole_kernel-trusted_component OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/trusted_component.cpp)

# Production tools use their original optimization and linkage choices.
tool(source-control.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/whole_kernel/source_control.cpp)
tool(stack-records.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/stack_record_choices.cpp)
tool(sections.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/sections/pass.cpp)
tool(clamp.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/user_pointer_clamp.cpp)
tool(fences.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/hardware_fences.cpp)
tool(kop-bindings.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/koperation_bindings.cpp)
tool(assembly.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/plan/x86_ir_pass.cpp)
tool(memory.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/memory_loops.cpp)
tool(bounds.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/coupled_bounds.cpp)
tool(cttz.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/whole_kernel/lower_cttz.cpp)
tool(types.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/btf_type_pass.cpp)
tool(kernel-globals.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/native_set/kernel_global_storage_pass.cpp)
tool(abi.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/abi/abi_debug_pass.cpp)
tool(subprograms.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/whole_kernel/subprograms.cpp)
tool(returns.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/source_return_types.cpp)
tool(induction.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/pointer_induction.cpp)
tool(loop-counts.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/constant_loop_counts.cpp)
tool(offsets.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/constant_pointer_offsets.cpp)
tool(scaled.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/scaled_nonzero_guards.cpp)
tool(rounded.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/rounded_indices.cpp)
tool(identities.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/pointer_identities.cpp)
tool(roundtrips.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/guarded_integer_roundtrips.cpp)
tool(tables.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/constant_table_loads.cpp)
tool(scalar-switches.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/constant_scalar_switches.cpp)
tool(wide-integers.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/idioms/wide_integer.cpp)
tool(asm-files.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF OPTIONS -Wl,-z,defs -DEBPFOS_ASM_BATCH_PLUGIN
  SOURCES tools/componentizer/plan/asm_file_batch.cpp)
tool(units OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/batch_units.cpp)
tool(driver OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/batch_driver.cpp)
tool(source-reader OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/source_ownership.cpp)
tool(field-tool OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/idioms/field_write_table.cpp)
tool(scope-callx OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/scope/callx.cpp)
tool(scope-arguments OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/scope/arguments.cpp)
tool(loader OPT 2 NO_LLVM STATIC OPTIONS -std=c++17
  SOURCES tools/componentizer/whole_kernel/batch_load.cpp tools/componentizer/idioms/field_authority.c tools/componentizer/idioms/field_authority_load.c)
tool(result-codec OPT 2 NO_BPF NO_LLVM STATIC LIBRARIES zstd z
  SOURCES tools/componentizer/whole_kernel/result_codec.cpp)
tool(compiled-calls OPT 2 NO_LLVM
  SOURCES tools/componentizer/whole_kernel/compiled_calls.cpp)
tool(linker OPT 2 EXCEPTIONS
  SOURCES tools/componentizer/component_link/link.cpp tools/componentizer/btf/btf_model.cpp)
tool(function-sections.so OPT 2 PLUGIN NO_BPF
  SOURCES tools/aot/function_sections.cpp)
tool(aot-source-declarations.so OPT 2 PLUGIN NO_BPF LIBRARIES ${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1
  SOURCES tools/componentizer/native_set/source_declarations.cpp)
tool(namespace-private-bodies OPT 2 NO_BPF
  SOURCES tools/componentizer/native_set/namespace_private_bodies.cpp)
tool(census-unit OPT 2
  SOURCES tools/aot/census_unit.cpp)
tool(constant-names OPT 2 NO_BPF
  SOURCES tools/aot/constant_names.cpp)
tool(split OPT 2 NO_BPF
  SOURCES tools/componentizer/whole_kernel/split.cpp)
tool(koperation-ids OPT 2 NO_LLVM
  SOURCES tools/aot/koperation_ids.c)
tool(native-functions OPT 2 NO_LLVM
  SOURCES tools/aot/native_functions.c)
tool(native-linkage.so OPT 1 PLUGIN NO_BPF
  SOURCES tools/componentizer/whole_kernel/native_linkage_names.cpp)
tool(native-targets OPT 1 SHARED_BPF
  SOURCES tools/componentizer/whole_kernel/native_targets.cpp)
tool(trusted-component OPT 1 NO_BPF
  SOURCES tools/componentizer/whole_kernel/trusted_component.cpp)
tool(link-units OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/component_link/link_units.cpp)
tool(native-component OPT 1 NO_BPF
  SOURCES tools/componentizer/component_link/native_component.cpp)
tool(native-version OPT 1 NO_BPF
  SOURCES tools/componentizer/component_link/native_version.cpp)
tool(operations-tables OPT 1 NO_BPF
  SOURCES tools/componentizer/operations_tables.cpp)
tool(reserve-entry-slots OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/reserve_entry_slots.cpp)
tool(source-declarations.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs LIBRARIES ${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1
  SOURCES tools/componentizer/native_set/source_declarations.cpp)
tool(source-boundaries.so OPT 1 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/native_set/source_boundaries.cpp)
tool(source-context.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs LIBRARIES ${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1
  SOURCES tools/componentizer/native_set/source_context_effects.cpp)
tool(native-retention.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/native_set/native_retention.cpp)
tool(native-type-witnesses OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/native_type_witnesses.cpp)
tool(native-image-versions OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/native_image_versions.cpp)
tool(native-imports OPT 1 NO_BPF
  SOURCES tools/componentizer/native_set/native_imports.cpp)
tool(native-entry-bodies OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/native_set/native_entry_bodies.cpp)
tool(complete-table-entry-types OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/native_set/complete_table_entry_types.cpp)
tool(native-version-btf OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/native_set/native_version_btf.cpp)
tool(native-context-contracts OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/native_context_contracts.cpp)
tool(native-reference-contracts OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/native_reference_contracts.cpp)
tool(stock-scope-aliases OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/stock_scope_aliases.cpp)
tool(apply-context-flags OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/apply_context_flags.cpp)
tool(native-abi-inventory OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/native_abi_inventory.cpp)
tool(infer-user-contracts OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/infer_user_contracts.cpp)
tool(complete-global-vars OPT 2 SHARED_BPF LIBRARIES dw
  SOURCES tools/componentizer/native_set/append_static_vars.cpp)
tool(finalize-linked-storage OPT 2 SHARED_BPF
  SOURCES tools/componentizer/native_set/finalize_linked_storage.cpp)
tool(append-function-types OPT 1 SHARED_BPF
  SOURCES tools/componentizer/native_set/append_function_types.cpp)
tool(prepare-global-vars OPT 0 SHARED_BPF
  SOURCES tools/componentizer/native_set/prepare_global_vars.cpp)
tool(append-storage-views OPT 0 SHARED_BPF
  SOURCES tools/componentizer/native_set/append_storage_views.cpp)
tool(binding-domains OPT 2 NO_BPF
  SOURCES tools/componentizer/binding_domains.cpp)
tool(inlineasm-retarget OPT 0 NO_BPF
  SOURCES tools/componentizer/../../runtime/tests/fixtures/inlineasm_retarget.cpp)
tool(core-fields OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/migrate/core_fields.cpp)
tool(side-fields OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/migrate/side_fields.cpp)
tool(object-fields OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/migrate/object_fields.cpp)
tool(link-migration OPT 1 NO_BPF
  SOURCES tools/componentizer/migrate/link_migration.cpp)
tool(layout-users.so OPT 1 PLUGIN NO_BPF LIBRARIES ${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1
  SOURCES tools/componentizer/migrate/layout_users.cpp)
tool(layout-types OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/layout_types.cpp tools/componentizer/btf/btf_model.cpp)
tool(static-roots OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/static_roots.cpp tools/componentizer/btf/btf_model.cpp)
tool(owned-components OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/owned_components.cpp tools/componentizer/btf/btf_model.cpp)


file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/sdk.json" CONTENT "{\"libLLVM.so\":\"${LLVM_LIBRARY_DIRS}/libLLVM.so\",\"libclang-cpp.so.18.1\":\"${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1\",\"libclang.so.1\":\"${LLVM_LIBRARY_DIRS}/libclang.so.1\"}")

tool(test-aot-koperation_calls OPT 0 EXCEPTIONS SOURCES tools/aot/koperation_calls.cpp)

tool(entry-bundle-entry-points OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/entry_points.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-export-abi OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/export_abi.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-prepare.so OPT 2 EXCEPTIONS SHARED_BPF PLUGIN OPTIONS -Wl,-z,defs SOURCES tools/componentizer/component_link/elf_prepare.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-image-link OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/image_link.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-field-relocate OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/field_relocate.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-compiled-imports OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/compiled_imports.cpp tools/componentizer/btf/btf_model.cpp)

tool(legacy-split OPT 0 NO_BPF OPTIONS -g -rdynamic -Wl,-z,defs SOURCES tools/componentizer/whole_kernel/split.cpp )

tool(compose-link OPT 0 NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/compose/link.cpp )

tool(legacy-linker OPT 0 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs SOURCES tools/componentizer/component_link/link.cpp tools/componentizer/btf/btf_model.cpp)

tool(legacy-subprograms.so OPT 0 PLUGIN SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs SOURCES tools/componentizer/component_link/subprograms.cpp )

tool(btf-versions OPT 2 SHARED_BPF SOURCES tools/componentizer/btf/btf_versions.cpp tools/componentizer/btf/btf_model.cpp)

tool(version-pass OPT 2 SHARED_BPF SOURCES tools/componentizer/migrate/version_pass.cpp tools/componentizer/btf/btf_model.cpp)

tool(btf-container.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/btf_container_pass.cpp )

tool(btf-types.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/btf_type_pass.cpp )

tool(source-return-types.so OPT 2 PLUGIN NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/source_return_types.cpp )

tool(effect-field-writes OPT 2  SOURCES tools/componentizer/idioms/effect_field_writes.cpp )

tool(semantics OPT 2 NO_BPF OPTIONS -Wall -Wextra -Werror -Wno-unused-parameter -Wl,-z,defs SOURCES tools/componentizer/imports/semantics.cpp )

tool(spin-regions.so OPT 2 PLUGIN SHARED_BPF SOURCES tools/componentizer/imports/spin_regions.cpp )

tool(asm-census OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_file_census.cpp )

tool(asm-module-object OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_module_object.cpp )

tool(asm-lift OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_file_lift.cpp )

tool(x86-lower.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/plan/x86_ir_pass.cpp )

tool(inventory.so OPT 0 PLUGIN NO_BPF SOURCES tools/componentizer/plan/inventory_pass.cpp )

tool(write-type-aliases OPT 2 NO_BPF OPTIONS -fno-exceptions SOURCES tools/componentizer/scope/write_type_aliases.cpp )

tool(read-contracts OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/scope/read_contracts.cpp )

tool(loops OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/scope/loops.cpp )

tool(roundtrip OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/scope/roundtrip.cpp )

tool(legacy-scope-callx OPT 2 NO_BPF SOURCES tools/componentizer/scope/callx.cpp )

tool(legacy-scope-arguments OPT 2 SHARED_BPF SOURCES tools/componentizer/scope/arguments.cpp )

tool(typed-kernel-globals OPT 1 EXCEPTIONS LIBRARIES dw SOURCES tools/componentizer/native_set/typed_kernel_globals.cpp )

tool(koperation-bindings OPT 2 NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/plan/koperation_bindings.cpp )

tool(koperation-btf-id OPT 2 NO_LLVM SHARED_BPF OPTIONS -Wall -Wextra -Werror SOURCES tools/componentizer/plan/koperation_btf_id.c )


tool(entry-points OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/entry_points.cpp )

tool(private-arguments OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/component_link/private_arguments.cpp )


tool(elf-link OPT 2 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/elf_link.cpp tools/componentizer/btf/btf_model.cpp)

tool(elf-prepare.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/elf_prepare.cpp )

tool(legacy-compiled-imports OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/compiled_imports.cpp )

tool(legacy-export-abi OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/export_abi.cpp )

tool(import-readonly-bodies OPT 2 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/import_readonly_bodies.cpp )

tool(legacy-sections.so OPT 0 PLUGIN NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/sections/pass.cpp)

tool(legacy-x86.so OPT 0 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/plan/x86_ir_pass.cpp)

tool(test-abi-abi_debug_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/abi/abi_debug_pass.cpp)

tool(test-binding_domains OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/binding_domains.cpp)

tool(test-btf_container_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/btf_container_pass.cpp)

tool(test-changes-function_spans-plugin OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1"
  SOURCES tools/componentizer/changes/function_spans.cpp)

tool(test-component_link-call_argument_policy OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/call_argument_policy.cpp)

tool(test-component_link-call_cells OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/call_cells.cpp)

tool(test-component_link-context_object OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/context_object.cpp)

tool(test-component_link-elf_link OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/elf_link.cpp tools/componentizer/btf/btf_model.cpp)

tool(test-component_link-elf_prepare-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/component_link/elf_prepare.cpp)

tool(test-component_link-entry_plan OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/entry_plan.cpp)

tool(test-component_link-entry_points OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/entry_points.cpp)

tool(test-component_link-export_abi OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/export_abi.cpp)

tool(test-component_link-field_relocate OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/field_relocate.cpp)

tool(test-component_link-image_link OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/image_link.cpp)

tool(test-component_link-import_readonly_bodies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/import_readonly_bodies.cpp)

tool(test-component_link-module_scope OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/module_scope.cpp)

tool(test-component_link-native_version OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/native_version.cpp)

tool(test-component_link-private_arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/private_arguments.cpp)

tool(test-component_link-task_routes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/task_routes.cpp)

tool(test-component_link-test_atomic_rcu_regions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_atomic_rcu_regions.cpp)

tool(test-component_link-test_callback_relocations OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_callback_relocations.cpp)

tool(test-component_link-test_compiler_functions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_compiler_functions.cpp)

tool(test-component_link-test_compiler_rcu_scopes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_compiler_rcu_scopes.cpp)

tool(test-component_link-test_field_relocate OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_field_relocate.cpp)

tool(test-component_link-test_finite_data_result_fixture OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_finite_data_result_fixture.cpp)

tool(test-component_link-test_native_entry_context OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_native_entry_context.cpp)

tool(test-component_link-test_native_entry_pointees OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_native_entry_pointees.cpp)

tool(test-component_link-test_native_entry_slots OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_native_entry_slots.cpp)

tool(test-component_link-test_opaque_identity OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_opaque_identity.cpp)

tool(test-component_link-test_pointer_graph_fixture OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_pointer_graph_fixture.cpp)

tool(test-component_link-test_pointer_graph_runner OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_pointer_graph_runner.cpp)

tool(test-component_link-test_pointer_write_paths OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_pointer_write_paths.cpp)

tool(test-component_link-test_symbol_result_fixture OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_symbol_result_fixture.cpp)

tool(test-component_link-test_undefined_operand OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/test_undefined_operand.cpp)

tool(test-component_link-version_object OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/component_link/version_object.cpp)

tool(test-compose-link OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/compose/link.cpp)

tool(test-discovery-operations_owners OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/discovery/operations_owners.cpp)

tool(test-idioms-assembly_calls OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/assembly_calls.cpp)

tool(test-idioms-census-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/census.cpp)

tool(test-idioms-constant_pointer_offsets-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/constant_pointer_offsets.cpp)

tool(test-idioms-constant_scalar_switches-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/constant_scalar_switches.cpp)

tool(test-idioms-constant_table_loads-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/constant_table_loads.cpp)

tool(test-idioms-coupled_bounds-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/coupled_bounds.cpp)

tool(test-idioms-field_census OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/field_census.cpp)

tool(test-idioms-guarded_integer_roundtrips-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/guarded_integer_roundtrips.cpp)

tool(test-idioms-hardware_fences-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/hardware_fences.cpp)

tool(test-idioms-inline_owners-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/inline_owners.cpp)

tool(test-idioms-inlined_bodies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/inlined_bodies.cpp)

tool(test-idioms-linker_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/linker_storage.cpp)

tool(test-idioms-local_layouts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/local_layouts.cpp)

tool(test-idioms-memory_loops-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/memory_loops.cpp)

tool(test-idioms-partition OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/partition.cpp)

tool(test-idioms-pointer_identities-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/pointer_identities.cpp)

tool(test-idioms-pointer_induction-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/pointer_induction.cpp)

tool(test-idioms-pointer_low_bits-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/pointer_low_bits.cpp)

tool(test-idioms-pointer_observations-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/pointer_observations.cpp)

tool(test-idioms-private_global_facts-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/private_global_facts.cpp)

tool(test-idioms-private_scalar_ranges-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/private_scalar_ranges.cpp)

tool(test-idioms-rounded_indices-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/rounded_indices.cpp)

tool(test-idioms-scaled_nonzero_guards-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/scaled_nonzero_guards.cpp)

tool(test-idioms-shared_scalar_calls-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/shared_scalar_calls.cpp)

tool(test-idioms-stack_record_choices-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/stack_record_choices.cpp)

tool(test-idioms-structure-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/structure.cpp)

tool(test-idioms-test_closed_image_nonnull OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_closed_image_nonnull.cpp)

tool(test-idioms-test_finite_recursion_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/test_finite_recursion_pass.cpp)

tool(test-idioms-test_finite_symbol_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_finite_symbol_results.cpp)

tool(test-idioms-test_forwarded_cursor_reads OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_forwarded_cursor_reads.cpp)

tool(test-idioms-test_frame_addresses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_frame_addresses.cpp)

tool(test-idioms-test_generated_field_hints OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_generated_field_hints.cpp)

tool(test-idioms-test_header_loop_exits OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_header_loop_exits.cpp)

tool(test-idioms-test_image_field_construction OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_field_construction.cpp)

tool(test-idioms-test_image_global_pointer_cells OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_global_pointer_cells.cpp)

tool(test-idioms-test_image_integer_bounds OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_integer_bounds.cpp)

tool(test-idioms-test_image_nonnull_arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_nonnull_arguments.cpp)

tool(test-idioms-test_image_nonnull_assembly OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_nonnull_assembly.cpp)

tool(test-idioms-test_image_nonnull_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_image_nonnull_contracts.cpp)

tool(test-idioms-test_indexed_object_arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_indexed_object_arguments.cpp)

tool(test-idioms-test_joined_writer_offsets OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_joined_writer_offsets.cpp)

tool(test-idioms-test_loaded_address_offsets OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_loaded_address_offsets.cpp)

tool(test-idioms-test_loaded_induction_fields OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_loaded_induction_fields.cpp)

tool(test-idioms-test_local_pointer_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_local_pointer_storage.cpp)

tool(test-idioms-test_local_write_footprints OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_local_write_footprints.cpp)

tool(test-idioms-test_narrow_atomic_bits OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_narrow_atomic_bits.cpp)

tool(test-idioms-test_object_writes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_object_writes.cpp)

tool(test-idioms-test_percpu_arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_arguments.cpp)

tool(test-idioms-test_percpu_current_offset OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_current_offset.cpp)

tool(test-idioms-test_percpu_effects OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_effects.cpp)

tool(test-idioms-test_percpu_local_bits OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_local_bits.cpp)

tool(test-idioms-test_percpu_local_effects OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_local_effects.cpp)

tool(test-idioms-test_percpu_selection OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_percpu_selection.cpp)

tool(test-idioms-test_private_encoded_slots OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_private_encoded_slots.cpp)

tool(test-idioms-test_private_pointer_spills OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_private_pointer_spills.cpp)

tool(test-idioms-test_readonly_argument_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_readonly_argument_contracts.cpp)

tool(test-idioms-test_recovered_record_writers OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_recovered_record_writers.cpp)

tool(test-idioms-test_required_object_arguments OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_required_object_arguments.cpp)

tool(test-idioms-test_returned_field_postconditions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_returned_field_postconditions.cpp)

tool(test-idioms-test_saved_read_cursors OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_saved_read_cursors.cpp)

tool(test-idioms-test_scalar_data_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_scalar_data_results.cpp)

tool(test-idioms-test_scalar_store_authority_widths OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_scalar_store_authority_widths.cpp)

tool(test-idioms-test_scalar_write_region OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_scalar_write_region.cpp)

tool(test-idioms-test_source_array_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_array_storage.cpp)

tool(test-idioms-test_source_assembly_value_effects OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_assembly_value_effects.cpp)

tool(test-idioms-test_source_call_field_writes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_call_field_writes.cpp)

tool(test-idioms-test_source_callable_abi_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/test_source_callable_abi_pass.cpp)

tool(test-idioms-test_source_field_cell_forwarding OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_field_cell_forwarding.cpp)

tool(test-idioms-test_source_initializer_witnesses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_initializer_witnesses.cpp)

tool(test-idioms-test_source_integer_bounds OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_integer_bounds.cpp)

tool(test-idioms-test_source_memory_effects OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_memory_effects.cpp)

tool(test-idioms-test_source_pointer_words OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_pointer_words.cpp)

tool(test-idioms-test_source_private_object OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_private_object.cpp)

tool(test-idioms-test_source_stored_integer_bounds OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_source_stored_integer_bounds.cpp)

tool(test-idioms-test_typed_memory_fields OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_typed_memory_fields.cpp)

tool(test-idioms-test_typed_scalar_store_widths OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_typed_scalar_store_widths.cpp)

tool(test-idioms-test_union_representation_writes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_union_representation_writes.cpp)

tool(test-idioms-test_wide_divide OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_wide_divide.cpp)

tool(test-idioms-test_wide_product_path OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/test_wide_product_path.cpp)

tool(test-idioms-typed_cpu_store_widths OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/typed_cpu_store_widths.cpp)

tool(test-idioms-user_pointer_clamp-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/user_pointer_clamp.cpp)

tool(test-idioms-views OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/idioms/views.cpp)

tool(test-idioms-wait_effects-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/wait_effects.cpp)

tool(test-idioms-wait_liveness-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/wait_liveness.cpp)

tool(test-idioms-wide_integer-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/idioms/wide_integer.cpp)

tool(test-imports-entry_context-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/imports/entry_context.cpp)

tool(test-imports-semantics OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/imports/semantics.cpp)

tool(test-imports-spin_regions-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/imports/spin_regions.cpp)

tool(test-imports-subprograms-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/imports/subprograms.cpp)

tool(test-migrate-epoch_metadata OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/epoch_metadata.cpp)

tool(test-migrate-layout_types OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/layout_types.cpp tools/componentizer/btf/btf_model.cpp)

tool(test-migrate-link_migration OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/link_migration.cpp)

tool(test-migrate-native_epoch OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/native_epoch.cpp)

tool(test-migrate-nominal_population OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/nominal_population.cpp)

tool(test-migrate-object_fields OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/object_fields.cpp)

tool(test-migrate-owned_components OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/owned_components.cpp tools/componentizer/btf/btf_model.cpp)

tool(test-migrate-side_fields OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/side_fields.cpp)

tool(test-migrate-source_population-plugin OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1"
  SOURCES tools/componentizer/migrate/source_population.cpp)

tool(test-migrate-static_population OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/static_population.cpp)

tool(test-migrate-static_roots OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/static_roots.cpp tools/componentizer/btf/btf_model.cpp)

tool(test-migrate-typed_migration OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/migrate/typed_migration.cpp tools/componentizer/btf/btf_model.cpp)

tool(test-native_set-append_function_types OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/append_function_types.cpp)

tool(test-native_set-append_variable_types OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/append_variable_types.cpp)

tool(test-native_set-apply_context_flags OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/apply_context_flags.cpp)

tool(test-native_set-call_cost OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/call_cost.cpp)

tool(test-native_set-complete_table_entry_types OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/complete_table_entry_types.cpp)

tool(test-native_set-encoded_value_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/encoded_value_driver.cpp)

tool(test-native_set-export_body_abi OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/export_body_abi.cpp)

tool(test-native_set-export_data_descriptions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/export_data_descriptions.cpp)

tool(test-native_set-export_retained_code OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/export_retained_code.cpp)

tool(test-native_set-export_scalar_loads OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/export_scalar_loads.cpp)

tool(test-native_set-finalize_linked_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/finalize_linked_storage.cpp)

tool(test-native_set-flexible_native_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/flexible_native_driver.cpp)

tool(test-native_set-function_static_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/function_static_driver.cpp)

tool(test-native_set-infer_user_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/infer_user_contracts.cpp)

tool(test-native_set-kernel_symbol_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/kernel_symbol_driver.cpp)

tool(test-native_set-local_initializer_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/local_initializer_driver.cpp)

tool(test-native_set-merge_provider_exports OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/merge_provider_exports.cpp)

tool(test-native_set-named_alias_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/named_alias_driver.cpp)

tool(test-native_set-native_abi_inventory OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_abi_inventory.cpp)

tool(test-native_set-native_context_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_context_contracts.cpp)

tool(test-native_set-native_entry_bodies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_entry_bodies.cpp)

tool(test-native_set-native_image_versions OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_image_versions.cpp)

tool(test-native_set-native_imports OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_imports.cpp)

tool(test-native_set-native_reference_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_reference_contracts.cpp)

tool(test-native_set-native_source_names OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_source_names.cpp)

tool(test-native_set-native_type_witnesses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_type_witnesses.cpp)

tool(test-native_set-native_version_btf OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_version_btf.cpp)

tool(test-native_set-native_version_names OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_version_names.cpp)

tool(test-native_set-record_adapters OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/record_adapters.cpp)

tool(test-native_set-register_boundary OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/register_boundary.cpp)

tool(test-native_set-reserve_entry_slots OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/reserve_entry_slots.cpp)

tool(test-native_set-runtime_constant_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/runtime_constant_driver.cpp)

tool(test-native_set-select_compiler_catalog OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/select_compiler_catalog.cpp)

tool(test-native_set-source_context_effects-plugin OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1"
  SOURCES tools/componentizer/native_set/source_context_effects.cpp)

tool(test-native_set-stock_scope_aliases OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/stock_scope_aliases.cpp)

tool(test-native_set-storage_array_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/storage_array_driver.cpp)

tool(test-native_set-test_aggregate_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_aggregate_storage.cpp)

tool(test-native_set-test_anchored_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_anchored_storage.cpp)

tool(test-native_set-test_anonymous_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_anonymous_storage.cpp)

tool(test-native_set-test_append_static_vars OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_append_static_vars.cpp)

tool(test-native_set-test_bitfield_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_bitfield_storage.cpp)

tool(test-native_set-test_bound_object_consumers OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_bound_object_consumers.cpp)

tool(test-native_set-test_call_declarations OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_call_declarations.cpp)

tool(test-native_set-test_call_sites OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_call_sites.cpp)

tool(test-native_set-test_call_witness OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_call_witness.cpp)

tool(test-native_set-test_constant_formals OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_constant_formals.cpp)

tool(test-native_set-test_constant_local_initializers OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_constant_local_initializers.cpp)

tool(test-native_set-test_cpu_storage_calls OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_cpu_storage_calls.cpp)

tool(test-native_set-test_discarded_addressability OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_discarded_addressability.cpp)

tool(test-native_set-test_finalize_btf OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_finalize_btf.cpp)

tool(test-native_set-test_flexible_kernel_uses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_flexible_kernel_uses.cpp)

tool(test-native_set-test_flexible_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_flexible_storage.cpp)

tool(test-native_set-test_forward_enum_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_forward_enum_storage.cpp)

tool(test-native_set-test_fresh_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_fresh_storage.cpp)

tool(test-native_set-test_function_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_function_storage.cpp)

tool(test-native_set-test_global_identities OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_global_identities.cpp)

tool(test-native_set-test_global_storage_views OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_global_storage_views.cpp)

tool(test-native_set-test_graph_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_graph_storage.cpp)

tool(test-native_set-test_inert_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_inert_storage.cpp)

tool(test-native_set-test_integer_record_kvm OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_integer_record_kvm.cpp)

tool(test-native_set-test_integer_record_result OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_integer_record_result.cpp)

tool(test-native_set-test_kernel_symbol_addresses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_kernel_symbol_addresses.cpp)

tool(test-native_set-test_memory_effects OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_memory_effects.cpp)

tool(test-native_set-test_mixed_storage_calls OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_mixed_storage_calls.cpp)

tool(test-native_set-test_native_entry_convention OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_native_entry_convention.cpp)

tool(test-native_set-test_native_enum_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_native_enum_storage.cpp)

tool(test-native_set-test_native_pool_input OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_native_pool_input.cpp)

tool(test-native_set-test_refresh_internal_unit OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_refresh_internal_unit.cpp)

tool(test-native_set-test_retained_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_retained_storage.cpp)

tool(test-native_set-test_scalar_storage_expression OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_scalar_storage_expression.cpp)

tool(test-native_set-test_static_storage_vars OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_static_storage_vars.cpp)

tool(test-native_set-test_unsized_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_unsized_storage.cpp)

tool(test-native_set-test_void_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/test_void_storage.cpp)

tool(test-native_set-timed_loop OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/native_set/timed_loop.cpp)

tool(test-operations_tables OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/operations_tables.cpp)

tool(test-plan-asm_file_batch OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/asm_file_batch.cpp)

tool(test-plan-asm_file_census OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/asm_file_census.cpp)

tool(test-plan-asm_module_object OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/asm_module_object.cpp)

tool(test-plan-call_abi_audit OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/call_abi_audit.cpp)

tool(test-plan-dead_stackframes-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/plan/dead_stackframes.cpp)

tool(test-plan-inventory_pass-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/plan/inventory_pass.cpp)

tool(test-plan-koperation_bindings OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/koperation_bindings.cpp)

tool(test-plan-mincut OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/mincut.cpp)

tool(test-plan-ops_bindings OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/ops_bindings.cpp)

tool(test-plan-ops_constructor OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/ops_constructor.cpp)

tool(test-plan-ops_projection OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/ops_projection.cpp)

tool(test-plan-pointer_tag_inventory OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/pointer_tag_inventory.cpp)

tool(test-plan-table_output_slots OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/table_output_slots.cpp)

tool(test-plan-table_parameter_flow OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/table_parameter_flow.cpp)

tool(test-plan-table_return_uses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/table_return_uses.cpp)

tool(test-plan-test_asm_runtime_sites OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/test_asm_runtime_sites.cpp)

tool(test-plan-test_narrow_offsets_fixture-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/plan/test_narrow_offsets_fixture.cpp)

tool(test-plan-test_ops_bindings OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/plan/test_ops_bindings.cpp)

tool(test-scope-callx OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/callx.cpp)

tool(test-scope-read_contracts OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/read_contracts.cpp)

tool(test-scope-read_uses OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/read_uses.cpp)

tool(test-scope-roundtrip OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/roundtrip.cpp)

tool(test-scope-test_callx OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/test_callx.cpp)

tool(test-scope-test_callx_kvm OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/scope/test_callx_kvm.cpp)

tool(test-source_return_types-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/source_return_types.cpp)

tool(test-tests-frames-driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/frames/driver.cpp)

tool(test-tests-native_abi-aggregate_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/aggregate_driver.cpp)

tool(test-tests-native_abi-count_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/count_driver.cpp)

tool(test-tests-native_abi-driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/driver.cpp)

tool(test-tests-native_abi-native_record_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/native_record_driver.cpp)

tool(test-tests-native_abi-pointer_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/pointer_driver.cpp)

tool(test-tests-native_abi-record_pointer_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/record_pointer_driver.cpp)

tool(test-tests-native_abi-record_result_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/record_result_driver.cpp)

tool(test-tests-native_abi-scalar_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/scalar_driver.cpp)

tool(test-tests-native_abi-stack_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/stack_driver.cpp)

tool(test-tests-native_abi-stack_link_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/native_abi/stack_link_driver.cpp)

tool(test-tests-percpu-driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/percpu/driver.cpp)

tool(test-tests-test_btf_array_layout OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/test_btf_array_layout.cpp)

tool(test-tests-test_btf_storage_arrays OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/test_btf_storage_arrays.cpp)

tool(test-tests-test_btf_storage_tails OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/test_btf_storage_tails.cpp)

tool(test-tests-test_stored_pointer_arrays OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/test_stored_pointer_arrays.cpp)

tool(test-tests-type_authority-driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/tests/type_authority/driver.cpp)

tool(test-whole_kernel-batch_load OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/batch_load.cpp)

tool(test-whole_kernel-bit_count_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/bit_count_driver.cpp)

tool(test-whole_kernel-component_rebuild_inventory OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/component_rebuild_inventory.cpp)

tool(test-whole_kernel-extern_use_audit OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/extern_use_audit.cpp)

tool(test-whole_kernel-frame_probe_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/frame_probe_driver.cpp)

tool(test-whole_kernel-global_ref_audit OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/global_ref_audit.cpp)

tool(test-whole_kernel-native_call_clobber_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/native_call_clobber_driver.cpp)

tool(test-whole_kernel-native_record_extent_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/native_record_extent_driver.cpp)

tool(test-whole_kernel-native_targets OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/native_targets.cpp)

tool(test-whole_kernel-native_va_list_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/native_va_list_driver.cpp)

tool(test-whole_kernel-native_varargs_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/native_varargs_driver.cpp)

tool(test-whole_kernel-result_codec OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/result_codec.cpp)

tool(test-whole_kernel-scalar_writer_test_driver OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/scalar_writer_test_driver.cpp)

tool(test-whole_kernel-subprograms-plugin OPT 0 EXCEPTIONS PLUGIN
  SOURCES tools/componentizer/whole_kernel/subprograms.cpp)

tool(test-whole_kernel-test_code_dependencies OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_code_dependencies.cpp)

tool(test-whole_kernel-test_native_context_alignment OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_native_context_alignment.cpp)

tool(test-whole_kernel-test_native_scalar_results OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_native_scalar_results.cpp)

tool(test-whole_kernel-test_native_storage_inputs OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_native_storage_inputs.cpp)

tool(test-whole_kernel-test_native_storage_members OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_native_storage_members.cpp)

tool(test-whole_kernel-test_program_storage OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_program_storage.cpp)

tool(test-whole_kernel-test_verifier_successes OPT 0 EXCEPTIONS
  SOURCES tools/componentizer/whole_kernel/test_verifier_successes.cpp)


tool(typed-memory-prepare OPT 1 SOURCES tests/typed-kernel-memory/prepare.cpp)
tool(typed-memory-control OPT 2 NO_LLVM STATIC SOURCES tests/typed-kernel-memory/control.cpp)
tool(typed-memory-current-task OPT 2 NO_LLVM STATIC SOURCES tests/typed-kernel-memory/current_task.cpp)
tool(typed-pointer-control OPT 2 NO_LLVM STATIC SOURCES tests/typed-pointer-stores/control.cpp)
add_library(field-authority-objects OBJECT EXCLUDE_FROM_ALL
  "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority.c"
  "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority_load.c")
set_target_properties(field-authority-objects PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON C_EXTENSIONS OFF)
target_compile_options(field-authority-objects PRIVATE -O2)
target_include_directories(field-authority-objects PRIVATE "${KERNEL_SOURCE}/tools/lib"
  "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/tools/include/uapi")
target_sources(typed-pointer-control PRIVATE $<TARGET_OBJECTS:field-authority-objects>)

add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/field-authority.o"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${CMAKE_BINARY_DIR}/CMakeFiles/field-authority-objects.dir/source/tools/componentizer/idioms/field_authority.c.o" "${CMAKE_BINARY_DIR}/bin/field-authority.o"
  DEPENDS field-authority-objects "${CMAKE_BINARY_DIR}/CMakeFiles/field-authority-objects.dir/source/tools/componentizer/idioms/field_authority.c.o" VERBATIM)
add_custom_target(field-authority.o DEPENDS "${CMAKE_BINARY_DIR}/bin/field-authority.o")

add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/field-authority-load.o"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${CMAKE_BINARY_DIR}/CMakeFiles/field-authority-objects.dir/source/tools/componentizer/idioms/field_authority_load.c.o" "${CMAKE_BINARY_DIR}/bin/field-authority-load.o"
  DEPENDS field-authority-objects "${CMAKE_BINARY_DIR}/CMakeFiles/field-authority-objects.dir/source/tools/componentizer/idioms/field_authority_load.c.o" VERBATIM)
add_custom_target(field-authority-load.o DEPENDS "${CMAKE_BINARY_DIR}/bin/field-authority-load.o")

find_program(AWK awk REQUIRED)
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/inat-tables.c"
  COMMAND sh -c "exec '${AWK}' -f '${KERNEL_SOURCE}/tools/arch/x86/tools/gen-insn-attr-x86.awk' '${KERNEL_SOURCE}/tools/arch/x86/lib/x86-opcode-map.txt' > '${CMAKE_BINARY_DIR}/inat-tables.c'"
  DEPENDS "${KERNEL_SOURCE}/tools/arch/x86/tools/gen-insn-attr-x86.awk"
          "${KERNEL_SOURCE}/tools/arch/x86/lib/x86-opcode-map.txt" VERBATIM)
add_custom_target(x86-inat DEPENDS "${CMAKE_BINARY_DIR}/inat-tables.c")
tool(x86-decoder.so OPT 2 PLUGIN NO_LLVM NO_BPF SOURCES tools/aot/x86_length.c)
set_property(TARGET x86-decoder.so PROPERTY C_EXTENSIONS ON)
target_sources(x86-decoder.so PRIVATE "${KERNEL_SOURCE}/tools/arch/x86/lib/insn.c" "${KERNEL_SOURCE}/tools/arch/x86/lib/inat.c")
target_include_directories(x86-decoder.so PRIVATE "${KERNEL_SOURCE}/tools/arch/x86/include" "${CMAKE_BINARY_DIR}")
add_dependencies(x86-decoder.so x86-inat)

include(ExternalProject)
set(pahole_patch_contents "")
foreach(name pahole-static-storage.patch pahole-native-abi.patch pahole-linkage-name.patch)
  file(READ "${PROJECT_ROOT}/tools/componentizer/native_set/${name}" contents)
  string(APPEND pahole_patch_contents "${contents}")
endforeach()
string(SHA256 pahole_patch_key "${pahole_patch_contents}")
ExternalProject_Add(pahole
  PREFIX "${CMAKE_BINARY_DIR}/pahole-${pahole_patch_key}"
  GIT_REPOSITORY https://github.com/acmel/dwarves.git GIT_TAG v1.31 GIT_SHALLOW TRUE
  PATCH_COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-static-storage.patch"
    COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-native-abi.patch"
    COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-linkage-name.patch"
  CMAKE_ARGS -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF
  BUILD_COMMAND "${CMAKE_COMMAND}" --build <BINARY_DIR> --target pahole
  INSTALL_COMMAND "${CMAKE_COMMAND}" -E copy_if_different <BINARY_DIR>/pahole "${CMAKE_BINARY_DIR}/bin/pahole"
  BUILD_BYPRODUCTS "${CMAKE_BINARY_DIR}/bin/pahole"
  EXCLUDE_FROM_ALL TRUE)

file(READ "${PROJECT_ROOT}/tools/componentizer/component_link/test_pointer_graph_fixture.cpp" graph_source_text)
string(REGEX REPLACE "}[\r\n ]*$" "  return 0;\n}\n" graph_source_text "${graph_source_text}")
set(graph_source "${TOOL_SOURCE}/tools/componentizer/component_link/graph_fixture_main.cpp")
file(CONFIGURE OUTPUT "${graph_source}" CONTENT "${graph_source_text}" @ONLY)
add_library(graph-fixture-object OBJECT EXCLUDE_FROM_ALL "${graph_source}")
target_include_directories(graph-fixture-object SYSTEM PRIVATE ${LLVM_INCLUDE_DIRS})
target_compile_options(graph-fixture-object PRIVATE -O1 -fno-exceptions -funwind-tables)
target_compile_definitions(graph-fixture-object PRIVATE ${LLVM_DEFINITIONS} main=graphFixtureMain)
tool(symbol-fixture OPT 1 NO_BPF SOURCES tools/componentizer/component_link/test_symbol_result_fixture.cpp)
target_sources(symbol-fixture PRIVATE $<TARGET_OBJECTS:graph-fixture-object>)
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/graph-fixture.o"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different $<TARGET_OBJECTS:graph-fixture-object> "${CMAKE_BINARY_DIR}/bin/graph-fixture.o"
  DEPENDS graph-fixture-object VERBATIM)
add_custom_target(graph-fixture.o DEPENDS "${CMAKE_BINARY_DIR}/bin/graph-fixture.o")
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/graph-fixture-source"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${graph_source}" "${CMAKE_BINARY_DIR}/bin/graph-fixture-source"
  DEPENDS "${graph_source}" VERBATIM)
add_custom_target(graph-fixture-source DEPENDS "${CMAKE_BINARY_DIR}/bin/graph-fixture-source")

tool(kernel-symbol-fixture OPT 0 SHARED_BPF SOURCES tools/componentizer/native_set/test_kernel_symbol_addresses.cpp)

get_property(toolchain_tools GLOBAL PROPERTY EBPFOS_TOOLCHAIN_TARGETS)
add_custom_target(toolchain ALL DEPENDS bpf-codegen pahole ${toolchain_tools})
