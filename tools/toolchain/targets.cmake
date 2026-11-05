# Host tools share LLVM's installed SDK and the pinned kernel's libbpf.
# Per-target options retain the existing production and test recipes.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
find_program(KERNEL_MAKE make REQUIRED)
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/libbpf")
file(GLOB libbpf_sources "${PROJECT_ROOT}/kernel/tools/lib/bpf/*.[ch]"
                           "${PROJECT_ROOT}/kernel/tools/lib/bpf/*.map")
set(exported_headers)
foreach(header linux/bpf.h linux/byteorder/big_endian.h linux/byteorder/little_endian.h)
  set(output "${CMAKE_BINARY_DIR}/uapi/${header}")
  get_filename_component(parent "${output}" DIRECTORY)
  add_custom_command(OUTPUT "${output}"
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${parent}"
    COMMAND sh "${PROJECT_ROOT}/kernel/scripts/headers_install.sh"
            "${PROJECT_ROOT}/kernel/include/uapi/${header}" "${output}"
    WORKING_DIRECTORY "${PROJECT_ROOT}/kernel"
    DEPENDS "${PROJECT_ROOT}/kernel/include/uapi/${header}"
            "${PROJECT_ROOT}/kernel/scripts/headers_install.sh" VERBATIM)
  list(APPEND exported_headers "${output}")
endforeach()
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/libbpf/libbpf.a"
  COMMAND "${KERNEL_MAKE}" -s -C "${PROJECT_ROOT}/kernel/tools/lib/bpf"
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
  "${PROJECT_ROOT}/runtime/tests/fixtures/*.cpp" "${PROJECT_ROOT}/runtime/tests/fixtures/*.h")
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
  target_include_directories("${name}" PRIVATE "${PROJECT_ROOT}/kernel/tools/lib"
    "${CMAKE_BINARY_DIR}/uapi" "${PROJECT_ROOT}/kernel/tools/include" "${PROJECT_ROOT}/kernel/tools/include/uapi" ${T_INCLUDES})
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
tool(test-plan-asm_file_batch-plugin-EBPFOS_ASM_BATCH_PLUGIN OPT 0 EXCEPTIONS PLUGIN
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

add_custom_target(toolchain ALL DEPENDS bpf-codegen source-control.so stack-records.so sections.so clamp.so fences.so kop-bindings.so assembly.so memory.so bounds.so cttz.so types.so kernel-globals.so abi.so subprograms.so returns.so induction.so loop-counts.so offsets.so scaled.so rounded.so identities.so roundtrips.so tables.so scalar-switches.so wide-integers.so asm-files.so units driver source-reader field-tool scope-callx scope-arguments loader result-codec compiled-calls linker function-sections.so aot-source-declarations.so namespace-private-bodies census-unit constant-names split koperation-ids native-functions native-linkage.so native-targets trusted-component link-units native-component native-version operations-tables reserve-entry-slots source-declarations.so source-boundaries.so source-context.so native-retention.so native-type-witnesses native-image-versions native-imports native-entry-bodies complete-table-entry-types native-version-btf native-context-contracts native-reference-contracts stock-scope-aliases apply-context-flags native-abi-inventory infer-user-contracts complete-global-vars finalize-linked-storage append-function-types prepare-global-vars append-storage-views binding-domains inlineasm-retarget core-fields side-fields object-fields link-migration layout-users.so layout-types static-roots owned-components)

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
