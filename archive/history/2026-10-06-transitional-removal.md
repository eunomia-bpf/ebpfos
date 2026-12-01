# Transitional removal — 2026-10-06

Inventory published before deletion, against design `4fc6ead1` and implementation
`05e98ecc`. These mechanisms exist to mix native Linux and eBPF in one running
kernel and violate the end-state design. Native Linux remains a **separately
run differential oracle**, never a callable fallback. Historical result reports
are retained as history, not current execution claims.

## Whole paths to remove

Each line includes build/test adapters belonging solely to the retired mechanism.

### Kernel submodule

- `kernel/include/linux/ebpfos_entry.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_fops_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_function_direct.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_function_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_irq_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_block.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_completion.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_irq_event.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_napi.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_vq_drain.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_restricted_work.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_services.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/linux/ebpfos_typed.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_block_effect.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_bops_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_fops_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_locked_section.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_mqops_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_netdev_route.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_block.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_completion.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_irq_event.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_napi.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_vq_drain.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/include/uapi/linux/ebpfos_restricted_work.h` — Public/internal native route, object takeover or effect-service ABI.
- `kernel/kernel/ebpfos/atomic_byte.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/bops-route-generated.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/bops_route.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/component_entry.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/cut-imports-generated.inc` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/fops-route-generated.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/fops_route.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/fops_route_dispatch.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/function_route.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/function_stubs_generated.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/imports-generated.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/irq_route_dispatch.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/irq_route_dispatch.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/mqops-route-generated.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/mqops_route.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/netdev-route-generated.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/netdev_route.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted-block-route-generated.h` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_block.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_completion.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_irq_event.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_napi.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_vq_drain.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/restricted_work.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/services.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/typed_args.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.
- `kernel/kernel/ebpfos/typed_entry.c` — Native function/object routes, imports, effect services or native argument/ABI marshalling.

### Tools and runtime

- `runtime/audit_cut_probe.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/build_native_cohort.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/build_unified_lowering.sh` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/cohort-native.mk` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/cohort_bindings.c` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/cohort_bindings.h` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/completed_build.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/completed_logs.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/compose_admitted.c` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/field_access.h` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/kvm-test.sh` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/native_symbols.cpp` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/prepare_native_runtime.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/prepare_unified.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/run_native_round.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/run_provider_bound_round.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/run_unified_load.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/structops-eval/bench.h` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/structops-eval/net-bench.h` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/structops-eval/probe.c` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/structops-eval/run-kvm.sh` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_completed_build.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_completed_logs.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_native_metadata.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_native_registry.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_native_round_resume.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_provider_hints.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_btf.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_guest.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_koperations.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_loops.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_pin.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_publish.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/test_unified_slot.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/unified-load-init.sh` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `runtime/unified_cohort.py` — Builds, loads, publishes or measures compiled functions inside a still-running native kernel (including tests and native binding tables).
- `tools/componentizer/arch/ebpf/arena-runtime.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/atomic.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/barrier.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/byteorder.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/cmpxchg.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/current.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/elf.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/io.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/jump_label.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/mmu_context.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/page.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/pgtable.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/processor.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/ptrace.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/sigcontext.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/smp.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/sparsemem.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/spinlock.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/spinlock_types.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/string.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/sync_core.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/thread_info.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/tlbbatch.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/topology.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/uaccess.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/uprobes.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/asm/vmalloc.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/linux/mutex.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/linux/mutex_types.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arch/ebpf/include/linux/wait.h` — Arena compatibility architecture substitutes native services for kernel execution.
- `tools/componentizer/arena_abi_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/arena_roots.bpf.c` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/build.sh` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/component_link/loader.c` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/loader.h` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-cut-imports.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-image.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-import-abi.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-import-nonnull.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-import-returned.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-indirect-imports.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-linked-btf.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-map-exports.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-packages.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-preempt-binding.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-retained-graph.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-retained-members.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/component_link/test-slots.py` — Individual replacement/import route diagnostics or freplace stub loader; component extraction/linking stays.
- `tools/componentizer/context/device_work_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/irq_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/private_mmio_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_completion_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_drain_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_napi_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_owner_bind_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_request_drain_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_wake_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/context/vq_work_route_pass.cpp` — Compiles native device/object takeover routes and their scope adapters.
- `tools/componentizer/foreign_handle_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/function_route/address_arguments.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/build-compiler.sh` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/compare_route_contracts.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/native_objects.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/output.c` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_binding.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_btf.h` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_contracts.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_contracts.h` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_debug.h` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_entry.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_globals.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_native_abi.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_publish.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_registry.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_result_types.h` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/route_slot.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_address_symbols.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_address_symbols.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_address_symbols_kvm.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_address_symbols_kvm.sh` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_address_symbols_run.c` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_btf_bitfields.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_native_record_names.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_binding.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_debug.cpp` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_entry.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_globals.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_publish.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/function_route/test_route_slot.py` — Generates native caller entries, slots, native object projections or route substitution (and its tests).
- `tools/componentizer/imports/bind.c` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/build-bind.sh` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/build-cut-register.sh` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/build-lower.sh` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/build-sleep.sh` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/build.sh` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/context_pairs.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/cut_authority.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/generate.c` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/irq_pairs.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/lower.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/machine.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/native_section.h` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/sleep.cpp` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/test_machine_counters.py` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/test_machine_lower.py` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/imports/test_unused_externs.py` — Resolves/registers native imports, counted machine/native services or native context-pair wrappers.
- `tools/componentizer/indirect/build-native-identity.sh` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/build.sh` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/native_identity.cpp` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/pass.cpp` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/run.py` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test-module-asm-kvm.sh` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test-module-asm-run.c` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test.py` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test_cut_callbacks.py` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test_native_identity.py` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/indirect/test_typed_imports.py` — Dispatches native-address callback/import identities or executes their native-coexistence diagnostics.
- `tools/componentizer/iter_effect_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/migrate/build.sh` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/gen.c` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/live_arena.c` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/live_arena.h` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/pipe_version_report.py` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/relayout.c` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/relayout.h` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/root_call.bpf.c` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/schema.h` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/migrate/version_provider.bpf.c` — Arena compatibility migration/live-object takeover fixture; BTF migration pass and graph algorithms stay.
- `tools/componentizer/mutex_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/native_globals_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/net_effect_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/pipe_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/plan/entry_inline/pass.cpp` — Native route entry/fallback adaptation and its diagnostic.
- `tools/componentizer/plan/entry_inline/test_retained_scopes.py` — Native route entry/fallback adaptation and its diagnostic.
- `tools/componentizer/plan/entry_root/map.c` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/pass.cpp` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/pointer_graph.cpp` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_constant_gep.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_graph_arguments.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_loop_indices.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_opaque_leaf_fallback.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_pointer_fields.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_pointer_graph.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_pointer_select.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_scalar_callees.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/entry_root/test_sparse_mirrors.py` — Copies native argument graphs into synthetic map roots; not a component entry.
- `tools/componentizer/plan/test_loop_route_entry.py` — Native route entry/fallback adaptation and its diagnostic.
- `tools/componentizer/plan/wait_caller_ir.py` — Native route entry/fallback adaptation and its diagnostic.
- `tools/componentizer/plan/wait_handoff_ir.py` — Native route entry/fallback adaptation and its diagnostic.
- `tools/componentizer/run-differentials.sh` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/spin_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/test_btf_imports.py` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/test_btf_registered_imports.py` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/test_native_globals.py` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/tests/foreign_handles.c` — Foreign native objects are replaced by handles and native services.
- `tools/componentizer/tests/foreign_handles.tsv` — Foreign native objects are replaced by handles and native services.
- `tools/componentizer/tests/run-foreign-handles.sh` — Foreign native objects are replaced by handles and native services.
- `tools/componentizer/wait_pass.cpp` — Arena/handle/native-effect compatibility compilation or its native runtime test/build adapter.
- `tools/componentizer/whole_kernel/native_global_btf.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/native_storage_debug.h` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/native_var_debug.cpp` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/pahole-native-vars.patch` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/prepare.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/run.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/select_btf_retry.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/test_cut.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/test_cut_result.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/test_guest_results.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/componentizer/whole_kernel/test_koperation_inputs.py` — Native-cut/coexistence pipeline, native global storage or retry against native entries.
- `tools/difftest/run-composed-differentials.sh` — Exercises translated packages through native takeover routes; separate Linux oracle adapters stay.
- `tools/difftest/run-package-differentials.sh` — Exercises translated packages through native takeover routes; separate Linux oracle adapters stay.
- `tools/dl-count/dl-count-test.c` — Counts native dependencies for the retired D_L metric.
- `tools/dl-count/dl-count.bpf.c` — Counts native dependencies for the retired D_L metric.
- `tools/dl-count/dl-count.c` — Counts native dependencies for the retired D_L metric.
- `tools/dl-count/dl-count.h` — Counts native dependencies for the retired D_L metric.
- `tools/dl-count/run-dl-count.sh` — Counts native dependencies for the retired D_L metric.

## Mixed files: remove only these regions

- `kernel/kernel/ebpfos/Makefile`, `Kconfig` — route/service object lists and build inputs for generated native registrations; keep component publication and KOperation build entries.
- `kernel/kernel/ebpfos/core.c` — native function-route ioctl case and include; keep component publication/quiescence control.
- `kernel/kernel/ebpfos/executor_root.c`, `executor_root.h` — native typed exports, marshaller images, native FUNC IDs, native pointer-result channels and native entry leases; keep immutable eBPF bundle publication, drain, retirement, rollback and eBPF-to-eBPF component call.
- `kernel/kernel/ebpfos/step_scope.c`, `step_scope.h` — native result, kptr transfer and native-import scope detection; keep bounded-step checkpoint/re-entry state.
- `kernel/include/linux/ebpfos.h`, `include/uapi/linux/ebpfos.h` — native/IRQ caller argument frames and function-route command/types; keep component/version and publication ABI.
- `kernel/kernel/ebpfos/admission.c` — native caller ABI admission; keep component identity/type compatibility and transactional admission.
- `kernel/include/linux/fs.h`, `include/linux/netdevice.h` — route pointers inserted into native file/netdevice objects; these supported native takeover.
- `kernel/tools/include/uapi/linux/bpf.h` — obsolete provider/meta flags for native coexistence; retain generic component field ownership declaration.
- `tools/componentizer/whole_kernel/split.cpp` — matching-native-address cut, native BTF fallback, admitted-provider retry and native identity/call metadata; retain per-function units and explicit full-closure extraction.
- `tools/componentizer/whole_kernel/prune_unit.cpp` — native route entry roots; retain ordinary dead definition pruning.
- `tools/componentizer/component_link/link.cpp` — native candidate bindings, native address inventory, route admission/export pairs, fentry context checks, private native ABI helpers and route call restoration; retain component discovery/contract resolution, type versions, IR unit/member assembly and static/global subprogram policy.
- `tools/componentizer/component_link/subprograms.h`, `subprograms.cpp`, `parameter_debug.h` — route/native-entry handling only; retain source BTF and global/static subprogram metadata.
- `tools/componentizer/imports/spin_regions.cpp`, `build-spin-regions.sh` — native fixed-address wrappers, registrations, counters and unfinished borrowed-native-argument getters; retain generic paired-lock idiom analysis/lowering, without native runtime emission.
- `tools/componentizer/imports/entry_context.cpp`, `test_entry_context.py` — synthetic native route entry wrapping; retain context effect analysis only where applicable to a verified component entry.
- `tools/componentizer/imports/subprograms.cpp` — native-provider naming; retain subprogram preservation; source initcall/export tables stay for section interpretation and component initialization.
- `tools/componentizer/indirect/module_asm.cpp`, `runtime_constants.h` — native import/identity handoff only; retain LLVM MC instruction lifting and kernel runtime-constant section interpretation.
- `tools/componentizer/plan/asm_stack_call.h` — fixed native addresses in assembly-call lowering; keep direct source-call lifting for compiled callees.
- `tools/componentizer/plan/loop_steps.cpp`, `loop_graph_steps.h` — native caller route/result plumbing; keep bounded loop continuation analysis and same-CPU step lowering.
- `tools/componentizer/plan/x86_ir_pass.cpp`, `asm_lifter.h`, `koperation_result.h` — native effect/import bridges and copied native-object accesses; keep instruction semantics, verifier-proof KOperation emission and compiler barrier handling.
- `tools/componentizer/btf_type_pass.cpp`, `btf_container_pass.cpp`, `btf_storage_types.h` — native entry/route compatibility branches only; retain source/BTF type recovery and enclosing-object idiom analysis.
- `tools/componentizer/whole_kernel/preflight.py`, `modules.py`, `summarize.py`, `tools/componentizer/plan/plan.py` — stale invocations/measurements of removed native generators; keep diagnostic orchestration/reporting if independent of them.
- `runtime/link/include/ebpfos_runtime.h`, `ebpfos_runtime.c`, `ebpfos_control.c` — first-native-handoff assumptions only; retain the host transaction model for component epochs, quiescence, migration and rollback (a model, not the end-state eBPF runtime).
- `tools/componentizer/migrate/version_pass.cpp`, `graph.c`, `graph.h` — native-address/object takeover or arena access adapters only; retain layout-derived migration IR and graph/version transaction algorithms.
- `Makefile` and build/test adapters that reference the removed paths — retire native-coexistence targets, retain compiler, ownership, migration and separate-oracle checks.
- `docs/idioms/README.md` and U's unfinished spin pilot edits — drop native-entry trust/getter design and argument-access helper work. Earlier native pilots remain historical, not closure-complete proofs.

## End-state work retained

- LLVM MC instruction lifter (`plan/asm_lifter.h`, `x86_ir_pass.cpp`, `indirect/module_asm.cpp`) and section conventions (`sections/pass.cpp`).
- C++ BTF type recovery, component/field ownership discovery and idiom census; paired idiom designs/analysis are kept independently of native wrappers.
- Per-function IR extraction, compiled component linking and BTF signature/layout-version comparison; missing compiled callees stay unresolved, never native fallbacks.
- Immutable component bundles, eBPF-to-eBPF call semantics, epochs, quiescence, migration and rollback algorithms. Existing host/kernel C is source/diagnostic scaffolding that must itself compile to eBPF; retention is no claim that end-state boot exists.
- BTF migration compiler and graph algorithms; arena/native takeover fixtures are removed.
- KOperation proof descriptors, compiler emission, generic verifier/JIT integration and hardware/section semantics. KOperations remain the only permitted machine-code exception.
- Native Linux build/boot and differential adapters **only as separate oracle processes/guests**, plus host tests of retained algorithms.

## Delivery record

Pending: remove the listed mechanisms, rebuild retained compiler/kernel targets,
and run retained host tests. No new execution or closure-complete result is
claimed by this inventory.

## Additional regions found during deletion

- `tools/componentizer/plan/plan.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/plan/test.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-entries.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-native-context.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-pointer-units.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-resumable-units.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-percpu-binding.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-unit-passes.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-provider-components.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-compiled-cut.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-indirect-members.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-import-effects.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-import-noalias.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-scope-policy.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-collection.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-cut-components.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-private-storage.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/component_link/test-admission-units.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/plan/test_asm_dynamic_gs.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/plan/test_asm_gs_unary.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/plan/test_asm_user_read.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `tools/componentizer/plan/test_asm_xadd16.py` — Native import, entry, pointer binding or service-fallback diagnostic/generator; retired with its mechanism.
- `cmd/ebpfosctl.c: function_route and route-on/off CLI` — Control client for the removed native substitution ioctl; generic publication stays.
- `Makefile: kvm-test` — Launches the deleted native/coexistence diagnostic pipeline.
- `tools/componentizer/btf_container_pass.cpp: readonlyPrototype and native cast emission` — Retypes an address through a running native helper; source view analysis stays without granting authority.
- `tools/componentizer/plan/asm_lifter.h: user-read helper, per-CPU native storage and word-atomic helper` — Native helper fallback for source instructions; MC/IR/KOperation lifting stays.
- `tools/componentizer/plan/x86_ir_pass.cpp: nofault helper fallback` — Native fault-access service; unsupported source accesses stay explicit until their idiom is proved.
- `tools/componentizer/imports/subprograms.cpp: ProviderClosure` — Native provider-root selection adapter; generic BPF subprogram normalization stays.
- `tools/componentizer/plan/loop_iterators.h, loop_graph_steps.h and loop_steps.cpp: native service sections` — Runtime declarations become ordinary compiled-component symbols; iterator and continuation analysis stays.
- `tools/componentizer/migrate/graph.c and graph.h` — Arena/native-object graph serialization coupled to the removed arena schema; versioned migration IR stays.
- `tools/componentizer/component_link/test-units.py and test-parameter-debug.py` — Native cut/entry adapters; per-function ABI and pointee tests stay.
- `tools/componentizer/imports/test_entry_context.py` — Synthetic native admission wrapper test; source effect analysis stays.
- `tools/componentizer/plan/test_source_caller.py and test_source_caller_context.cpp` — Native caller return-address helper test.

The initial retention note for `migrate/graph.c/.h` is superseded: these files are arena compatibility serializers, not the end-state migration implementation.

- `tools/componentizer/plan/round.py` — Arena/native-helper orchestration or its test; requires the removed compilation adapters.
- `tools/componentizer/plan/test_asm_gs_memory.py` — Arena/native-helper orchestration or its test; requires the removed compilation adapters.
- `tools/componentizer/plan/test_section_machine_order.py` — Arena/native-helper orchestration or its test; requires the removed compilation adapters.
- `tools/componentizer/btf_image.h` — Retains only generic source BTF parsing/indexing formerly shared with route code; no signature marshaller or binding.
- `tools/componentizer/test_btf_container.cpp` — Native readonly-cast execution/authority diagnostic; source container relation analysis stays.
- `tools/componentizer/test_btf_container.py` — Native readonly-cast execution/authority diagnostic; source container relation analysis stays.
- `tools/componentizer/sections/pass.cpp: lowerFeatureEffect/lowerFaultLoad` — Native boot-feature and dual nofault service fallback; metadata/alternative selection stays.
- `tools/componentizer/plan/loop_graph_steps.h: pointer checkpoint cast` — Restored pointer bits through a native readonly cast; scalar continuations stay, pointer snapshots now require an end-state design.
- `tools/componentizer/test_abi_static_alloca.py` — Retired arena ABI or native linked-object/entry-pair admission harness; compiled ABI/type-version checks stay.
- `tools/componentizer/component_link/test-interface-records.py` — Retired arena ABI or native linked-object/entry-pair admission harness; compiled ABI/type-version checks stay.
- `tools/componentizer/test_abi_frame_types.py: arena compiler harness` — Retired arena ABI frame compiler test; the read-only BTF report parser stays.


## Delivered removal and retained checks

Kernel commit `29b9b93fd` was pushed before updating the parent pin. It removes
52 whole paths and native regions in 12 retained files. The retained nucleus
and full `bzImage` build pass with LLVM 18.1.3. No stock verifier budgets,
registration limits or admission analyses were changed.

The compiler/runtime removal includes every whole path above plus the mixed
regions. Historical runtime/toolchain reports were moved under
`archive/history/runtime-before-end-state/` and
`archive/history/toolchain-before-end-state/`. Pending edits on retired paths
were preserved in the raw patch rather than silently overwritten. The
unfinished native borrowed-argument helper and its probe were dropped.

Remaining C++ passes lift source instructions, select section alternatives,
recover source BTF, analyze effects and link compiled definitions. Missing
compiled exports, mismatched ABI/layouts and unsupported idioms remain explicit
failures; there is no callable native fallback. Container reads and spin-region
candidates are analyses, not admitted idiom lowerings. Initcall/export tables
are preserved rather than discarded to open isolated objects. Scalar
continuations remain; restoring pointer authority through native casts is gone.

The retained C runtime/kernel nucleus is a reference implementation of
component publication, epochs, quiescence, explicit step state, migration and
rollback. It still needs compilation to eBPF before satisfying the end state.
KOperation proof/data/JIT integration and field-ownership checking remain.

Passing host checks: per-function/closure extraction with aliases and BPF
codegen; compiled-export/version/SCC planning; aggregate ABI, recursive pointee,
constant/state conflicts and global/static placement; private MC helper BTF;
source BTF recovery and KOperation pointer-result metadata with identical
executable bytes; scope effects; scalar/graph continuations; assembly-call and
opcode differentials; section/alternative differentials; 24 KOperation data
checks; runtime transactions; ELF program sets and component entrypoint linking.
Native oracle calls in these host tests are diagnostics, not in-kernel native
substitution or KVM evidence.

Raw logs: `results/u-transitional-removal-20261006/`. Kernel build cache:
`.build/u-endstate-kernel/`; compiler cache: `.build/u-endstate-compiler/`.
Obsolete own kernel/pilot caches were removed; historical generators were
neither restored nor called. No large image or whole-kernel IR was put in results.

Measurement: no new KVM admission or execution claim. Latest M2 headline is
0/21,462 configured-image functions **confirmed** closure-complete; actual
admission share and all-eBPF BusyBox boot are unmeasured. This cleanup establishes
no additional confirmed closure; prior native-route counts remain historical.

## Follow-up audit: retained native storage and stale drivers

- `tools/componentizer/btf_storage_types.h: nativeStorageRoots/nativePerCpuStorage` — Types extern `.ksyms` storage and native helper 154; keep only exact source storage definitions and ordinary constant addresses.
- `tools/componentizer/btf_type_pass.cpp: native global recovery` — Imports erased native pointer VAR declarations; source definition layout recovery remains.
- `tools/componentizer/test_btf_globals.py` and `test_btf_type_ir.cpp: global modes` — Fixture generation for imported native pointer slots; retire those modes.
- `tools/componentizer/test_btf_native_storage.cpp/.py` — Native extern aggregate storage fixtures; replace with compiled-storage diagnostics.
- `tools/componentizer/plan/test_asm_dynamic_gs.cpp` — Test adapter replaces native per-CPU helper 154; its paired native test was retired.
- `tools/componentizer/plan/x86_codegen_round.py` — Invokes retired arena ABI and generated native bindings.
- `tools/componentizer/plan/x86_ir_round.py` — Uses the retired native/arena candidate planner and text-classified service imports.
- `tools/componentizer/plan/service_dwarf_compare.py` — Depends on the retired native service/cut planner.
- `tools/componentizer/component_link/test-link.sh: native import/stub/entry cases` — Invokes deleted native binding and substitution options; compiled linking, ordinary imports and placement tests stay.
- `tools/componentizer/migrate/README.md: arena workflow` — Instructions invoke retired native arena migration routes; C++ BTF migration generation stays.

This is a removal/build follow-up, not an admission or running gain. The current
confirmed closure-complete count remains 0/21,462 before this step.

Follow-up result (2026-10-07): native pointer-global imports and per-CPU helper
154 recovery are removed. Storage facts require an allocated compiled
definition with exact source BTF and debug layout; extern/native slots produce
no facts. Ten storage diagnostics pass (layout/bounds/ambiguity/extern/metadata
refusals), along with source BTF and KOperation type tests and the repaired
20,000-call compiled-link host test. Executable bytes remain unchanged.
A first/second-pass annotation difference was fixed by completing DIBuilder's
retained parameters before annotating ordinary BPF calls. Old arena/native
round drivers and service comparison were deleted. Migration instructions
now describe only the retained C++ generator. Raw:
`results/u-endstate-storage-20261007/`. No kernel change or KVM gain;
confirmed closure count remains 0/21,462.

## Follow-up audit: remaining retired reports and tool instructions

Inventory before removal, 2026-10-07:

- `tools/componentizer/migrate/version_report.py` — Generates a live native eventfd takeover/arena rollback report for a retired route experiment; the independent C++ BTF migration compiler and host test stay.
- `tools/componentizer/whole_kernel/summarize.py` — Reports the removed synthetic native-caller/arena census as the tool's aggregate result; end-state closure accounting is workstream M2's current measurement.
- `tools/componentizer/whole_kernel/build-libbpf-syscall-probe.sh` — Python patches libbpf source to use the removed native entry flag; use upstream libbpf with a supported test-bed configuration.
- `tools/componentizer/whole_kernel/README.md: cut/import/address/entry/arena/retry instructions` — Advertises deleted native bindings, native object identity and post-codegen repair; replace with the retained per-function and full-closure extraction interface.
- `tools/componentizer/whole_kernel/STATUS.md`, `global-baseline.md`, `NATIVE-GLOBALS.md` — Historical native admission/binding reports; move to `archive/history/`, not current tool status or build instructions.
- `tools/componentizer/component_link/test-import-debug.py: fixture .ksyms section and unbound extern FUNC BTF` — Marks a compiled-provider fixture as a native kernel import; replace with ordinary unresolved symbols followed by actual compiled-body linking and defined BTF checks.

No kernel source change is needed for these remnants. Lifting, idiom analysis,
source closure extraction, compiled linking, BTF migration, epochs and
KOperations remain. This audit claims no additional admitted/running function.

Delivery: the two retired report generators and libbpf source patcher are
deleted. The three historical tool reports move under
`archive/history/toolchain-before-end-state/whole-kernel/`; current tool
instructions cover only the retained extraction interface. Compiled imports
remain ordinary unresolved symbols until their source bodies are linked.
The updated module/cached-unit diagnostic checks defined provider FUNC BTF,
the scalar prototype and actual libbpf object opening, with no `.ksyms` fixture.

Retained C++ splitter and migration compiler builds pass. Host diagnostics
pass for source aliases, one function per unit, complete direct closures,
compiled linking/BPF codegen (201 differential inputs per form), provider BTF,
and migration fields/defaults/bounds/ambiguity/version binding. Raw:
`results/u-removal-reports-20261007/`. No new KVM claim; latest U write pilots
remain 2 compiled / 2 admitted / 2 running on 1,024 paired cases in
`results/u-field-closures-20261007/final/`. General effect idioms remain open.

Completed removal/storage raw directories cited above are now preserved as
`results/u-transitional-removal-20261006.tar.gz` and
`results/u-endstate-storage-20261007.tar.gz` with their original member paths.
The current field-pilot evidence stays available for the closure join.

The retained section-feature capture orchestration also drops its stale global
KVM lock, following the maintainer's superseding resource instructions.
Shell syntax passes; feature capture is not rerun or newly claimed here.

## Follow-up audit: differential takeover harness

Inventory before removal, 2026-10-07:

- `tools/difftest/check-coverage.sh` — Gates generated packages on old native-object takeover rows, route masks and retired generators; not closure-complete admission.
- `tools/difftest/check-drivers.sh` — Validates only the retired native char/net/veth route drivers and their generated-package manifest.
- `tools/difftest/kvm-run.sh` — Builds and launches the native-route adapter harness used by those substitution drivers; current closure pilots have independent BPF/native guests.
- `tools/difftest/packages.tsv` — Names native file-operations/netdev takeovers and their retired generation/driver pipeline; retain only its historical record.
- `tools/difftest/composed-shapes.tsv` — Names native address-entry/callback-route provider selections and fallback counters; retain only its historical record.
- `tools/difftest/check.sh: package coverage and driver invocations` — Runs the two retired route gates as part of an otherwise independent comparator self-test.
- `tools/difftest/char_adapter.h`, `char_adapter_example.c: native file-operations routing instructions` — Propose taking over a native device node; keep the inert host adapter interface without this route recipe.
- `tools/difftest/net_adapter.h`, `linux_net_adapter.c: component route and shared-native-stack instructions` — Advertise native netdev takeover; keep the separate native oracle engine and test interface.
- `tools/difftest/README.md`, `tools/difftest/STATUS.md` — Advertise retired generators, routes, masks and substitutions as current execution evidence; move those reports to history and document only retained diagnostics.
- `archive/history/retired-experiments/modules/char/difftest-adapter.c` — Opens native device nodes and attaches a compiled provider through the removed fops route, then dispatches ordinary syscalls to the native object.
- `archive/history/retired-experiments/modules/char/run-difftest-kvm.sh` — Builds generated native-route packages and invokes the retired KVM runner with the char takeover adapter.
- `archive/history/retired-experiments/modules/net/difftest-adapter.c` — Opens native dummy/veth devices, installs compiled providers through the removed netdev route and reports native-route counters.
- `archive/history/retired-experiments/modules/net/run-difftest-kvm.sh`, `run-difftest-veth-kvm.sh` — Build and launch those native netdev takeovers through retired package/route helpers.

The seeded trace generator, byte-stream comparator, Linux syscall oracle,
deliberately incorrect host adapters and optional host test interfaces remain.
They establish comparator diagnostics, not eBPF closure admission. The C++
lifter, idiom passes, compiled linking/runtime, epochs, migration and
single-instruction KOperations remain outside this removal. No new native
caller helper or coexistence mechanism is introduced.

Delivery: the two takeover/generator gates and KVM launcher are deleted,
along with the five char/net route adapter/driver callers. The old manifests,
README and status move to
`archive/history/toolchain-before-end-state/difftest/`. Retained char/net
interfaces no longer advertise native object routing; the comparator self-test
no longer invokes takeover coverage gates. All six identical-oracle controls
pass and all six deliberately incorrect adapters are detected (seed 7,
400 requested operations). Both retained shell scripts pass syntax checks.
Raw: `results/u-difftest-removal-20261007/host-controls.log` and
`comparator-logs.tar.gz` in that directory. The experiments retains traces,
full byte-stream logs and divergence output, without build executables.

No kernel source/build changes or new KVM claim accompany this follow-up.
U's distinct scoped source pilots remain six compiled / six admitted / six
running (+0); ownership transfer, locking and shared-object authority are still
open. The current canonical accounting remains workstream M2's separate join.

## Follow-up audit: retained FENTRY admission

Inventory before removal, 2026-10-07:

- `kernel/kernel/ebpfos/admission.c: ebpfos_check_program tracing/FENTRY alternative` — Admits native-function tracing entries with an attached native BTF signature; remove this alternative while retaining component admission for the existing direct fixture/program contexts.
- `kernel/kernel/ebpfos/koperation.c: ebpfos_kprog_component_filter tracing/FENTRY alternative` — Grants component KOperations to that retired native-caller tracing route; remove the alternative without changing upstream verifier rules, limits or KOperation instruction semantics.
- `tools/component-gen/elf_audit.py` — Orphaned retired generator/admission library: produces code through Python with regex inspection of IR and a synthetic ELF/map/tool identity contract; current code production and type analysis are C++ LLVM/libbpf.
- `tools/componentizer/plan/x86_report_round.py` — Orphaned report for the deleted partial-import/native-entry codegen round; retains the takeover metric and cannot supply complete-closure evidence. Current closure accounting stays in workstream M2.
- `tools/componentizer/FOREIGN_HANDLES.md` — Advertises the deleted opaque native-handle lowering, arena compatibility and native network effect route; experiments the report instead of presenting it as a current compiler interface.
- `tools/componentizer/indirect/README.md` — Documents deleted native identity/import dispatch, ABI packaging and arena runtime fallbacks; experiments the historical report and describe only retained assembly/stack diagnostics.
- `tools/componentizer/compose/README.md: native boundary and arena workflow` — Sends unresolved linked declarations into a deleted native-import boundary; replace that recipe with complete compiled-closure requirements.
- `tools/componentizer/BTF-TYPES.md: native import and FENTRY argument contracts` — Describes deleted native exports and native-caller admission as consumers of type recovery; retain source/BTF recovery and ordinary compiled-call typing, which grant no pointer trust or ownership.

The generic compiled-component publication, type/layout compatibility,
epochs, migration, rollback and single-instruction KOperations stay. These
remaining context filters do not establish an all-eBPF runtime; the retained
reference implementation still needs compilation and complete closure proofs.

Delivery: kernel `e5604910b` removes both FENTRY alternatives and was pushed
before the parent pin. The retired Python generator library and native-era
round report are deleted. Foreign-handle and indirect-route documentation
move to history; retained compiled-link and BTF documentation no longer
advertise native import, caller-entry or arena fallbacks.

The full LLVM 18 `bzImage` build passes in the reused
`.build/u-endstate-kernel` directory. Retained runtime transaction,
ELF program-set and component closure-entrypoint host checks pass. The ELF
host test deliberately exercises a mock load rejection; that is not an
admission claim. Old objects for previously deleted kernel routes and
helpers were removed from this build directory. Raw build output is compressed
at `results/u-fentry-removal-20261007/kernel-build.log.gz`; the same directory
contains the host logs and exact test-bed configuration.

The counter closure regression on the rebuilt image passes in separate real
four-vCPU native/BPF KVM guests: `__file_ref_put` and
`__file_ref_put_badval`, two compiled / two admitted / two running,
1,024 paired cases and zero differences. Stock verification processes
182 instructions. Source IR/BTF is the pinned `2d3e88d9f` configuration;
the execution test bed is explicitly the rebuilt `e5604910b` image, not
that canonical kernel revision. Exact identities, commands, closure audit,
verifier output and both guest logs are under
`results/u-fentry-removal-20261007/counter-regression/`. Images and IR remain
in `.build/`. This proves only the existing private numeric-counter fixture;
object ownership, destruction and concurrent synchronization remain open.

This cleanup moves no coverage count: U remains six distinct scoped source
pilots compiled / admitted / running (+0 each). M2's latest joined headline
is 13/21,462 configured functions, with arbitrary kernel entry contexts,
full subsystem admission and all-eBPF boot still unproven.

## Follow-up audit: orphaned native-entry field grants

Inventory before removal, 2026-10-07:

- `tools/componentizer/idioms/field_grants.cpp` — Generates per-root native-BTF field permissions from a manually supplied publisher table for the deleted native-entry write interface; it neither derives each function's source write set nor has a retained consumer.
- `experiments/m2-busybox-set/run-write-pilots.py` — Builds grants and runs the deleted native-cohort binding/substitution pipeline; it is not a complete compiled closure test.
- `experiments/m2-busybox-set/write-permissions.tsv` — Hand-selected permissions for that removed native-caller entry; experiments as experimental input, not current field authority.
- `experiments/m2-busybox-set/WRITE-PILOTS.md`, `write-pilots-2d3e88d-20261006.tsv` — Native-entry substitutions/counters and stale reproduction instructions; experiments the historical result and retain no active route recipe.

The retained C++ `write_contract.cpp` computes source scalar/range facts from
original LLVM/BTF and grants no verifier authority. Its private-storage
closure pilots, current measurement, MC lifter, idiom analyses, compiled
linking/runtime algorithms, epochs, migration and KOperations stay.

The same dependency audit identifies these retired caller/recipe paths:

- `experiments/m2-busybox-set/design-coverage.json` — Unused design list credits native-caller pilots as current effect designs; experiments these historical scopes.
- `experiments/m2-busybox-set/prepare-unified-round.py` — Prepares deleted native imports, typed native entries and native substitutions.
- `experiments/m2-busybox-set/test_prepare_unified_round.py` — Tests that retired native recipe and has no retained pipeline consumer.
- `experiments/m2-busybox-set/resume-unified-build.py` — Executes a frozen copy of the removed native-cohort compiler pipeline; recorded results remain readable without executing it.
- `experiments/m2-busybox-set/composed-runner.c` — Installs native function routes and records fallback/native-import counters during BusyBox.
- `experiments/m2-busybox-set/run-composed-kvm.sh` — Builds and launches that native substitution runner.
- `experiments/m2-busybox-set/composed-oracle.md` — Advertises native-route execution and retired reproduction commands; experiments the result.
- `archive/experiments/lk-component-linker/route.py` — Generates native-entry routing packages and staged writeback from the removed function-route pipeline.
- `archive/experiments/lk-component-linker/import-bridges.py` — Generates kfunc bridges to native fallback/stable native-entry stubs.
- `archive/experiments/lk-component-linker/build-component.py` — Uses the deleted native-cohort code-production recipe around the retained C++ linker.
- `archive/experiments/lk-component-linker/bundle-runner.c` — Installs function substitution routes and measures native calls/fallbacks.
- `archive/experiments/lk-component-linker/collection-runner.c` — Publishes collections behind the same native function routes.
- `archive/experiments/lk-component-linker/run-bundle-kvm.sh` — Launches those native substitution/bundle runners.
- `archive/experiments/lk-component-linker/slot-runner.c` — Calls compiled providers through a native direct-slot device and counts native caller invocations.
- `archive/experiments/lk-component-linker/run-slots-kvm.sh` — Builds and launches the deleted native slot-entry pipeline.
- `archive/experiments/lk-component-linker/native-context-run.c` — Reuses removed native caller entry/argument runners to execute compiled providers.
- `archive/experiments/lk-component-linker/run-native-context-kvm.sh` — Builds and launches that native caller context.
- `archive/experiments/lk-component-linker/run-source-caller-kvm.sh` — Runs substituted compiled functions from an unchanged native kernel caller.
- `archive/experiments/lk-component-linker/run-pointer-entry-kvm.sh` — Runs compiled pointer entries through a native caller object oracle.
- `archive/experiments/lk-component-linker/typed-export-refusal-run.c` — Uses the removed typed native-entry publication runner.
- `archive/experiments/lk-component-linker/typed-export-refusal.bpf.c` — Fixture tags target that deleted native-entry ABI and its publication controls.
- `archive/experiments/lk-component-linker/README.md` — Current instructions propose removed native routes, caller entries and generated bridges; experiments and document retained diagnostics.
- `archive/experiments/lk-component-linker/STATUS.md` — Native coexistence rounds and counters belong in history, not current end-state status.
- `archive/experiments/lk-component-linker/COORDINATION.md` — Old native bridge/route implementation instructions belong in history.
- `archive/experiments/u-imports/raw_field_load.c` — Loads handwritten field grants through the removed native BTF-write/FENTRY interface.
- `archive/experiments/u-imports/run-raw-field-kvm.sh` — Builds and launches that retired field-permission probe.
- `archive/experiments/u-imports/ARGUMENT-WRITES-6531.md` — Advertises native argument-write admission and helpers; experiments rather than retain the old route recipe.
- `archive/experiments/lk-component-linker/run-cycle-kvm.sh` — Driver imports the removed native-bridge generator and retired publication-package planner; retain its eBPF-to-eBPF fixture/model sources, not this obsolete recipe.
- `archive/experiments/lk-component-linker/test-imports.py` — Compatibility launcher for the removed native-era package test; retained compiled-link tests live in `tools/componentizer/component_link/`.

Delivery: 25 orphaned code/driver/test paths are deleted, including the C++
field-grant generator. Nine old inputs or reports move to history; LK's
current README/status describe retained compiled-link diagnostics. The
eBPF-to-eBPF cycle sources and source-derived write contracts remain. No
native argument helper, manual grant generator or frozen native-cohort
pipeline is rebuilt or used for comparison.

The retained C++ linker rebuild and host regression pass (20,000 compiled
calls and BPF codegen), as do runtime transaction controls (100,000 calls),
ELF program-set controls and compiled closure-entrypoint checks. The ELF
test intentionally checks a mock load rejection; it is not stock admission.
All 122 remaining M2 host tests pass in the shared checkout, including
concurrent M2 edits not included in this removal commit. Raw logs are in
`results/u-field-route-removal-20261007.tar.gz`. This step changes no kernel
code or image; the retained `e5604910b` full LLVM 18 image build is recorded
above. No new KVM execution is claimed for this removal.

This step adds zero compiled/admitted/running source pilots: U remains seven
distinct scoped functions (7 -> 7). M2's latest evidence join now includes
the earlier HChaCha pilot and V's event reader pair: 16/21,462 configured
functions closure-complete, versus 13 before that join. That +3 belongs to
those pilots, not this removal. Complete subsystem/switching admissions
remain zero and all-eBPF boot/BusyBox remains untested.

## Follow-up audit: obsolete native test entrypoints

Inventory before removal, 2026-10-07:

- `tests/component-function-route/run-kvm.sh` — Launches native function substitution and fallback-counter tests through the removed route ioctl.
- `tests/component-function-route/runner.c` — Installs native function routes, invokes native Linux callers and counts native fallbacks.
- `tests/component-native-drain/run-kvm.sh` — Launches pipe-object takeover/drain tests through the removed native file-operation route.
- `tests/component-native-drain/runner.c` — Attaches native pipe objects to routes and tests native invocation counters and takeover gates.
- `tests/component-entry-root/run-kvm.sh` — Combines native import/arena adapters, post-codegen repairs and the retired per-function loader.
- `archive/experiments/f-per-function/build.sh` — Builds the retired native-entry/arena/poll-route unit producer.
- `archive/experiments/f-per-function/unit_pass.cpp` — Emits native fentry argument adapters, arena tags and native poll effects; current complete-closure extraction uses the retained C++ splitter.
- `archive/experiments/f-per-function/load.c` — Loads manual native BTF field permissions, native fentry retries and arena compatibility maps.
- `archive/experiments/f-per-function/run.py` — Invokes deleted Python code producers and native import/poll routes rather than the current complete-closure pipeline.
- `archive/experiments/f-per-function/run-kvm.sh` — Launches that native-entry/field-permission/arena loader.
- `archive/experiments/f-per-function/typed_probe.c` — Fixtures target the retired native-entry/arena-tag producer.
- `archive/experiments/f-per-function/select-typed-retries.py` — Selects retries into that removed native fentry caller ABI.
- `archive/experiments/u-imports/check-lower.sh` — Invokes the deleted native import wrapper/rename and Python code-production recipe.
- `archive/experiments/u-imports/run.sh` — Builds generated native registrations and arena compatibility adapters through removed producers.
- `archive/experiments/u-imports/load_cut_set.py` — Post-processes BPF map exports and loads native-cut imports/manual permissions through the removed loader.
- `archive/experiments/u-imports/test_load_cut_set.py` — Tests that retired native-cut loader and imports its deleted ELF mutator.
- `archive/experiments/u-imports/test_argument_writes.py` — Tests native import registration from manually supplied argument-write permission facts.
- `archive/experiments/u-imports/test_argument_storage.cpp` — Includes the deleted native authority generator to test its native-caller permission storage.
- `archive/experiments/u-imports/test_field_authority.py` — Generates permissions for native BTF arguments through the removed native registration tool.
- `archive/experiments/u-imports/test_tracing_authority.py` — Tests native import registration/fallback for native tracing entries.
- `archive/experiments/u-imports/generated_kfunc_probe.bpf.c` — Calls a native kernel function to probe its generated registration.
- `archive/experiments/u-imports/generated_kfunc_load.c` — Loader exists solely to measure the retired generated native registration probe.
- `archive/experiments/u-imports/run-generated-kfunc-kvm.sh` — Builds and runs that native registration probe.
- `archive/experiments/u-imports/run-spin-pilot.py` — Builds native lock guards and caller routes using deleted or frozen native-cohort producers.
- `archive/experiments/u-imports/spin-guard-probe.bpf.c` — Calls native lock-guard wrappers on a native task object through fentry.
- `archive/experiments/u-imports/ref_probe.bpf.c` — Calls generated native fget/fput wrappers instead of compiled ownership producers.
- `archive/experiments/u-imports/tracing_generated_probe.bpf.c` — Probes generated native kfunc registration from fentry.
- `archive/experiments/u-imports/tracing_nonsleep_probe.bpf.c` — Probes a retired multi-instruction native memory-barrier effect from fentry.
- `archive/experiments/u-imports/tracing_tsc_probe.bpf.c` — Probes a retired tracing-entry effect interface; current MC/KOperation lowering stays.
- `archive/experiments/u-imports/tracing_atomic_probe.bpf.c` — Probes a retired native tracing-entry atomic effect interface.
- `archive/experiments/p-planner/loop-steps/run-kvm.py` — Rewrites a native function-route runner and launches compiled loops from native callers.
- `archive/experiments/p-planner/loop-steps/kvm-entry.c` — Binds native caller arguments through removed token accessors.
- `archive/experiments/p-planner/loop-steps/run-direct-slot.py` — Builds a native ioctl/slot dispatch testbed and native child-call registration.
- `archive/experiments/p-planner/loop-steps/direct-slot-kernel.c` — Implements native ioctl and kfunc calls into compiled slot providers.
- `archive/experiments/p-planner/loop-steps/direct-slot.h` — Defines the native slot-caller ioctl/transport ABI.
- `archive/experiments/p-planner/loop-steps/direct-slot.bpf.c` — Targets that native slot/child-call dispatch ABI.
- `archive/experiments/p-planner/loop-steps/direct-slot-runner.c` — Publishes providers for and invokes the native slot device.
- `archive/experiments/p-planner/loop-steps/run-published-slot.py` — Uses removed native entry/binding producers and the native slot testbed.
- `archive/experiments/p-planner/loop-steps/published-runner.c` — Invokes compiled providers from the retired native slot device.
- `archive/experiments/p-planner/loop-steps/published-raw-fixture.cpp` — Adapts the removed native route publication ABI to its native slot test context.
- `archive/experiments/p-planner/loop-steps/direct-entry-native.c` — Oracle stub consumes the retired native caller entry ABI and argument transport.
- `archive/experiments/p-planner/loop-steps/native-entry.c` — Emits removed native token argument accessors; replace its host-only test use with a typed fixture context.
- `archive/history/retired-experiments/p-planner/source-caller/run-kvm.py` — Builds native source caller substitution, fallback binding and dispatch fixtures.
- `archive/history/retired-experiments/p-planner/source-caller/fixture.c` — Implements the native ioctl/caller slot/fallback test device.
- `archive/history/retired-experiments/p-planner/source-caller/run.c` — Publishes and calls that native caller substitution fixture.

The old U/F, entry-root, loop-step slot and source-caller reports move to
`archive/history/toolchain-before-end-state/`; their native admission/takeover
counts are historical only. Current READMEs point at retained complete-closure
work. The loop-step host regression keeps checkpoint, result-publication and
resume checks, using typed host fixture storage without native token argument
helpers. It is a host model, not a KVM or ownership claim. The MC lifter,
source/BTF/idiom analyses, complete compiled linking, component runtime
algorithms, epochs, migration and KOperations stay.

Delivery: all 45 code/driver/test paths in this follow-up inventory are
deleted. Twenty-five old README/status/report paths move to history. Four
current READMEs describe retained source-closure work and diagnostic inputs.
The loop regression now passes its pointers through a typed host fixture
context, with no native token argument/output helpers. The C++ loop pass
rebuilds; all eleven 1,000-case host comparisons pass, including final-only
result publication, resumable memory effects, snapshots, derived pointers,
forward/reverse walks and copies. Existing unsupported-loop refusals and BPF
codegen checks pass too. These are compiler/model diagnostics, not stock
admission or KVM execution.

Retained runtime, ELF program-set and compiled closure-entrypoint host checks
pass, as do all 122 M2 host tests in the shared checkout. Raw logs:
`results/u-native-test-removal-20261007.tar.gz`. Kernel code and the image
are unchanged; the previous retained full LLVM 18 image build is cited above.
The latest source metric stays U 7 compiled / 7 admitted / 7 running and M2
16/21,462 closure-complete functions: +0 from this cleanup. Complete subsystem
and switching counts remain zero; all-eBPF boot/BusyBox is untested.

The dependency audit also finds remaining native performance launchers under
`archive/history/retired-experiments/s-composed-perf/`, including `check-root-locator.sh`,
`check-native-drain.sh` and `run-slot-kvm.sh`. Those launchers and the README
already contain another workstream's uncommitted edits. They are left untouched
under the shared-checkout rule, and cannot run on the current kernel: the
native route/caller APIs and the drivers they invoke have been removed.
Their old native benchmark fixtures need a separate removal step; this
follow-up does not claim that every experimental recipe is eliminated.

## Follow-up audit: native performance fixtures

Inventory before removal, 2026-10-07:

- `archive/history/retired-experiments/s-composed-perf/bridge-fixture.c` — Native ioctl device calls compiled providers through native caller routes and counts fallbacks.
- `archive/history/retired-experiments/s-composed-perf/bridge-fixture.h` — Defines the retired native bridge binding, invocation and fallback-counter ioctl ABI.
- `archive/history/retired-experiments/s-composed-perf/bridge-run.c` — Publishes providers to that native bridge and invokes its mixed native/compiled caller.
- `archive/history/retired-experiments/s-composed-perf/aggregate-result-owner.c` — Native ioctl device invokes compiled result providers from native callers and compares native fallbacks in the same runtime.
- `archive/history/retired-experiments/s-composed-perf/aggregate-result-run.c` — Binds compiled aggregate-result providers to that native caller device.
- `archive/history/retired-experiments/s-composed-perf/aggregate-result-negative.bpf.c` — Tests native entry result channels and native caller aggregate-return restrictions.
- `archive/history/retired-experiments/s-composed-perf/slot-bench.c` — Implements native slot callers, native fallback wrappers, generated native kfunc registration and borrowed native object transport.
- `archive/history/retired-experiments/s-composed-perf/slot-bench.h` — Defines that native slot device and native caller argument/result transport ABI.
- `archive/history/retired-experiments/s-composed-perf/slot-program.bpf.c` — Targets native fentry caller slots and their argument, pointer-result and fault channels.
- `archive/history/retired-experiments/s-composed-perf/slot-run.c` — Publishes to and invokes native caller slots, testing fallback counters and borrowed native objects.
- `archive/history/retired-experiments/s-composed-perf/slot-body.h` — Workload helper used only by the retired native slot fixture.
- `archive/history/retired-experiments/s-composed-perf/slot-linked.h` — Transport state used only by that native slot fixture.
- `archive/history/retired-experiments/s-composed-perf/bench.h` — Defines native benchmark, caller lease and staged scope ioctl transport; its consumers are retired.
- `archive/history/retired-experiments/s-composed-perf/scope-incomplete.bpf.c` — Exercises native route copy-in and incomplete staged writeback to force native fallback.
- `archive/history/retired-experiments/s-composed-perf/check-scope-flags.sh` — Launches the native staged-writeback fixture and requires native fallback counters.
- `archive/history/retired-experiments/s-composed-perf/scope-drain.c` — Invokes native function routes while testing staged result commit after native caller leases.
- `archive/history/retired-experiments/s-composed-perf/scope-probe.h` — Instruments the native route staged-writeback interval in a native test device.
- `archive/history/retired-experiments/s-composed-perf/root-drain.c` — Invokes native function routes and tests closed-route native fallback counters.
- `archive/history/retired-experiments/s-composed-perf/publish-run.c` — Installs native function substitutions and tracks compiled/native fallback invocation counts.
- `archive/history/retired-experiments/s-composed-perf/lease-probe.h` — Native slot-device instrumentation holds leases around native caller transport.
- `archive/history/retired-experiments/s-composed-perf/stage-profile.h` — Declares instrumentation and switches for native caller routing, scope copying and per-call accounting.
- `archive/history/retired-experiments/s-composed-perf/instrument-stages.py` — Regular-expression code producer modifies frozen native route sources and native caller instrumentation.
- `archive/history/retired-experiments/s-composed-perf/generate-bench.py` — Python code producer emits native function address timers and native route fixtures.
- `archive/history/retired-experiments/s-composed-perf/test-direct-abi.py` — Uses the removed Python native trampoline producer to test native caller fallback and argument bridges.
- `archive/history/retired-experiments/s-composed-perf/build-source-timer.sh` — Combines retained compiled timer code with arena adapters and post-codegen BPF assembly rewriting.

Regions removed from otherwise retained diagnostics:

- `archive/history/retired-experiments/s-composed-perf/measure.c` — Remove the native benchmark-device ioctl mode and its lease/profile transport, and the arena map-address adapter; retain plain compiled-program test-run timing, source timers and a separately invoked BusyBox oracle.
- `archive/history/retired-experiments/s-composed-perf/aggregate-result-fixture.h` — Remove native binding/result-counter ioctl transport; retain plain C aggregate layouts and declarations as ABI diagnostic inputs.
- `archive/history/retired-experiments/s-composed-perf/aggregate-result-native.c` — Remove the obsolete native-publication restriction comment; retain plain, uninstrumented source definitions as separate native ABI oracle inputs.

The clean compiled-to-compiled scalar caller/callee and `check-link.sh`,
C++ `time-source.cpp`, BTF/Clang ABI layout diagnostics, the generic
`component_graph.h` gate model, and read-only historical reports/tests stay.
The raw-tracepoint timer is only a test trigger for a directly linked compiled
body; it substitutes no native function. No native registration, caller slot,
staged writeback or fallback is needed by these retained diagnostics.

Already modified by another workstream, and not overwritten by this removal:

- `archive/history/retired-experiments/s-composed-perf/README.md` — Still describes the obsolete native performance routes.
- `archive/history/retired-experiments/s-composed-perf/build-bench-kernel.sh` — Builds a native route benchmark image.
- `archive/history/retired-experiments/s-composed-perf/run-composed.sh` — Runs native function substitution and native fallback comparisons.
- `archive/history/retired-experiments/s-composed-perf/run-guest.sh` — Launches that native substitution benchmark.
- `archive/history/retired-experiments/s-composed-perf/run-bridge-kvm.sh` — Launches the retired native argument/result bridge.
- `archive/history/retired-experiments/s-composed-perf/run-aggregate-result-kvm.sh` — Launches the retired native aggregate-result bridge.
- `archive/history/retired-experiments/s-composed-perf/run-slot-kvm.sh` — Launches native caller slot benchmarks.
- `archive/history/retired-experiments/s-composed-perf/run-slot-image-kvm.sh` — Builds and launches the native caller slot image.
- `archive/history/retired-experiments/s-composed-perf/run-slot-timing.sh` — Times native slot calls and fallback paths.
- `archive/history/retired-experiments/s-composed-perf/check-native-drain.sh` — Launches native object takeover/drain tests.
- `archive/history/retired-experiments/s-composed-perf/check-root-locator.sh` — Launches native route root-locator/drain tests.
- `archive/history/retired-experiments/s-composed-perf/check-gate-kvm.sh` — Its generic gate model stays, but the surrounding image recipe still depends on retired native benchmark generation.

Their uncommitted edits are a shared-checkout constraint under `CONTRIBUTING.md`;
they are not runnable product paths on the current kernel, and this inventory
does not claim their deletion. The untracked `runner-env.sh` is also foreign.
The end-state lifter, idiom passes, complete compiled linking, runtime reference
algorithms, epochs, migration and single-instruction KOperations remain.

Delivery: all 25 clean code/producer/transport paths in this performance
inventory are deleted. The measurement driver retains only plain BPF timing,
compiled source timers and separate BusyBox oracle invocation; its native
ioctl mode and arena map adapter are gone. Aggregate layouts stay as plain
ABI diagnostic inputs, without native binding or fallback-counter transport.

Retained C++ scalar linking passes direct, transitive, ABI-mismatch and
ambiguous-provider checks and BPF codegen. The C++ timer rebuilds and produces
both standalone and directly linked timer objects. The BTF/Clang ABI diagnostic
rebuilds and confirms its five layout-equality/ABI-difference cases; the plain
aggregate header and libbpf measurement driver compile. Seven historical timing
report tests and the trace-boundary diagnostic pass. Retained runtime tests
pass 100,000 calls with no mixed versions, and the ELF program-set and compiled
closure-entrypoint host checks pass. All 122 M2 host tests pass in the shared
checkout. Raw logs: `results/u-perf-route-removal-20261007.tar.gz`; build
outputs stay under `.build/u-endstate-compiler/perf-host/`.

No kernel change, new KVM execution or admission gain is claimed. The retained
kernel `e5604910b` full LLVM 18 build remains the latest removal build. U's
scoped compiled/admitted/running count remains 7 -> 7; the canonical M2
closure-complete headline remains 16/21,462 (+0 this cleanup), with zero
complete subsystem/switching admissions and all-eBPF boot/BusyBox untested.
The twelve foreign dirty launchers/documents listed above and untracked
runner environment are preserved; their removal remains blocked by the
shared-checkout no-overwrite rule, not by a retained native runtime API.

## Follow-up audit: orphaned native takeover experiments

Inventory before removal, 2026-10-07. These are clean, tracked callers,
producers and test adapters for APIs already removed from the current kernel.
Reports are retained in history; no frozen producer is executed.

- `archive/experiments/e1-carrier/arena_entry.h` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/arena_services.h` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/difftest_adapter.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_component.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_poll.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_arena_from.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_from.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_irq_arena.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_lock_arena.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_lock_map.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_locked_section.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_signal.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_probe_to.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_read.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_release.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/entry_write.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/execute.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/execute.h` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/extract.py` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/l1_effects.h` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/load.c` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/pipe_shim.h` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/run-difftest.sh` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/e1-carrier/run.sh` — Native pipe caller takeover, arena compatibility or its retired native effect-service build/test adapter.
- `archive/experiments/g-migrate/arena-probe.bpf.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/arena-workload.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/brd-oracle.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/char-rollback.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/live.h` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/oracle.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/quiesce-workload.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/run-char-smoke.sh` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/run-kvm.sh` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/g-migrate/workload.c` — Exports or takes over native Linux objects through the removed G/native route and arena transport.
- `archive/experiments/i-indirect/slot/fixture.c` — Native caller slot binding, invocation transport or its retired test fixture.
- `archive/experiments/i-indirect/slot/fixture.h` — Native caller slot binding, invocation transport or its retired test fixture.
- `archive/experiments/i-indirect/slot/run-kvm.sh` — Native caller slot binding, invocation transport or its retired test fixture.
- `archive/experiments/i-indirect/slot/run.c` — Native caller slot binding, invocation transport or its retired test fixture.
- `archive/experiments/i-indirect/typed-entry/fault.bpf.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/fixture.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/fixture.h` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/pointer-fault.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/pointer-run.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/run-kvm.sh` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/run-pointer-kvm.sh` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/run-wide-kvm.sh` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/run.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/wide-fault.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/experiments/i-indirect/typed-entry/wide-run.c` — Native caller argument/result bridge or its retired typed native-entry fixture.
- `archive/history/retired-experiments/modules/batch/admit.py` — Retired native service/package producers, generated native BTF binding headers or their admission loader.
- `archive/history/retired-experiments/modules/batch/load-admission.c` — Retired native service/package producers, generated native BTF binding headers or their admission loader.
- `archive/history/retired-experiments/modules/batch/prepare-admission.py` — Retired native service/package producers, generated native BTF binding headers or their admission loader.
- `archive/history/retired-experiments/modules/batch/run-admission-kvm.sh` — Retired native service/package producers, generated native BTF binding headers or their admission loader.
- `archive/history/retired-experiments/modules/batch/run.py` — Retired native service/package producers, generated native BTF binding headers or their admission loader.
- `archive/history/retired-experiments/modules/block/arena-load.c` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/arena-string-probe.bpf.c` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/audit-foreign.sh` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/compile-brd.py` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/effect-probe.bpf.c` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/fixed-arena-root.bpf.c` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/generate-bops-route.py` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/route-native-test.c` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/block/run-brd-native.sh` — Remove the optional native-route caller branch; retain the independent native brd workload oracle.
- `archive/history/retired-experiments/modules/block/run-effect-load.sh` — Generated native block routes, native effect wrappers or arena compatibility build/test adapter.
- `archive/history/retired-experiments/modules/char/absent-lifecycle.c` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/build-source-provider.sh` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/oracle.c` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/package.py` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/provider-wrapper.c` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/run-absent-lifecycle-kvm.sh` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/char/run-native-kvm.sh` — Native open-file takeover and native iterator effect wrappers or their build/package/test adapter.
- `archive/history/retired-experiments/modules/fs/oracle.c` — Native file-operation takeover and its native/compiled caller comparison fixture.
- `archive/history/retired-experiments/modules/fs/run-native-kvm.sh` — Native file-operation takeover and its native/compiled caller comparison fixture.
- `archive/history/retired-experiments/modules/net/abi_fixture.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/arena-runtime.h` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/build-abi-pass.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/build-source-provider.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/build-veth-source-provider.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/compile.py` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/dummy-provider.bpf.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/dummy-source-wrapper.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/generate-netdev-route.py` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/oracle.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/package.py` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/route-control.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/run-native-kvm.sh` — Remove native route-control/provider overlay and substituted-init hooks; retain the independent dummy/veth workload oracle.
- `archive/history/retired-experiments/modules/net/run-route-kvm.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/run-takeover-kvm.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/run-veth-takeover-kvm.sh` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/net/veth-provider.bpf.c` — Native netdev takeover, native effect wrappers or arena compatibility producer/build/test adapter.
- `archive/history/retired-experiments/modules/null_blk/bops-postentry-oracle.c` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/build-source-provider.sh` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/generate-mqops-route.py` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/oracle.c` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/package.py` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/postentry-fault.bpf.c` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/provider-wrapper.c` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/run-bops-postentry-kvm.sh` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/null_blk/run-native-kvm.sh` — Native request-queue takeover and native block effects or their build/package/test adapter.
- `archive/history/retired-experiments/modules/restricted/bandwidth-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/config-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/fault.bpf.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/hpet-fault.bpf.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/hpet-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/load.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/nbd-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-bandwidth-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-hpet-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-load-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-nbd-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vblk-config-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vblk-drain-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vconsole-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vnet-config-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vnet-rx-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vnet-tx-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vnet-tx-zero-weight-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-control-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-drain-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-event-drain-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-rng-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-stats-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/run-vq-wake-kvm.sh` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-balloon-stats-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-balloon-wake-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-blk-config-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-blk-request-drain-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-console-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-control-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-net-config-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-net-rx-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-net-rx-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-net-tx-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-rng-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-scsi-control-drain-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/virtio-scsi-event-drain-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/vq-drain-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/vq-event-drain-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/modules/restricted/vq-request-drain-provider-oracle.c` — Native device callback takeover and native restricted effect services or their test fixture.
- `archive/history/retired-experiments/w-blocking/eventfd-oracle.c` — Exercises removed native eventfd blocking routes or native wait services.
- `archive/history/retired-experiments/w-blocking/run-eventfd-kvm.sh` — Exercises removed native eventfd blocking routes or native wait services.
- `archive/history/retired-experiments/w-blocking/run-kunit-kvm.sh` — Exercises removed native eventfd blocking routes or native wait services.
- `archive/history/retired-experiments/z-componentizer/arena-root-probe.bpf.c` — Native eventfd takeover or arena compatibility build/load fixture.
- `archive/history/retired-experiments/z-componentizer/load.c` — Native eventfd takeover or arena compatibility build/load fixture.
- `archive/history/retired-experiments/z-componentizer/route-eventfd.c` — Native eventfd takeover or arena compatibility build/load fixture.
- `archive/history/retired-experiments/z-componentizer/run-kvm.sh` — Native eventfd takeover or arena compatibility build/load fixture.
- `archive/history/retired-experiments/z-componentizer/run-route-kvm.sh` — Native eventfd takeover or arena compatibility build/load fixture.
- `archive/experiments/m3-components/pipe-version-workload.c` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `archive/experiments/m3-components/version-workload.c` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `archive/experiments/m3-components/version-publication.c` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `archive/experiments/m3-components/version-publication.h` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `archive/experiments/m3-components/run-pipe-version-kvm.sh` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `archive/experiments/m3-components/run-version-kvm.sh` — Takes over native pipe/eventfd objects and publishes accessors over exported arena copies; source/BTF ownership census stays.
- `tests/component-irq-admission/irq-test-module.c` — Native timer-to-provider IRQ route or its retired publication/admission fixture; the IRQ route ABI is removed.
- `tests/component-irq-admission/run-kvm.sh` — Native timer-to-provider IRQ route or its retired publication/admission fixture; the IRQ route ABI is removed.
- `tests/component-irq-admission/runner.c` — Native timer-to-provider IRQ route or its retired publication/admission fixture; the IRQ route ABI is removed.
- `tests/component-irq-admission/provider.bpf.c` — Native timer-to-provider IRQ route or its retired publication/admission fixture; the IRQ route ABI is removed.
- `tests/component-irq-admission/import-fault.bpf.c` — Native timer-to-provider IRQ route or its retired publication/admission fixture; the IRQ route ABI is removed.
- `tests/component-call-execution/package.py` — Imports the removed Python package producer; replace only its retained eBPF-to-eBPF test fixture metadata with a C fixture using current UAPI declarations.

Retain the current C++ MC lifter, idiom/source/BTF/ownership passes, complete
compiled component linking and runtime reference algorithms for eBPF-to-eBPF
calls, epochs, migration, rollback and KOperations. In particular, M3's
ownership tables/census and C++ migration/version passes stay: removing its
native object export/workload adapters does not remove layout analysis.
Read-only libbpf open audits, stock verifier pointer/loop diagnostics,
independent native tracing/control utilities and compiled XDP inputs stay.
The plain E1 guest-exit utility stays because the separate net oracle uses it.

The retained component-call, closure-dispatch and replacement model test
recipes use only compiled BPF callers/providers; their orphaned Python
package dependency is replaced with a C metadata fixture built against the
current UAPI. This fixture is not a product code producer or native caller
adapter. No full source-kernel closure, end-state compiled runtime or boot
proof is inferred from these model tests.

Old READMEs/status and reports from the retired experiment directories move
under `archive/history/toolchain-before-end-state/retired-takeover/`.
Current brief READMEs identify retained diagnostic inputs and point at
complete source-closure work. The foreign dirty performance launchers from
the preceding inventory remain untouched.

Additional dependency inventory before removal:

- `tools/ownership/test_field_version_consumer.py` — Calls the removed native registration/grant producer; current type-version checks remain in C++ ownership and compiled-component link tests.
- `archive/experiments/m3-components/README.md` — Archive the mixed old source-analysis/native takeover recipe; retain a current source/BTF census README without native publication instructions.
- `archive/experiments/m3-components/CPP-PORT.md` — Archive the old port report that instructs generated native registrations and the removed grant-consumer test.
- `archive/experiments/m3-components/STATUS.md` — Remove claims/instructions for the deleted U native permission consumer; retain census counts and label old takeover evidence as history.

Delivery: 160 obsolete code/producer/test paths are deleted and 98 old reports
are archived. Fourteen current READMEs identify retained inputs and source
analysis. The brd/net workload baselines retain their independent native
oracles with optional takeover/overlay hooks removed. M3's source/BTF census,
ownership tables and C++ migration/version tools remain. The sole native
field-grant consumer regression is removed with its deleted producer.

The retained eBPF-to-eBPF model test recipes now compile `package.c` for plain
typed-ABI metadata and initial private state; no code, native binding or write
authority is generated. The call, dispatch and replacement runners compile,
as do their BPF caller/provider fixtures, independent guest exit and compiled
XDP inputs. The read-only libbpf object audit compiles. Shell syntax checks pass
for all five changed recipes. Generic compiled linking passes 20 host cases
and incompatible aggregate layout/packing/size refusal. C++ BTF/version and
field ownership tools rebuild and pass their existing real-Clang layout and
ambiguity tests. The migration tool rebuilds and passes retained-field
forward/reverse projection, current-state/range checks and version refusal.
These builds/tests include concurrent M2 migration edits in the shared
checkout, which are not staged in the removal commit.

Retained runtime checks pass 100,000 calls with no mixed versions. The ELF
program-set mock rejection and compiled closure-entrypoint checks pass;
neither is a stock-admission claim. All 126 current M2 host tests pass. Raw:
`results/u-takeover-fixture-removal-20261007.tar.gz`; code/IR outputs stay in
`.build/u-endstate-compiler/takeover-host/`. No new kernel image or KVM run is
claimed; the retained kernel `e5604910b` full LLVM 18 build remains the latest
removal build. U stays 7 compiled / 7 admitted / 7 running (+0); M2's latest
canonical headline remains 16/21,462 closure-complete (+0 this cleanup), with
complete subsystem/switching admissions zero and all-eBPF boot/BusyBox untested.

The dependency audit now finds the removed native route/slot/generated-binding
symbols only in the previously listed foreign dirty performance launchers.
Those twelve launchers/documents and the untracked runner environment are
preserved under the shared-checkout rule; their removal remains an external
constraint. Current source/BTF analysis, MC/idiom passes, complete compiled
linking, epochs, migration, runtime reference algorithms and KOperations stay.

## Orphaned frozen compiler and binding recipes — 2026-10-07

Inventory before deletion. These clean paths survived earlier implementation
removals; none is an available end-state compilation or closure-test route.

- `archive/experiments/lk-component-linker/census.py` — Runs removed native import binding, arena ABI and post-codegen BTF rewriting; imports a deleted Python compiler driver.
- `archive/experiments/lk-component-linker/member_abi.py` — Parses LLVM IR and textual BTF with regular expressions to validate the retired native/member bridge ABI.
- `archive/experiments/lk-component-linker/run-kvm.sh` — Builds import stubs and the retired freplace binding loader rather than complete compiled component linking.
- `archive/experiments/lk-component-linker/probe.c` — Loads and substitutes generated import stubs with freplace exports using the deleted binding loader.
- `archive/experiments/lk-component-linker/export.bpf.c` — Export fixture for the retired freplace/stub binding experiment.
- `archive/experiments/lk-component-linker/target.bpf.c` — Caller fixture used only by the retired freplace/stub binding experiment.
- `archive/history/retired-experiments/p-planner/entry-root/build-current.sh` — Builds the deleted map-root/native entry adapter over saved old IR.
- `archive/history/retired-experiments/p-planner/entry-root/build-timer-current.sh` — Replays frozen native import binding and arena compatibility plugins before the deleted entry adapter.
- `archive/history/retired-experiments/p-planner/entry-root/run-current-kvm.sh` — Loads the obsolete map-root/native entry experiment.
- `archive/history/retired-experiments/p-planner/entry-root/run-timer-current.sh` — Loads the obsolete timer-root/native import and arena experiment.
- `archive/experiments/i-indirect/rerun.py` — Executes the deleted Python compiler driver from git history, including native calls, arena ABI and native binding snapshots.
- `archive/experiments/i-indirect/test_rerun_records.py` — Tests the obsolete frozen driver handoff rather than the retained C++ compiler.
- `archive/experiments/i-indirect/normalize-btf-parameters.py` — Rewrites ELF BTF names and linkage after code generation using deleted Python ELF parsers.
- `archive/experiments/i-indirect/normalize-cut-maps.py` — Rewrites map relocation instruction immediates and symbols in existing BPF objects after code generation.
- `archive/experiments/i-indirect/fixture.c` — Mixes compiled callback targets with native TSC/static-call targets through the removed dispatch mechanism.
- `archive/experiments/i-indirect/fixture-runner.c` — Resolves live native target addresses and checks counted native calls through the removed dispatch mechanism.
- `archive/experiments/i-indirect/run-fixture-kvm.sh` — Builds and loads the counted-native/static-call dispatch fixture.

The old indirect-workstream STATUS/compiler-interface reports and five entry-root
reports move to history. Retain the C++ component linker and subprogram/scope
passes, source/BTF global-variable diagnostics, read-only historical reports,
private compiled-call fixtures and eBPF-to-eBPF runtime reference tests. The
independent native oracle inputs remain; no saved native-import/arena plugin
or deleted Python compiler driver may supply an implementation.

Additional orphan dependency inventory before deletion:

- `archive/experiments/lk-component-linker/slot-fixture.c` — Includes the removed native slot benchmark header and retains the retired native IRQ frame ABI; current compiled-call fixtures stay.
- `experiments/v-verifier/run_static_stack.py` — Wraps the deleted native cut/compiler driver (including an optional external saved driver); the C++ static-stack idiom pass and its current host tests stay.
- `archive/experiments/lk-component-linker/cohort.py` — Orchestrates the removed native cut/package census planner and native-candidate selection, not the current compiled-export planner.
- `archive/experiments/lk-component-linker/test-cohort.py` — Requires that retired planner's native candidates and stub-first publication policy; current compiled-export/type-version controls stay.
- `archive/experiments/lk-component-linker/package-plan.py` — Compatibility consumer of the removed native package planner; current C++ compiled-component contracts stay.
- `archive/experiments/lk-component-linker/run-planned-components-kvm.py` — Consumes the removed native package collection/load-order planner; the generic compiled-object load harness stays.

Delivery: 23 obsolete executable/producer/fixture paths removed, seven reports
archived, current READMEs retain the source/BTF diagnostics and compiled linking.
The cleanup removes the last clean recipes found calling saved native-import/
arena plugins, post-codegen ELF repairs or the deleted Python compiler driver.
It does not overwrite foreign dirty performance or M2 recipes. The core kernel,
tools and runtime scan finds no remaining native import/registration/route
definitions; the current kernel pin remains clean at `e5604910b`.

Verification: the C++ linker and subprogram plugin rebuild. Direct/transitive
compiled calls match 20,000 host results and emit BPF; unresolved imports stay
ordinary declarations without `.ksyms`. Compiled export/type-version planning
passes missing/ambiguous/prototype/layout refusal and SCC controls. Caller-context
global/static placement emits BPF and matches four host calls. Per-function unit
linking matches 20 host cases and refuses incompatible fields, packing and sizes.
The retained generic C/libbpf compiled-object loader builds against current UAPI.
An initial build omitted that header search path and failed to resolve the
component flag; the documented recipe's UAPI flags fix that host command.

The runtime model passes 100,000 calls with zero mixed versions and rollback/
abort controls. The ELF mock rejection and closure-entrypoint host checks pass;
neither is a real verifier admission. All 127 current M2 host tests pass,
including concurrent measurement edits that are not staged here. Retained LK
report controls pass. The generator-restoration report finds 0/82 removed
Python paths present. Raw logs:
`results/u-frozen-binding-removal-20261007.tar.gz`; build outputs stay in
`.build/u-endstate-compiler/`. No new kernel image or KVM execution is claimed.
U source pilots remain 7 compiled /7 admitted /7 running (+0); the latest M2
canonical result remains 16/21,462 closure-complete (+0), complete subsystem/
switching admissions zero, all-eBPF boot/BusyBox untested. The twelve previously
inventoried foreign dirty performance recipes remain the cleanup constraint.

## Remaining raw-loader adapter — 2026-10-07

Inventory before deletion:

- `archive/experiments/u-imports/raw_component_load.c` — Assigns an arena compatibility base and native-cut component flags to old objects; unused by the current source-closure loader, which uses ordinary libbpf and no arena adapter.

Retain `write_closure_runner.c`, complete source-closure drivers, the C++
lifter/idiom/linking passes and separate native oracle. Read-only reports do
not load or bind their old native-cut objects.

Delivery: the orphaned raw loader is removed. Current ELF/closure-entrypoint
host checks and all 130 current M2 host tests pass; raw logs are
`results/u-raw-loader-removal-20261007.tar.gz`. No kernel change or KVM run.
U remains 7 compiled/admitted/running and M2 remains 16/21,462 closure-complete
(+0 this cleanup). The previously listed foreign dirty recipes are preserved.

## Remaining generator and arena recipes — 2026-10-07

Inventory before deletion:

- `archive/experiments/u-imports/p-inventory.py` — Invokes the deleted native wrapper/registration and sleep-classification generators, emits native binding candidates and uses regular expressions to rewrite textual IR before compilation.
- `archive/experiments/m3-busybox-set/test-wide-mul.sh` — Builds the removed arena compatibility ABI producer to run its retired multiplication pass; there is no retained implementation behind this recipe.

Archive M3's nine pre-end-state reports (`STATUS.md`, `wide-mul-round.md`,
`WIDE-MUL-SHIFT.md`, `DYNAMIC-MEMORY.md`, `MAP-SECTION.md`,
`SLICE-OR16.md`, `SLICE-RUNTIME-POINTER.md`, `entry-root-self-pointer.md`,
`entry-root-cross-store.md`) under `archive/history/toolchain-before-end-state/`.
They record native imports, arena translation and isolated-object admission;
they are not current closure tests or runnable recipes.

Retain the plain `wide-mul-input.c`/`wide-mul-test.c` source/oracle fixtures,
LLVM MC arithmetic lifter and its differential controls. Retain Clang AST/BTF
semantics discovery and the C++ spin/preemption analyses, which report source
effects without replacing them or creating native services. Component linking,
runtime reference algorithms, epochs/migration/rollback and KOperations stay.
The twelve foreign dirty performance recipes remain a shared-checkout
constraint and are not overwritten.

Delivery: both orphaned launchers are removed, nine old reports are archived,
and the retained M3 fixtures have a current README. No deleted generator was
restored or executed. The dependency scan finds no remaining clean code caller
of the deleted import generators or arena ABI pass. The remaining core scan
finds no native-import, registration, substitution or arena-adapter definition.

Verification: remaining ELF program-set and compiled closure-entrypoint host
checks pass, including their expected mock rejection diagnostics. All 132
current M2 host tests pass. Raw logs:
`results/u-generator-recipe-removal-20261007.tar.gz`. No kernel change, rebuild
or fresh KVM admission is claimed. U remains 10 compiled /10 admitted /10
running (+0 this cleanup); latest M2 headline is 18/21,462 closure-complete,
pending U's preceding three-body min/max join. Full subsystem/switching
admissions remain zero; all-eBPF boot/BusyBox remains untested. The twelve
previously listed foreign dirty recipes remain the removal constraint.

## Remaining kfifo arena pointer adapter — 2026-10-07

Inventory before deletion:

- `archive/experiments/kfifo-source-closure/pointer_probe.bpf.c` — Constructs Linux objects at fixed arena addresses, emits an address-space cast as raw BPF bytes, and passes an arena pointer to an unchanged method as an ordinary Linux pointer; this is the retired arena compatibility route.
- `archive/experiments/kfifo-source-closure/pointer_runner.c` — Supplies the arena base and allocation binding to load and run that compatibility fixture.
- `archive/experiments/kfifo-source-closure/run-pointer-kvm.sh` — Builds and launches the arena pointer adapter; no retained end-state closure test uses it.
- `archive/experiments/kfifo-source-closure/README.md`, "Pointer-bearing source method" — Archive the old adapter recipe and rejection report, rather than keep current instructions to build it.

Retain the source-only kfifo compiler probe, its ARRAY-map scalar diagnostics,
LLVM MC lifter, idiom passes, component linking, runtime reference algorithms,
epochs, migration and KOperations. Ordinary stock arena API diagnostics do
not adapt Linux pointers and remain test support. The ELF loader's remaining
kfunc relocation users are stock API probes and the retained eBPF-to-eBPF
runtime reference tests; no native Linux import resolver or registration
generator remains behind that API. These reference tests are not completed
Linux source closures or an all-eBPF runtime.

The twelve foreign dirty performance recipes remain a shared-checkout
constraint under `CONTRIBUTING.md` and are not overwritten.

Delivery: three arena adapter files are deleted and the rejection report is
archived at `toolchain-before-end-state/kfifo-source-closure-pointer.md`.
The retained scalar fixture entries compile to BPF, and the native oracle
fixture compiles separately. ELF program-set and closure-entrypoint host
checks pass; all 136 current M2 host tests pass. Raw host logs:
`results/u-kfifo-arena-removal-20261007.tar.gz`. No kernel rebuild, fresh KVM
admission or execution is claimed. U remains 12 compiled/admitted/running
(+0); M2 has independently joined the preceding counter pair and now reports
23/21,462 closure-complete (+0 from this removal). Full-subsystem/switching
admissions remain zero and all-eBPF boot/BusyBox remains untested.

The follow-up dependency audit also finds the old source compiler launcher
calling the already deleted `package/x86_frontend.py`, and a separate kfifo
BSR experiment still rewriting textual IR in Python. These are not executed;
the next cleanup must retire or replace their generation recipes. Retaining
scalar fixtures does not claim those old launchers are working.

## Kfifo compiler recipe replacement — 2026-10-07

Inventory before replacement/removal:

- `archive/experiments/kfifo-source-closure/run.sh` — Calls the deleted Python x86 frontend and removed aggregate native-import pass; replace it with extraction from pinned LTO IR and the current C++ section/MC passes.
- `archive/experiments/kfifo-source-closure/run-kvm.sh` — Consumes the old frontend's result layout; update it to consume the new build directory, keeping its private scalar fixture and separate oracle.
- `archive/experiments/kfifo-bsr-lowering/lower_bsr.py` — Produces code by matching/replacing textual LLVM IR; remove it in favor of the existing generic LLVM MC instruction lifter.
- `archive/experiments/kfifo-bsr-lowering/run.sh` — Executes the textual-IR generator; replace the hand substitution with the current C++ compiler probe.
- `archive/experiments/kfifo-bsr-lowering/run-native-kvm.sh` — Its original arm must read the retained original source IR, rather than a transformed compiler artifact.
- The two kfifo READMEs — Archive retired frontend/textual-rewrite instructions and label current compiler diagnostics separately from old execution reports.

Keep the original source bodies, independent scalar/native fixture inputs,
stock-verifier test support, and the current C++ lifter. This is compiler
orchestration repair, not a native import fallback or new admission evidence.

Delivery: the Python BSR rewriter is deleted. The source/BSR compiler recipes
now extract original closures from the pinned LTO directory and invoke the
current C++ section/MC passes, with no deleted frontend or aggregate native
import pass. Original source IR is retained for the native diagnostic. The
scalar guest recipe drops its stale SHA256 source dependency and uses the
LLVM18 native backend explicitly. Both old READMEs are archived under
`toolchain-before-end-state/`. Generated IR/objects/plugins stay in the two
active `.build/u-kfifo-*-probe` directories, protected only against writers
to those same outputs. Old output files are removed before compilation, so
failed rounds cannot expose stale objects through result links.

Verification: all six selected source closures extract, lower and emit BPF
with LLVM18. Original kfifo-init x86 IR still fails BPF codegen (status 1);
the generic C++ BSR lowering emits successfully (status 0). LLVM19 is absent
and recorded as unavailable, not as a compiler failure. These are compiler
diagnostics, not stock-verifier admissions. Current init/scalar C loaders,
source-derived native scalar oracle and differential runner build. The
initial host command still referenced removed `cmd/ebpfos-sha256.c` and
failed; the recipe/current host links omit it. Remaining ELF/entrypoint host
checks and 137 current M2 host tests pass. The deleted-generator report finds
0/82 Python paths present. Initial storage/tool-availability diagnostics are
preserved, but only `final/` is the stable compiler run: the first run's
orchestration changed mid-run and its mixed table is not a measured outcome.
Completed initial build outputs and intermediate bitcode are deleted.

Raw logs and artifact paths: `results/u-kfifo-compiler-removal-20261007.tar.gz`.
No kernel change or new KVM run. U remains 12 compiled/admitted/running (+0);
M2 remains 23/21,462 closure-complete (+0). Complete subsystem/switching
admissions remain zero; all-eBPF boot/BusyBox remains untested. The twelve
inventoried foreign dirty performance recipes remain the removal constraint.

## Remaining native-cut selectors and AST launcher — 2026-10-07

Inventory before deletion:

- `archive/experiments/u-imports/select_provider.py` — Emits loader binding tables selecting a compiled provider or a prior native-cut object, retaining native-call counts and native candidate edges; this is orchestration for the removed coexistence pipeline.
- `archive/experiments/u-imports/select_wide_retry.py` — Emits bindings choosing a wide-ABI retry or the old native-cut object for cohort loading; the retained base path depends on native imports and their registration image.
- `archive/experiments/u-imports/discover.py` — Drives the old native-import AST/effect discovery inventory and invokes the deleted `tools/componentizer/imports/build-semantics.sh`; it no longer has a compiler or runtime consumer.
- `archive/experiments/u-imports/CLOSURE-PROVIDERS.md`, `WIDE-ABI-RETRY.md`, `CONTEXT-PAIR-GENERATOR.md` — Archive the associated native-cut/registration reproduction reports, retaining only historical pointers at their original paths.

Keep the C++ lifter, section/idiom passes, BTF analyses, component linking,
compiled-to-compiled runtime algorithms, epochs, migration and KOperations.
The current complete-source closure pilots and their separately run native
oracle stay. Recorded-result frontier reports are historical diagnostics;
they grant no admission, select no live native implementation and supply no
runtime fallback. No executable caller of the three deleted recipes exists
in the remaining tracked Python/shell/build files. The twelve foreign dirty
performance recipes remain protected by the shared-checkout git rule.

Delivery: the three Python recipes are deleted. The three associated reports
are archived unchanged under `toolchain-before-end-state/u-imports-native/`,
with explicit historical pointers at the former paths. U's README now lists
the current NULL-write closure pilot too. No product code, kernel change or
native replacement is added. The post-removal dependency audit finds no
executable caller of the retired recipes and 0/82 restored Python generators.

Verification: the ELF/program-set and closure-entrypoint host checks pass,
as do all 142 current M2 host tests and 53 U write-contract controls. The
retained component-runtime transaction model builds and passes its host
tests; that is a reference-model diagnostic, not an eBPF execution claim.
Raw logs: `results/u-cut-selector-removal-20261007.tar.gz`. No new KVM run or
source-function gain is claimed for this deletion. U remains 14 compiled /
14 admitted /14 running (+0); its latest two complete NULL-write bodies have
separate canonical stock admission and 1,024 paired KVM cases recorded in
`results/u-null-writes-closures-20261007.tar.gz`. M2's independently published
headline at this cleanup is 24/21,462, pending the pointer-clear pair's join.
Complete-subsystem/switching admissions remain zero; all-eBPF boot is untested.

## Remaining component-arena fixtures and native-global test regions — 2026-10-07

Inventory before removal. These paths are clean in the shared checkout;
the twelve foreign dirty performance recipes above remain untouched.

- `archive/experiments/arena-atomic-rmw/provider.bpf.c` — Compatibility component allocates native arena pages and casts their pointers to execute synthetic methods.
- `archive/experiments/arena-atomic-rmw/load_probe.bpf.c` — Atomic-load input for that removed arena component route, not an original Linux source closure.
- `archive/experiments/arena-atomic-rmw/runner.c` — Uses the retired ELF/kfunc relocation loader and component-arena flags to run the native allocation compatibility fixture.
- `archive/experiments/arena-atomic-rmw/run-kvm.sh` — Builds and launches that compatibility fixture with removed loader/SHA transport sources.
- `archive/experiments/arena-cross-program/provider.bpf.c` — Shares a native-allocated arena between synthetic component methods through address-space casts.
- `archive/experiments/arena-cross-program/runner.c` — Uses retired component-arena loading, native allocation and map-lease handoff as a compatibility route.
- `archive/experiments/arena-cross-program/run-kvm.sh` — Builds and runs that retired arena loading/handoff route.
- `archive/experiments/arena-fault-semantics/provider.bpf.c` — Executes synthetic component methods using native arena allocation/free and compatibility pointer representations.
- `archive/experiments/arena-fault-semantics/runner.c` — Resolves native arena kfunc IDs for the retired component loader.
- `archive/experiments/arena-fault-semantics/run-kvm.sh` — Launches the retired compatibility allocation/free fixture.
- `archive/experiments/arena-reserved-page/provider.bpf.c` — Uses native arena allocation/reservation as the storage and guard model of a compatibility component.
- `archive/experiments/arena-reserved-page/runner.c` — Binds native arena kfuncs through the retired component loader.
- `archive/experiments/arena-reserved-page/run-kvm.sh` — Builds and launches that compatibility component fixture.
- The four arena experiment `README.md` files — Archive unchanged as retired compatibility reports; replace current locations with historical pointers and remove runnable reproduction instructions.
- `archive/experiments/i-indirect/test_array_var_btf.py::test_typed_import_keeps_source_array_element` and its `globals-plugin` option — Invokes the deleted native-global import pass and native runtime BTF/address binding; remove this test region, retaining genuine array BTF/extent diagnostics.
- `archive/experiments/i-indirect/test_narrow_var_btf.py::test_matching_runtime_storage_import_keeps_llvm_reconstruction` and its `globals-plugin` option — Converts source globals to native `.ksyms` imports using runtime addresses; remove this region, retaining original source debug/layout and separate native semantics checks.
- `archive/experiments/i-indirect/test_flexible_var_btf.py::test_import_uses_exact_flexible_allocation_and_preserves_type` and its `globals-plugin` option — Emits native flexible-array imports and tests native storage fallback matching; remove this region, retaining the independent real allocation/type diagnostic.
- `archive/experiments/i-indirect/native-var-array-fixture.c::read_word` section attribute — Names a retired `fentry/fixture` substitution entry; remove the section attribute, retaining the ordinary host source body and genuine C type declaration.

Keep LLVM MC lifting, section/idiom passes, compiled component linking,
source/BTF debug and extent analysis, and compiled-to-compiled runtime
reference algorithms, epochs, migration and KOperations. Stock arena
instruction/type diagnostics are distinct from these component compatibility
routes and supply no source-function admission. The independently run native
oracle stays; no native import replacement is introduced.

The first retained-BTF test rebuild exposes additional orphaned dependencies:
`native_var_debug.cpp` and `native_storage_debug.h` were already removed.
The wrapper fails to build, LLD ignores the absent plugin, and the array and
narrowed-global tests fail on missing BTF variable records. These failures
remain raw diagnostics; no deleted producer or frozen plugin is restored.
Supplemental inventory before removal/repair:

- `scripts/build-native-var-debug.sh` — Builds the already deleted native-global storage debug producer; remove the dead launcher.
- `scripts/lld-native-vars.sh` — Injects that deleted producer into native full-LTO links; remove this wrapper.
- `archive/experiments/i-indirect/test_array_var_btf.py`, `test_narrow_var_btf.py`, `test_native_var_debug.py` — Remaining assertions require the deleted producer, not the current source/BTF compiler; delete these orphaned suites rather than claiming that their ignored plugin establishes a type.
- `archive/experiments/i-indirect/diagnose-native-var-link.py` — Replays a native link through the deleted storage reconstruction producer; remove this launcher.
- `experiments/m2-busybox-set/refresh-pin.py: linker/plugin options` — Default native-image construction still injects the removed producer; use ordinary upstream LLD and remove the frozen-plugin option/environment.
- `scripts/build-pahole-globals.sh` — References the deleted native variable patch and its application marker; retain only upstream dwarves/pahole build orchestration.
- `scripts/pahole-globals.sh` — Requires that deleted patch even for normal Kbuild; retain only upstream `global_var` feature selection and an explicit encoder override.

Keep the standalone flexible-array and static-storage BTF diagnostics,
ordinary host source fixtures, upstream native differential-oracle builds and
the current C++ source/BTF analyses. This supersedes the earlier intention to
retain the array/narrow debug suites: their compiler implementation is absent.

Delivery: nineteen compatibility fixture/launcher and deleted-producer test
paths are removed. Three native-global import test regions are gone, including
the flexible-array region in its retained suite. The four arena reports are
archived unchanged under `toolchain-before-end-state/arena-compat-probes/`;
the old `archive/experiments/i-indirect/GLOBAL-VAR-BTF.md` native debug/import report
is likewise archived under `toolchain-before-end-state/i-indirect-metadata/`,
with historical pointers replacing current reproduction instructions.
The array host fixture retains its ordinary source body without the obsolete
fentry section. Native image refresh defaults to upstream `ld.lld`, with no
frozen native storage plugin option. Pahole build/wrapping retains only
upstream dwarves v1.31 and its `global_var` feature, without the removed patch.

Verification: upstream dwarves commit `1f2805b6eef104df3125143c949b391f6122e5b9`
builds successfully from an unmodified source checkout. The C/libbpf metadata
probe builds, upstream wrapper/version and refresh CLI checks pass, and the
remaining ELF/program-set and complete-entrypoint host checks pass. The runtime
transaction reference-model host check passes 100,000 calls with zero mixed
versions; all 146 current M2 host tests pass. No kernel source changed or new
kernel build/KVM admission was performed.

The upstream BTF diagnostic has three passing controls and two explicit
expected failures: full flexible-array allocation extents and these
function-local storage names remain unsupported in unmodified pahole v1.31.
Their original assertions are retained, not weakened to grant bounds from
incorrect or missing metadata. The passing controls independently check
genuine source prefix/global types, ELF allocation sizes and original native
fixture execution. The initial missing-producer build and missing-record
failures, and the two unsupported metadata failures before annotation, remain
raw evidence. No source-function admission follows from these host checks.

Raw: `results/u-component-arena-removal-20261007.tar.gz`; small host fixtures
stay in `.build/u-endstate-compiler/global-var-host/`, one upstream pahole build
in `.build/pahole-globals-upstream/`. The post-removal audit finds zero code
files in the four retired arena experiment paths, 0/82 restored Python
producers, and obsolete producer/import dependency names only in the already
inventoried foreign dirty bridge launcher. Those twelve shared performance
recipes and their foreign runner environment remain untouched under AGENTS.

U's distinct source pilots remain 17 compiled /17 admitted /17 running (+0
this cleanup). Latest canonical M2 headline is 29/21,462 (`c0c6ae4f`, after its
independent join of U's three descriptor helpers); this removal contributes
zero additional admissions. Complete subsystem/switching admissions remain
zero, and all-eBPF boot/BusyBox is untested. Latest U execution is still the
four-body descriptor pilot: 1,024 paired four-vCPU KVM cases, zero differences,
at `results/u-borrow-writes-closures-20261007.tar.gz`.

## Remaining native-call counter reader — 2026-10-07

Inventory before deletion:

- `archive/experiments/lk-component-linker/component-admit.c`: `native_transitions()` and its invocation after fixture execution — Reads the retired `i_native_calls` map and reports native-call transitions; it is a remaining consumer of the removed D_L/coexistence metric, not an end-state closure property.

Keep the rest of this C/libbpf harness: ordinary stock admission, inspection
of actual admitted function BTF, and standalone compiled fixture invocation.
It neither attaches to nor replaces native Linux functions. The instruction
lifter, section/idiom passes, BTF analyses, compiled linking, compiled runtime
algorithms, epochs, migration and KOperations remain. Recorded-result report
scripts remain historical diagnostics; they generate no product code and
supply no runtime native implementation. The twelve previously inventoried
foreign dirty performance recipes remain untouched under CONTRIBUTING.md.

Delivery: removed the twenty-line counter reader and its call. The remaining
C/libbpf harness builds with `-Wall -Wextra -Werror`. Recreating the preceding
six-body descriptor closure from its saved final bitcode gives the exact
previous object hash `60d0b3176beca4c8068d045f2b600cff99c8ddb16b76d7e0a6d15a1857f46f97`.
Before/after canonical four-vCPU KVM loads both admit all six source bodies,
with 573 analyzed instructions under the unchanged 1,000,000 budget. This
run loads but does not execute the fixture; its previous separate-oracle
1,024-case execution remains in the descriptor pilot report. No new running
claim accompanies the cleanup.

ELF/program-set and closure-entrypoint host checks pass; the runtime
transaction reference model passes 100,000 calls; all 149 current M2 host
tests pass. Raw before/after serial logs, compiler logs and object/harness
identities: `results/u-native-counter-removal-20261007.tar.gz` (20 files,
byte-verified before deleting the expanded directory). Seven older completed
U result directories are likewise compressed and verified. Two unused U
kfifo diagnostic builds are deleted; the active kernel build stays.

U remains 20 compiled/20 admitted/20 running (+0). M2's latest committed
headline at verification remains 29/21,462; its working tree has the pending
32-function join of the previously delivered descriptor pilot. That +3 is
prior source-closure work, not this removal. Complete-subsystem/switching
admissions remain zero; all-eBPF boot remains untested. No kernel change.
The twelve foreign dirty performance recipes are still protected by the
shared-checkout git rule; their removal is not claimed.

## Remaining native-round replay adapter and callback metric — 2026-10-07

Inventory before deletion:

- `tools/componentizer/component_link/test-unified-subprograms.py` — Replays cached native-cut units by importing `build_one` from the removed `runtime/unified_cohort.py` and keeping its producer recipe; this is an orphaned adapter for the retired native-coexistence build, not a current compiled-closure regression.
- `archive/experiments/lk-component-linker/indirect-member-run.c`: `i_native_calls` name check and `native_target_transitions=0` result field — Rejects a map by the old counter's name and prints a constant coexistence metric. A name check cannot prove the absence of external source implementations; delete both while retaining actual stock admission, BTF member inspection and compiled fixture execution.

Keep the current C++ compiled-call linker and subprogram placement pass,
including direct-call, caller-context, scope, private-helper and BTF/layout
host regressions. The lifter, section/idiom passes, compiled runtime
algorithms, epochs, migration and KOperations remain. Historical raw round
reports are not restored as executable recipes. The twelve foreign dirty
performance recipes remain untouched under the shared-checkout git rule.

Delivery: deleted the orphaned native-round replay adapter. The compiled
callback harness no longer checks the old native counter's map name or prints
its constant transition metric. Actual admitted BTF inspection, fixture
result checks and stock load behavior remain. No replacement native route,
Python product generator or post-codegen repair is introduced.

Verification: the current C++ linker and subprogram-placement plugin build;
the C/libbpf callback harness builds with `-Wall -Wextra -Werror`. Retained
contract/version/SCC, compiled-symbol/BTF and global/static caller-context
host regressions pass, including four host result comparisons and ordinary
BPF code generation. ELF/program-set and closure-entrypoint host checks,
the 100,000-call runtime reference model and all 149 M2 host tests pass.
The linker reports libbpf's ignored `.eh_frame` diagnostic without hiding it.
No new KVM execution or admission is inferred from these host checks.

Raw: `results/u-native-replay-removal-20261007.tar.gz` (21 files, byte-verified
before removing the expanded directory). The kernel pin stays `e5604910b`.
The preceding exact-object canonical four-vCPU load still admits all six
descriptor bodies at 573 analyzed instructions; its evidence is separately
recorded above. U remains 20 compiled/20 admitted/20 running (+0 cleanup).
M2 independently joined the earlier descriptor pilot in `c2ba866d`: the
latest committed headline is 32/21,462, not a gain from this deletion.
Complete-subsystem/switching admissions stay zero; all-eBPF boot is untested.
The twelve foreign dirty performance recipes remain the removal constraint.

## Remaining native pointer-read trial producers — 2026-10-07

Inventory before deletion:

- `experiments/v-verifier/native_pointer_reads.cpp` — Inserts external native `bpf_rdonly_cast` calls for reads recovered from native parameters, imports and `.ksyms` storage; this is a native/eBPF boundary adapter, not a compiled source closure.
- `experiments/v-verifier/native_storage_reads.cpp` — Registers the native-storage read adapter as an executable LLVM pass.
- `experiments/v-verifier/native_storage_reads.h` — Rebuilds reads through that native cast using native allocated-storage identities; no compiled producer or caller establishes those allocations.
- `experiments/v-verifier/build-native-pointer-reads.sh` — Builds the retired pointer-read adapter.
- `experiments/v-verifier/build-native-storage-reads.sh` — Builds the retired storage-read adapter.
- `experiments/v-verifier/test_native_pointer_reads.cpp` — Inspects and replays reads rewritten through native imports, including the retired trial's oracle renaming.
- `experiments/v-verifier/test_native_pointer_reads.py` — Runs that native-import producer and a deleted native-storage fixture producer; not an end-state closure test.
- `experiments/v-verifier/test_btf_storage_reads.cpp` — Generates and inspects native storage/cast trial fixtures using an already removed native-import producer.
- `experiments/v-verifier/test_btf_storage_reads.py` — Replays the native-storage consumer and its import fixtures.
- `experiments/v-verifier/test_btf_percpu_storage.cpp` — Constructs an external per-CPU `.ksyms` slot and consumes it through the native cast adapter; its original native storage analysis was already removed.
- `experiments/v-verifier/test_btf_percpu_storage.py` — Builds and launches that retired native per-CPU import fixture.
- `experiments/v-verifier/test_definition_parameters.cpp`: native read-consumer calls and cast-count assertions — Remove these while retaining the independent source/BTF argument-layout analysis, changed internal return-ABI controls, exclusions, null-guard preservation and idempotence checks.
- `experiments/v-verifier/test_definition_parameters.py`: native cast stub — Remove the unnecessary helper definition from the retained source/BTF analysis fixture.
- `experiments/v-verifier/BTF-POINTER-READS.md`, `BTF-STORAGE-READS.md`, `BTF-POINTER-JOINS.md`, `BTF-PERCPU-STORAGE.md` — Archive unchanged as historical trial reports; their current paths become pointers, with no runnable native-adapter recipe.

Keep `tools/componentizer/btf_type_pass.cpp`, its source storage/type facts,
and the source definition-parameter regression: metadata describes source
layouts and does not manufacture pointer authority. Keep the lifter, section
and idiom passes, compiled linking and runtime algorithms, epochs, migration,
rollback and KOperations. No native cast replacement is proposed. These
optional trials had no end-state admission credit. The twelve foreign dirty
performance recipes remain untouched under the shared-checkout git rule.

Delivery: eleven producer, launcher and retired replay-fixture paths deleted.
The four reports are preserved byte-for-byte in
[`toolchain-before-end-state/v-native-read-trials/`](toolchain-before-end-state/v-native-read-trials/README.md);
their current locations are historical pointers. The definition-parameter
regression includes the current source/BTF analysis directly and has no native
cast producer or stub. Its Python runner now uses the retained generic
source-storage test helper rather than the already deleted native-global
fixture module. No kernel or product compiler rule changes.

Verification: the current C++ type plugin and compiled-call linker build;
all nine definition-parameter modes and ten source-storage/layout modes pass.
The retained controls check prototype ambiguity/tags, changed internal return
ABI, incompatible source/IR layouts, bounds, source null guards, idempotence,
unchanged executable/BTF bytes and compiled direct-call results. ELF/program-set
and closure-entrypoint host checks, the 100,000-call runtime reference model
and all 154 M2 host tests pass. The first retained test attempt exposed the
orphaned Python import; a subsequent overly strict assertion conflated exact
prototype matching with independent source-debug layout facts. Both diagnostics
are retained, with the corrected final controls. Layout facts grant no pointer
permission. No removed Python producer is restored or executed: 0/82 present.

Raw: `results/u-native-read-removal-20261007.tar.gz`, including report experiments
hashes, commands, failures and final host logs. Three own completed diagnostic
build directories were deleted. Kernel remains clean at `e5604910b`; no new
KVM run is claimed for this deletion. Latest actual U closure evidence remains
23 compiled/23 admitted/23 running (+0 cleanup), including the three inode
accounting bodies at 6,690 canonical analyzed instructions and 1,024 paired
native/eBPF cases with zero differences:
[`INODE-COUNT-CLOSURES.md`](../archive/experiments/u-imports/INODE-COUNT-CLOSURES.md),
`results/u-inode-count-closures-20261007.tar.gz`. Latest independently committed
M2 headline at verification is 32/21,462; inode join remains pending. Complete
subsystem/switching admissions stay zero and all-eBPF boot remains untested.
The twelve foreign dirty performance recipes remain the external cleanup
constraint; their removal is not claimed.

## Remaining native enclosing-read replay regions — 2026-10-07

Inventory before removal:

- `experiments/v-verifier/test_container_aliases.py` — Frozen native-cast control/candidate plugins, cast stubs and cast-count assertions replay the retired enclosing-read adapter; retain source alias/guard/store diagnostics using the current read-only analysis.
- `experiments/v-verifier/test_container_aliases.cpp`: cast inspection and count regions — Expect rewritten reads through native imports; replace with preservation checks while keeping the LLVM alias/CFG fixtures.
- `experiments/v-verifier/test_union_containers.py` — Frozen native-cast replay and helper stubs; retain real union-layout exclusions and unchanged source behavior diagnostics.
- `experiments/v-verifier/test_union_containers.cpp`: cast inspection and count regions — Describe the retired read adapter; keep the BTF embedded-layout and bitfield controls and preservation checks.
- `experiments/v-verifier/test_loop_pointer_facts.py` — Runs old native-cast plugins and helper stubs after type analysis; retain anchored-loop, atomic/tag exclusions and source behavior diagnostics with current analysis only.
- `experiments/v-verifier/test_loop_pointer_facts.cpp`: cast inspection/count regions — Requires native imports after source fact recovery; retain actual PHI facts and atomic/tag fixtures, requiring no cast insertion.
- `experiments/v-verifier/test_member_pointer_facts.py` — Frozen native-cast control/candidate replay and stubs; retain finite-index source facts and differing branch-route host diagnostics.
- `experiments/v-verifier/test_member_pointer_facts.cpp`: cast inspection/count regions — Expects native-cast calls for recovered fields; retain dynamic-load/PHI facts and the LLVM finite-index exclusions.
- `experiments/v-verifier/test_void_pointer_facts.py` — Frozen native-cast replay and stub; retain source field/return type descriptions and separate host source behavior checks.
- `experiments/v-verifier/test_void_pointer_facts.cpp`: cast inspection/count regions — Requires the retired native read adapter; keep exact source pointee and genuinely opaque-return exclusions.
- `experiments/v-verifier/test_source_return_types.py`: cast stub, frozen consumer invocation and result assertions — Replays the native enclosing-read adapter after a valid source return-view carrier; retain the carrier, current read-only candidate analysis, unchanged source instructions and host null/behavior controls.
- The six associated reports `BTF-CONTAINER-ALIASES.md`, `BTF-UNION-CONTAINERS.md`, `BTF-LOOP-POINTER-FACTS.md`, `BTF-MEMBER-POINTER-FACTS.md`, `BTF-VOID-POINTER-FACTS.md`, `SOURCE-RETURN-CONTAINER-PILOTS.md` — Archive unchanged as retired native-adapter measurements; current paths become historical pointers.

Keep `btf_container_pass.cpp` as read-only candidate analysis, the source
type/storage and return-view analyses, all original test C bodies, the LLVM
alias/finite-index fixtures and BTF layout exclusions. No permission cast,
native route or replacement helper is introduced. Keep the lifter, idiom
passes, compiled linking/runtime algorithms, epochs, migration, rollback and
KOperations. These are host diagnostics with no new closure-admission credit.
The twelve foreign dirty performance recipes remain untouched.

Delivery: all six host regression families now use only the current C++
source/type and read-only enclosing-view analyses. Frozen native-cast control
plugins, helper stubs and cast insertion/count expectations are gone. Source
type facts, LLVM alias/finite-index fixtures, union/bitfield exclusions,
anchored-loop/atomic/tag controls, opaque-return exclusions and source
return-view metadata checks remain. The source return carrier still preserves
executable instructions and is idempotent. Read-only candidate discovery
preserves its input bitcode byte-for-byte, also on a repeated run. Three old
constant-zero cast-count variables were removed. No product compiler or kernel
rule changes. Six reports are archived unchanged with historical pointers.

Verification: current C++ type, enclosing-view and source-return plugins build.
All six regression families pass, including 12,000 host input cases comparing
unchanged source behavior; these are not KVM or admission claims. ELF/program-set
and closure-entrypoint checks, the 100,000-call runtime reference model and all
154 M2 host tests pass. Current recipes are in
[`TYPE-ANALYSIS-HOST.md`](../../experiments/v-verifier/TYPE-ANALYSIS-HOST.md).
The removed Python generator presence audit remains 0/82. No native cast
producer or frozen native producer binary is run or restored.

Raw: `results/u-native-view-removal-20261007.tar.gz`, including current build/test
commands, report experiments hashes and final logs (25 byte-verified files).
Three obsolete own type/view plugin copies were deleted; current variants
reuse `.build/u-endstate-compiler/native-read-removal/`. Kernel stays clean at
`e5604910b`; this removal runs no new guest. Latest real U closure evidence is
still 23 compiled/23 admitted/23 running (+0 cleanup), with the inode pilot's
three complete bodies stock admitted at 6,690 analyzed instructions and 1,024
identical paired KVM cases in `results/u-inode-count-closures-20261007.tar.gz`.
M2 independently joined the prior U inode pilot and its own pipe-limit bodies,
then V's prior VMA closures: the committed headline is now 40/21,462. That +8
over the previous 32 is prior closure work, not this removal. Complete-subsystem
and switching admissions stay zero; all-eBPF boot is untested. The twelve
foreign dirty performance recipes remain the external cleanup constraint.


## Retired kfifo lifecycle code-generation route — 2026-10-07

Inventory before removal:

- `archive/experiments/kfifo-lifecycle/generate-layout-migration.py` — Parses textual `pahole` output with regular expressions and emits C migration tables; code production belongs in the retained C++ BTF migration pass.
- `archive/experiments/kfifo-lifecycle/run-kvm.sh` — Replays deleted textual IR producers, restores a frozen loader and removes BPF ELF sections after codegen; delete the retired pipeline launcher.
- `archive/experiments/kfifo-ir-capacity/run-dynamic-migrate-kvm.sh` — Runs the Python migration producer and restores the frozen loader to replay old generated artifacts; delete this launcher.
- `archive/experiments/kfifo-ir-capacity/dynamic_migrate_runner.c` — Depends unconditionally on the Python-produced `migration_plan.h`; delete the obsolete generator-only consumer.
- `archive/experiments/kfifo-lifecycle/persistent_reload_runner.c`: `AUTO_LAYOUT_MIGRATION` and `RENAME_REPLACEMENT` regions — Consume the removed Python-produced copy/initialization tables; remove these branches while retaining the independent manual object-migration reference fixture.
- `archive/experiments/kfifo-lifecycle/README.md` — Advertises the retired producer/ELF-rewrite launcher; experiments unchanged and leave a historical pointer with the scope of retained fixtures.
- `archive/experiments/kfifo-ir-capacity/README.md` — Advertises the retired generated migration route and its old measurements; experiments unchanged and leave a historical pointer without replay instructions.

Keep the current C++ `tools/componentizer/migrate/version_pass.cpp`, its
libbpf BTF model and host regressions, and the runtime migration/epoch/rollback
reference algorithms. Object migration between versions remains part of the
end state; the deleted route's Python code producer and post-codegen rewriting
do not. The retained manual kfifo fixture is a reference model, not an admitted
migration component or an end-state switching proof. Keep the lifter, idiom
passes, compiled component linking, eBPF-to-eBPF runtime algorithms and
KOperations. No native adapter or replacement generator is introduced.
The twelve foreign dirty performance recipes remain untouched.


Delivery: four obsolete producer/launcher/consumer files deleted. The retained
reload fixture no longer includes Python-generated headers or automatic/rename
branches. Two reports are archived byte-for-byte in
[`toolchain-before-end-state/kfifo-lifecycle/`](toolchain-before-end-state/kfifo-lifecycle/README.md);
current report paths explain their historical scope without replay commands.
No kernel or C++ product compiler change, and no replacement adapter.

Verification: five retained reload/migration fixture modes build and link
against the current loader. The first build diagnostic referenced the already
absent old SHA helper; corrected builds use only current `cmd/ebpfos-elf.c`.
The C++ LLVM/libbpf migration pass builds; its retained-field forward/reverse,
reordered layout, bounds/overlap, unsupported field-change and type/version
controls pass. ELF/program-set and closure-entrypoint host checks, the
100,000-call runtime reference model and 169 M2 working-checkout host tests
pass. Removed Python producers remain 0/82. No retired producer or frozen
loader is restored or run. Host diagnostics are not execution admissions.

Raw: `results/u-lifecycle-route-removal-20261007.tar.gz`, including commands,
initial diagnostic, final logs and report hashes. Five completed fixture
binaries and one obsolete own migration-pass binary are deleted; the current
pass reuses `.build/u-endstate-compiler/lifecycle-removal/`. Kernel is clean at
`e5604910b`; no new guest is needed or claimed for this deletion. Latest actual
U closure evidence remains 26 compiled/26 admitted/26 running (+0 cleanup):
the latest three file-mode bodies pass stock admission at 7,467 analyzed
instructions with four JIT subprograms and 1,024 identical paired four-vCPU
KVM cases in `results/u-file-mode-closures-20261007.tar.gz`.
[Result](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md).
Latest independently committed M2 headline is 40/21,462; the three file-mode
joins remain pending. Complete-subsystem and switching admissions stay zero;
all-eBPF boot is untested. Twelve foreign dirty performance recipes remain the
external cleanup constraint and are not deleted or claimed removed.


## Retired descriptor bind/commit code-generation route — 2026-10-07

Inventory before removal:

- `archive/experiments/kfifo-descriptor-binding/generate.py` — Parses textual DWARF with regular expressions and emits per-call descriptor bind/commit C code and asserted pointer mappings; delete this Python code producer.
- `archive/experiments/kfifo-descriptor-binding/run-kvm.sh` — Calls that producer, restores a frozen loader and rewrites BPF ELF sections after codegen; delete the retired pipeline launcher.
- `archive/experiments/kfifo-ir-capacity/run.sh` — Feeds C++ extent diagnostics into the retired Python descriptor producer; delete this generator-dependent recipe, retaining the read-only C++ analysis.
- `archive/experiments/kfifo-ir-capacity/run-variable-esize.sh` — Emits generated bind/commit code through the same Python producer; delete this recipe.
- `archive/experiments/kfifo-ir-capacity/run-dynamic-kvm.sh` — Runs the producer, restores a frozen loader and rewrites BPF ELF sections; delete this launcher.
- `archive/experiments/kfifo-ir-capacity/run-dynamic-lifecycle-kvm.sh` — Replays the producer and frozen source/loader artifacts with post-codegen BPF ELF rewriting; delete this launcher.
- `archive/experiments/kfifo-ir-capacity/dynamic_probe.bpf.c`: `GENERATED_BINDING` regions — Include and call the Python-generated bind/commit helpers; remove those regions, keeping the independent manual extent fixture.
- `archive/experiments/kfifo-ir-capacity/dynamic_lifecycle_probe.bpf.c`: `GENERATED_BINDING` regions — Same generated bind/commit consumer; remove it, preserving the manual reference fixture.
- `archive/experiments/kfifo-lifecycle/persistent_probe.bpf.c`: `GENERATED_BINDING` regions — Same generated bind/commit consumer; remove it, preserving manual reference fixture variants.
- `archive/experiments/kfifo-descriptor-binding/README.md` — Advertises the retired producer and launcher; experiments unchanged and leave a historical pointer.

Already modified by another workstream and preserved under the shared-checkout rule:

- `archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh` — Still calls the retired descriptor producer, restores a frozen loader and rewrites BPF ELF sections; its foreign uncommitted edits prevent removal now.
- `archive/experiments/kfifo-ir-capacity/variable_esize_probe.bpf.c`: `GENERATED_BINDING` regions — Still consume the retired generated header; foreign uncommitted edits prevent changing these regions now.

The associated foreign-edited `variable_esize_runner.c` is also untouched.
Keep the read-only C++ `archive/experiments/kfifo-ir-capacity/extract.cpp`, exact source
fixture instructions in the manual modes, the current C++ LLVM/libbpf
migration pass, lifter, idiom passes, component linking and eBPF-to-eBPF
runtime algorithms, epochs/migration/rollback and KOperations. An extent report
is a source fact, not pointer ownership, verifier permission or an admission.
No producer is replaced with another script or a native binding. The twelve
foreign dirty performance recipes remain the other cleanup constraint.


Delivery: six clean producer/launcher paths deleted, and generated-header
bind/commit branches removed from three clean manual fixtures. The descriptor
report is archived byte-for-byte in
[`toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md`](toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md);
its current path is a historical pointer. The retained C++ extent diagnostic
has an explicit `ConstantRange` include, fixing the observed LLVM18 build
failure. Current host commands are in the
[extent README](../experiments/kfifo-ir-capacity/README.md). No kernel change.

Verification: all twelve retained manual fixture variants produce identical
LLVM bitcode before/after removal. The read-only extent analyzer builds on
LLVM18.1.3: five exact byte/element-bound and offset cases pass; unbounded
extent, wrong offset and absent initializer are refused. The initial include
failure is preserved with corrected final output. ELF/program-set and closure
entrypoint host checks, the 100,000-call runtime reference model and 169 M2
working-checkout host tests pass. Removed Python producers remain 0/82.
No retired generator or frozen loader is restored or run. These diagnostics
provide no new execution or admission claim.

Raw: `results/u-descriptor-route-removal-20261007.tar.gz`, including commands,
manual-fixture hashes, initial failure and final logs, and report experiments hash.
Completed own fixture bitcode is deleted after hash comparison; the current
extent analyzer reuses `.build/u-endstate-compiler/extent-removal/`. Kernel
stays clean at `e5604910b`; no new guest is run. U remains 26 compiled/26
admitted/26 running (+0 cleanup); latest actual evidence is the three file-mode
closures, 1,024 identical paired four-vCPU KVM cases, 7,467 canonical analyzed
instructions and four JIT subprograms in
`results/u-file-mode-closures-20261007.tar.gz`.
[Result](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md).
M2 independently joined those prior bodies in `52be88ca`: 40→43/21,462;
that +3 is prior closure work, not this removal. Complete-subsystem and
switching admissions stay zero and all-eBPF boot is untested. Twelve foreign
dirty performance recipes and two variable-element generated-route consumers
remain untouched under the shared-checkout rule; their removal is not claimed.


## Remaining kfifo BPF object-rewrite recipes — 2026-10-07

Inventory before removal:

- `archive/experiments/kfifo-source-closure/run-kvm.sh` — Removes BPF export sections and strips the compiled object before linking, and builds a mixed native/BPF comparison executable; delete this legacy guest recipe.
- `archive/experiments/kfifo-memcpy-lowering/run-stack-kvm.sh` — Removes BPF export sections and strips the object after codegen; delete this legacy guest recipe.
- `archive/experiments/kfifo-memcpy-lowering/run-inline-kvm.sh` — Removes BPF export sections after codegen and depends on an absent legacy loader helper; delete this recipe.
- `archive/experiments/kfifo-memcpy-lowering/run-roundtrip-kvm.sh` — Rewrites BPF export sections and restores a frozen loader; delete this recipe.
- `archive/experiments/kfifo-memcpy-lowering/run-persistent-kvm.sh` — Same BPF ELF rewrite and frozen-loader replay for persistent fixtures; delete this recipe.
- `archive/experiments/kfifo-memcpy-lowering/run-memmove-overlap-kvm.sh` — Same BPF ELF rewrite and frozen-loader replay for overlap fixtures; delete this recipe.
- `archive/experiments/kfifo-bsr-lowering/run-bpf-kvm.sh` — Restores a frozen native-import-capable loader for an old compiler replay; remove it, keeping the current C++ compiler diagnostic and independent oracle fixtures.
- The associated `README.md` files in `kfifo-source-closure`, `kfifo-memcpy-lowering` and `kfifo-bsr-lowering` — Archive their current records unchanged; current descriptions distinguish retained compiler/host diagnostics from removed guest recipes.

Keep `archive/experiments/kfifo-source-closure/run.sh`, the current section/MC lifter,
the C++ `expand_memcpy.cpp` pass and standalone host memory-copy differential
fixture. Its host recipe will use installed LLVM18 instead of unavailable
LLVM19. Native-only source-versus-lowered compiler oracle diagnostics remain
separate diagnostics, with no component entry, native function substitution,
object takeover or runtime fallback. Keep the source fixture C bodies, idiom
passes, compiled linking/runtime algorithms, epochs/migration/rollback and
KOperations. No object-repair producer or native adapter replaces the removed
recipes. The fourteen inventoried foreign dirty cleanup regions remain untouched.


Delivery: seven legacy guest recipes deleted. The three current descriptions
are archived byte-for-byte in
[`toolchain-before-end-state/kfifo-postcodegen/`](toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md);
current paths describe only retained compiler/host diagnostics. The standalone
memory-copy host recipe now uses installed LLVM18 and keeps IR/plugin outputs
under `.build/u-kfifo-copy-host`, with only its output writer lock. Current C++
passes and source/oracle fixture bodies remain. No new native route or object
repair, and no kernel change.

Verification: the retained C++ copy plugin builds on LLVM18.1.3; the original
and lowered memmove host fixtures each pass all 4,352 cases. ELF/program-set
and closure-entrypoint host checks, the 100,000-call runtime reference model
and 170 M2 working-checkout host tests pass. Removed Python generators remain
0/82. No retired producer or frozen loader is restored or run. Host checks and
LLVM fixture execution are not KVM or admission claims.

Raw: `results/u-postcodegen-route-removal-20261007.tar.gz`, with current commands,
compiler/fixture output, identities and report experiments hashes. Completed own
fixture IR/bitcode is deleted after recording hashes; the active copy plugin
remains in `.build/u-kfifo-copy-host`. Kernel stays clean at `e5604910b`; no
new guest is run for deletion. U remains 26 compiled/26 admitted/26 running
(+0 cleanup). Latest actual U file-mode evidence has three stock-admitted
source bodies, 7,467 canonical analyzed instructions/four JIT subprograms and
1,024 identical paired four-vCPU KVM cases:
[report](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md),
`results/u-file-mode-closures-20261007.tar.gz`. M2 headline remains
43/21,462 (+0 cleanup). Complete-subsystem and switching admissions stay zero;
all-eBPF boot is untested. Fourteen inventoried foreign dirty cleanup paths
remain untouched under the shared-checkout rule; their removal is not claimed.

## Remaining planner and native-entry cohort recipes — 2026-10-07

Inventory before removal:

- `archive/experiments/p-planner/bit-scan/run-kvm.sh` — Restores the frozen `59f89c7` loader and removed identity helpers for a retired synthetic-entry guest; delete the executable replay.
- `archive/history/retired-experiments/p-planner/bounded-memcpy/run-kvm.sh` — Uses Python regular expressions to add an LLVM function attribute and copies removed loader helpers; delete the executable replay, retaining the C++ instruction/copy passes and source fixtures.
- `experiments/m2-busybox-set/measure-pin.py` — Builds the former native-symbol cut and publishes BTF IDs for native entry/context/result helpers before reloading native-import cohorts; delete this retired orchestration.
- `experiments/m2-busybox-set/reload-pinned.sh` — Replays those objects with `E1_COMPONENT` and probes removed native typed-entry helpers; delete the retired guest recipe.
- `experiments/m2-busybox-set/stock-load.c` — Sole loader for that recipe, with a native typed-lease admission branch and an include of the removed staged field-access runtime; delete it.

Keep the planner's current C++ LLVM MC lifter and copy lowering, original C
probe/runner fixtures, and dated result reports. Keep the current closure
loaders, unchanged-object archives and report parsers, separate native oracle,
component linking/runtime reference algorithms, epochs/migration/rollback,
idiom analyses and KOperations. `apply-lowerings.py` changes report labels in a
TSV, not code; `call_abi_pack_trial.py` orchestrates the C++ LLVM pass without
editing its IR. Neither replaces a removed producer. The fourteen previously
inventoried foreign dirty cleanup regions remain untouched.

Delivery: all five clean recipes deleted after inventory `771bb058` was pushed.
The two planner summaries explicitly mark their old execution records as
history. No replacement producer, frozen loader or native route is introduced.
The current C++ LLVM MC lifter builds on LLVM18.1.3; its 47 lifted opcode
fixtures have no unmapped forms and match the native host fixtures. ELF/program
set and closure-entrypoint host checks, the 100,000-call runtime reference
model and 170 current M2 host tests pass. Host BPF load permission failures
remain diagnostics, not admissions. No executable references to the five
deleted recipes remain; removed Python product producers remain absent (0/82).

Raw: `results/u-planner-cohort-removal-20261007.tar.gz`, nine byte-verified
files/3,009 bytes, SHA-256
`9d5d285fcb524c979705c57b7d30e5b2c4d5b59e3939a879fe34345432a82599`.
Temporary lifter build outputs were removed by its host harness, and expanded
logs removed after experiments verification. No kernel change or new KVM run.
Kernel stays clean at `e5604910b`; U remains 26 compiled/26 admitted/26 running
(+0 cleanup). Latest actual U evidence is the three file-mode source closures,
1,024 identical paired four-vCPU KVM cases, 7,467 canonical analyzed
instructions and four JIT subprograms:
[result](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md),
`results/u-file-mode-closures-20261007.tar.gz`. M2 committed headline remains
43/21,462 (+0 cleanup); complete-subsystem and switching admissions stay zero,
and all-eBPF boot is untested. Fourteen inventoried foreign dirty cleanup
regions remain pending under the shared-checkout rule; their removal is not
claimed.

## Orphan native first-fault fixture — 2026-10-07

Inventory before removal:

- `archive/experiments/lk-component-linker/pointer-storage-fault.c` — Calls the removed native `bpf_ebpfos_component_fault` helper from a synthetic native-slot pointer-return body; delete this orphan executable fixture.

No tracked executable recipe or test references this fixture. Keep the current
C++ component linker, ordinary unresolved compiled declarations, compiled
provider linking and BTF records, LLVM MC lifter, idiom analyses, separate
native oracle, component runtime reference algorithms, epochs/migration/
rollback and KOperations. The fourteen foreign dirty cleanup regions remain
untouched. No new native fault or argument adapter replaces the fixture.

Delivery: the orphan fixture is deleted after inventory `a66bd4d4` was pushed;
the linking README records the removal. Current C++ component linker and
subprogram plugin rebuild on LLVM18.1.3. Whole-module and cached-unit host
controls retain ordinary unresolved compiled declarations (no `.ksyms`
conversion); linked compiled providers retain defined function BTF and exact
scalar prototypes, and their actual objects open in libbpf. Input source
bitcode stays unchanged. ELF/program-set and closure-entrypoint host checks,
the 100,000-call runtime reference model and 174 current M2 working-checkout
host tests pass. Host permission failures are diagnostics, not admissions.
Removed Python product producers remain absent (0/82).

Raw: `results/u-first-fault-removal-20261007.tar.gz`, 17 byte-verified
files/12,787 bytes, SHA-256
`a4f9c3285102cbf918543e772fdcca6efa2c7ee3cca683525e538d95e99c7bb9`.
The active linker/plugin reuse `.build/u-endstate-compiler`; temporary test
builds and expanded logs are deleted. The inspected `file_close_fd_locked`
closure reaches `__put_unused_fd` and writes through loaded fdtable/bitmap
pointers, outside the current exact-argument write-contract model. This is
source inspection only, with no pilot, admission or general ownership claim;
its temporary 56 MiB IR outputs are deleted. No kernel change or new guest.
Kernel remains clean at `e5604910b`. U compiled/admitted/running remain
26/26/26 (+0); latest actual file-mode evidence still has three admitted
original bodies and 1,024 identical paired four-vCPU KVM cases:
[report](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md),
`results/u-file-mode-closures-20261007.tar.gz`. M2 committed headline stays
43/21,462 (+0 cleanup); complete-subsystem/switching admissions stay zero,
and all-eBPF boot is untested. Fourteen inventoried foreign dirty cleanup
regions remain pending and untouched; their removal is not claimed.

## Remaining assembly-to-native-effect fallback — 2026-10-07

Inventory before removal:

- `tools/componentizer/plan/x86_ir_pass.cpp`, `rule.starts_with("import:")` branch — Turns an assembly rule into a call to a named native effect service; historical tables use retired `bpf_ebpfos_effect_*` providers. Delete this fallback rather than retaining an unsupported native callee.

Keep the LLVM MC instruction lifter, explicit single-instruction KOperation
emission, section/idiom passes, ordinary compiled component imports and
linking, runtime reference algorithms, epochs/migration/rollback, and separate
native oracle. Historical trial TSVs remain recorded measurements, not native
service producer inputs. Unmapped assembly stays visible as assembly rather
than acquiring a native implementation. The fourteen foreign dirty cleanup
regions remain untouched.

Delivery: the six-line fallback is removed after inventory `b4a92ebf` was
pushed. The current C++ LLVM18.1.3 lifter rebuilds. A host regression using
the recorded RDMSR native-effect rule produces `changed=0 unmapped=1`, no
native effect declaration/call, and visible original assembly/exception
metadata. No retired service or Python producer is restored or run.
The current time pilot's prepared closure bitcode, write report and fixture
declarations remain byte-identical to the recorded `b2ef82be` result; its
actual stock-admitted object is unchanged. Existing compiled imports and
single-instruction KOperation emission remain. ELF/entrypoint host checks,
the 100,000-call runtime reference model and 175 current M2 working-checkout
host tests pass; host permission failures remain diagnostics, not admissions.
Removed Python product generators remain absent (0/82).

Raw: `results/u-asm-effect-removal-20261007.tar.gz`, 15 byte-verified files,
5,602 bytes, SHA-256
`ad21b0551bfbef94c78202f2c721ca72897c1e720c9a55ed975d49e8e493ac0d`.
The active compiler variant reuses `.build/u-time-write-closures`; temporary
comparison bitcode and expanded raw logs are deleted. Kernel stays clean at
`e5604910b`; no kernel change or additional guest for this removal. Latest
real execution evidence is the preceding private time-output pilot: two
source bodies, 1,024 identical paired four-vCPU KVM cases and fresh canonical
stock admission (1,809 analyzed instructions, three JIT subprograms):
[result](../archive/experiments/u-imports/TIME-WRITE-CLOSURES.md),
`results/u-time-write-closures-20261007.tar.gz` (47 byte-verified files,
344,717 bytes; SHA-256
`8bbd570fd52c3b427992907f9c5c6315eec72a53fefebce365f0fa2bb9155104`).
U compiled/admitted/running move 26→28 from that pilot (+2 each); removal
adds zero. M2 committed headline is 44/21,462, with these two bodies awaiting
its join; subsystem/switching admissions remain zero and all-eBPF boot is
untested. Fourteen foreign dirty cleanup regions remain pending and untouched.

## Continued end-state field-write proof — 2026-10-07

The clean executable-path audit finds retained source/BTF analyses, compiled
linking and single-instruction KOperation emission rather than another native
binding to remove. The fourteen inventoried foreign dirty cleanup regions
remain an external git-workflow constraint; they and the associated foreign
runner are not overwritten or claimed removed. No native argument helper,
registration, fallback, object takeover or arena adapter is restored.

Unblocked effect work now proves the original RTC constructor and its two
consumers in one complete source closure. Current C++ linking retains the
original month-length initializer; the C++ body report gains a read-only data
listing for ordinary LLVM extraction. No source/IR regex producer or object
repair is introduced. The first clone carried unrelated kernel file assembly
and stopped before codegen; its diagnostic remains in raw output. Corrected
extraction retains source bodies and data definitions, with inline assembly
and unresolved calls still visible. The three RTC bodies have neither.

Separate four-vCPU native/eBPF KVM guests match 1,024 paired cases, including
all twelve months, century/leap boundaries, epoch zero/-1 and year 9999.
The actual object has no undefined symbol and passes a fresh canonical stock
load: 2,949 analyzed instructions, unchanged 1,000,000 limit, four JIT
subprograms/1,858 JIT bytes with all three source bodies in loaded BTF.
Original private stores and table checks remain. ELF/entrypoint, the
100,000-call runtime reference model and 179 working-checkout M2 host tests
pass; deleted Python producer presence stays 0/82. Kernel is clean at
`e5604910b` and unchanged.

U scoped compiled/admitted/running move 28→31 (+3 each); cleanup adds zero.
M2 joined the prior time bodies in `9e2df3d2`, moving 44→46/21,462; the RTC
bodies await its join. Private contexts only: shared authority, general
locking/allocation/owned references, subsystem/switching and boot remain
unproven. [Result](../archive/experiments/u-imports/RTC-WRITE-CLOSURES.md).
Raw: `results/u-rtc-write-closures-20261007.tar.gz`, 66 byte-verified files,
3,048,597 bytes, SHA-256
`3c43e098e314536b3f4c2bb34d7d6e0035fcbf3c7ed8cf8fac1f66ac46cc3f05`.
Large cited source/final/object artifacts stay in `.build/u-rtc-write-closures`;
ten redundant own outputs (135,359,028 bytes) and expanded logs are deleted
after hash recording and experiments byte verification.


## Final stopped-workstream cleanup — 2026-10-07

The maintainer explicitly authorizes discarding the stopped S and old kfifo
workstreams' uncommitted edits under `archive/history/retired-experiments/s-composed-perf/` and
`archive/experiments/kfifo-ir-capacity/`. The previously recorded shared-checkout
constraint is resolved for these paths only. No other workstream's edits are
changed. This inventory is published before deletion.

- `archive/history/retired-experiments/s-composed-perf/build-bench-kernel.sh` — Generates a native route benchmark kernel and restores retired native entry support; delete.
- `archive/history/retired-experiments/s-composed-perf/run-composed.sh` — Substitutes source functions inside native Linux and measures native fallback; delete.
- `archive/history/retired-experiments/s-composed-perf/run-guest.sh` — Launches the retired native-substitution benchmark; delete.
- `archive/history/retired-experiments/s-composed-perf/run-bridge-kvm.sh` — Builds and runs native argument/result marshalling and slot bindings; delete.
- `archive/history/retired-experiments/s-composed-perf/run-aggregate-result-kvm.sh` — Builds and runs the native aggregate-result bridge; delete.
- `archive/history/retired-experiments/s-composed-perf/run-slot-kvm.sh` — Restores historical native caller entries and runs their slot benchmarks; delete.
- `archive/history/retired-experiments/s-composed-perf/run-slot-image-kvm.sh` — Builds the retired native slot-entry image; delete.
- `archive/history/retired-experiments/s-composed-perf/run-slot-timing.sh` — Times native caller slots, argument helpers and fallback paths; delete.
- `archive/history/retired-experiments/s-composed-perf/check-native-drain.sh` — Launches native object takeover/drain tests; delete.
- `archive/history/retired-experiments/s-composed-perf/check-root-locator.sh` — Launches native route root-locator/drain tests; delete.
- `archive/history/retired-experiments/s-composed-perf/check-gate-kvm.sh` — Depends on the retired native benchmark-image producer; delete the recipe, retain the independent gate model.
- `archive/history/retired-experiments/s-composed-perf/runner-env.sh` — Untracked environment bootstrap used only by those stopped native-route recipes; delete.
- `archive/history/retired-experiments/s-composed-perf/README.md` — Presents native substitution, slot and fallback recipes as current; replace with the retained compiled-call diagnostics and historical references.
- `archive/experiments/kfifo-ir-capacity/run-variable-esize-kvm.sh` — Calls the deleted Python descriptor producer, restores a frozen loader and rewrites the BPF object after codegen; delete.
- `archive/experiments/kfifo-ir-capacity/variable_esize_probe.bpf.c`, `GENERATED_BINDING` regions — Consume the retired generated descriptor binding/commit header; remove these branches, retain the independently written fixture.
- `archive/experiments/kfifo-ir-capacity/variable_esize_runner.c` — Discard the stopped workstream's uncommitted specialization edits; retain the ordinary explicit-loader test driver, with no native route or generated binding.

Keep C++ LLVM MC lifting, section and idiom passes, BTF/source analyses,
compiled component linking, runtime reference algorithms for compiled calls,
epochs, migration, rollback and single-instruction KOperations. Retained
performance fixtures and reports are diagnostics, not live native/eBPF
coexistence. The manual kfifo descriptor/map-state model is not an end-state
ownership, shared-data or switching proof. Prior performance evidence stays
in Git history and the archived raw results; no retired recipe is replayed.


Delivery: inventory `0cba2c9d` was pushed before the authorized edits were
discarded. Twelve tracked launch recipes and the untracked S environment
bootstrap are deleted; four generated-binding regions in the variable-element
probe are removed. S's README now describes only retained compiled-call,
ABI/layout, timing and reference-model diagnostics. The kfifo README records
the remaining independent manual fixture's limits. The stopped runner's
uncommitted edits were discarded; its tracked explicit-loader fixture stays.
There is no remaining foreign-edit constraint on this inventoried removal.
Other workstreams' uncommitted paths remain untouched.

LLVM18.1.3 compiles all six manual variable-element fixture modes; each bitcode
is byte-identical to its pre-removal HEAD counterpart. The explicit-loader
runner compiles against the current headers. Current C++ compiled linking
rebuilds and passes direct, transitive and multiple-import/ambiguity controls.
ELF/program-set and closure-entrypoint host checks, the 100,000-call runtime
reference model, seven timing-parser tests, the boundary report control and
181 current M2 host tests pass. Host BPF permission failures remain diagnostics,
not admissions. The deleted Python producers remain absent (0/82).

Raw: `results/u-final-route-removal-20261007.tar.gz`, 17 byte-verified files,
9,332 payload bytes, SHA-256
`b65ea311af29f80dc83eb8f2a7d91cdf20db271f678900a0c56d4fd3573e3de1`.
No kernel change or extra guest is needed for deletion. Kernel remains clean
at `e5604910b`; retained L1, lifter, idiom and compiled runtime/linking parts
are unchanged. U compiled/admitted/running remain 31/31/31 (+0 cleanup).
Latest actual execution remains the RTC three-body closure with 1,024
identical paired four-vCPU cases and fresh canonical stock admission; its
object/final bitcode/type declaration hashes still match `1fb61c9c`.
[Result](../archive/experiments/u-imports/RTC-WRITE-CLOSURES.md).
M2 joined that evidence and V's explicit-instance capacity query in
`eabb6872`, moving 46→50/21,462 (+4 from those pilots, zero from this cleanup).
Complete-subsystem/switching admissions remain zero and all-eBPF boot remains
untested. Next U work is the complete compiled producer/caller protocol for
locking, allocation/ownership, reference counts and field writes, without
native acquire services or argument-access helpers.

## Residual component-arena loader adaptation — 2026-10-07

The removal audit found a remaining adapter in the pinned libbpf. This
addendum inventories it before deletion. A fresh static/shared libbpf build
passes before the deletion; no nonexistent build failure is claimed.

- `kernel/tools/lib/bpf/libbpf.c`: `bpf_object_release_component_arena_mmaps` — Unmaps every newly created arena when all loaded programs carry the component flag, to satisfy the retired component-arena exclusive lease path; this implicit compatibility adaptation is removed.
- `kernel/tools/lib/bpf/libbpf.c`: invocation immediately before `bpf_object__load_progs` — Automatically applies that adapter during normal object loading; restore the ordinary load sequence.

Standard upstream arena mappings and libbpf loading/BTF APIs stay. Removing
the adapter neither changes the stock checker nor grants a map lease. The
L1 scalar field-access declarations and their existing syscall/BTF access
consumer stay: they are authority-table infrastructure, not native imports or
caller marshalling. Source write declarations, lifters, idiom passes, compiled
linking/runtime algorithms, epochs, migration and KOperations stay.

The complete original `file_close_fd_locked` / `__put_unused_fd` closure was
also examined. Both appear in the frozen BusyBox trace (25/26 events). The
recorded existing MC plugin leaves two non-LOCK `btrq` updates and one `btq`
bit-string read unresolved before field-write analysis; no compile/admission
or execution is claimed. These instructions require faithful address and
atomicity treatment in their caller context. They are not replaced with
native imports, unrelated atomics or permission annotations. The source
closure remains available for the instruction lifter; no pilot lowering or
partial execution is presented as coverage.

Delivery: kernel `f8a56e728` removes the adapter and its invocation (36 lines),
and was pushed before the parent gitlink. Static and shared libbpf build both
before and after the removal. A freshly linked standard source-closure loader
also compiles with `-Wall -Wextra -Werror`. No in-kernel code or verifier source
changes; the existing stock guest images remain the execution test beds.

Using that new library/loader, the unchanged original seven-body FIFO record
object is admitted and executed in four-vCPU KVM. Separate native/BPF guests
match all 1,024 pairs, with the independent record model checking 51,200 values
per guest. Fresh canonical stock admission of the exact object also passes:
39,939 analyzed instructions, unchanged 1M limit, states9/1,328/282; loaded
source bodies and JIT size match the preceding proof. All 322 current M2 host
tests pass. U compiled/admitted/running stay **71/71/71 (+0 cleanup)**, including
66 scoped private write/consumer bodies and five numeric reference-counter
bodies; general locking, heap ownership and lifetime references stay zero.

Latest independently committed M2 headline is **92/21,462** (`84b724b3`),
adding the original copy root in that workstream's round. This deletion adds zero;
the new record FIFO proof still awaits independent join. Full subsystem,
switching, kernel views and all-eBPF boot/BusyBox remain unproved.
[Latest source closure](../archive/experiments/u-imports/KFIFO-RECORD-CLOSURES.md).

Raw: `results/u-libbpf-removal-20261007.tar.gz`, 20 files byte-compared with
the experiments before removing the expanded directory, 1,321,029 payload bytes.
SHA-256: `d89fdae3ae8c82b107ce217a142433377cb83bddc6e881119e5fc75b62ec0bee`.
The new library/loader remain in `.build/u-clean-libbpf/`; the unchanged
record source/oracle/final IR and exact object remain in
`.build/u-kfifo-record-closures/`. The unresolved fd-close source remains at
`.build/u-fd-close-closures/source.bc`; disposable lifted/section/text IR is
removed. Another 34,049,483 bytes of completed build outputs are pruned.
