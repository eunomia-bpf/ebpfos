set(CLANG_CPP_LIBRARY "${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1" CACHE FILEPATH "Clang C++ library used by frontend plugins")
set(KERNEL_SOURCE "${PROJECT_ROOT}/kernel" CACHE PATH "Pinned kernel source used by host tools")
# Host tools share LLVM's installed SDK and the pinned kernel's libbpf.
# Per-target options retain the existing production and test recipes.
set(CMAKE_RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
set(CMAKE_LIBRARY_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin")
find_program(KERNEL_MAKE make REQUIRED)
file(MAKE_DIRECTORY "${CMAKE_BINARY_DIR}/libbpf" "${CMAKE_BINARY_DIR}/bin")
add_executable(uapi-unifdef EXCLUDE_FROM_ALL "${KERNEL_SOURCE}/scripts/unifdef.c")
set_target_properties(uapi-unifdef PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/scripts" OUTPUT_NAME unifdef)
set(exported_headers)
foreach(header linux/bpf.h linux/byteorder/big_endian.h linux/byteorder/little_endian.h)
  set(output "${CMAKE_BINARY_DIR}/uapi/${header}")
  get_filename_component(parent "${output}" DIRECTORY)
  add_custom_command(OUTPUT "${output}"
    COMMAND "${CMAKE_COMMAND}" -E make_directory "${parent}"
    COMMAND sh "${KERNEL_SOURCE}/scripts/headers_install.sh"
            "${KERNEL_SOURCE}/include/uapi/${header}" "${output}"
    WORKING_DIRECTORY "${CMAKE_BINARY_DIR}"
    DEPENDS uapi-unifdef "${KERNEL_SOURCE}/include/uapi/${header}"
            "${KERNEL_SOURCE}/scripts/headers_install.sh" VERBATIM)
  list(APPEND exported_headers "${output}")
endforeach()
# Keep the test/plugin PIC recipe and the upstream native-tool recipe distinct.
# The upstream Makefile owns dependency discovery and incremental compilation.
foreach(variant libbpf libbpf-native)
  set(directory "${CMAKE_BINARY_DIR}/${variant}")
  file(MAKE_DIRECTORY "${directory}")
  if(INPUT_LIBBPF_ARCHIVE)
    configure_file("${INPUT_LIBBPF_ARCHIVE}" "${directory}/libbpf.a" COPYONLY)
    add_custom_target(${variant} DEPENDS "${directory}/libbpf.a")
  else()
    set(flags)
    if(variant STREQUAL "libbpf")
      set(flags "EXTRA_CFLAGS=-fPIC -I${CMAKE_BINARY_DIR}/uapi")
    endif()
    add_custom_target(${variant}
      COMMAND "${KERNEL_MAKE}" -s -C "${KERNEL_SOURCE}/tools/lib/bpf"
              "OUTPUT=${directory}/" ${flags} "${directory}/libbpf.a"
      BYPRODUCTS "${directory}/libbpf.a" VERBATIM)
  endif()
endforeach()
add_custom_target(uapi DEPENDS ${exported_headers})
add_dependencies(libbpf uapi)
# CMake captures source contents before Ninja sees them. configure_file only
# changes a captured file when its bytes change, including restored timestamps.
set(TOOL_SOURCE "${CMAKE_BINARY_DIR}/source")
file(GLOB_RECURSE tool_inputs CONFIGURE_DEPENDS
  "${PROJECT_ROOT}/tools/*.cpp" "${PROJECT_ROOT}/tools/*.h" "${PROJECT_ROOT}/tools/*.c"
  "${PROJECT_ROOT}/tools/*.inc" "${PROJECT_ROOT}/tools/*.def"
  "${PROJECT_ROOT}/runtime/*.cpp" "${PROJECT_ROOT}/runtime/*.h" "${PROJECT_ROOT}/runtime/*.c"
  "${PROJECT_ROOT}/runtime/*.inc" "${PROJECT_ROOT}/runtime/*.def"
  "${PROJECT_ROOT}/tests/*.cpp" "${PROJECT_ROOT}/tests/*.h" "${PROJECT_ROOT}/tests/*.c")
foreach(input IN LISTS tool_inputs)
  file(RELATIVE_PATH relative "${PROJECT_ROOT}" "${input}")
  configure_file("${input}" "${TOOL_SOURCE}/${relative}" COPYONLY)
endforeach()
file(CREATE_LINK "${KERNEL_SOURCE}" "${TOOL_SOURCE}/kernel" SYMBOLIC)
include("${CMAKE_CURRENT_LIST_DIR}/tool.cmake")

# Existing host-test recipes retain O0 and exceptions.
foreach(source IN ITEMS
  tools/aot/census_unit.cpp
  tools/aot/constant_names.cpp
  tools/aot/source_imports.cpp
  tools/componentizer/btf/binding_points.cpp
  tools/componentizer/component_link/compiled_imports.cpp
  tools/componentizer/component_link/link_units.cpp
  tools/componentizer/component_link/native_component.cpp
  tools/componentizer/idioms/effect_field_writes.cpp
  tools/componentizer/idioms/field_write_table.cpp
  tools/componentizer/idioms/test_container_vocabulary.cpp
  tools/componentizer/idioms/test_image_integer_contracts.cpp
  tools/componentizer/idioms/test_incoming_address_copies.cpp
  tools/componentizer/idioms/test_mutable_address_copies.cpp
  tools/componentizer/idioms/test_user_address_values.cpp
  tools/componentizer/idioms/write_contract.cpp
  tools/componentizer/idioms/writer_unit_test.cpp
  tools/componentizer/indirect/test-module-asm.cpp
  tools/componentizer/indirect/test-stack-calls.cpp
  tools/componentizer/migrate/core_fields.cpp
  tools/componentizer/native_set/append_storage_views.cpp
  tools/componentizer/native_set/namespace_private_bodies.cpp
  tools/componentizer/native_set/prepare_global_vars.cpp
  tools/componentizer/native_set/test_array_private_storage.cpp
  tools/componentizer/native_set/test_compiler_imports.cpp
  tools/componentizer/native_set/test_encoded_private_storage.cpp
  tools/componentizer/native_set/test_encoded_storage.cpp
  tools/componentizer/native_set/test_flexible_native_input.cpp
  tools/componentizer/native_set/test_function_static_input.cpp
  tools/componentizer/native_set/test_merged_storage.cpp
  tools/componentizer/native_set/test_source_static_functions.cpp
  tools/componentizer/native_set/typed_kernel_globals.cpp
  tools/componentizer/plan/asm_file_lift.cpp
  tools/componentizer/plan/test_asm_source_direction.cpp
  tools/componentizer/scope/arguments.cpp
  tools/componentizer/scope/loops.cpp
  tools/componentizer/scope/write_type_aliases.cpp
  tools/componentizer/tests/default_scope_entry.cpp
  tools/componentizer/tests/field_native_entry.cpp
  tools/componentizer/tests/owned_native_entry.cpp
  tools/componentizer/whole_kernel/batch_driver.cpp
  tools/componentizer/whole_kernel/batch_units.cpp
  tools/componentizer/whole_kernel/bpf_codegen.cpp
  tools/componentizer/whole_kernel/compiled_calls.cpp
  tools/componentizer/whole_kernel/scalar_test_driver.cpp
  tools/componentizer/whole_kernel/source_ownership.cpp
  tools/componentizer/whole_kernel/split.cpp
  tools/componentizer/whole_kernel/test_global_writes.cpp
  tools/componentizer/whole_kernel/test_null_results.cpp
  tools/componentizer/whole_kernel/test_primitive_readers.cpp
  tools/componentizer/whole_kernel/test_readonly_kernel_results.cpp
  tools/componentizer/whole_kernel/test_record_readers.cpp
  tools/componentizer/whole_kernel/test_scalar_context.cpp
  tools/componentizer/whole_kernel/test_typed_readonly_results.cpp
  tools/componentizer/whole_kernel/trusted_component.cpp
  tools/aot/koperation_calls.cpp
  tools/componentizer/binding_domains.cpp
  tools/componentizer/component_link/call_argument_policy.cpp
  tools/componentizer/component_link/call_cells.cpp
  tools/componentizer/component_link/context_object.cpp
  tools/componentizer/component_link/entry_plan.cpp
  tools/componentizer/component_link/entry_points.cpp
  tools/componentizer/component_link/export_abi.cpp
  tools/componentizer/component_link/field_relocate.cpp
  tools/componentizer/component_link/image_link.cpp
  tools/componentizer/component_link/import_readonly_bodies.cpp
  tools/componentizer/component_link/module_scope.cpp
  tools/componentizer/component_link/native_version.cpp
  tools/componentizer/component_link/private_arguments.cpp
  tools/componentizer/component_link/task_routes.cpp
  tools/componentizer/component_link/test_atomic_rcu_regions.cpp
  tools/componentizer/component_link/test_callback_relocations.cpp
  tools/componentizer/component_link/test_compiler_functions.cpp
  tools/componentizer/component_link/test_compiler_rcu_scopes.cpp
  tools/componentizer/component_link/test_field_relocate.cpp
  tools/componentizer/component_link/test_finite_data_result_fixture.cpp
  tools/componentizer/component_link/test_native_entry_pointees.cpp
  tools/componentizer/component_link/test_native_entry_slots.cpp
  tools/componentizer/component_link/test_opaque_identity.cpp
  tools/componentizer/component_link/test_pointer_graph_fixture.cpp
  tools/componentizer/component_link/test_pointer_graph_runner.cpp
  tools/componentizer/component_link/test_pointer_write_paths.cpp
  tools/componentizer/component_link/test_symbol_result_fixture.cpp
  tools/componentizer/component_link/test_undefined_operand.cpp
  tools/componentizer/component_link/version_object.cpp
  tools/componentizer/compose/link.cpp
  tools/componentizer/discovery/operations_owners.cpp
  tools/componentizer/idioms/assembly_calls.cpp
  tools/componentizer/idioms/field_census.cpp
  tools/componentizer/idioms/inlined_bodies.cpp
  tools/componentizer/idioms/linker_storage.cpp
  tools/componentizer/idioms/local_layouts.cpp
  tools/componentizer/idioms/partition.cpp
  tools/componentizer/idioms/test_closed_image_nonnull.cpp
  tools/componentizer/idioms/test_finite_symbol_results.cpp
  tools/componentizer/idioms/test_forwarded_cursor_reads.cpp
  tools/componentizer/idioms/test_frame_addresses.cpp
  tools/componentizer/idioms/test_generated_field_hints.cpp
  tools/componentizer/idioms/test_header_loop_exits.cpp
  tools/componentizer/idioms/test_image_field_construction.cpp
  tools/componentizer/idioms/test_image_global_pointer_cells.cpp
  tools/componentizer/idioms/test_image_integer_bounds.cpp
  tools/componentizer/idioms/test_image_nonnull_arguments.cpp
  tools/componentizer/idioms/test_image_nonnull_assembly.cpp
  tools/componentizer/idioms/test_image_nonnull_contracts.cpp
  tools/componentizer/idioms/test_indexed_object_arguments.cpp
  tools/componentizer/idioms/test_joined_writer_offsets.cpp
  tools/componentizer/idioms/test_loaded_address_offsets.cpp
  tools/componentizer/idioms/test_loaded_induction_fields.cpp
  tools/componentizer/idioms/test_local_pointer_storage.cpp
  tools/componentizer/idioms/test_local_write_footprints.cpp
  tools/componentizer/idioms/test_narrow_atomic_bits.cpp
  tools/componentizer/idioms/test_object_writes.cpp
  tools/componentizer/idioms/test_percpu_arguments.cpp
  tools/componentizer/idioms/test_percpu_current_offset.cpp
  tools/componentizer/idioms/test_percpu_effects.cpp
  tools/componentizer/idioms/test_percpu_local_bits.cpp
  tools/componentizer/idioms/test_percpu_local_effects.cpp
  tools/componentizer/idioms/test_percpu_selection.cpp
  tools/componentizer/idioms/test_private_encoded_slots.cpp
  tools/componentizer/idioms/test_private_pointer_spills.cpp
  tools/componentizer/idioms/test_readonly_argument_contracts.cpp
  tools/componentizer/idioms/test_recovered_record_writers.cpp
  tools/componentizer/idioms/test_required_object_arguments.cpp
  tools/componentizer/idioms/test_returned_field_postconditions.cpp
  tools/componentizer/idioms/test_saved_read_cursors.cpp
  tools/componentizer/idioms/test_scalar_data_results.cpp
  tools/componentizer/idioms/test_scalar_store_authority_widths.cpp
  tools/componentizer/idioms/test_scalar_write_region.cpp
  tools/componentizer/idioms/test_source_array_storage.cpp
  tools/componentizer/idioms/test_source_assembly_value_effects.cpp
  tools/componentizer/idioms/test_source_call_field_writes.cpp
  tools/componentizer/idioms/test_source_field_cell_forwarding.cpp
  tools/componentizer/idioms/test_source_initializer_witnesses.cpp
  tools/componentizer/idioms/test_source_integer_bounds.cpp
  tools/componentizer/idioms/test_source_memory_effects.cpp
  tools/componentizer/idioms/test_source_pointer_words.cpp
  tools/componentizer/idioms/test_source_private_object.cpp
  tools/componentizer/idioms/test_source_stored_integer_bounds.cpp
  tools/componentizer/idioms/test_typed_memory_fields.cpp
  tools/componentizer/idioms/test_typed_scalar_store_widths.cpp
  tools/componentizer/idioms/test_union_representation_writes.cpp
  tools/componentizer/idioms/test_wide_divide.cpp
  tools/componentizer/idioms/test_wide_product_path.cpp
  tools/componentizer/idioms/typed_cpu_store_widths.cpp
  tools/componentizer/idioms/views.cpp
  tools/componentizer/imports/semantics.cpp
  tools/componentizer/migrate/epoch_metadata.cpp
  tools/componentizer/migrate/link_migration.cpp
  tools/componentizer/migrate/native_epoch.cpp
  tools/componentizer/migrate/nominal_population.cpp
  tools/componentizer/migrate/object_fields.cpp
  tools/componentizer/migrate/side_fields.cpp
  tools/componentizer/migrate/static_population.cpp
  tools/componentizer/native_set/append_function_types.cpp
  tools/componentizer/native_set/append_variable_types.cpp
  tools/componentizer/native_set/apply_context_flags.cpp
  tools/componentizer/native_set/call_cost.cpp
  tools/componentizer/native_set/complete_table_entry_types.cpp
  tools/componentizer/native_set/encoded_value_driver.cpp
  tools/componentizer/native_set/export_body_abi.cpp
  tools/componentizer/native_set/export_data_descriptions.cpp
  tools/componentizer/native_set/export_retained_code.cpp
  tools/componentizer/native_set/export_scalar_loads.cpp
  tools/componentizer/native_set/finalize_linked_storage.cpp
  tools/componentizer/native_set/flexible_native_driver.cpp
  tools/componentizer/native_set/function_static_driver.cpp
  tools/componentizer/native_set/infer_user_contracts.cpp
  tools/componentizer/native_set/kernel_symbol_driver.cpp
  tools/componentizer/native_set/local_initializer_driver.cpp
  tools/componentizer/native_set/merge_provider_exports.cpp
  tools/componentizer/native_set/named_alias_driver.cpp
  tools/componentizer/native_set/native_abi_inventory.cpp
  tools/componentizer/native_set/native_context_contracts.cpp
  tools/componentizer/native_set/native_entry_bodies.cpp
  tools/componentizer/native_set/native_image_versions.cpp
  tools/componentizer/native_set/native_imports.cpp
  tools/componentizer/native_set/native_reference_contracts.cpp
  tools/componentizer/native_set/native_source_names.cpp
  tools/componentizer/native_set/native_type_witnesses.cpp
  tools/componentizer/native_set/native_version_btf.cpp
  tools/componentizer/native_set/native_version_names.cpp
  tools/componentizer/native_set/record_adapters.cpp
  tools/componentizer/native_set/register_boundary.cpp
  tools/componentizer/native_set/reserve_entry_slots.cpp
  tools/componentizer/native_set/runtime_constant_driver.cpp
  tools/componentizer/native_set/select_compiler_catalog.cpp
  tools/componentizer/native_set/stock_scope_aliases.cpp
  tools/componentizer/native_set/storage_array_driver.cpp
  tools/componentizer/native_set/test_aggregate_storage.cpp
  tools/componentizer/native_set/test_anchored_storage.cpp
  tools/componentizer/native_set/test_anonymous_storage.cpp
  tools/componentizer/native_set/test_append_static_vars.cpp
  tools/componentizer/native_set/test_bitfield_storage.cpp
  tools/componentizer/native_set/test_bound_object_consumers.cpp
  tools/componentizer/native_set/test_call_declarations.cpp
  tools/componentizer/native_set/test_call_sites.cpp
  tools/componentizer/native_set/test_call_witness.cpp
  tools/componentizer/native_set/test_constant_formals.cpp
  tools/componentizer/native_set/test_constant_local_initializers.cpp
  tools/componentizer/native_set/test_cpu_storage_calls.cpp
  tools/componentizer/native_set/test_discarded_addressability.cpp
  tools/componentizer/native_set/test_finalize_btf.cpp
  tools/componentizer/native_set/test_flexible_kernel_uses.cpp
  tools/componentizer/native_set/test_flexible_storage.cpp
  tools/componentizer/native_set/test_forward_enum_storage.cpp
  tools/componentizer/native_set/test_fresh_storage.cpp
  tools/componentizer/native_set/test_function_storage.cpp
  tools/componentizer/native_set/test_global_identities.cpp
  tools/componentizer/native_set/test_global_storage_views.cpp
  tools/componentizer/native_set/test_graph_storage.cpp
  tools/componentizer/native_set/test_inert_storage.cpp
  tools/componentizer/native_set/test_integer_record_kvm.cpp
  tools/componentizer/native_set/test_integer_record_result.cpp
  tools/componentizer/native_set/test_kernel_symbol_addresses.cpp
  tools/componentizer/native_set/test_memory_effects.cpp
  tools/componentizer/native_set/test_mixed_storage_calls.cpp
  tools/componentizer/native_set/test_native_entry_convention.cpp
  tools/componentizer/native_set/test_native_enum_storage.cpp
  tools/componentizer/native_set/test_native_pool_input.cpp
  tools/componentizer/native_set/test_refresh_internal_unit.cpp
  tools/componentizer/native_set/test_retained_storage.cpp
  tools/componentizer/native_set/test_scalar_storage_expression.cpp
  tools/componentizer/native_set/test_static_storage_vars.cpp
  tools/componentizer/native_set/test_unsized_storage.cpp
  tools/componentizer/native_set/test_void_storage.cpp
  tools/componentizer/native_set/timed_loop.cpp
  tools/componentizer/operations_tables.cpp
  tools/componentizer/plan/asm_file_batch.cpp
  tools/componentizer/plan/asm_file_census.cpp
  tools/componentizer/plan/asm_module_object.cpp
  tools/componentizer/plan/call_abi_audit.cpp
  tools/componentizer/plan/koperation_bindings.cpp
  tools/componentizer/plan/mincut.cpp
  tools/componentizer/plan/ops_bindings.cpp
  tools/componentizer/plan/ops_constructor.cpp
  tools/componentizer/plan/ops_projection.cpp
  tools/componentizer/plan/pointer_tag_inventory.cpp
  tools/componentizer/plan/table_output_slots.cpp
  tools/componentizer/plan/table_parameter_flow.cpp
  tools/componentizer/plan/table_return_uses.cpp
  tools/componentizer/plan/test_asm_runtime_sites.cpp
  tools/componentizer/plan/test_ops_bindings.cpp
  tools/componentizer/scope/callx.cpp
  tools/componentizer/scope/read_contracts.cpp
  tools/componentizer/scope/read_uses.cpp
  tools/componentizer/scope/roundtrip.cpp
  tools/componentizer/scope/test_callx.cpp
  tools/componentizer/scope/test_callx_kvm.cpp
  tools/componentizer/tests/frames/driver.cpp
  tools/componentizer/tests/native_abi/aggregate_driver.cpp
  tools/componentizer/tests/native_abi/count_driver.cpp
  tools/componentizer/tests/native_abi/driver.cpp
  tools/componentizer/tests/native_abi/native_record_driver.cpp
  tools/componentizer/tests/native_abi/pointer_driver.cpp
  tools/componentizer/tests/native_abi/record_pointer_driver.cpp
  tools/componentizer/tests/native_abi/record_result_driver.cpp
  tools/componentizer/tests/native_abi/scalar_driver.cpp
  tools/componentizer/tests/native_abi/stack_driver.cpp
  tools/componentizer/tests/native_abi/stack_link_driver.cpp
  tools/componentizer/tests/percpu/driver.cpp
  tools/componentizer/tests/test_btf_array_layout.cpp
  tools/componentizer/tests/test_btf_storage_arrays.cpp
  tools/componentizer/tests/test_btf_storage_tails.cpp
  tools/componentizer/tests/test_stored_pointer_arrays.cpp
  tools/componentizer/whole_kernel/batch_load.cpp
  tools/componentizer/whole_kernel/bit_count_driver.cpp
  tools/componentizer/whole_kernel/component_rebuild_inventory.cpp
  tools/componentizer/whole_kernel/extern_use_audit.cpp
  tools/componentizer/whole_kernel/frame_probe_driver.cpp
  tools/componentizer/whole_kernel/global_ref_audit.cpp
  tools/componentizer/whole_kernel/native_call_clobber_driver.cpp
  tools/componentizer/whole_kernel/native_record_extent_driver.cpp
  tools/componentizer/whole_kernel/native_targets.cpp
  tools/componentizer/whole_kernel/native_va_list_driver.cpp
  tools/componentizer/whole_kernel/native_varargs_driver.cpp
  tools/componentizer/whole_kernel/result_codec.cpp
  tools/componentizer/whole_kernel/scalar_writer_test_driver.cpp
  tools/componentizer/whole_kernel/test_code_dependencies.cpp
  tools/componentizer/whole_kernel/test_native_context_alignment.cpp
  tools/componentizer/whole_kernel/test_native_scalar_results.cpp
  tools/componentizer/whole_kernel/test_native_storage_inputs.cpp
  tools/componentizer/whole_kernel/test_native_storage_members.cpp
  tools/componentizer/whole_kernel/test_program_storage.cpp
  tools/componentizer/whole_kernel/test_verifier_successes.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}" OPT 0 EXCEPTIONS
    SOURCES "${source}" )
endforeach()

foreach(source IN ITEMS
  tools/aot/function_sections.cpp
  tools/componentizer/btf_type_pass.cpp
  tools/componentizer/component_link/subprograms.cpp
  tools/componentizer/idioms/constant_loop_counts.cpp
  tools/componentizer/idioms/koperation_bindings.cpp
  tools/componentizer/indirect/module_asm.cpp
  tools/componentizer/native_set/kernel_global_storage_pass.cpp
  tools/componentizer/native_set/native_memory_contracts.cpp
  tools/componentizer/native_set/native_retention.cpp
  tools/componentizer/native_set/source_boundaries.cpp
  tools/componentizer/plan/call_abi_pack.cpp
  tools/componentizer/plan/x86_ir_pass.cpp
  tools/componentizer/sections/pass.cpp
  tools/componentizer/whole_kernel/lower_cttz.cpp
  tools/componentizer/whole_kernel/native_linkage_names.cpp
  tools/componentizer/abi/abi_debug_pass.cpp
  tools/componentizer/btf_container_pass.cpp
  tools/componentizer/component_link/elf_prepare.cpp
  tools/componentizer/idioms/census.cpp
  tools/componentizer/idioms/constant_pointer_offsets.cpp
  tools/componentizer/idioms/constant_scalar_switches.cpp
  tools/componentizer/idioms/constant_table_loads.cpp
  tools/componentizer/idioms/coupled_bounds.cpp
  tools/componentizer/idioms/guarded_integer_roundtrips.cpp
  tools/componentizer/idioms/hardware_fences.cpp
  tools/componentizer/idioms/inline_owners.cpp
  tools/componentizer/idioms/memory_loops.cpp
  tools/componentizer/idioms/pointer_identities.cpp
  tools/componentizer/idioms/pointer_induction.cpp
  tools/componentizer/idioms/pointer_low_bits.cpp
  tools/componentizer/idioms/pointer_observations.cpp
  tools/componentizer/idioms/private_global_facts.cpp
  tools/componentizer/idioms/private_scalar_ranges.cpp
  tools/componentizer/idioms/rounded_indices.cpp
  tools/componentizer/idioms/scaled_nonzero_guards.cpp
  tools/componentizer/idioms/shared_scalar_calls.cpp
  tools/componentizer/idioms/stack_record_choices.cpp
  tools/componentizer/idioms/structure.cpp
  tools/componentizer/idioms/test_finite_recursion_pass.cpp
  tools/componentizer/idioms/test_source_callable_abi_pass.cpp
  tools/componentizer/idioms/user_pointer_clamp.cpp
  tools/componentizer/idioms/wait_effects.cpp
  tools/componentizer/idioms/wait_liveness.cpp
  tools/componentizer/idioms/wide_integer.cpp
  tools/componentizer/imports/entry_context.cpp
  tools/componentizer/imports/spin_regions.cpp
  tools/componentizer/imports/subprograms.cpp
  tools/componentizer/plan/dead_stackframes.cpp
  tools/componentizer/plan/inventory_pass.cpp
  tools/componentizer/plan/test_narrow_offsets_fixture.cpp
  tools/componentizer/source_return_types.cpp
  tools/componentizer/whole_kernel/subprograms.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}-plugin" OPT 0 EXCEPTIONS PLUGIN
    SOURCES "${source}" )
endforeach()

foreach(source IN ITEMS
  tools/componentizer/btf/btf_versions.cpp
  tools/componentizer/component_link/link.cpp
  tools/componentizer/migrate/append_layout.cpp
  tools/componentizer/migrate/contained_graph.cpp
  tools/componentizer/migrate/value_relayout.cpp
  tools/componentizer/migrate/version_pass.cpp
  tools/componentizer/component_link/elf_link.cpp
  tools/componentizer/migrate/layout_types.cpp
  tools/componentizer/migrate/owned_components.cpp
  tools/componentizer/migrate/static_roots.cpp
  tools/componentizer/migrate/typed_migration.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}" OPT 0 EXCEPTIONS
    SOURCES "${source}" tools/componentizer/btf/btf_model.cpp)
endforeach()

foreach(source IN ITEMS
  tools/componentizer/migrate/layout_users.cpp
  tools/componentizer/native_set/source_declarations.cpp
  tools/componentizer/changes/function_spans.cpp
  tools/componentizer/migrate/source_population.cpp
  tools/componentizer/native_set/source_context_effects.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}-plugin" OPT 0 EXCEPTIONS PLUGIN LIBRARIES "${CLANG_CPP_LIBRARY}"
    SOURCES "${source}" )
endforeach()

foreach(source IN ITEMS
  tools/componentizer/native_set/append_static_vars.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}" OPT 0 EXCEPTIONS LIBRARIES dw
    SOURCES "${source}" )
endforeach()

foreach(source IN ITEMS
  tools/componentizer/plan/asm_file_batch.cpp
)
  file(RELATIVE_PATH test_name "${PROJECT_ROOT}/tools/componentizer" "${PROJECT_ROOT}/${source}")
  string(REGEX REPLACE "^[.][.]/" "" test_name "${test_name}")
  string(REGEX REPLACE "[.]cpp$" "" test_name "${test_name}")
  string(REPLACE "/" "-" test_name "${test_name}")
  tool("test-${test_name}-plugin-EBPFOS_ASM_BATCH_PLUGIN" OPT 0 EXCEPTIONS PLUGIN DEFINES EBPFOS_ASM_BATCH_PLUGIN
    SOURCES "${source}" )
endforeach()

# Production tools use their original optimization and linkage choices.
tool(stack-records.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/stack_record_choices.cpp)
tool(sections.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/sections/pass.cpp)
tool(clamp.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/user_pointer_clamp.cpp)
tool(fences.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/hardware_fences.cpp)
tool(kop-bindings.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/koperation_bindings.cpp)
tool(assembly.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/plan/x86_ir_pass.cpp)
tool(memory.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/memory_loops.cpp)
tool(bounds.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/coupled_bounds.cpp)
tool(cttz.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/lower_cttz.cpp)
tool(types.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/btf_type_pass.cpp)
tool(kernel-globals.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/native_set/kernel_global_storage_pass.cpp)
tool(abi.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/abi/abi_debug_pass.cpp)
tool(subprograms.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/subprograms.cpp)
tool(returns.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/source_return_types.cpp)
tool(induction.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/pointer_induction.cpp)
tool(loop-counts.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/constant_loop_counts.cpp)
tool(offsets.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/constant_pointer_offsets.cpp)
tool(scaled.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/scaled_nonzero_guards.cpp)
tool(rounded.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/rounded_indices.cpp)
tool(identities.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/pointer_identities.cpp)
tool(roundtrips.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/guarded_integer_roundtrips.cpp)
tool(tables.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/constant_table_loads.cpp)
tool(scalar-switches.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/constant_scalar_switches.cpp)
tool(wide-integers.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/wide_integer.cpp)
tool(asm-files.so OPT 2 PLUGIN EXCEPTIONS SHARED_BPF LIBRARIES zstd OPTIONS -Wl,-z,defs -DEBPFOS_ASM_BATCH_PLUGIN INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/plan/asm_file_batch.cpp)
tool(units OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/batch_units.cpp)
tool(driver OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/batch_driver.cpp)
tool(source-reader OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/source_ownership.cpp)
tool(field-tool OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/idioms/field_write_table.cpp)
tool(scope-callx OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/scope/callx.cpp)
tool(scope-arguments OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/scope/arguments.cpp)
tool(loader OPT 2 NO_LLVM STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" INCLUDES "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/tools/include/uapi"
  SOURCES tools/componentizer/whole_kernel/batch_load.cpp)
tool(result-codec OPT 2 NO_BPF NO_LLVM STATIC LIBRARIES zstd z INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/result_codec.cpp)
tool(compiled-calls OPT 2 NO_LLVM INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/whole_kernel/compiled_calls.cpp)
tool(linker OPT 2 EXCEPTIONS INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/component_link/link.cpp tools/componentizer/btf/btf_model.cpp)
tool(function-sections.so OPT 2 PLUGIN NO_BPF
  SOURCES tools/aot/function_sections.cpp)
tool(aot-source-declarations.so OPT 2 PLUGIN NO_BPF LIBRARIES "${CLANG_CPP_LIBRARY}"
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
tool(native-targets OPT 1 NO_BPF
  SOURCES tools/componentizer/whole_kernel/native_targets.cpp)
add_dependencies(native-targets libbpf-native)
target_link_libraries(native-targets PRIVATE "${CMAKE_BINARY_DIR}/libbpf-native/libbpf.a" elf z zstd)
tool(trusted-component OPT 1
  SOURCES tools/componentizer/whole_kernel/trusted_component.cpp)
tool(link-units OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/component_link/link_units.cpp)
tool(native-component OPT 1 NO_BPF
  INCLUDES "${KERNEL_SOURCE}/tools/include/uapi" SOURCES tools/componentizer/component_link/native_component.cpp)
tool(native-version OPT 1 NO_BPF
  SOURCES tools/componentizer/component_link/native_version.cpp)
tool(operations-tables OPT 1 NO_BPF
  SOURCES tools/componentizer/operations_tables.cpp)
tool(reserve-entry-slots OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/reserve_entry_slots.cpp)
tool(source-declarations.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs LIBRARIES "${CLANG_CPP_LIBRARY}" INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/native_set/source_declarations.cpp)
tool(source-boundaries.so OPT 1 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include"
  SOURCES tools/componentizer/native_set/source_boundaries.cpp)
tool(source-context.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs LIBRARIES "${CLANG_CPP_LIBRARY}"
  SOURCES tools/componentizer/native_set/source_context_effects.cpp)
tool(native-retention.so OPT 1 PLUGIN NO_BPF OPTIONS -Wl,-z,defs
  SOURCES tools/componentizer/native_set/native_retention.cpp)
tool(native-type-witnesses OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/native_type_witnesses.cpp)
tool(native-image-versions OPT 1 EXCEPTIONS NO_BPF
  SOURCES tools/componentizer/native_set/native_image_versions.cpp)
tool(native-imports OPT 1 NO_BPF
  SOURCES tools/componentizer/native_set/native_imports.cpp)
tool(native-entry-bodies OPT 1 EXCEPTIONS
  SOURCES tools/componentizer/native_set/native_entry_bodies.cpp)
tool(complete-table-entry-types OPT 1 EXCEPTIONS
  SOURCES tools/componentizer/native_set/complete_table_entry_types.cpp)
tool(native-version-btf OPT 1 EXCEPTIONS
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
tool(append-function-types OPT 1 NO_LLVM SHARED_BPF
  SOURCES tools/componentizer/native_set/append_function_types.cpp)
tool(prepare-global-vars OPT 0 NO_LLVM SHARED_BPF
  SOURCES tools/componentizer/native_set/prepare_global_vars.cpp)
tool(append-storage-views OPT 0 NO_LLVM SHARED_BPF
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
tool(layout-users.so OPT 1 PLUGIN NO_BPF LIBRARIES "${CLANG_CPP_LIBRARY}"
  SOURCES tools/componentizer/migrate/layout_users.cpp)
tool(layout-types OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/layout_types.cpp tools/componentizer/btf/btf_model.cpp)
tool(static-roots OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/static_roots.cpp tools/componentizer/btf/btf_model.cpp)
tool(owned-components OPT 1 EXCEPTIONS SHARED_BPF
  SOURCES tools/componentizer/migrate/owned_components.cpp tools/componentizer/btf/btf_model.cpp)

file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/sdk.json" CONTENT "{\"libLLVM.so\":\"${LLVM_LIBRARY_DIRS}/libLLVM.so\",\"libclang-cpp.so.18.1\":\"${LLVM_LIBRARY_DIRS}/libclang-cpp.so.18.1\",\"libclang.so.1\":\"${LLVM_LIBRARY_DIRS}/libclang.so.1\"}")

tool(entry-bundle-entry-points OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/entry_points.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-export-abi OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/export_abi.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-prepare.so OPT 2 EXCEPTIONS SHARED_BPF PLUGIN OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/elf_prepare.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-image-link OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/image_link.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-field-relocate OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/field_relocate.cpp tools/componentizer/btf/btf_model.cpp)

tool(entry-bundle-compiled-imports OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/compiled_imports.cpp tools/componentizer/btf/btf_model.cpp)

tool(legacy-split OPT 0 NO_BPF OPTIONS -g -rdynamic -Wl,-z,defs SOURCES tools/componentizer/whole_kernel/split.cpp )

tool(compose-link OPT 0 NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/compose/link.cpp )

tool(legacy-linker OPT 0 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/link.cpp tools/componentizer/btf/btf_model.cpp)

tool(legacy-subprograms.so OPT 0 PLUGIN SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/subprograms.cpp )

tool(btf-versions OPT 2 SHARED_BPF SOURCES tools/componentizer/btf/btf_versions.cpp tools/componentizer/btf/btf_model.cpp)

tool(version-pass OPT 2 EXCEPTIONS SHARED_BPF SOURCES tools/componentizer/migrate/version_pass.cpp tools/componentizer/btf/btf_model.cpp)

tool(btf-container.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/btf_container_pass.cpp )

tool(btf-types.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/btf_type_pass.cpp )

tool(source-return-types.so OPT 2 PLUGIN NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/source_return_types.cpp )

tool(effect-field-writes OPT 2 INCLUDES "${KERNEL_SOURCE}/tools/include"  SOURCES tools/componentizer/idioms/effect_field_writes.cpp )

tool(semantics OPT 2 NO_BPF OPTIONS -Wall -Wextra -Werror -Wno-unused-parameter -Wl,-z,defs SOURCES tools/componentizer/imports/semantics.cpp )

tool(spin-regions.so OPT 2 PLUGIN SHARED_BPF SOURCES tools/componentizer/imports/spin_regions.cpp )

tool(asm-census OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_file_census.cpp )

tool(asm-module-object OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_module_object.cpp )

tool(asm-lift OPT 2 NO_BPF SOURCES tools/componentizer/plan/asm_file_lift.cpp )

tool(x86-lower.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/plan/x86_ir_pass.cpp )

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

tool(entry-points OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/entry_points.cpp )

tool(private-arguments OPT 2 EXCEPTIONS SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/private_arguments.cpp )

tool(elf-link OPT 2 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/elf_link.cpp tools/componentizer/btf/btf_model.cpp)

tool(elf-prepare.so OPT 2 PLUGIN SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/component_link/elf_prepare.cpp )

tool(legacy-compiled-imports OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/compiled_imports.cpp )

tool(legacy-export-abi OPT 2 NO_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/export_abi.cpp )

tool(import-readonly-bodies OPT 2 SHARED_BPF OPTIONS -Wall -Wextra -Wno-unused-parameter SOURCES tools/componentizer/component_link/import_readonly_bodies.cpp )

tool(legacy-sections.so OPT 0 PLUGIN NO_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/sections/pass.cpp)

tool(legacy-x86.so OPT 0 PLUGIN SHARED_BPF OPTIONS -Wl,-z,defs SOURCES tools/componentizer/plan/x86_ir_pass.cpp)

tool(typed-memory-prepare OPT 1 SOURCES tests/typed-kernel-memory/prepare.cpp)
tool(typed-memory-control OPT 2 NO_LLVM STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/include/uapi" SOURCES tests/typed-kernel-memory/control.cpp)
tool(typed-memory-current-task OPT 2 NO_LLVM STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/include/uapi" SOURCES tests/typed-kernel-memory/current_task.cpp)
tool(typed-pointer-control OPT 2 NO_LLVM STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/include/uapi" SOURCES tests/typed-pointer-stores/control.cpp)
add_library(field-authority-objects OBJECT EXCLUDE_FROM_ALL
  "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority.c"
  "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority_load.c")
set_target_properties(field-authority-objects PROPERTIES C_STANDARD 11 C_STANDARD_REQUIRED ON C_EXTENSIONS OFF)
target_compile_options(field-authority-objects PRIVATE -O2)
target_include_directories(field-authority-objects PRIVATE "${KERNEL_SOURCE}/tools/lib"
  "${KERNEL_SOURCE}/tools/include" "${KERNEL_SOURCE}/tools/include/uapi")
target_sources(typed-pointer-control PRIVATE $<TARGET_OBJECTS:field-authority-objects>)
target_sources(loader PRIVATE $<TARGET_OBJECTS:field-authority-objects>)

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
target_include_directories(x86-decoder.so PRIVATE "${KERNEL_SOURCE}/tools/arch/x86/include" "${KERNEL_SOURCE}/tools/include" "${CMAKE_BINARY_DIR}")
add_dependencies(x86-decoder.so x86-inat)

include(ExternalProject)
ExternalProject_Add(pahole
  PREFIX "${CMAKE_BINARY_DIR}/pahole"
  GIT_REPOSITORY https://github.com/acmel/dwarves.git GIT_TAG v1.31 GIT_SHALLOW TRUE
  UPDATE_DISCONNECTED TRUE
  # A changed patch applies again to the pinned release: git restores the
  # files the patches touched, then all patches apply (audit 2026-11-07 F13).
  PATCH_COMMAND git checkout -- .
    COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-static-storage.patch"
    COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-native-abi.patch"
    COMMAND patch --batch -p1 -i "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-linkage-name.patch"
  CMAKE_ARGS -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=OFF
  BUILD_COMMAND "${CMAKE_COMMAND}" --build <BINARY_DIR> --target pahole
  INSTALL_COMMAND "${CMAKE_COMMAND}" -E copy_if_different <BINARY_DIR>/pahole "${CMAKE_BINARY_DIR}/bin/pahole"
  BUILD_BYPRODUCTS "${CMAKE_BINARY_DIR}/bin/pahole"
  EXCLUDE_FROM_ALL TRUE)
# With UPDATE_DISCONNECTED the build runs the patch_disconnected step.
foreach(step patch patch_disconnected)
  ExternalProject_Add_StepDependencies(pahole ${step}
    "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-static-storage.patch"
    "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-native-abi.patch"
    "${PROJECT_ROOT}/tools/componentizer/native_set/pahole-linkage-name.patch")
endforeach()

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
  DEPENDS graph-fixture-object $<TARGET_OBJECTS:graph-fixture-object> VERBATIM)
add_custom_target(graph-fixture.o DEPENDS "${CMAKE_BINARY_DIR}/bin/graph-fixture.o")
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/graph-fixture-source"
  COMMAND "${CMAKE_COMMAND}" -E copy_if_different "${graph_source}" "${CMAKE_BINARY_DIR}/bin/graph-fixture-source"
  DEPENDS "${graph_source}" VERBATIM)
add_custom_target(graph-fixture-source DEPENDS "${CMAKE_BINARY_DIR}/bin/graph-fixture-source")

tool(kernel-symbol-fixture OPT 0 SHARED_BPF INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tools/componentizer/native_set/test_kernel_symbol_addresses.cpp)

tool(native-source-names OPT 2 EXCEPTIONS SOURCES tools/componentizer/native_set/native_source_names.cpp)

tool(guest-tools-eval-whole_image-compile_queue_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/eval/whole_image/compile_queue_driver.cpp)
set_target_properties(guest-tools-eval-whole_image-compile_queue_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-bit_count_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/bit_count_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-bit_count_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-native_varargs_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/native_varargs_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-native_varargs_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-native_va_list_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/native_va_list_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-native_va_list_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-native_call_clobber_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/native_call_clobber_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-native_call_clobber_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-frame_probe_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/frame_probe_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-frame_probe_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-whole_kernel-native_record_extent_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/whole_kernel/native_record_extent_driver.cpp)
set_target_properties(guest-tools-componentizer-whole_kernel-native_record_extent_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-named_alias_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/named_alias_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-named_alias_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-storage_array_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/storage_array_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-storage_array_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-kernel_symbol_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/kernel_symbol_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-kernel_symbol_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-local_initializer_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/local_initializer_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-local_initializer_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-runtime_constant_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/runtime_constant_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-runtime_constant_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-flexible_native_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/flexible_native_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-flexible_native_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-encoded_value_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/encoded_value_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-encoded_value_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-native_set-function_static_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/native_set/function_static_driver.cpp)
set_target_properties(guest-tools-componentizer-native_set-function_static_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-stack_link_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/include/uapi" "${KERNEL_SOURCE}/kernel/ebpfos" "${TOOL_SOURCE}/runtime/link" SOURCES tools/componentizer/tests/native_abi/stack_link_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-stack_link_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/native_abi/driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-record_pointer_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/tests/native_abi/record_pointer_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-record_pointer_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-stack_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/tests/native_abi/stack_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-stack_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-native_record_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/tests/native_abi/native_record_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-native_record_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-record_result_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES tools/componentizer/tests/native_abi/record_result_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-record_result_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-count_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/native_abi/count_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-count_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-pointer_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/native_abi/pointer_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-pointer_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-scalar_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/native_abi/scalar_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-scalar_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-native_abi-aggregate_driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/native_abi/aggregate_driver.cpp)
set_target_properties(guest-tools-componentizer-tests-native_abi-aggregate_driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-frames-driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/frames/driver.cpp)
set_target_properties(guest-tools-componentizer-tests-frames-driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tools-componentizer-tests-percpu-driver.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC SOURCES tools/componentizer/tests/percpu/driver.cpp)
set_target_properties(guest-tools-componentizer-tests-percpu-driver.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tests-percpu-section-base-control.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tests/percpu-section-base/control.cpp)

tool(guest-tests-constant-scalar-switches-control.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${KERNEL_SOURCE}/tools/include" SOURCES tests/constant-scalar-switches/control.cpp)
set_target_properties(guest-tests-constant-scalar-switches-control.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-tests-constant-scalar-switches-control-NATIVE.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC OPTIONS -DNATIVE SOURCES tests/constant-scalar-switches/control.cpp)
set_target_properties(guest-tests-constant-scalar-switches-control-NATIVE.o-object PROPERTIES CXX_EXTENSIONS ON)

set_source_files_properties("${TOOL_SOURCE}/tools/componentizer/btf/btf_model.cpp" PROPERTIES COMPILE_OPTIONS -fexceptions)


tool(guest-tools-componentizer-scope-test_callx_kvm.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" /usr/include/x86_64-linux-gnu SOURCES tools/componentizer/scope/test_callx_kvm.cpp)
set_target_properties(guest-tools-componentizer-scope-test_callx_kvm.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-runtime-tests-storage_symbols_check.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" /usr/include/x86_64-linux-gnu SOURCES runtime/tests/storage_symbols_check.cpp)
set_target_properties(guest-runtime-tests-storage_symbols_check.o-object PROPERTIES CXX_EXTENSIONS ON)

tool(guest-runtime-measure-type_authority_load.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" /usr/include/x86_64-linux-gnu SOURCES runtime/measure/type_authority_load.cpp)
set_target_properties(guest-runtime-measure-type_authority_load.o-object PROPERTIES CXX_EXTENSIONS OFF)

tool(guest-runtime-measure-owned_native_load.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" /usr/include/x86_64-linux-gnu SOURCES runtime/measure/owned_native_load.cpp)
set_target_properties(guest-runtime-measure-owned_native_load.o-object PROPERTIES CXX_EXTENSIONS OFF)



tool(baseline-sched-ext-switch OPT 2 NO_LLVM NO_BPF STATIC SOURCES tools/eval/baselines/sched_ext_switch.cpp)
set_target_properties(baseline-sched-ext-switch PROPERTIES CXX_STANDARD 17 CXX_EXTENSIONS ON)
tool(baseline-livepatch-control OPT 2 NO_LLVM NO_BPF STATIC SOURCES experiments/eval/livepatch-tty-20261024/control.cpp)
set_target_properties(baseline-livepatch-control PROPERTIES CXX_STANDARD 17 CXX_EXTENSIONS ON)

# These harnesses originally use the host C compiler with its default C dialect.
find_program(HOST_CC cc REQUIRED)
add_custom_command(OUTPUT "${CMAKE_BINARY_DIR}/bin/field-authority-host-plain.o"
  COMMAND "${HOST_CC}" -O2 -I "${CMAKE_BINARY_DIR}/uapi"
          -I "${KERNEL_SOURCE}/tools/lib" -I /usr/include/x86_64-linux-gnu
          -MD -MF "${CMAKE_BINARY_DIR}/field-authority-host-plain.d"
          -c "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority.c"
          -o "${CMAKE_BINARY_DIR}/bin/field-authority-host-plain.o"
  DEPENDS uapi "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority.c"
          "${TOOL_SOURCE}/tools/componentizer/idioms/field_authority.h"
  DEPFILE "${CMAKE_BINARY_DIR}/field-authority-host-plain.d" VERBATIM)
add_custom_target(field-authority-host-plain.o DEPENDS "${CMAKE_BINARY_DIR}/bin/field-authority-host-plain.o")


tool(guest-tools-componentizer-native_set-test_integer_record_kvm.o OPT 2 OBJECT NO_LLVM NO_BPF STATIC
  SOURCES tools/componentizer/native_set/test_integer_record_kvm.cpp)
set_target_properties(guest-tools-componentizer-native_set-test_integer_record_kvm.o-object PROPERTIES CXX_EXTENSIONS ON)

# Runtime loaders use the same SDK and incremental archive targets as tools.
tool(trace-drain OPT 2 NO_LLVM STATIC SOURCES runtime/measure/trace_drain.c)
tool(trace-clock OPT 2 NO_LLVM STATIC SOURCES runtime/measure/trace_clock.c)
tool(native-call-check OPT 2 NO_LLVM STATIC
  INCLUDES "${CMAKE_BINARY_DIR}/uapi" SOURCES runtime/tests/native_call_check.c)
tool(file-choice-probe OPT 2 NO_LLVM STATIC
  SOURCES runtime/tests/file_choice_probe.c)
tool(process-rule-check OPT 2 NO_LLVM STATIC LIBRARIES pthread
  INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" "${KERNEL_SOURCE}/include/uapi"
  SOURCES runtime/tests/process_rule_check.c runtime/link/kernel_rule.c runtime/link/entry_bpf.c)
tool(image-link OPT 2 NO_LLVM STATIC
  OPTIONS -std=gnu11
  DEFINES __EXPORTED_HEADERS__
  INCLUDES "${CMAKE_BINARY_DIR}/uapi" "${KERNEL_SOURCE}/tools/include/uapi" "${KERNEL_SOURCE}/include/uapi"
  LIBRARIES pthread
  SOURCES runtime/link/image_link.c runtime/link/entry_bpf.c
          runtime/link/kernel_rule.c runtime/link/cgroup_rule.c)
tool(libcomponent.so OPT 2 PLUGIN NO_LLVM
  OPTIONS -g -Wall -Wextra -Werror
  INCLUDES "${KERNEL_SOURCE}/tools/include/uapi" "${KERNEL_SOURCE}/include/uapi"
  LIBRARIES pthread
  SOURCES runtime/link/component_version.c runtime/link/kernel_rule.c
          runtime/link/cgroup_rule.c runtime/link/entry_bpf.c)
set_target_properties(libcomponent.so PROPERTIES C_STANDARD 11 C_EXTENSIONS ON)

foreach(name export image_export test-image-export-workers)
  set(inputs "runtime/aot/${name}.c")
  if(name STREQUAL "test-image-export-workers")
    set(inputs runtime/aot/test_image_export_workers.c)
  endif()
  if(NOT name STREQUAL "export")
    list(APPEND inputs runtime/link/entry_bpf.c)
  endif()
  tool(${name} OPT 2 NO_LLVM NO_BPF STATIC
    OPTIONS -Wall -ffunction-sections -fdata-sections -Wl,--gc-sections
    INCLUDES "${KERNEL_SOURCE}/tools/include/uapi" "${KERNEL_SOURCE}/include/uapi"
    LIBRARIES "${CMAKE_BINARY_DIR}/libbpf-native/libbpf.a" elf z zstd
    SOURCES ${inputs})
  add_dependencies(${name} libbpf-native)
endforeach()

foreach(name smoke symbols)
  set(output "${CMAKE_BINARY_DIR}/bin/${name}.bpf.o")
  add_custom_command(OUTPUT "${output}"
    COMMAND "${CMAKE_C_COMPILER}" -target bpf -mllvm -bpf-stack-size=32768 -O2 -g
            "-I${KERNEL_SOURCE}/tools/lib" "-I${CMAKE_BINARY_DIR}/libbpf-native"
            "-I${KERNEL_SOURCE}/tools/include/uapi" -I/usr/include/x86_64-linux-gnu
            -MD -MF "${CMAKE_BINARY_DIR}/${name}.d"
            -c "${PROJECT_ROOT}/runtime/aot/${name}.bpf.c" -o "${output}"
    WORKING_DIRECTORY "${PROJECT_ROOT}"
    DEPENDS libbpf-native "${TOOL_SOURCE}/runtime/aot/${name}.bpf.c"
    DEPFILE "${CMAKE_BINARY_DIR}/${name}.d" VERBATIM)
  add_custom_target(${name}.bpf.o DEPENDS "${output}")
  set_property(GLOBAL APPEND PROPERTY EBPFOS_TOOLCHAIN_TARGETS "${name}.bpf.o")
endforeach()

get_property(toolchain_tools GLOBAL PROPERTY EBPFOS_TOOLCHAIN_TARGETS)
add_custom_target(toolchain ALL DEPENDS bpf-codegen pahole ${toolchain_tools})
