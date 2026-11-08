# sc-static-calls — retained report and round record

Archived on 2026-10-10. These are historical snapshots; current work follows [the implementation plan](../../docs/implementation.md). No technical sections were removed. Paths in commands retain their original repository working-directory meaning; Markdown links are rebased.

<a id="closure-test"></a>

## Original report: `archive/experiments/sc-static-calls/CLOSURE-TEST.md`

<a id="closure-test-static-call-closure-test"></a>
# Static-call closure test

**Both target selections pass stock KVM admission; 1,024 native/eBPF cases
match, with zero differences.** This is a synthetic compiler fixture, adding
zero configured-image source admissions. The static-call measurement remains
73/21,462 for its frozen M2 admission snapshot.

The closure test was rebuilt and rerun after discovery began following typed
source field initializers and stores. Compiler controls also retain constants
from an optimized field-writing helper, distinguish another field with the
same function prototype and another explicit object, and refuse selection
from mutable field candidates. These field controls are host compiler tests;
the KVM execution below still uses the small two-target closure.

The source fixture defines a key initially bound to `target_add`, a source
update selecting `target_add` or `target_xor`, and `caller`, which calls the
static-call declaration and multiplies its result by three. Both targets have
the binding's BTF/LLVM prototype, `long (long)`. A second fixture key with a
parameter-supplied target tests refusal of incomplete target sets on the host;
it is outside the executed closure.

The C++ lowering produces the binding registry and a typed entry. The C++
selection pass selects each permitted target in turn, changing the registry's
selected target and direct call. Product `whole_kernel/split --closure`
retains both target bodies, including after selection; LLVM extraction then
removes unrelated fixture functions/data and compiler registry metadata from
that unit. No missing body is supplied by extraction. An eBPF driver calls
`caller` and both targets, ensuring every permitted target belongs to the same
admitted program. No native source implementation, native call import,
trampoline body, text patch or rewritten BPF object is used by that program.

For each selection the stock verifier's loaded function information contains
`static_call_driver`, `caller`, `target_add` and `target_xor`; the JIT length
is 179 bytes. Fresh admission of those exact objects in the canonical image
reports 27 analyzed instructions, unchanged 1,000,000 limit, maximum states
per instruction 1, total states 2 and peak states 2, for each selection.
These are verifier measurements of the fixture, not proof of arbitrary
kernel caller contexts.

The differential run uses separate four-vCPU KVM guests. Native Linux runs
the original fixture source and its C binding oracle support separately;
no eBPF is loaded there. The eBPF guest runs the translated closure through
`BPF_PROG_TEST_RUN` with a compiled eBPF test driver. Inputs are all integers
from -256 through 255 for each selection. All four observation words
(input, caller result, add result, xor result) match in every case. Independent
report arithmetic also checks both target results and the selected caller
result on every input.

Real image identities are retained in `images.json`, compiler version logs and the serial logs:
execution guests identify as Linux `7.1.8+ #9`, built 2026-10-07 01:15:52 UTC;
the canonical admission guest identifies as Linux `7.1.8 #10`, built
2026-10-06 18:08:32 UTC. LLVM/Clang is 18.1.3. The execution test bed is
`.build/u-endstate-kernel/arch/x86/boot/bzImage`; canonical admission uses
`/workspaces/canonical/20261006-2d3e88d9f/image.bzImage`. The changed persistent
canonical `vmlinux` is not used. LLVM emits different source/driver target
triple and data-layout warnings when linking the x86 source IR to the BPF
driver IR; this scalar fixture does not exercise source pointer layouts.
Libbpf also reports skipping `.eh_frame` and its relocation section. Raw logs
preserve these diagnostics.

The binding registry is compiler IR. The test loader retires the first fixture
object after all synchronous calls return, then loads the separately compiled
second selection. **Live runtime rebinding is not implemented or tested.** The
missing code is the compiled runtime that admits a candidate, closes affected
caller/updater entries, drains old calls, publishes direct relocations,
serializes source updates and rolls back from the drained state. No concurrent
switch, per-process kernel view, effect-ledger rebind or runtime handover is
claimed. Building a native switch route would violate the repository design;
this pilot does not supply one.

Reproduce:

```sh
python3 archive/experiments/sc-static-calls/run-closure.py \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --out results/sc-static-fields-kvm-20261007
```

Raw: `results/sc-static-fields-kvm-20261007/`: commands, compiler logs,
binding selections, product-extracted units, BPF objects, native oracle,
three serial logs, four raw verifier logs and summary.
Host field-flow controls: `results/sc-static-fields-20261007/controls/`.
[Discovery](#discovery), [measurement](../archive/experiments/sc-static-calls/MEASUREMENT.md),
[compiler](../../tools/componentizer/static_calls/README.md).

<a id="discovery"></a>

## Original report: `archive/experiments/sc-static-calls/DISCOVERY.md`

<a id="discovery-static-call-discovery"></a>
# Static-call discovery

Canonical BusyBox `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.

The C++ LLVM pass discovers **374 keys**, 310 tracepoint bindings, 602 call sites and 104 source update sites. 374 bindings have a recovered BTF prototype; 0 have no unresolved value-flow obligation.

Discovery reads LLVM operands, Linux macro symbol conventions and BTF declarations. It does not parse source, IR or assembly text. The saved canonical linked IR and raw BTF are the inputs; the changed persistent vmlinux is not used.

The key variable supplies its BTF storage definition. Its func field is void *, so a variable record alone does not define a call prototype. Trampoline declarations have no FUNC record in the saved image BTF. The prototype is recovered from a type-compatible initial target, or a typed update field/target, and its origin stays explicit. Missing prototypes remain unresolved.

Constant functions, NULL and every PHI/select alternative are retained. For loads the report records the producing instruction, address, base, constant byte offset and BTF field type. Mutable memory remains open even when an initializer names a function. Typed field loads also retain matching global initializers and pointer stores, including their source locations and stored operands. Fields are distinguished by source record and byte offset; an explicit global excludes stores to other explicit objects. Unknown object pointers conservatively include every matching object/store. Optimized helper arguments use debug value mappings to source parameters when their arity changes; duplicate BTF function records must agree on the source prototype. Argument flows retain the parameter and observed caller operands; external parameters, memory flows, cycles and analysis limits remain open. Observed functions are candidate dependencies, not an exhaustive permitted set.

Tracepoints are associated through BTF tracepoint initializer fields (static_call_key and iterator). Registration and unregistration calls record tracepoint and probe operands. A dynamic tracepoint operand conservatively applies to every discovered tracepoint and remains open; the source effect ledger must supply registered functions before publication. Linux uses an int-returning iterator prototype with void-returning probes; incompatible targets are recorded as such, never treated as typed executable links.

Private caller contexts retain exact object addresses and paired store values. Reads from constant descriptor fields follow their initializer; mutable fields remain open. Nested BTF records and union members contribute initializer leaves at their declared byte offsets. Source fields use nominal record identity through nested projections.

533 contextual registration/unregistration effects are recorded; 525 have an exact destination. The interfaces include `tracepoint_probe_register_prio_may_exist`. Shared `registration_effects` records retain complete producing value flows and caller paths; each binding’s registration row refers to that record and summarizes its probe candidates. An exact destination does not establish a closed effect ledger.

Unassociated update sites: 2. These remain a global uncertainty rather than being silently omitted.

| Unresolved flow | Bindings |
| --- | ---: |
| `cyclic_or_deep_value_flow` | 310 |
| `dynamic_tracepoint_registration` | 310 |
| `memory_flow` | 327 |
| `mutable_memory` | 44 |
| `parameter_flow` | 310 |
| `unassociated_update_sites` | 374 |

Every key is listed below. Long candidate lists show the first twelve; every candidate is retained in the raw JSON. Full instruction positions, debug locations, initializers, update operand provenance, direct stores, caller sites and probe registration operands are in `results/sc-registration-effects-20261007.tar.gz` (member `sc-registration-effects-20261007/discovery.json`). The pass preserves the module; host controls compare bitcode before/after. This discovery establishes no compiler admission or KVM execution.

| Key | BTF VAR / prototype | Initial | Known candidate functions | Updates (containing functions) | Call sites | Tracepoint / iterator |
| --- | --- | --- | --- | --- | ---: | --- |
| `__SCK__amd_pmu_branch_add` | 23702 / 13610 | `null` | `amd_pmu_brs_add`, `amd_pmu_lbr_add` | `amd_core_pmu_init` | 1 | — |
| `__SCK__amd_pmu_branch_del` | 23703 / 13610 | `null` | `amd_pmu_brs_del`, `amd_pmu_lbr_del` | `amd_core_pmu_init` | 1 | — |
| `__SCK__amd_pmu_branch_hw_config` | 23704 / 15729 | `@__static_call_return0` | `__static_call_return0` (ABI mismatch), `amd_brs_hw_config`, `amd_pmu_lbr_hw_config` | `amd_core_pmu_init` | 1 | — |
| `__SCK__amd_pmu_branch_reset` | 23705 / 823 | `null` | `amd_brs_reset`, `amd_pmu_lbr_reset` | `amd_core_pmu_init` | 1 | — |
| `__SCK__amd_pmu_test_overflow` | 23706 / 15842 | `@amd_pmu_test_overflow_topbit` | `amd_pmu_test_overflow_status`, `amd_pmu_test_overflow_topbit` | `amd_core_pmu_init` | 1 | — |
| `__SCK__amd_pstate_cppc_enable` | 23707 / 14034 | `@msr_cppc_enable` | `msr_cppc_enable`, `shmem_cppc_enable` | `amd_pstate_init` | 3 | — |
| `__SCK__amd_pstate_get_epp` | 23708 / 20261 | `@msr_get_epp` | `msr_get_epp`, `shmem_get_epp` | `amd_pstate_init` | 1 | — |
| `__SCK__amd_pstate_init_perf` | 23709 / 15850 | `@msr_init_perf` | `msr_init_perf`, `shmem_init_perf` | `amd_pstate_init` | 2 | — |
| `__SCK__amd_pstate_set_epp` | 23710 / 20262 | `@msr_set_epp` | `msr_set_epp`, `shmem_set_epp` | `amd_pstate_init` | 7 | — |
| `__SCK__amd_pstate_update_perf` | 23711 / 20263 | `@msr_update_perf` | `msr_update_perf`, `shmem_update_perf` | `amd_pstate_init` | 7 | — |
| `__SCK__apic_call_eoi` | 23712 / 823 | `null` | `native_apic_mem_eoi`, `noop_apic_eoi` | `update_static_calls` | 17 | — |
| `__SCK__apic_call_icr_read` | 23713 / 1159 | `null` | `native_apic_icr_read`, `noop_apic_icr_read` | `update_static_calls` | 2 | — |
| `__SCK__apic_call_icr_write` | 23714 / 4180 | `null` | `native_apic_icr_write`, `noop_apic_icr_write` | `update_static_calls` | 3 | — |
| `__SCK__apic_call_native_eoi` | 23715 / 823 | `null` | `native_apic_mem_eoi`, `noop_apic_eoi` | `update_static_calls` | 0 | — |
| `__SCK__apic_call_read` | 23716 / 4182 | `null` | `native_apic_mem_read`, `noop_apic_read` | `update_static_calls` | 79 | — |
| `__SCK__apic_call_send_IPI` | 23717 / 4186 | `null` | `default_send_IPI_single_phys`, `noop_send_IPI` | `update_static_calls` | 5 | — |
| `__SCK__apic_call_send_IPI_all` | 23718 / 821 | `null` | `default_send_IPI_all`, `noop_send_IPI_all` | `update_static_calls` | 1 | — |
| `__SCK__apic_call_send_IPI_allbutself` | 23719 / 821 | `null` | `default_send_IPI_allbutself`, `noop_send_IPI_allbutself` | `update_static_calls` | 2 | — |
| `__SCK__apic_call_send_IPI_mask` | 23720 / 4188 | `null` | `default_send_IPI_mask_sequence_phys`, `noop_send_IPI_mask` | `update_static_calls` | 4 | — |
| `__SCK__apic_call_send_IPI_mask_allbutself` | 23721 / 4188 | `null` | `default_send_IPI_mask_allbutself_phys`, `noop_send_IPI_mask_allbutself` | `update_static_calls` | 1 | — |
| `__SCK__apic_call_send_IPI_self` | 23722 / 821 | `null` | `default_send_IPI_self`, `noop_send_IPI_self` | `update_static_calls` | 1 | — |
| `__SCK__apic_call_wait_icr_idle` | 23723 / 823 | `null` | `apic_mem_wait_icr_idle` | `update_static_calls` | 2 | — |
| `__SCK__apic_call_wakeup_secondary_cpu` | 23724 / 4196 | `null` | `noop_wakeup_secondary_cpu` | `update_static_calls` | 0 | — |
| `__SCK__apic_call_wakeup_secondary_cpu_64` | 23725 / 15671 | `null` | `acpi_wakeup_cpu` | `acpi_parse_mp_wake`, `update_static_calls` | 0 | — |
| `__SCK__apic_call_write` | 23726 / 4180 | `null` | `native_apic_mem_write`, `noop_apic_write` | `update_static_calls` | 65 | — |
| `__SCK__bpf_arch_pred_flush` | 23727 / 823 | `null` | `bpf_arch_ibpb` | `spectre_v2_apply_mitigation` | 1 | — |
| `__SCK__fgraph_func` | 23728 / 18322 | `@ftrace_graph_entry_stub` | `fgraph_pid_func`, `ftrace_graph_entry_stub`, `trace_graph_entry`, `trace_graph_entry_args` | `fgraph_update_pid_func`, `ftrace_graph_enable_direct`, `register_ftrace_graph`, `unregister_ftrace_graph` | 1 | — |
| `__SCK__fgraph_retfunc` | 23729 / 18683 | `@ftrace_graph_ret_stub` | `ftrace_graph_ret_stub`, `trace_graph_return`, `trace_graph_thresh_return` | `ftrace_graph_enable_direct`, `register_ftrace_graph`, `unregister_ftrace_graph` | 1 | — |
| `__SCK__intel_pmu_disable_event_ext` | 23730 / 13610 | `null` | `intel_pmu_disable_event_ext` | `intel_pmu_init` | 2 | — |
| `__SCK__intel_pmu_enable_acr_event` | 23731 / 13610 | `null` | `intel_pmu_enable_acr` | `intel_pmu_init` | 2 | — |
| `__SCK__intel_pmu_enable_event_ext` | 23732 / 13610 | `null` | `intel_pmu_enable_event_ext` | `intel_pmu_init` | 2 | — |
| `__SCK__intel_pmu_set_topdown_event_period` | 23733 / 15729 | `@x86_perf_event_set_period` | `icl_set_topdown_event_period`, `x86_perf_event_set_period` | `intel_pmu_init` | 1 | — |
| `__SCK__intel_pmu_update_topdown_event` | 23734 / 19155 | `@intel_pmu_topdown_event_update` | `icl_update_topdown_event`, `intel_pmu_topdown_event_update` | `intel_pmu_init` | 4 | — |
| `__SCK__perf_snapshot_branch_stack` | 23735 / 15843 | `@__static_call_return0` | `__static_call_return0` (ABI mismatch), `amd_pmu_v2_snapshot_branch_stack`, `intel_pmu_snapshot_arch_branch_stack`, `intel_pmu_snapshot_branch_stack` | `amd_core_pmu_init`, `intel_pmu_init` | 1 | — |
| `__SCK__sha256_blocks_x86` | 23736 / 21816 | `@sha256_blocks_generic` | `sha256_blocks_avx`, `sha256_blocks_avx2`, `sha256_blocks_generic`, `sha256_blocks_ni`, `sha256_blocks_phe`, `sha256_blocks_ssse3` | `sha256_mod_init` | 7 | — |
| `__SCK__tp_func_alarmtimer_cancel` | 23737 / 14433 | `@__traceiter_alarmtimer_cancel` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_alarmtimer_cancel` / `__traceiter_alarmtimer_cancel` |
| `__SCK__tp_func_alarmtimer_fired` | 23738 / 14433 | `@__traceiter_alarmtimer_fired` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_alarmtimer_fired` / `__traceiter_alarmtimer_fired` |
| `__SCK__tp_func_alarmtimer_start` | 23739 / 14433 | `@__traceiter_alarmtimer_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_alarmtimer_start` / `__traceiter_alarmtimer_start` |
| `__SCK__tp_func_alloc_vmap_area` | 23740 / 14434 | `@__traceiter_alloc_vmap_area` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_alloc_vmap_area` / `__traceiter_alloc_vmap_area` |
| `__SCK__tp_func_amd_pstate_cppc_req2` | 23741 / 14435 | `@__traceiter_amd_pstate_cppc_req2` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_amd_pstate_cppc_req2` / `__traceiter_amd_pstate_cppc_req2` |
| `__SCK__tp_func_amd_pstate_epp_perf` | 23742 / 14436 | `@__traceiter_amd_pstate_epp_perf` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 4 | `__tracepoint_amd_pstate_epp_perf` / `__traceiter_amd_pstate_epp_perf` |
| `__SCK__tp_func_amd_pstate_perf` | 23743 / 14437 | `@__traceiter_amd_pstate_perf` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_amd_pstate_perf` / `__traceiter_amd_pstate_perf` |
| `__SCK__tp_func_balance_dirty_pages` | 23744 / 14438 | `@__traceiter_balance_dirty_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_balance_dirty_pages` / `__traceiter_balance_dirty_pages` |
| `__SCK__tp_func_bdi_dirty_ratelimit` | 23745 / 14439 | `@__traceiter_bdi_dirty_ratelimit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_bdi_dirty_ratelimit` / `__traceiter_bdi_dirty_ratelimit` |
| `__SCK__tp_func_bpf_trace_printk` | 23746 / 14440 | `@__traceiter_bpf_trace_printk` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_bpf_trace_printk` / `__traceiter_bpf_trace_printk` |
| `__SCK__tp_func_bpf_xdp_link_attach_failed` | 23747 / 14441 | `@__traceiter_bpf_xdp_link_attach_failed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_bpf_xdp_link_attach_failed` / `__traceiter_bpf_xdp_link_attach_failed` |
| `__SCK__tp_func_call_function_entry` | 23748 / 14442 | `@__traceiter_call_function_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_call_function_entry` / `__traceiter_call_function_entry` |
| `__SCK__tp_func_call_function_exit` | 23749 / 14442 | `@__traceiter_call_function_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_call_function_exit` / `__traceiter_call_function_exit` |
| `__SCK__tp_func_call_function_single_entry` | 23750 / 14442 | `@__traceiter_call_function_single_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_call_function_single_entry` / `__traceiter_call_function_single_entry` |
| `__SCK__tp_func_call_function_single_exit` | 23751 / 14442 | `@__traceiter_call_function_single_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_call_function_single_exit` / `__traceiter_call_function_single_exit` |
| `__SCK__tp_func_cap_capable` | 23752 / 14443 | `@__traceiter_cap_capable` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cap_capable` / `__traceiter_cap_capable` |
| `__SCK__tp_func_cdev_update` | 23753 / 14444 | `@__traceiter_cdev_update` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cdev_update` / `__traceiter_cdev_update` |
| `__SCK__tp_func_console` | 23754 / 14445 | `@__traceiter_console` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_console` / `__traceiter_console` |
| `__SCK__tp_func_contention_begin` | 23755 / 14446 | `@__traceiter_contention_begin` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 8 | `__tracepoint_contention_begin` / `__traceiter_contention_begin` |
| `__SCK__tp_func_contention_end` | 23756 / 14447 | `@__traceiter_contention_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 8 | `__tracepoint_contention_end` / `__traceiter_contention_end` |
| `__SCK__tp_func_cpu_frequency` | 23757 / 14448 | `@__traceiter_cpu_frequency` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 3 | `__tracepoint_cpu_frequency` / `__traceiter_cpu_frequency` |
| `__SCK__tp_func_cpu_frequency_limits` | 23758 / 14449 | `@__traceiter_cpu_frequency_limits` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cpu_frequency_limits` / `__traceiter_cpu_frequency_limits` |
| `__SCK__tp_func_cpu_idle` | 23759 / 14450 | `@__traceiter_cpu_idle` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_cpu_idle` / `__traceiter_cpu_idle` |
| `__SCK__tp_func_cpu_idle_miss` | 23760 / 14451 | `@__traceiter_cpu_idle_miss` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cpu_idle_miss` / `__traceiter_cpu_idle_miss` |
| `__SCK__tp_func_cpuhp_enter` | 23761 / 14452 | `@__traceiter_cpuhp_enter` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cpuhp_enter` / `__traceiter_cpuhp_enter` |
| `__SCK__tp_func_cpuhp_exit` | 23762 / 14453 | `@__traceiter_cpuhp_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cpuhp_exit` / `__traceiter_cpuhp_exit` |
| `__SCK__tp_func_cpuhp_multi_enter` | 23763 / 14454 | `@__traceiter_cpuhp_multi_enter` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_cpuhp_multi_enter` / `__traceiter_cpuhp_multi_enter` |
| `__SCK__tp_func_csd_function_entry` | 23764 / 14455 | `@__traceiter_csd_function_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_csd_function_entry` / `__traceiter_csd_function_entry` |
| `__SCK__tp_func_csd_function_exit` | 23765 / 14455 | `@__traceiter_csd_function_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_csd_function_exit` / `__traceiter_csd_function_exit` |
| `__SCK__tp_func_csd_queue_cpu` | 23766 / 14456 | `@__traceiter_csd_queue_cpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_csd_queue_cpu` / `__traceiter_csd_queue_cpu` |
| `__SCK__tp_func_ctime_ns_xchg` | 23767 / 14457 | `@__traceiter_ctime_ns_xchg` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ctime_ns_xchg` / `__traceiter_ctime_ns_xchg` |
| `__SCK__tp_func_ctime_xchg_skip` | 23768 / 14458 | `@__traceiter_ctime_xchg_skip` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ctime_xchg_skip` / `__traceiter_ctime_xchg_skip` |
| `__SCK__tp_func_dev_pm_qos_add_request` | 23769 / 14459 | `@__traceiter_dev_pm_qos_add_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_dev_pm_qos_add_request` / `__traceiter_dev_pm_qos_add_request` |
| `__SCK__tp_func_dev_pm_qos_remove_request` | 23770 / 14459 | `@__traceiter_dev_pm_qos_remove_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_dev_pm_qos_remove_request` / `__traceiter_dev_pm_qos_remove_request` |
| `__SCK__tp_func_dev_pm_qos_update_request` | 23771 / 14459 | `@__traceiter_dev_pm_qos_update_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_dev_pm_qos_update_request` / `__traceiter_dev_pm_qos_update_request` |
| `__SCK__tp_func_devres_log` | 23772 / 14460 | `@__traceiter_devres_log` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_devres_log` / `__traceiter_devres_log` |
| `__SCK__tp_func_dma_alloc` | 23773 / 14461 | `@__traceiter_dma_alloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_alloc` / `__traceiter_dma_alloc` |
| `__SCK__tp_func_dma_alloc_pages` | 23774 / 14461 | `@__traceiter_dma_alloc_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_alloc_pages` / `__traceiter_dma_alloc_pages` |
| `__SCK__tp_func_dma_alloc_sgt` | 23775 / 14462 | `@__traceiter_dma_alloc_sgt` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_alloc_sgt` / `__traceiter_dma_alloc_sgt` |
| `__SCK__tp_func_dma_alloc_sgt_err` | 23776 / 14461 | `@__traceiter_dma_alloc_sgt_err` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_alloc_sgt_err` / `__traceiter_dma_alloc_sgt_err` |
| `__SCK__tp_func_dma_free` | 23777 / 14463 | `@__traceiter_dma_free` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_free` / `__traceiter_dma_free` |
| `__SCK__tp_func_dma_free_pages` | 23778 / 14463 | `@__traceiter_dma_free_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_free_pages` / `__traceiter_dma_free_pages` |
| `__SCK__tp_func_dma_free_sgt` | 23779 / 14464 | `@__traceiter_dma_free_sgt` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_free_sgt` / `__traceiter_dma_free_sgt` |
| `__SCK__tp_func_dma_map_phys` | 23780 / 14465 | `@__traceiter_dma_map_phys` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_map_phys` / `__traceiter_dma_map_phys` |
| `__SCK__tp_func_dma_map_sg` | 23781 / 14466 | `@__traceiter_dma_map_sg` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_map_sg` / `__traceiter_dma_map_sg` |
| `__SCK__tp_func_dma_map_sg_err` | 23782 / 14467 | `@__traceiter_dma_map_sg_err` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_map_sg_err` / `__traceiter_dma_map_sg_err` |
| `__SCK__tp_func_dma_sync_sg_for_cpu` | 23783 / 14468 | `@__traceiter_dma_sync_sg_for_cpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_sync_sg_for_cpu` / `__traceiter_dma_sync_sg_for_cpu` |
| `__SCK__tp_func_dma_sync_sg_for_device` | 23784 / 14468 | `@__traceiter_dma_sync_sg_for_device` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_sync_sg_for_device` / `__traceiter_dma_sync_sg_for_device` |
| `__SCK__tp_func_dma_sync_single_for_cpu` | 23785 / 14469 | `@__traceiter_dma_sync_single_for_cpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_sync_single_for_cpu` / `__traceiter_dma_sync_single_for_cpu` |
| `__SCK__tp_func_dma_sync_single_for_device` | 23786 / 14469 | `@__traceiter_dma_sync_single_for_device` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_sync_single_for_device` / `__traceiter_dma_sync_single_for_device` |
| `__SCK__tp_func_dma_unmap_phys` | 23787 / 14470 | `@__traceiter_dma_unmap_phys` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_unmap_phys` / `__traceiter_dma_unmap_phys` |
| `__SCK__tp_func_dma_unmap_sg` | 23788 / 14471 | `@__traceiter_dma_unmap_sg` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_dma_unmap_sg` / `__traceiter_dma_unmap_sg` |
| `__SCK__tp_func_emulate_vsyscall` | 23789 / 14472 | `@__traceiter_emulate_vsyscall` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_emulate_vsyscall` / `__traceiter_emulate_vsyscall` |
| `__SCK__tp_func_error_apic_entry` | 23790 / 14442 | `@__traceiter_error_apic_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_error_apic_entry` / `__traceiter_error_apic_entry` |
| `__SCK__tp_func_error_apic_exit` | 23791 / 14442 | `@__traceiter_error_apic_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_error_apic_exit` / `__traceiter_error_apic_exit` |
| `__SCK__tp_func_error_report_end` | 23792 / 14473 | `@__traceiter_error_report_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_error_report_end` / `__traceiter_error_report_end` |
| `__SCK__tp_func_exit_mmap` | 23793 / 14474 | `@__traceiter_exit_mmap` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_exit_mmap` / `__traceiter_exit_mmap` |
| `__SCK__tp_func_file_check_and_advance_wb_err` | 23794 / 14475 | `@__traceiter_file_check_and_advance_wb_err` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_file_check_and_advance_wb_err` / `__traceiter_file_check_and_advance_wb_err` |
| `__SCK__tp_func_filemap_set_wb_err` | 23795 / 14476 | `@__traceiter_filemap_set_wb_err` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_filemap_set_wb_err` / `__traceiter_filemap_set_wb_err` |
| `__SCK__tp_func_fill_mg_cmtime` | 23796 / 14477 | `@__traceiter_fill_mg_cmtime` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_fill_mg_cmtime` / `__traceiter_fill_mg_cmtime` |
| `__SCK__tp_func_finish_task_reaping` | 23797 / 14478 | `@__traceiter_finish_task_reaping` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_finish_task_reaping` / `__traceiter_finish_task_reaping` |
| `__SCK__tp_func_folio_wait_writeback` | 23798 / 14479 | `@__traceiter_folio_wait_writeback` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_folio_wait_writeback` / `__traceiter_folio_wait_writeback` |
| `__SCK__tp_func_free_vmap_area_noflush` | 23799 / 14480 | `@__traceiter_free_vmap_area_noflush` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_free_vmap_area_noflush` / `__traceiter_free_vmap_area_noflush` |
| `__SCK__tp_func_global_dirty_state` | 23800 / 14481 | `@__traceiter_global_dirty_state` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_global_dirty_state` / `__traceiter_global_dirty_state` |
| `__SCK__tp_func_guest_halt_poll_ns` | 23801 / 14482 | `@__traceiter_guest_halt_poll_ns` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_guest_halt_poll_ns` / `__traceiter_guest_halt_poll_ns` |
| `__SCK__tp_func_hrtimer_cancel` | 23802 / 14483 | `@__traceiter_hrtimer_cancel` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_hrtimer_cancel` / `__traceiter_hrtimer_cancel` |
| `__SCK__tp_func_hrtimer_expire_entry` | 23803 / 14484 | `@__traceiter_hrtimer_expire_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_hrtimer_expire_entry` / `__traceiter_hrtimer_expire_entry` |
| `__SCK__tp_func_hrtimer_expire_exit` | 23804 / 14483 | `@__traceiter_hrtimer_expire_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_hrtimer_expire_exit` / `__traceiter_hrtimer_expire_exit` |
| `__SCK__tp_func_hrtimer_rearm` | 23805 / 14485 | `@__traceiter_hrtimer_rearm` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_hrtimer_rearm` / `__traceiter_hrtimer_rearm` |
| `__SCK__tp_func_hrtimer_setup` | 23806 / 14486 | `@__traceiter_hrtimer_setup` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_hrtimer_setup` / `__traceiter_hrtimer_setup` |
| `__SCK__tp_func_hrtimer_start` | 23807 / 14487 | `@__traceiter_hrtimer_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_hrtimer_start` / `__traceiter_hrtimer_start` |
| `__SCK__tp_func_initcall_finish` | 23808 / 14488 | `@__traceiter_initcall_finish` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +937 in raw JSON (949 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_initcall_finish` / `__traceiter_initcall_finish` |
| `__SCK__tp_func_initcall_level` | 23809 / 14489 | `@__traceiter_initcall_level` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +937 in raw JSON (949 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_initcall_level` / `__traceiter_initcall_level` |
| `__SCK__tp_func_initcall_start` | 23810 / 14490 | `@__traceiter_initcall_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +937 in raw JSON (949 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_initcall_start` / `__traceiter_initcall_start` |
| `__SCK__tp_func_inode_set_ctime_to_ts` | 23811 / 14458 | `@__traceiter_inode_set_ctime_to_ts` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_inode_set_ctime_to_ts` / `__traceiter_inode_set_ctime_to_ts` |
| `__SCK__tp_func_ipi_send_cpu` | 23812 / 14491 | `@__traceiter_ipi_send_cpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 3 | `__tracepoint_ipi_send_cpu` / `__traceiter_ipi_send_cpu` |
| `__SCK__tp_func_ipi_send_cpumask` | 23813 / 14492 | `@__traceiter_ipi_send_cpumask` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ipi_send_cpumask` / `__traceiter_ipi_send_cpumask` |
| `__SCK__tp_func_irq_handler_entry` | 23814 / 14493 | `@__traceiter_irq_handler_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_irq_handler_entry` / `__traceiter_irq_handler_entry` |
| `__SCK__tp_func_irq_handler_exit` | 23815 / 14494 | `@__traceiter_irq_handler_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_irq_handler_exit` / `__traceiter_irq_handler_exit` |
| `__SCK__tp_func_irq_matrix_alloc` | 23816 / 14495 | `@__traceiter_irq_matrix_alloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_alloc` / `__traceiter_irq_matrix_alloc` |
| `__SCK__tp_func_irq_matrix_alloc_managed` | 23817 / 14495 | `@__traceiter_irq_matrix_alloc_managed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_alloc_managed` / `__traceiter_irq_matrix_alloc_managed` |
| `__SCK__tp_func_irq_matrix_assign` | 23818 / 14495 | `@__traceiter_irq_matrix_assign` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_assign` / `__traceiter_irq_matrix_assign` |
| `__SCK__tp_func_irq_matrix_assign_system` | 23819 / 14496 | `@__traceiter_irq_matrix_assign_system` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_assign_system` / `__traceiter_irq_matrix_assign_system` |
| `__SCK__tp_func_irq_matrix_free` | 23820 / 14495 | `@__traceiter_irq_matrix_free` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_free` / `__traceiter_irq_matrix_free` |
| `__SCK__tp_func_irq_matrix_offline` | 23821 / 14497 | `@__traceiter_irq_matrix_offline` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_offline` / `__traceiter_irq_matrix_offline` |
| `__SCK__tp_func_irq_matrix_online` | 23822 / 14497 | `@__traceiter_irq_matrix_online` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_online` / `__traceiter_irq_matrix_online` |
| `__SCK__tp_func_irq_matrix_remove_managed` | 23823 / 14495 | `@__traceiter_irq_matrix_remove_managed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_remove_managed` / `__traceiter_irq_matrix_remove_managed` |
| `__SCK__tp_func_irq_matrix_remove_reserved` | 23824 / 14497 | `@__traceiter_irq_matrix_remove_reserved` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_remove_reserved` / `__traceiter_irq_matrix_remove_reserved` |
| `__SCK__tp_func_irq_matrix_reserve` | 23825 / 14497 | `@__traceiter_irq_matrix_reserve` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_reserve` / `__traceiter_irq_matrix_reserve` |
| `__SCK__tp_func_irq_matrix_reserve_managed` | 23826 / 14495 | `@__traceiter_irq_matrix_reserve_managed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_matrix_reserve_managed` / `__traceiter_irq_matrix_reserve_managed` |
| `__SCK__tp_func_irq_work_entry` | 23827 / 14442 | `@__traceiter_irq_work_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_work_entry` / `__traceiter_irq_work_entry` |
| `__SCK__tp_func_irq_work_exit` | 23828 / 14442 | `@__traceiter_irq_work_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_irq_work_exit` / `__traceiter_irq_work_exit` |
| `__SCK__tp_func_itimer_expire` | 23829 / 14498 | `@__traceiter_itimer_expire` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_itimer_expire` / `__traceiter_itimer_expire` |
| `__SCK__tp_func_itimer_state` | 23830 / 14499 | `@__traceiter_itimer_state` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_itimer_state` / `__traceiter_itimer_state` |
| `__SCK__tp_func_kfree` | 23831 / 14500 | `@__traceiter_kfree` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_kfree` / `__traceiter_kfree` |
| `__SCK__tp_func_kmalloc` | 23832 / 14501 | `@__traceiter_kmalloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_kmalloc` / `__traceiter_kmalloc` |
| `__SCK__tp_func_kmem_cache_alloc` | 23833 / 14502 | `@__traceiter_kmem_cache_alloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_kmem_cache_alloc` / `__traceiter_kmem_cache_alloc` |
| `__SCK__tp_func_kmem_cache_free` | 23834 / 14503 | `@__traceiter_kmem_cache_free` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_kmem_cache_free` / `__traceiter_kmem_cache_free` |
| `__SCK__tp_func_local_timer_entry` | 23835 / 14442 | `@__traceiter_local_timer_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_local_timer_entry` / `__traceiter_local_timer_entry` |
| `__SCK__tp_func_local_timer_exit` | 23836 / 14442 | `@__traceiter_local_timer_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_local_timer_exit` / `__traceiter_local_timer_exit` |
| `__SCK__tp_func_ma_op` | 23837 / 14504 | `@__traceiter_ma_op` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ma_op` / `__traceiter_ma_op` |
| `__SCK__tp_func_ma_read` | 23838 / 14504 | `@__traceiter_ma_read` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ma_read` / `__traceiter_ma_read` |
| `__SCK__tp_func_ma_write` | 23839 / 14505 | `@__traceiter_ma_write` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_ma_write` / `__traceiter_ma_write` |
| `__SCK__tp_func_mark_victim` | 23840 / 14506 | `@__traceiter_mark_victim` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mark_victim` / `__traceiter_mark_victim` |
| `__SCK__tp_func_mem_connect` | 23841 / 14507 | `@__traceiter_mem_connect` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mem_connect` / `__traceiter_mem_connect` |
| `__SCK__tp_func_mem_disconnect` | 23842 / 14508 | `@__traceiter_mem_disconnect` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mem_disconnect` / `__traceiter_mem_disconnect` |
| `__SCK__tp_func_mm_calculate_totalreserve_pages` | 23843 / 14509 | `@__traceiter_mm_calculate_totalreserve_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_calculate_totalreserve_pages` / `__traceiter_mm_calculate_totalreserve_pages` |
| `__SCK__tp_func_mm_filemap_add_to_page_cache` | 23844 / 14510 | `@__traceiter_mm_filemap_add_to_page_cache` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_filemap_add_to_page_cache` / `__traceiter_mm_filemap_add_to_page_cache` |
| `__SCK__tp_func_mm_filemap_delete_from_page_cache` | 23845 / 14510 | `@__traceiter_mm_filemap_delete_from_page_cache` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_filemap_delete_from_page_cache` / `__traceiter_mm_filemap_delete_from_page_cache` |
| `__SCK__tp_func_mm_filemap_fault` | 23846 / 14511 | `@__traceiter_mm_filemap_fault` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_filemap_fault` / `__traceiter_mm_filemap_fault` |
| `__SCK__tp_func_mm_filemap_get_pages` | 23847 / 14512 | `@__traceiter_mm_filemap_get_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_filemap_get_pages` / `__traceiter_mm_filemap_get_pages` |
| `__SCK__tp_func_mm_filemap_map_pages` | 23848 / 14512 | `@__traceiter_mm_filemap_map_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_filemap_map_pages` / `__traceiter_mm_filemap_map_pages` |
| `__SCK__tp_func_mm_lru_activate` | 23849 / 14513 | `@__traceiter_mm_lru_activate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_lru_activate` / `__traceiter_mm_lru_activate` |
| `__SCK__tp_func_mm_lru_insertion` | 23850 / 14513 | `@__traceiter_mm_lru_insertion` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_lru_insertion` / `__traceiter_mm_lru_insertion` |
| `__SCK__tp_func_mm_migrate_pages` | 23851 / 14514 | `@__traceiter_mm_migrate_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mm_migrate_pages` / `__traceiter_mm_migrate_pages` |
| `__SCK__tp_func_mm_migrate_pages_start` | 23852 / 14515 | `@__traceiter_mm_migrate_pages_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mm_migrate_pages_start` / `__traceiter_mm_migrate_pages_start` |
| `__SCK__tp_func_mm_page_alloc` | 23853 / 14516 | `@__traceiter_mm_page_alloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_alloc` / `__traceiter_mm_page_alloc` |
| `__SCK__tp_func_mm_page_alloc_extfrag` | 23854 / 14517 | `@__traceiter_mm_page_alloc_extfrag` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_alloc_extfrag` / `__traceiter_mm_page_alloc_extfrag` |
| `__SCK__tp_func_mm_page_alloc_zone_locked` | 23855 / 14518 | `@__traceiter_mm_page_alloc_zone_locked` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_alloc_zone_locked` / `__traceiter_mm_page_alloc_zone_locked` |
| `__SCK__tp_func_mm_page_free` | 23856 / 14519 | `@__traceiter_mm_page_free` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_free` / `__traceiter_mm_page_free` |
| `__SCK__tp_func_mm_page_free_batched` | 23857 / 14520 | `@__traceiter_mm_page_free_batched` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_free_batched` / `__traceiter_mm_page_free_batched` |
| `__SCK__tp_func_mm_page_pcpu_drain` | 23858 / 14521 | `@__traceiter_mm_page_pcpu_drain` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_page_pcpu_drain` / `__traceiter_mm_page_pcpu_drain` |
| `__SCK__tp_func_mm_setup_per_zone_lowmem_reserve` | 23859 / 14522 | `@__traceiter_mm_setup_per_zone_lowmem_reserve` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_setup_per_zone_lowmem_reserve` / `__traceiter_mm_setup_per_zone_lowmem_reserve` |
| `__SCK__tp_func_mm_setup_per_zone_wmarks` | 23860 / 14523 | `@__traceiter_mm_setup_per_zone_wmarks` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_setup_per_zone_wmarks` / `__traceiter_mm_setup_per_zone_wmarks` |
| `__SCK__tp_func_mm_shrink_slab_end` | 23861 / 14524 | `@__traceiter_mm_shrink_slab_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_shrink_slab_end` / `__traceiter_mm_shrink_slab_end` |
| `__SCK__tp_func_mm_shrink_slab_start` | 23862 / 14525 | `@__traceiter_mm_shrink_slab_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_shrink_slab_start` / `__traceiter_mm_shrink_slab_start` |
| `__SCK__tp_func_mm_vmscan_direct_reclaim_begin` | 23863 / 14526 | `@__traceiter_mm_vmscan_direct_reclaim_begin` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_direct_reclaim_begin` / `__traceiter_mm_vmscan_direct_reclaim_begin` |
| `__SCK__tp_func_mm_vmscan_direct_reclaim_end` | 23864 / 14527 | `@__traceiter_mm_vmscan_direct_reclaim_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_direct_reclaim_end` / `__traceiter_mm_vmscan_direct_reclaim_end` |
| `__SCK__tp_func_mm_vmscan_kswapd_clear_hopeless` | 23865 / 14528 | `@__traceiter_mm_vmscan_kswapd_clear_hopeless` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_kswapd_clear_hopeless` / `__traceiter_mm_vmscan_kswapd_clear_hopeless` |
| `__SCK__tp_func_mm_vmscan_kswapd_reclaim_fail` | 23866 / 14529 | `@__traceiter_mm_vmscan_kswapd_reclaim_fail` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_kswapd_reclaim_fail` / `__traceiter_mm_vmscan_kswapd_reclaim_fail` |
| `__SCK__tp_func_mm_vmscan_kswapd_sleep` | 23867 / 14530 | `@__traceiter_mm_vmscan_kswapd_sleep` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_kswapd_sleep` / `__traceiter_mm_vmscan_kswapd_sleep` |
| `__SCK__tp_func_mm_vmscan_kswapd_wake` | 23868 / 14531 | `@__traceiter_mm_vmscan_kswapd_wake` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_kswapd_wake` / `__traceiter_mm_vmscan_kswapd_wake` |
| `__SCK__tp_func_mm_vmscan_lru_isolate` | 23869 / 14532 | `@__traceiter_mm_vmscan_lru_isolate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_lru_isolate` / `__traceiter_mm_vmscan_lru_isolate` |
| `__SCK__tp_func_mm_vmscan_lru_shrink_active` | 23870 / 14533 | `@__traceiter_mm_vmscan_lru_shrink_active` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_lru_shrink_active` / `__traceiter_mm_vmscan_lru_shrink_active` |
| `__SCK__tp_func_mm_vmscan_lru_shrink_inactive` | 23871 / 14534 | `@__traceiter_mm_vmscan_lru_shrink_inactive` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_lru_shrink_inactive` / `__traceiter_mm_vmscan_lru_shrink_inactive` |
| `__SCK__tp_func_mm_vmscan_node_reclaim_begin` | 23872 / 14535 | `@__traceiter_mm_vmscan_node_reclaim_begin` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mm_vmscan_node_reclaim_begin` / `__traceiter_mm_vmscan_node_reclaim_begin` |
| `__SCK__tp_func_mm_vmscan_node_reclaim_end` | 23873 / 14527 | `@__traceiter_mm_vmscan_node_reclaim_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_mm_vmscan_node_reclaim_end` / `__traceiter_mm_vmscan_node_reclaim_end` |
| `__SCK__tp_func_mm_vmscan_reclaim_pages` | 23874 / 14536 | `@__traceiter_mm_vmscan_reclaim_pages` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_reclaim_pages` / `__traceiter_mm_vmscan_reclaim_pages` |
| `__SCK__tp_func_mm_vmscan_throttled` | 23875 / 14537 | `@__traceiter_mm_vmscan_throttled` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_throttled` / `__traceiter_mm_vmscan_throttled` |
| `__SCK__tp_func_mm_vmscan_wakeup_kswapd` | 23876 / 14538 | `@__traceiter_mm_vmscan_wakeup_kswapd` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_wakeup_kswapd` / `__traceiter_mm_vmscan_wakeup_kswapd` |
| `__SCK__tp_func_mm_vmscan_write_folio` | 23877 / 14510 | `@__traceiter_mm_vmscan_write_folio` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mm_vmscan_write_folio` / `__traceiter_mm_vmscan_write_folio` |
| `__SCK__tp_func_mmap_lock_acquire_returned` | 23878 / 14539 | `@__traceiter_mmap_lock_acquire_returned` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mmap_lock_acquire_returned` / `__traceiter_mmap_lock_acquire_returned` |
| `__SCK__tp_func_mmap_lock_released` | 23879 / 14540 | `@__traceiter_mmap_lock_released` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mmap_lock_released` / `__traceiter_mmap_lock_released` |
| `__SCK__tp_func_mmap_lock_start_locking` | 23880 / 14540 | `@__traceiter_mmap_lock_start_locking` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_mmap_lock_start_locking` / `__traceiter_mmap_lock_start_locking` |
| `__SCK__tp_func_nmi_handler` | 23881 / 14541 | `@__traceiter_nmi_handler` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_nmi_handler` / `__traceiter_nmi_handler` |
| `__SCK__tp_func_notifier_register` | 23882 / 14542 | `@__traceiter_notifier_register` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_notifier_register` / `__traceiter_notifier_register` |
| `__SCK__tp_func_notifier_run` | 23883 / 14542 | `@__traceiter_notifier_run` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_notifier_run` / `__traceiter_notifier_run` |
| `__SCK__tp_func_notifier_unregister` | 23884 / 14542 | `@__traceiter_notifier_unregister` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_notifier_unregister` / `__traceiter_notifier_unregister` |
| `__SCK__tp_func_oom_score_adj_update` | 23885 / 14543 | `@__traceiter_oom_score_adj_update` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_oom_score_adj_update` / `__traceiter_oom_score_adj_update` |
| `__SCK__tp_func_page_cache_async_ra` | 23886 / 14544 | `@__traceiter_page_cache_async_ra` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_cache_async_ra` / `__traceiter_page_cache_async_ra` |
| `__SCK__tp_func_page_cache_ra_order` | 23887 / 14545 | `@__traceiter_page_cache_ra_order` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_cache_ra_order` / `__traceiter_page_cache_ra_order` |
| `__SCK__tp_func_page_cache_ra_unbounded` | 23888 / 14546 | `@__traceiter_page_cache_ra_unbounded` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_cache_ra_unbounded` / `__traceiter_page_cache_ra_unbounded` |
| `__SCK__tp_func_page_cache_sync_ra` | 23889 / 14544 | `@__traceiter_page_cache_sync_ra` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_cache_sync_ra` / `__traceiter_page_cache_sync_ra` |
| `__SCK__tp_func_page_fault_kernel` | 23890 / 14547 | `@__traceiter_page_fault_kernel` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_fault_kernel` / `__traceiter_page_fault_kernel` |
| `__SCK__tp_func_page_fault_user` | 23891 / 14547 | `@__traceiter_page_fault_user` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_page_fault_user` / `__traceiter_page_fault_user` |
| `__SCK__tp_func_pci_hp_event` | 23892 / 14548 | `@__traceiter_pci_hp_event` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_pci_hp_event` / `__traceiter_pci_hp_event` |
| `__SCK__tp_func_pcie_link_event` | 23893 / 14549 | `@__traceiter_pcie_link_event` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_pcie_link_event` / `__traceiter_pcie_link_event` |
| `__SCK__tp_func_pcie_ltssm_state_transition` | 23894 / 14550 | `@__traceiter_pcie_ltssm_state_transition` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_pcie_ltssm_state_transition` / `__traceiter_pcie_ltssm_state_transition` |
| `__SCK__tp_func_pelt_cfs_tp` | 23895 / 14551 | `@__traceiter_pelt_cfs_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_pelt_cfs_tp` / `__traceiter_pelt_cfs_tp` |
| `__SCK__tp_func_pelt_dl_tp` | 23896 / 14552 | `@__traceiter_pelt_dl_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pelt_dl_tp` / `__traceiter_pelt_dl_tp` |
| `__SCK__tp_func_pelt_hw_tp` | 23897 / 14552 | `@__traceiter_pelt_hw_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_pelt_hw_tp` / `__traceiter_pelt_hw_tp` |
| `__SCK__tp_func_pelt_irq_tp` | 23898 / 14552 | `@__traceiter_pelt_irq_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_pelt_irq_tp` / `__traceiter_pelt_irq_tp` |
| `__SCK__tp_func_pelt_rt_tp` | 23899 / 14552 | `@__traceiter_pelt_rt_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pelt_rt_tp` / `__traceiter_pelt_rt_tp` |
| `__SCK__tp_func_pelt_se_tp` | 23900 / 14553 | `@__traceiter_pelt_se_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pelt_se_tp` / `__traceiter_pelt_se_tp` |
| `__SCK__tp_func_percpu_alloc_percpu` | 23901 / 14554 | `@__traceiter_percpu_alloc_percpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_percpu_alloc_percpu` / `__traceiter_percpu_alloc_percpu` |
| `__SCK__tp_func_percpu_alloc_percpu_fail` | 23902 / 14555 | `@__traceiter_percpu_alloc_percpu_fail` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_percpu_alloc_percpu_fail` / `__traceiter_percpu_alloc_percpu_fail` |
| `__SCK__tp_func_percpu_create_chunk` | 23903 / 14556 | `@__traceiter_percpu_create_chunk` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_percpu_create_chunk` / `__traceiter_percpu_create_chunk` |
| `__SCK__tp_func_percpu_destroy_chunk` | 23904 / 14556 | `@__traceiter_percpu_destroy_chunk` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_percpu_destroy_chunk` / `__traceiter_percpu_destroy_chunk` |
| `__SCK__tp_func_percpu_free_percpu` | 23905 / 14557 | `@__traceiter_percpu_free_percpu` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_percpu_free_percpu` / `__traceiter_percpu_free_percpu` |
| `__SCK__tp_func_pm_qos_add_request` | 23906 / 14558 | `@__traceiter_pm_qos_add_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pm_qos_add_request` / `__traceiter_pm_qos_add_request` |
| `__SCK__tp_func_pm_qos_remove_request` | 23907 / 14558 | `@__traceiter_pm_qos_remove_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pm_qos_remove_request` / `__traceiter_pm_qos_remove_request` |
| `__SCK__tp_func_pm_qos_update_flags` | 23908 / 14559 | `@__traceiter_pm_qos_update_flags` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pm_qos_update_flags` / `__traceiter_pm_qos_update_flags` |
| `__SCK__tp_func_pm_qos_update_request` | 23909 / 14558 | `@__traceiter_pm_qos_update_request` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pm_qos_update_request` / `__traceiter_pm_qos_update_request` |
| `__SCK__tp_func_pm_qos_update_target` | 23910 / 14559 | `@__traceiter_pm_qos_update_target` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_pm_qos_update_target` / `__traceiter_pm_qos_update_target` |
| `__SCK__tp_func_pstate_sample` | 23911 / 14560 | `@__traceiter_pstate_sample` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_pstate_sample` / `__traceiter_pstate_sample` |
| `__SCK__tp_func_purge_vmap_area_lazy` | 23912 / 14561 | `@__traceiter_purge_vmap_area_lazy` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_purge_vmap_area_lazy` / `__traceiter_purge_vmap_area_lazy` |
| `__SCK__tp_func_rcu_stall_warning` | 23913 / 14562 | `@__traceiter_rcu_stall_warning` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_rcu_stall_warning` / `__traceiter_rcu_stall_warning` |
| `__SCK__tp_func_rcu_utilization` | 23914 / 14563 | `@__traceiter_rcu_utilization` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_rcu_utilization` / `__traceiter_rcu_utilization` |
| `__SCK__tp_func_rdpmc` | 23915 / 14564 | `@__traceiter_rdpmc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_rdpmc` / `__traceiter_rdpmc` |
| `__SCK__tp_func_read_msr` | 23916 / 14564 | `@__traceiter_read_msr` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_read_msr` / `__traceiter_read_msr` |
| `__SCK__tp_func_reclaim_retry_zone` | 23917 / 14565 | `@__traceiter_reclaim_retry_zone` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_reclaim_retry_zone` / `__traceiter_reclaim_retry_zone` |
| `__SCK__tp_func_remove_migration_pte` | 23918 / 14566 | `@__traceiter_remove_migration_pte` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_remove_migration_pte` / `__traceiter_remove_migration_pte` |
| `__SCK__tp_func_reschedule_entry` | 23919 / 14442 | `@__traceiter_reschedule_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_reschedule_entry` / `__traceiter_reschedule_entry` |
| `__SCK__tp_func_reschedule_exit` | 23920 / 14442 | `@__traceiter_reschedule_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_reschedule_exit` / `__traceiter_reschedule_exit` |
| `__SCK__tp_func_rss_stat` | 23921 / 14567 | `@__traceiter_rss_stat` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 3 | `__tracepoint_rss_stat` / `__traceiter_rss_stat` |
| `__SCK__tp_func_sb_clear_inode_writeback` | 23922 / 14568 | `@__traceiter_sb_clear_inode_writeback` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sb_clear_inode_writeback` / `__traceiter_sb_clear_inode_writeback` |
| `__SCK__tp_func_sb_mark_inode_writeback` | 23923 / 14568 | `@__traceiter_sb_mark_inode_writeback` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sb_mark_inode_writeback` / `__traceiter_sb_mark_inode_writeback` |
| `__SCK__tp_func_sched_compute_energy_tp` | 23924 / 14569 | `@__traceiter_sched_compute_energy_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_sched_compute_energy_tp` / `__traceiter_sched_compute_energy_tp` |
| `__SCK__tp_func_sched_cpu_capacity_tp` | 23925 / 14552 | `@__traceiter_sched_cpu_capacity_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_cpu_capacity_tp` / `__traceiter_sched_cpu_capacity_tp` |
| `__SCK__tp_func_sched_dl_replenish_tp` | 23926 / 14570 | `@__traceiter_sched_dl_replenish_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_dl_replenish_tp` / `__traceiter_sched_dl_replenish_tp` |
| `__SCK__tp_func_sched_dl_server_start_tp` | 23927 / 14570 | `@__traceiter_sched_dl_server_start_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_dl_server_start_tp` / `__traceiter_sched_dl_server_start_tp` |
| `__SCK__tp_func_sched_dl_server_stop_tp` | 23928 / 14570 | `@__traceiter_sched_dl_server_stop_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_dl_server_stop_tp` / `__traceiter_sched_dl_server_stop_tp` |
| `__SCK__tp_func_sched_dl_throttle_tp` | 23929 / 14570 | `@__traceiter_sched_dl_throttle_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_dl_throttle_tp` / `__traceiter_sched_dl_throttle_tp` |
| `__SCK__tp_func_sched_dl_update_tp` | 23930 / 14570 | `@__traceiter_sched_dl_update_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_dl_update_tp` / `__traceiter_sched_dl_update_tp` |
| `__SCK__tp_func_sched_entry_tp` | 23931 / 14571 | `@__traceiter_sched_entry_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_entry_tp` / `__traceiter_sched_entry_tp` |
| `__SCK__tp_func_sched_exit_tp` | 23932 / 14572 | `@__traceiter_sched_exit_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_exit_tp` / `__traceiter_sched_exit_tp` |
| `__SCK__tp_func_sched_kthread_stop` | 23933 / 14573 | `@__traceiter_sched_kthread_stop` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_kthread_stop` / `__traceiter_sched_kthread_stop` |
| `__SCK__tp_func_sched_kthread_stop_ret` | 23934 / 14574 | `@__traceiter_sched_kthread_stop_ret` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_kthread_stop_ret` / `__traceiter_sched_kthread_stop_ret` |
| `__SCK__tp_func_sched_kthread_work_execute_end` | 23935 / 14575 | `@__traceiter_sched_kthread_work_execute_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_kthread_work_execute_end` / `__traceiter_sched_kthread_work_execute_end` |
| `__SCK__tp_func_sched_kthread_work_execute_start` | 23936 / 14576 | `@__traceiter_sched_kthread_work_execute_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_kthread_work_execute_start` / `__traceiter_sched_kthread_work_execute_start` |
| `__SCK__tp_func_sched_kthread_work_queue_work` | 23937 / 14577 | `@__traceiter_sched_kthread_work_queue_work` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_kthread_work_queue_work` / `__traceiter_sched_kthread_work_queue_work` |
| `__SCK__tp_func_sched_migrate_task` | 23938 / 14578 | `@__traceiter_sched_migrate_task` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_migrate_task` / `__traceiter_sched_migrate_task` |
| `__SCK__tp_func_sched_overutilized_tp` | 23939 / 14579 | `@__traceiter_sched_overutilized_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_sched_overutilized_tp` / `__traceiter_sched_overutilized_tp` |
| `__SCK__tp_func_sched_pi_setprio` | 23940 / 14580 | `@__traceiter_sched_pi_setprio` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_pi_setprio` / `__traceiter_sched_pi_setprio` |
| `__SCK__tp_func_sched_prepare_exec` | 23941 / 14581 | `@__traceiter_sched_prepare_exec` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_prepare_exec` / `__traceiter_sched_prepare_exec` |
| `__SCK__tp_func_sched_process_exec` | 23942 / 14582 | `@__traceiter_sched_process_exec` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_process_exec` / `__traceiter_sched_process_exec` |
| `__SCK__tp_func_sched_process_exit` | 23943 / 14583 | `@__traceiter_sched_process_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_process_exit` / `__traceiter_sched_process_exit` |
| `__SCK__tp_func_sched_process_fork` | 23944 / 14584 | `@__traceiter_sched_process_fork` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +938 in raw JSON (950 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_process_fork` / `__traceiter_sched_process_fork` |
| `__SCK__tp_func_sched_process_free` | 23945 / 14585 | `@__traceiter_sched_process_free` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +938 in raw JSON (950 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_process_free` / `__traceiter_sched_process_free` |
| `__SCK__tp_func_sched_process_wait` | 23946 / 14586 | `@__traceiter_sched_process_wait` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_process_wait` / `__traceiter_sched_process_wait` |
| `__SCK__tp_func_sched_set_need_resched_tp` | 23947 / 14587 | `@__traceiter_sched_set_need_resched_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_set_need_resched_tp` / `__traceiter_sched_set_need_resched_tp` |
| `__SCK__tp_func_sched_set_state_tp` | 23948 / 14588 | `@__traceiter_sched_set_state_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_sched_set_state_tp` / `__traceiter_sched_set_state_tp` |
| `__SCK__tp_func_sched_stat_runtime` | 23949 / 14589 | `@__traceiter_sched_stat_runtime` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_stat_runtime` / `__traceiter_sched_stat_runtime` |
| `__SCK__tp_func_sched_switch` | 23950 / 14590 | `@__traceiter_sched_switch` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +941 in raw JSON (953 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_switch` / `__traceiter_sched_switch` |
| `__SCK__tp_func_sched_update_nr_running_tp` | 23951 / 14591 | `@__traceiter_sched_update_nr_running_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_update_nr_running_tp` / `__traceiter_sched_update_nr_running_tp` |
| `__SCK__tp_func_sched_util_est_cfs_tp` | 23952 / 14551 | `@__traceiter_sched_util_est_cfs_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_util_est_cfs_tp` / `__traceiter_sched_util_est_cfs_tp` |
| `__SCK__tp_func_sched_util_est_se_tp` | 23953 / 14553 | `@__traceiter_sched_util_est_se_tp` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_util_est_se_tp` / `__traceiter_sched_util_est_se_tp` |
| `__SCK__tp_func_sched_wait_task` | 23954 / 14585 | `@__traceiter_sched_wait_task` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_wait_task` / `__traceiter_sched_wait_task` |
| `__SCK__tp_func_sched_wake_idle_without_ipi` | 23955 / 14592 | `@__traceiter_sched_wake_idle_without_ipi` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_wake_idle_without_ipi` / `__traceiter_sched_wake_idle_without_ipi` |
| `__SCK__tp_func_sched_wakeup` | 23956 / 14585 | `@__traceiter_sched_wakeup` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +939 in raw JSON (951 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_wakeup` / `__traceiter_sched_wakeup` |
| `__SCK__tp_func_sched_wakeup_new` | 23957 / 14585 | `@__traceiter_sched_wakeup_new` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +939 in raw JSON (951 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_wakeup_new` / `__traceiter_sched_wakeup_new` |
| `__SCK__tp_func_sched_waking` | 23958 / 14585 | `@__traceiter_sched_waking` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +938 in raw JSON (950 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sched_waking` / `__traceiter_sched_waking` |
| `__SCK__tp_func_set_migration_pte` | 23959 / 14566 | `@__traceiter_set_migration_pte` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_set_migration_pte` / `__traceiter_set_migration_pte` |
| `__SCK__tp_func_signal_deliver` | 23960 / 14593 | `@__traceiter_signal_deliver` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_signal_deliver` / `__traceiter_signal_deliver` |
| `__SCK__tp_func_signal_generate` | 23961 / 14594 | `@__traceiter_signal_generate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_signal_generate` / `__traceiter_signal_generate` |
| `__SCK__tp_func_skip_task_reaping` | 23962 / 14478 | `@__traceiter_skip_task_reaping` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_skip_task_reaping` / `__traceiter_skip_task_reaping` |
| `__SCK__tp_func_softirq_entry` | 23963 / 14595 | `@__traceiter_softirq_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_softirq_entry` / `__traceiter_softirq_entry` |
| `__SCK__tp_func_softirq_exit` | 23964 / 14595 | `@__traceiter_softirq_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_softirq_exit` / `__traceiter_softirq_exit` |
| `__SCK__tp_func_softirq_raise` | 23965 / 14595 | `@__traceiter_softirq_raise` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_softirq_raise` / `__traceiter_softirq_raise` |
| `__SCK__tp_func_spurious_apic_entry` | 23966 / 14442 | `@__traceiter_spurious_apic_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_spurious_apic_entry` / `__traceiter_spurious_apic_entry` |
| `__SCK__tp_func_spurious_apic_exit` | 23967 / 14442 | `@__traceiter_spurious_apic_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_spurious_apic_exit` / `__traceiter_spurious_apic_exit` |
| `__SCK__tp_func_start_task_reaping` | 23968 / 14478 | `@__traceiter_start_task_reaping` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_start_task_reaping` / `__traceiter_start_task_reaping` |
| `__SCK__tp_func_suspend_resume` | 23969 / 14596 | `@__traceiter_suspend_resume` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_suspend_resume` / `__traceiter_suspend_resume` |
| `__SCK__tp_func_swiotlb_bounced` | 23970 / 14597 | `@__traceiter_swiotlb_bounced` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_swiotlb_bounced` / `__traceiter_swiotlb_bounced` |
| `__SCK__tp_func_sys_enter` | 23971 / 14598 | `@__traceiter_sys_enter` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sys_enter` / `__traceiter_sys_enter` |
| `__SCK__tp_func_sys_exit` | 23972 / 14599 | `@__traceiter_sys_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_sys_exit` / `__traceiter_sys_exit` |
| `__SCK__tp_func_task_newtask` | 23973 / 14600 | `@__traceiter_task_newtask` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_task_newtask` / `__traceiter_task_newtask` |
| `__SCK__tp_func_task_prctl_unknown` | 23974 / 14601 | `@__traceiter_task_prctl_unknown` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_task_prctl_unknown` / `__traceiter_task_prctl_unknown` |
| `__SCK__tp_func_task_rename` | 23975 / 14602 | `@__traceiter_task_rename` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_task_rename` / `__traceiter_task_rename` |
| `__SCK__tp_func_tasklet_entry` | 23976 / 14603 | `@__traceiter_tasklet_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_tasklet_entry` / `__traceiter_tasklet_entry` |
| `__SCK__tp_func_tasklet_exit` | 23977 / 14603 | `@__traceiter_tasklet_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_tasklet_exit` / `__traceiter_tasklet_exit` |
| `__SCK__tp_func_thermal_apic_entry` | 23978 / 14442 | `@__traceiter_thermal_apic_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_thermal_apic_entry` / `__traceiter_thermal_apic_entry` |
| `__SCK__tp_func_thermal_apic_exit` | 23979 / 14442 | `@__traceiter_thermal_apic_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_thermal_apic_exit` / `__traceiter_thermal_apic_exit` |
| `__SCK__tp_func_thermal_temperature` | 23980 / 14604 | `@__traceiter_thermal_temperature` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_thermal_temperature` / `__traceiter_thermal_temperature` |
| `__SCK__tp_func_thermal_zone_trip` | 23981 / 14605 | `@__traceiter_thermal_zone_trip` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_thermal_zone_trip` / `__traceiter_thermal_zone_trip` |
| `__SCK__tp_func_timer_base_idle` | 23982 / 14606 | `@__traceiter_timer_base_idle` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_timer_base_idle` / `__traceiter_timer_base_idle` |
| `__SCK__tp_func_timer_cancel` | 23983 / 14607 | `@__traceiter_timer_cancel` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 3 | `__tracepoint_timer_cancel` / `__traceiter_timer_cancel` |
| `__SCK__tp_func_timer_expire_entry` | 23984 / 14608 | `@__traceiter_timer_expire_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_timer_expire_entry` / `__traceiter_timer_expire_entry` |
| `__SCK__tp_func_timer_expire_exit` | 23985 / 14607 | `@__traceiter_timer_expire_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_timer_expire_exit` / `__traceiter_timer_expire_exit` |
| `__SCK__tp_func_timer_init` | 23986 / 14607 | `@__traceiter_timer_init` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_timer_init` / `__traceiter_timer_init` |
| `__SCK__tp_func_timer_start` | 23987 / 14609 | `@__traceiter_timer_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_timer_start` / `__traceiter_timer_start` |
| `__SCK__tp_func_tlb_flush` | 23988 / 14610 | `@__traceiter_tlb_flush` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_tlb_flush` / `__traceiter_tlb_flush` |
| `__SCK__tp_func_vector_activate` | 23989 / 14611 | `@__traceiter_vector_activate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_activate` / `__traceiter_vector_activate` |
| `__SCK__tp_func_vector_alloc` | 23990 / 14612 | `@__traceiter_vector_alloc` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_alloc` / `__traceiter_vector_alloc` |
| `__SCK__tp_func_vector_alloc_managed` | 23991 / 14613 | `@__traceiter_vector_alloc_managed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_alloc_managed` / `__traceiter_vector_alloc_managed` |
| `__SCK__tp_func_vector_clear` | 23992 / 14614 | `@__traceiter_vector_clear` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_clear` / `__traceiter_vector_clear` |
| `__SCK__tp_func_vector_config` | 23993 / 14615 | `@__traceiter_vector_config` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_config` / `__traceiter_vector_config` |
| `__SCK__tp_func_vector_deactivate` | 23994 / 14611 | `@__traceiter_vector_deactivate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_deactivate` / `__traceiter_vector_deactivate` |
| `__SCK__tp_func_vector_free_moved` | 23995 / 14616 | `@__traceiter_vector_free_moved` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_free_moved` / `__traceiter_vector_free_moved` |
| `__SCK__tp_func_vector_reserve` | 23996 / 14617 | `@__traceiter_vector_reserve` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_reserve` / `__traceiter_vector_reserve` |
| `__SCK__tp_func_vector_reserve_managed` | 23997 / 14617 | `@__traceiter_vector_reserve_managed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_reserve_managed` / `__traceiter_vector_reserve_managed` |
| `__SCK__tp_func_vector_setup` | 23998 / 14618 | `@__traceiter_vector_setup` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_setup` / `__traceiter_vector_setup` |
| `__SCK__tp_func_vector_teardown` | 23999 / 14619 | `@__traceiter_vector_teardown` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_teardown` / `__traceiter_vector_teardown` |
| `__SCK__tp_func_vector_update` | 24000 / 14614 | `@__traceiter_vector_update` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vector_update` / `__traceiter_vector_update` |
| `__SCK__tp_func_vm_unmapped_area` | 24001 / 14620 | `@__traceiter_vm_unmapped_area` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_vm_unmapped_area` / `__traceiter_vm_unmapped_area` |
| `__SCK__tp_func_wake_reaper` | 24002 / 14478 | `@__traceiter_wake_reaper` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_wake_reaper` / `__traceiter_wake_reaper` |
| `__SCK__tp_func_wakeup_source_activate` | 24003 / 14621 | `@__traceiter_wakeup_source_activate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_wakeup_source_activate` / `__traceiter_wakeup_source_activate` |
| `__SCK__tp_func_wakeup_source_deactivate` | 24004 / 14621 | `@__traceiter_wakeup_source_deactivate` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_wakeup_source_deactivate` / `__traceiter_wakeup_source_deactivate` |
| `__SCK__tp_func_wbc_writepage` | 24005 / 14622 | `@__traceiter_wbc_writepage` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_wbc_writepage` / `__traceiter_wbc_writepage` |
| `__SCK__tp_func_workqueue_activate_work` | 24006 / 14623 | `@__traceiter_workqueue_activate_work` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_workqueue_activate_work` / `__traceiter_workqueue_activate_work` |
| `__SCK__tp_func_workqueue_execute_end` | 24007 / 14624 | `@__traceiter_workqueue_execute_end` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_workqueue_execute_end` / `__traceiter_workqueue_execute_end` |
| `__SCK__tp_func_workqueue_execute_start` | 24008 / 14623 | `@__traceiter_workqueue_execute_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_workqueue_execute_start` / `__traceiter_workqueue_execute_start` |
| `__SCK__tp_func_workqueue_queue_work` | 24009 / 14625 | `@__traceiter_workqueue_queue_work` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_workqueue_queue_work` / `__traceiter_workqueue_queue_work` |
| `__SCK__tp_func_write_msr` | 24010 / 14564 | `@__traceiter_write_msr` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_write_msr` / `__traceiter_write_msr` |
| `__SCK__tp_func_writeback_bdi_register` | 24011 / 14626 | `@__traceiter_writeback_bdi_register` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_bdi_register` / `__traceiter_writeback_bdi_register` |
| `__SCK__tp_func_writeback_dirty_folio` | 24012 / 14479 | `@__traceiter_writeback_dirty_folio` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_dirty_folio` / `__traceiter_writeback_dirty_folio` |
| `__SCK__tp_func_writeback_dirty_inode` | 24013 / 14627 | `@__traceiter_writeback_dirty_inode` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_dirty_inode` / `__traceiter_writeback_dirty_inode` |
| `__SCK__tp_func_writeback_dirty_inode_enqueue` | 24014 / 14568 | `@__traceiter_writeback_dirty_inode_enqueue` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_dirty_inode_enqueue` / `__traceiter_writeback_dirty_inode_enqueue` |
| `__SCK__tp_func_writeback_dirty_inode_start` | 24015 / 14627 | `@__traceiter_writeback_dirty_inode_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_dirty_inode_start` / `__traceiter_writeback_dirty_inode_start` |
| `__SCK__tp_func_writeback_exec` | 24016 / 14628 | `@__traceiter_writeback_exec` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_exec` / `__traceiter_writeback_exec` |
| `__SCK__tp_func_writeback_lazytime` | 24017 / 14568 | `@__traceiter_writeback_lazytime` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_lazytime` / `__traceiter_writeback_lazytime` |
| `__SCK__tp_func_writeback_mark_inode_dirty` | 24018 / 14627 | `@__traceiter_writeback_mark_inode_dirty` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_mark_inode_dirty` / `__traceiter_writeback_mark_inode_dirty` |
| `__SCK__tp_func_writeback_pages_written` | 24019 / 14629 | `@__traceiter_writeback_pages_written` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_pages_written` / `__traceiter_writeback_pages_written` |
| `__SCK__tp_func_writeback_queue` | 24020 / 14628 | `@__traceiter_writeback_queue` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_queue` / `__traceiter_writeback_queue` |
| `__SCK__tp_func_writeback_queue_io` | 24021 / 14630 | `@__traceiter_writeback_queue_io` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_queue_io` / `__traceiter_writeback_queue_io` |
| `__SCK__tp_func_writeback_sb_inodes_requeue` | 24022 / 14568 | `@__traceiter_writeback_sb_inodes_requeue` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_sb_inodes_requeue` / `__traceiter_writeback_sb_inodes_requeue` |
| `__SCK__tp_func_writeback_single_inode` | 24023 / 14631 | `@__traceiter_writeback_single_inode` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_single_inode` / `__traceiter_writeback_single_inode` |
| `__SCK__tp_func_writeback_single_inode_start` | 24024 / 14631 | `@__traceiter_writeback_single_inode_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_single_inode_start` / `__traceiter_writeback_single_inode_start` |
| `__SCK__tp_func_writeback_start` | 24025 / 14628 | `@__traceiter_writeback_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_start` / `__traceiter_writeback_start` |
| `__SCK__tp_func_writeback_wait` | 24026 / 14628 | `@__traceiter_writeback_wait` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_wait` / `__traceiter_writeback_wait` |
| `__SCK__tp_func_writeback_wake_background` | 24027 / 14632 | `@__traceiter_writeback_wake_background` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_wake_background` / `__traceiter_writeback_wake_background` |
| `__SCK__tp_func_writeback_write_inode` | 24028 / 14633 | `@__traceiter_writeback_write_inode` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_write_inode` / `__traceiter_writeback_write_inode` |
| `__SCK__tp_func_writeback_write_inode_start` | 24029 / 14633 | `@__traceiter_writeback_write_inode_start` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_write_inode_start` / `__traceiter_writeback_write_inode_start` |
| `__SCK__tp_func_writeback_written` | 24030 / 14628 | `@__traceiter_writeback_written` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_writeback_written` / `__traceiter_writeback_written` |
| `__SCK__tp_func_x86_fpu_after_save` | 24031 / 14634 | `@__traceiter_x86_fpu_after_save` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_fpu_after_save` / `__traceiter_x86_fpu_after_save` |
| `__SCK__tp_func_x86_fpu_before_save` | 24032 / 14634 | `@__traceiter_x86_fpu_before_save` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_fpu_before_save` / `__traceiter_x86_fpu_before_save` |
| `__SCK__tp_func_x86_fpu_copy_dst` | 24033 / 14634 | `@__traceiter_x86_fpu_copy_dst` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_fpu_copy_dst` / `__traceiter_x86_fpu_copy_dst` |
| `__SCK__tp_func_x86_fpu_dropped` | 24034 / 14634 | `@__traceiter_x86_fpu_dropped` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_fpu_dropped` / `__traceiter_x86_fpu_dropped` |
| `__SCK__tp_func_x86_fpu_regs_activated` | 24035 / 14634 | `@__traceiter_x86_fpu_regs_activated` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 3 | `__tracepoint_x86_fpu_regs_activated` / `__traceiter_x86_fpu_regs_activated` |
| `__SCK__tp_func_x86_fpu_regs_deactivated` | 24036 / 14634 | `@__traceiter_x86_fpu_regs_deactivated` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 2 | `__tracepoint_x86_fpu_regs_deactivated` / `__traceiter_x86_fpu_regs_deactivated` |
| `__SCK__tp_func_x86_fpu_xstate_check_failed` | 24037 / 14634 | `@__traceiter_x86_fpu_xstate_check_failed` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_fpu_xstate_check_failed` / `__traceiter_x86_fpu_xstate_check_failed` |
| `__SCK__tp_func_x86_platform_ipi_entry` | 24038 / 14442 | `@__traceiter_x86_platform_ipi_entry` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_platform_ipi_entry` / `__traceiter_x86_platform_ipi_entry` |
| `__SCK__tp_func_x86_platform_ipi_exit` | 24039 / 14442 | `@__traceiter_x86_platform_ipi_exit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 1 | `__tracepoint_x86_platform_ipi_exit` / `__traceiter_x86_platform_ipi_exit` |
| `__SCK__tp_func_xdp_bulk_tx` | 24040 / 14635 | `@__traceiter_xdp_bulk_tx` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_bulk_tx` / `__traceiter_xdp_bulk_tx` |
| `__SCK__tp_func_xdp_cpumap_enqueue` | 24041 / 14636 | `@__traceiter_xdp_cpumap_enqueue` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_cpumap_enqueue` / `__traceiter_xdp_cpumap_enqueue` |
| `__SCK__tp_func_xdp_cpumap_kthread` | 24042 / 14637 | `@__traceiter_xdp_cpumap_kthread` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_cpumap_kthread` / `__traceiter_xdp_cpumap_kthread` |
| `__SCK__tp_func_xdp_devmap_xmit` | 24043 / 14638 | `@__traceiter_xdp_devmap_xmit` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_devmap_xmit` / `__traceiter_xdp_devmap_xmit` |
| `__SCK__tp_func_xdp_exception` | 24044 / 14639 | `@__traceiter_xdp_exception` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_exception` / `__traceiter_xdp_exception` |
| `__SCK__tp_func_xdp_redirect` | 24045 / 14640 | `@__traceiter_xdp_redirect` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_redirect` / `__traceiter_xdp_redirect` |
| `__SCK__tp_func_xdp_redirect_err` | 24046 / 14640 | `@__traceiter_xdp_redirect_err` | `__bpf_trace_alarm_class` (ABI mismatch), `__bpf_trace_alloc_vmap_area` (ABI mismatch), `__bpf_trace_amd_pstate_cppc_req2` (ABI mismatch), `__bpf_trace_amd_pstate_epp_perf` (ABI mismatch), `__bpf_trace_amd_pstate_perf` (ABI mismatch), `__bpf_trace_balance_dirty_pages` (ABI mismatch), `__bpf_trace_bdi_dirty_ratelimit` (ABI mismatch), `__bpf_trace_bpf_trace_printk` (ABI mismatch), `__bpf_trace_bpf_xdp_link_attach_failed` (ABI mismatch), `__bpf_trace_cap_capable` (ABI mismatch), `__bpf_trace_cdev_update` (ABI mismatch), `__bpf_trace_console` (ABI mismatch), +936 in raw JSON (948 total) | `tracepoint_probe_unregister`, `tracepoint_update_call` | 0 | `__tracepoint_xdp_redirect_err` / `__traceiter_xdp_redirect_err` |
| `__SCK__x86_idle` | 24047 / 823 | `null` | `default_idle`, `mwait_idle` | `select_idle_routine` | 1 | — |
| `__SCK__x86_pmu_add` | 24048 / 1112 | `null` | — | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_assign` | 24049 / 1110 | `null` | `intel_pmu_assign_event` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_commit_scheduling` | 24050 / 2721 | `null` | `intel_commit_scheduling`, `intel_tfa_commit_scheduling` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_del` | 24051 / 1112 | `null` | — | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_disable` | 24052 / 1112 | `null` | — | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_disable_all` | 24053 / 823 | `null` | `amd_pmu_v2_disable_all` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_drain_pebs` | 24054 / 2729 | `null` | `intel_pmu_drain_arch_pebs`, `intel_pmu_drain_pebs_core`, `intel_pmu_drain_pebs_icl`, `intel_pmu_drain_pebs_nhm` | `init_hw_perf_events` | 9 | — |
| `__SCK__x86_pmu_enable` | 24055 / 1112 | `null` | `amd_pmu_v2_enable_event` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_enable_all` | 24056 / 821 | `null` | `amd_pmu_v2_enable_all`, `intel_pmu_nhm_enable_all`, `intel_tfa_pmu_enable_all` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_filter` | 24057 / 2739 | `null` | `intel_pmu_filter` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_get_event_constraints` | 24058 / 2715 | `null` | `adl_get_event_constraints`, `amd_get_event_constraints_f15h`, `amd_get_event_constraints_f17h`, `amd_get_event_constraints_f19h`, `arl_h_get_event_constraints`, `cmt_get_event_constraints`, `glc_get_event_constraints`, `glp_get_event_constraints`, `hsw_get_event_constraints`, `icl_get_event_constraints`, `mtl_get_event_constraints`, `tfa_get_event_constraints`, +1 in raw JSON (13 total) | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_guest_get_msrs` | 24059 / 2736 | `@__static_call_return0` | `__static_call_return0` (ABI mismatch) | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_handle_irq` | 24060 / 2703 | `null` | `amd_pmu_v2_handle_irq` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_late_setup` | 24061 / 823 | `null` | `intel_pmu_late_setup` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_limit_period` | 24062 / 2724 | `null` | `amd_pmu_limit_period`, `bdw_limit_period`, `glc_limit_period`, `hsw_limit_period`, `nhm_limit_period` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_pebs_aliases` | 24063 / 1112 | `null` | `intel_pebs_aliases_core2`, `intel_pebs_aliases_ivb`, `intel_pebs_aliases_skl`, `intel_pebs_aliases_snb` | `init_hw_perf_events` | 0 | — |
| `__SCK__x86_pmu_pebs_disable` | 24064 / 1112 | `null` | `__intel_pmu_pebs_disable`, `intel_pmu_pebs_disable` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_pebs_disable_all` | 24065 / 823 | `null` | `intel_pmu_pebs_disable_all` | `init_hw_perf_events` | 2 | — |
| `__SCK__x86_pmu_pebs_enable` | 24066 / 1112 | `null` | `__intel_pmu_pebs_enable`, `intel_pmu_pebs_enable` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_pebs_enable_all` | 24067 / 823 | `null` | `intel_pmu_pebs_enable_all` | `init_hw_perf_events` | 5 | — |
| `__SCK__x86_pmu_put_event_constraints` | 24068 / 2717 | `null` | `amd_put_event_constraints_f17h` | `init_hw_perf_events` | 2 | — |
| `__SCK__x86_pmu_read` | 24069 / 1112 | `null` | `_x86_pmu_read` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_sched_task` | 24070 / 1118 | `null` | `amd_pmu_brs_sched_task`, `amd_pmu_lbr_sched_task` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_schedule_events` | 24071 / 2708 | `null` | — | `init_hw_perf_events` | 2 | — |
| `__SCK__x86_pmu_set_period` | 24072 / 1104 | `null` | `x86_perf_event_set_period` | `init_hw_perf_events` | 10 | — |
| `__SCK__x86_pmu_start_scheduling` | 24073 / 2719 | `null` | `intel_start_scheduling` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_stop_scheduling` | 24074 / 2719 | `null` | `intel_stop_scheduling` | `init_hw_perf_events` | 1 | — |
| `__SCK__x86_pmu_update` | 24075 / 2706 | `null` | `x86_perf_event_update` | `init_hw_perf_events` | 5 | — |

<a id="field-effects"></a>

## Original report: `archive/experiments/sc-static-calls/FIELD-EFFECTS.md`

<a id="field-effects-callback-field-copies"></a>
# Callback field copies

The C++ LLVM analysis now records nominal callback-field copy dependencies
and solves their initializer/store values to a fixed point. In the saved
canonical IR/BTF it records **66 copy edges** across 1,557 discovered fields
(previously 1,541). The additional fields include typed loads used as copy
sources, even when those fields are not themselves called.

It recovers **60 additional stored-target edges** in three fields:

| Source field | Previous known targets | After source-copy analysis |
| --- | ---: | ---: |
| `ftrace_ops.saved_func` | 9 | 12 |
| `perf_buffer.free_aux` | 1 | 2 |
| `pr_cont_work_struct.func` | 40 | 96 |

Targets come from initializers and stores, including values copied from
another nominal field; sharing a function prototype creates no dependency.
Reports identify a field by BTF record/member IDs, since displayed type names
can repeat. Correcting unresolved-index attribution also removes 29 formerly
recorded field-target edges: an uncertain address is retained as an unresolved
memory effect, rather than assigned to field zero. Prototype checks
remain separate from target-set completeness and body availability.

All canonical field sets remain open: erased destinations, memory copies,
opaque code effects and incomplete registrations remain obligations. There
are still 23 closed call sites, 21 lowered calls, 14 encoded private callback
parameters and 3,447 remaining indirect sites. Source-copy discovery supplies
no configured-image admission evidence.

The compiler control includes a cycle between two different source fields,
seeded by two methods and NULL. Both sets close; an externally supplied
callback propagated into another copy cycle keeps both sets open. A partial
load/store control also remains open. An indexed-load control reproduces an
old false closed set: the second field was incorrectly attributed to the
first field and its target. It now remains unresolved. The lowering encodes a copy dependency
group only when every producer and reader uses a supported representation,
and records source-field edges in its typed publication table.

Raw compiler evidence: `results/sc-field-effects-20261007/`:
`discovery-final.json`, `source-summary-final.json`, `target-changes-final.json`,
`controls-final.log`, `indexed-before.json`, `lower-final.log`,
`bindings-final.json` and `static-controls-final.log`.
The [source preservation argument](../idioms/function-pointer-calls.md)
extends across any finite execution of supported field copies. Unresolved
memory effects continue to prevent canonical field encoding.

M2's existing closure analysis reports **zero additional functions leaving
the indirect-call barrier** in this step. The cumulative result remains
[eight functions leaving it](../archive/experiments/sc-static-calls/INDIRECT-MEASUREMENT.md): seven reach an
unavailable body and one awaits admission. Both sides use the same frozen
admission input; its headline remains 73/21,462 (0.3401%). This controlled
comparison does not replace M2's separately advancing shared headline.
Raw incremental measurement: `measurement-final/measurement.json` in the
run above; cumulative measurement: `measurement-total/measurement.json`.

Static-call targets, prototypes and unresolved obligations are unchanged
after correcting indexed field attribution. The corrected static-call
measurement remains [53 functions leaving unavailable bodies](../archive/experiments/sc-static-calls/MEASUREMENT.md).

Callback producer discovery now also maps optimized IR arguments back to
their original BTF source parameters. Its constructor control has a removed
object parameter and an inlined helper: the callback's IR argument 0 maps to
source argument 1 and retains both compatible targets. Debug variables from
the inlined helper cannot supply the constructor's source parameter number.
This fixes the previously omitted constructor producer.

In the canonical IR it recovers two additional callback-argument sites
(1,447 to **1,449**), each at IR argument 6 / BTF source argument 7. Existing
callback sites are retained. Stored target sets, call target sets, prototype
compatibility and completeness are unchanged. The report now includes the
source callback prototype and candidate BTF compatibility; it gives no IR
ABI verdict for a producer without an actual callback call. The effect-ledger
completeness flag remains false. Raw:
`producer-scope-discovery.json`, `producer-scope-comparison.json`,
`producer-scope-value-comparison.json`, `producer-scope-controls.log` and
`producer-lower.log` in the compiler run above. This is discovery evidence,
not a new execution or admission result.

<a id="indirect"></a>

## Original report: `archive/experiments/sc-static-calls/INDIRECT.md`

<a id="indirect-indirect-call-discovery"></a>
# Indirect-call discovery

Saved canonical BusyBox `20261006-2d3e88d9f` linked IR and raw BTF; LLVM 18.1.3.

**3,468 indirect call sites in 2,196 source functions. 2,260 sites have a recovered nominal field; 23 have a closed, prototype-compatible target set.**

The C++ pass reads LLVM operands and BTF records. A field is identified by its nominal BTF record and member, through nested records/constant array offsets. All matching global initializer leaves and IR stores (including atomic writes) contribute values. Every known function is checked against the field BTF prototype and the actual call ABI. Non-field calls retain their value flow. NULL values remain distinct from function candidates.

Private helpers whose address is not taken have a closed set of direct IR callers. Their callback parameters collect the actual arguments from those callers. Call results follow the defined body’s return values using that call’s own actual arguments; constant conditions retain only their selected arm. Externally supplied or address-taken helper parameters remain open. Static-call updates and tracepoint registrations keep the destination and stored callback paired through private wrappers.

Callback field copies form explicit source-effect dependencies. Initializer/store targets, NULL and unresolved inputs propagate through those dependencies to a fixed point, including cycles. Partial callback loads/stores remain unresolved; field-copy analysis does not remove unattributed write or registration obligations.

A copy from one known global object uses that object’s initializer and all stores that can reach it, following private caller arguments. A store with an unresolved destination still contributes to every matching object. Calls retain the whole nominal field target set. The report includes 124 object-specific source summaries. They do not close unresolved writes or registrations.

Completeness is conservative. Unknown stored operands, parameters, unsupported encodings, cycles and analysis limits stay open. Erased store destinations and memory intrinsics or opaque call effects can clobber callback storage: until their source field/span effects are resolved, all field sets remain open. Direct callback arguments are recorded with their interface and producing value, but this is not a closed registration effect ledger. No observed target is granted permission by this report.

1,557 nominal callback fields, 1,449 direct callback-argument sites, 79,009 unresolved write/copy/call-effect sites (including integer writes that can carry encoded code values).

| Open call-set reason | Sites |
| --- | ---: |
| `btf_prototype_mismatch` | 148 |
| `call_prototype_mismatch` | 170 |
| `cyclic_or_deep_value_flow` | 33 |
| `memory_flow` | 992 |
| `missing_btf_prototype` | 1,067 |
| `mutable_memory` | 119 |
| `no_function_targets` | 1,554 |
| `parameter_flow` | 386 |
| `unattributed_memory_writes` | 2,263 |
| `unresolved_value` | 101 |

Full per-site locations, value flows, fields, target compatibility, initializer/store sources, writers and callback arguments: `results/sc-object-effects-20261007/discovery-final.json`. This is discovery, not admission.

| Source function | Indirect sites | Field sites | Closed sites |
| --- | ---: | ---: | ---: |
| `ZSTD_DCtx_loadDictionary_advanced` | 2 | 2 | 0 |
| `ZSTD_DCtx_refDDict` | 7 | 7 | 0 |
| `ZSTD_DCtx_reset` | 2 | 2 | 0 |
| `ZSTD_DCtx_selectFrameDDict` | 2 | 2 | 0 |
| `ZSTD_createDCtx_advanced` | 1 | 0 | 0 |
| `ZSTD_createDDict_advanced` | 3 | 2 | 0 |
| `ZSTD_createDStream_advanced` | 1 | 0 | 0 |
| `ZSTD_decompressStream` | 2 | 2 | 0 |
| `ZSTD_freeDCtx` | 6 | 6 | 0 |
| `ZSTD_freeDDict` | 2 | 2 | 0 |
| `ZSTD_getDDict` | 2 | 2 | 0 |
| `ZSTD_initDDict_internal` | 1 | 1 | 0 |
| `ZSTD_initDStream` | 2 | 2 | 0 |
| `__access_remote_vm` | 1 | 0 | 0 |
| `__acpi_processor_get_throttling` | 1 | 1 | 0 |
| `__acpi_processor_set_throttling` | 2 | 2 | 0 |
| `__apply_to_page_range` | 1 | 0 | 0 |
| `__balance_callbacks` | 2 | 0 | 0 |
| `__bpf_free_used_maps` | 1 | 0 | 0 |
| `__bpf_lru_list_shrink` | 2 | 2 | 0 |
| `__bpf_prog_enter_recur` | 1 | 1 | 0 |
| `__bpf_prog_enter_recur_rcu` | 1 | 1 | 0 |
| `__bpf_prog_enter_sleepable_recur` | 1 | 1 | 0 |
| `__bpf_tramp_exit` | 1 | 1 | 0 |
| `__btf_array_show` | 1 | 1 | 0 |
| `__btf_kfunc_is_allowed` | 1 | 0 | 0 |
| `__btf_struct_show` | 1 | 1 | 0 |
| `__btf_verifier_log_type` | 1 | 1 | 0 |
| `__cleanup_nmi` | 1 | 1 | 0 |
| `__clockevents_update_freq` | 1 | 1 | 0 |
| `__clocksource_unstable` | 1 | 1 | 0 |
| `__common_interrupt` | 2 | 2 | 0 |
| `__const_udelay` | 1 | 0 | 0 |
| `__cpufreq_driver_target` | 4 | 4 | 0 |
| `__cpufreq_offline` | 4 | 4 | 0 |
| `__d_alloc` | 1 | 1 | 0 |
| `__d_lookup_rcu_op_compare` | 1 | 1 | 0 |
| `__d_unalias` | 2 | 2 | 0 |
| `__delay` | 1 | 0 | 0 |
| `__dentry_kill` | 2 | 2 | 0 |
| `__device_attach_driver` | 1 | 1 | 0 |
| `__devm_ioremap` | 1 | 0 | 0 |
| `__devm_irq_alloc_descs` | 1 | 0 | 0 |
| `__devm_release_region` | 1 | 0 | 0 |
| `__devm_request_region` | 1 | 0 | 0 |
| `__disable_irq_nosync` | 1 | 1 | 0 |
| `__do_SAK` | 2 | 2 | 0 |
| `__do_fault` | 1 | 1 | 0 |
| `__driver_attach` | 1 | 0 | 0 |
| `__eoi_ioapic_pin` | 2 | 2 | 0 |
| `__fd_array_map_delete_elem` | 2 | 2 | 0 |
| `__find_resource_space` | 1 | 1 | 0 |
| `__flush_smp_call_function_queue` | 2 | 2 | 0 |
| `__follow_mount_rcu` | 1 | 0 | 0 |
| `__fput` | 2 | 2 | 0 |
| `__free_event` | 1 | 1 | 0 |
| `__fs_parse` | 1 | 1 | 0 |
| `__ftrace_event_enable_disable` | 2 | 2 | 0 |
| `__ftrace_hash_update_ipmodify` | 1 | 1 | 0 |
| `__func_get_name` | 1 | 1 | 0 |
| `__func_imm_name` | 1 | 1 | 0 |
| `__get_unmapped_area` | 1 | 1 | 0 |
| `__gunzip` | 10 | 0 | 0 |
| `__handle_irq_event_percpu` | 2 | 0 | 0 |
| `__hid_bus_reprobe_drivers` | 1 | 1 | 0 |
| `__hid_hw_output_report` | 1 | 1 | 0 |
| `__hid_hw_raw_request` | 1 | 1 | 0 |
| `__hid_input_report` | 1 | 1 | 0 |
| `__hid_request` | 1 | 1 | 0 |
| `__hidinput_change_resolution_multipliers` | 2 | 2 | 0 |
| `__hrtimer_run_queues` | 1 | 1 | 0 |
| `__htab_map_lookup_and_delete_batch` | 1 | 1 | 0 |
| `__initstub__kmod_init__358_223_do_init_real_modeearly` | 1 | 1 | 0 |
| `__input_release_device` | 1 | 1 | 0 |
| `__input_unregister_device` | 1 | 1 | 0 |
| `__intel_pstate_cpu_init` | 9 | 0 | 0 |
| `__irq_apply_affinity_hint` | 1 | 1 | 0 |
| `__irq_disable` | 1 | 1 | 0 |
| `__irq_do_set_handler` | 3 | 3 | 0 |
| `__irq_domain_activate_irq` | 2 | 2 | 0 |
| `__irq_domain_instantiate` | 2 | 2 | 0 |
| `__irq_get_desc_lock` | 1 | 1 | 0 |
| `__irq_move_irq` | 2 | 2 | 0 |
| `__irq_put_desc_unlock` | 1 | 1 | 0 |
| `__irq_set_handler` | 1 | 1 | 0 |
| `__irq_set_trigger` | 3 | 3 | 0 |
| `__irq_startup` | 1 | 1 | 0 |
| `__iterate_supers` | 2 | 0 | 0 |
| `__kernel_read` | 1 | 1 | 0 |
| `__kernel_write_iter` | 2 | 2 | 0 |
| `__list_lru_walk_one` | 1 | 0 | 0 |
| `__lookup_slow` | 2 | 2 | 0 |
| `__mark_inode_dirty` | 2 | 2 | 0 |
| `__mbox_bind_client` | 1 | 1 | 0 |
| `__ns_ref_active_get` | 1 | 1 | 0 |
| `__ns_ref_active_put` | 1 | 1 | 0 |
| `__ns_tree_add_raw` | 1 | 1 | 0 |
| `__ns_tree_remove` | 1 | 1 | 0 |
| `__percpu_ref_switch_mode` | 1 | 0 | 0 |
| `__perf_event_disable` | 2 | 2 | 0 |
| `__perf_event_header__init_id` | 1 | 1 | 0 |
| `__perf_event_overflow` | 4 | 4 | 0 |
| `__perf_event_period` | 4 | 4 | 0 |
| `__perf_event_read` | 5 | 5 | 0 |
| `__perf_event_set_bpf_prog` | 1 | 1 | 0 |
| `__perf_event_stop` | 2 | 2 | 0 |
| `__pmu_ctx_sched_out` | 2 | 2 | 0 |
| `__pnp_add_device` | 1 | 1 | 0 |
| `__pnp_bus_suspend` | 3 | 3 | 0 |
| `__power_supply_am_i_supplied` | 1 | 1 | 0 |
| `__power_supply_changed_work` | 1 | 1 | 0 |
| `__power_supply_get_property` | 2 | 2 | 0 |
| `__power_supply_is_system_supplied` | 2 | 2 | 0 |
| `__process_echoes` | 11 | 11 | 0 |
| `__psmouse_reconnect` | 2 | 1 | 0 |
| `__rb_erase_color` | 6 | 0 | 0 |
| `__rb_free_aux` | 1 | 1 | 0 |
| `__rb_insert_augmented` | 4 | 0 | 0 |
| `__rb_reserve_next` | 2 | 2 | 0 |
| `__regset_get` | 1 | 1 | 0 |
| `__remove_instance` | 1 | 1 | 0 |
| `__remove_mapping` | 1 | 1 | 0 |
| `__resched_curr` | 1 | 1 | 0 |
| `__reset_stat_session` | 1 | 1 | 0 |
| `__rmap_walk_file` | 3 | 3 | 0 |
| `__rwmsr_on_cpus` | 1 | 0 | 1 |
| `__sched_balance_update_blocked_averages` | 1 | 0 | 0 |
| `__schedule` | 7 | 6 | 0 |
| `__serial8250_isa_init_ports` | 1 | 0 | 0 |
| `__set_cpus_allowed_ptr_locked` | 1 | 1 | 0 |
| `__set_tracer_option` | 1 | 1 | 0 |
| `__setup_irq` | 5 | 5 | 0 |
| `__sg_alloc_table` | 1 | 0 | 0 |
| `__sg_free_table` | 1 | 0 | 0 |
| `__simple_recursive_removal` | 1 | 0 | 0 |
| `__smp_call_single_queue` | 1 | 1 | 0 |
| `__smpboot_create_thread` | 1 | 1 | 0 |
| `__sort_r` | 8 | 0 | 0 |
| `__splice_from_pipe` | 3 | 1 | 0 |
| `__split_vma` | 2 | 2 | 0 |
| `__start_tty` | 1 | 1 | 0 |
| `__stop_tty` | 1 | 1 | 0 |
| `__stop_tx` | 3 | 3 | 0 |
| `__synchronize_hardirq` | 1 | 1 | 0 |
| `__sysvec_apic_timer_interrupt` | 1 | 0 | 0 |
| `__sysvec_x86_platform_ipi` | 1 | 0 | 0 |
| `__text_poke` | 1 | 0 | 1 |
| `__thermal_cdev_update` | 1 | 1 | 0 |
| `__thermal_cooling_device_register` | 2 | 2 | 0 |
| `__thermal_zone_cdev_bind` | 2 | 2 | 0 |
| `__thermal_zone_cdev_unbind` | 1 | 1 | 0 |
| `__thermal_zone_device_update` | 6 | 3 | 0 |
| `__thermal_zone_get_temp` | 1 | 1 | 0 |
| `__timekeeping_advance` | 1 | 1 | 0 |
| `__traceiter_alarmtimer_cancel` | 1 | 0 | 0 |
| `__traceiter_alarmtimer_fired` | 1 | 0 | 0 |
| `__traceiter_alarmtimer_start` | 1 | 0 | 0 |
| `__traceiter_alloc_vmap_area` | 1 | 0 | 0 |
| `__traceiter_amd_pstate_cppc_req2` | 1 | 0 | 0 |
| `__traceiter_amd_pstate_epp_perf` | 1 | 0 | 0 |
| `__traceiter_amd_pstate_perf` | 1 | 0 | 0 |
| `__traceiter_balance_dirty_pages` | 1 | 0 | 0 |
| `__traceiter_bdi_dirty_ratelimit` | 1 | 0 | 0 |
| `__traceiter_bpf_trace_printk` | 1 | 0 | 0 |
| `__traceiter_bpf_xdp_link_attach_failed` | 1 | 0 | 0 |
| `__traceiter_call_function_entry` | 1 | 0 | 0 |
| `__traceiter_call_function_exit` | 1 | 0 | 0 |
| `__traceiter_call_function_single_entry` | 1 | 0 | 0 |
| `__traceiter_call_function_single_exit` | 1 | 0 | 0 |
| `__traceiter_cap_capable` | 1 | 0 | 0 |
| `__traceiter_cdev_update` | 1 | 0 | 0 |
| `__traceiter_console` | 1 | 0 | 0 |
| `__traceiter_contention_begin` | 1 | 0 | 0 |
| `__traceiter_contention_end` | 1 | 0 | 0 |
| `__traceiter_cpu_frequency` | 1 | 0 | 0 |
| `__traceiter_cpu_frequency_limits` | 1 | 0 | 0 |
| `__traceiter_cpu_idle` | 1 | 0 | 0 |
| `__traceiter_cpu_idle_miss` | 1 | 0 | 0 |
| `__traceiter_cpuhp_enter` | 1 | 0 | 0 |
| `__traceiter_cpuhp_exit` | 1 | 0 | 0 |
| `__traceiter_cpuhp_multi_enter` | 1 | 0 | 0 |
| `__traceiter_csd_function_entry` | 1 | 0 | 0 |
| `__traceiter_csd_function_exit` | 1 | 0 | 0 |
| `__traceiter_csd_queue_cpu` | 1 | 0 | 0 |
| `__traceiter_ctime_ns_xchg` | 1 | 0 | 0 |
| `__traceiter_ctime_xchg_skip` | 1 | 0 | 0 |
| `__traceiter_dev_pm_qos_add_request` | 1 | 0 | 0 |
| `__traceiter_dev_pm_qos_remove_request` | 1 | 0 | 0 |
| `__traceiter_dev_pm_qos_update_request` | 1 | 0 | 0 |
| `__traceiter_devres_log` | 1 | 0 | 0 |
| `__traceiter_dma_alloc` | 1 | 0 | 0 |
| `__traceiter_dma_alloc_pages` | 1 | 0 | 0 |
| `__traceiter_dma_alloc_sgt` | 1 | 0 | 0 |
| `__traceiter_dma_alloc_sgt_err` | 1 | 0 | 0 |
| `__traceiter_dma_free` | 1 | 0 | 0 |
| `__traceiter_dma_free_pages` | 1 | 0 | 0 |
| `__traceiter_dma_free_sgt` | 1 | 0 | 0 |
| `__traceiter_dma_map_phys` | 1 | 0 | 0 |
| `__traceiter_dma_map_sg` | 1 | 0 | 0 |
| `__traceiter_dma_map_sg_err` | 1 | 0 | 0 |
| `__traceiter_dma_sync_sg_for_cpu` | 1 | 0 | 0 |
| `__traceiter_dma_sync_sg_for_device` | 1 | 0 | 0 |
| `__traceiter_dma_sync_single_for_cpu` | 1 | 0 | 0 |
| `__traceiter_dma_sync_single_for_device` | 1 | 0 | 0 |
| `__traceiter_dma_unmap_phys` | 1 | 0 | 0 |
| `__traceiter_dma_unmap_sg` | 1 | 0 | 0 |
| `__traceiter_emulate_vsyscall` | 1 | 0 | 0 |
| `__traceiter_error_apic_entry` | 1 | 0 | 0 |
| `__traceiter_error_apic_exit` | 1 | 0 | 0 |
| `__traceiter_error_report_end` | 1 | 0 | 0 |
| `__traceiter_exit_mmap` | 1 | 0 | 0 |
| `__traceiter_file_check_and_advance_wb_err` | 1 | 0 | 0 |
| `__traceiter_filemap_set_wb_err` | 1 | 0 | 0 |
| `__traceiter_fill_mg_cmtime` | 1 | 0 | 0 |
| `__traceiter_finish_task_reaping` | 1 | 0 | 0 |
| `__traceiter_folio_wait_writeback` | 1 | 0 | 0 |
| `__traceiter_free_vmap_area_noflush` | 1 | 0 | 0 |
| `__traceiter_global_dirty_state` | 1 | 0 | 0 |
| `__traceiter_guest_halt_poll_ns` | 1 | 0 | 0 |
| `__traceiter_hrtimer_cancel` | 1 | 0 | 0 |
| `__traceiter_hrtimer_expire_entry` | 1 | 0 | 0 |
| `__traceiter_hrtimer_expire_exit` | 1 | 0 | 0 |
| `__traceiter_hrtimer_rearm` | 1 | 0 | 0 |
| `__traceiter_hrtimer_setup` | 1 | 0 | 0 |
| `__traceiter_hrtimer_start` | 1 | 0 | 0 |
| `__traceiter_initcall_finish` | 1 | 0 | 0 |
| `__traceiter_initcall_level` | 1 | 0 | 0 |
| `__traceiter_initcall_start` | 1 | 0 | 0 |
| `__traceiter_inode_set_ctime_to_ts` | 1 | 0 | 0 |
| `__traceiter_ipi_send_cpu` | 1 | 0 | 0 |
| `__traceiter_ipi_send_cpumask` | 1 | 0 | 0 |
| `__traceiter_irq_handler_entry` | 1 | 0 | 0 |
| `__traceiter_irq_handler_exit` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_alloc` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_alloc_managed` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_assign` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_assign_system` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_free` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_offline` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_online` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_remove_managed` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_remove_reserved` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_reserve` | 1 | 0 | 0 |
| `__traceiter_irq_matrix_reserve_managed` | 1 | 0 | 0 |
| `__traceiter_irq_work_entry` | 1 | 0 | 0 |
| `__traceiter_irq_work_exit` | 1 | 0 | 0 |
| `__traceiter_itimer_expire` | 1 | 0 | 0 |
| `__traceiter_itimer_state` | 1 | 0 | 0 |
| `__traceiter_kfree` | 1 | 0 | 0 |
| `__traceiter_kmalloc` | 1 | 0 | 0 |
| `__traceiter_kmem_cache_alloc` | 1 | 0 | 0 |
| `__traceiter_kmem_cache_free` | 1 | 0 | 0 |
| `__traceiter_local_timer_entry` | 1 | 0 | 0 |
| `__traceiter_local_timer_exit` | 1 | 0 | 0 |
| `__traceiter_ma_op` | 1 | 0 | 0 |
| `__traceiter_ma_read` | 1 | 0 | 0 |
| `__traceiter_ma_write` | 1 | 0 | 0 |
| `__traceiter_mark_victim` | 1 | 0 | 0 |
| `__traceiter_mem_connect` | 1 | 0 | 0 |
| `__traceiter_mem_disconnect` | 1 | 0 | 0 |
| `__traceiter_mm_calculate_totalreserve_pages` | 1 | 0 | 0 |
| `__traceiter_mm_filemap_add_to_page_cache` | 1 | 0 | 0 |
| `__traceiter_mm_filemap_delete_from_page_cache` | 1 | 0 | 0 |
| `__traceiter_mm_filemap_fault` | 1 | 0 | 0 |
| `__traceiter_mm_filemap_get_pages` | 1 | 0 | 0 |
| `__traceiter_mm_filemap_map_pages` | 1 | 0 | 0 |
| `__traceiter_mm_lru_activate` | 1 | 0 | 0 |
| `__traceiter_mm_lru_insertion` | 1 | 0 | 0 |
| `__traceiter_mm_migrate_pages` | 1 | 0 | 0 |
| `__traceiter_mm_migrate_pages_start` | 1 | 0 | 0 |
| `__traceiter_mm_page_alloc` | 1 | 0 | 0 |
| `__traceiter_mm_page_alloc_extfrag` | 1 | 0 | 0 |
| `__traceiter_mm_page_alloc_zone_locked` | 1 | 0 | 0 |
| `__traceiter_mm_page_free` | 1 | 0 | 0 |
| `__traceiter_mm_page_free_batched` | 1 | 0 | 0 |
| `__traceiter_mm_page_pcpu_drain` | 1 | 0 | 0 |
| `__traceiter_mm_setup_per_zone_lowmem_reserve` | 1 | 0 | 0 |
| `__traceiter_mm_setup_per_zone_wmarks` | 1 | 0 | 0 |
| `__traceiter_mm_shrink_slab_end` | 1 | 0 | 0 |
| `__traceiter_mm_shrink_slab_start` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_direct_reclaim_begin` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_direct_reclaim_end` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_kswapd_clear_hopeless` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_kswapd_reclaim_fail` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_kswapd_sleep` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_kswapd_wake` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_lru_isolate` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_lru_shrink_active` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_lru_shrink_inactive` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_node_reclaim_begin` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_node_reclaim_end` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_reclaim_pages` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_throttled` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_wakeup_kswapd` | 1 | 0 | 0 |
| `__traceiter_mm_vmscan_write_folio` | 1 | 0 | 0 |
| `__traceiter_mmap_lock_acquire_returned` | 1 | 0 | 0 |
| `__traceiter_mmap_lock_released` | 1 | 0 | 0 |
| `__traceiter_mmap_lock_start_locking` | 1 | 0 | 0 |
| `__traceiter_nmi_handler` | 1 | 0 | 0 |
| `__traceiter_notifier_register` | 1 | 0 | 0 |
| `__traceiter_notifier_run` | 1 | 0 | 0 |
| `__traceiter_notifier_unregister` | 1 | 0 | 0 |
| `__traceiter_oom_score_adj_update` | 1 | 0 | 0 |
| `__traceiter_page_cache_async_ra` | 1 | 0 | 0 |
| `__traceiter_page_cache_ra_order` | 1 | 0 | 0 |
| `__traceiter_page_cache_ra_unbounded` | 1 | 0 | 0 |
| `__traceiter_page_cache_sync_ra` | 1 | 0 | 0 |
| `__traceiter_page_fault_kernel` | 1 | 0 | 0 |
| `__traceiter_page_fault_user` | 1 | 0 | 0 |
| `__traceiter_pci_hp_event` | 1 | 0 | 0 |
| `__traceiter_pcie_link_event` | 1 | 0 | 0 |
| `__traceiter_pcie_ltssm_state_transition` | 1 | 0 | 0 |
| `__traceiter_pelt_cfs_tp` | 1 | 0 | 0 |
| `__traceiter_pelt_dl_tp` | 1 | 0 | 0 |
| `__traceiter_pelt_hw_tp` | 1 | 0 | 0 |
| `__traceiter_pelt_irq_tp` | 1 | 0 | 0 |
| `__traceiter_pelt_rt_tp` | 1 | 0 | 0 |
| `__traceiter_pelt_se_tp` | 1 | 0 | 0 |
| `__traceiter_percpu_alloc_percpu` | 1 | 0 | 0 |
| `__traceiter_percpu_alloc_percpu_fail` | 1 | 0 | 0 |
| `__traceiter_percpu_create_chunk` | 1 | 0 | 0 |
| `__traceiter_percpu_destroy_chunk` | 1 | 0 | 0 |
| `__traceiter_percpu_free_percpu` | 1 | 0 | 0 |
| `__traceiter_pm_qos_add_request` | 1 | 0 | 0 |
| `__traceiter_pm_qos_remove_request` | 1 | 0 | 0 |
| `__traceiter_pm_qos_update_flags` | 1 | 0 | 0 |
| `__traceiter_pm_qos_update_request` | 1 | 0 | 0 |
| `__traceiter_pm_qos_update_target` | 1 | 0 | 0 |
| `__traceiter_pstate_sample` | 1 | 0 | 0 |
| `__traceiter_purge_vmap_area_lazy` | 1 | 0 | 0 |
| `__traceiter_rcu_stall_warning` | 1 | 0 | 0 |
| `__traceiter_rcu_utilization` | 1 | 0 | 0 |
| `__traceiter_rdpmc` | 1 | 0 | 0 |
| `__traceiter_read_msr` | 1 | 0 | 0 |
| `__traceiter_reclaim_retry_zone` | 1 | 0 | 0 |
| `__traceiter_remove_migration_pte` | 1 | 0 | 0 |
| `__traceiter_reschedule_entry` | 1 | 0 | 0 |
| `__traceiter_reschedule_exit` | 1 | 0 | 0 |
| `__traceiter_rss_stat` | 1 | 0 | 0 |
| `__traceiter_sb_clear_inode_writeback` | 1 | 0 | 0 |
| `__traceiter_sb_mark_inode_writeback` | 1 | 0 | 0 |
| `__traceiter_sched_compute_energy_tp` | 1 | 0 | 0 |
| `__traceiter_sched_cpu_capacity_tp` | 1 | 0 | 0 |
| `__traceiter_sched_dl_replenish_tp` | 1 | 0 | 0 |
| `__traceiter_sched_dl_server_start_tp` | 1 | 0 | 0 |
| `__traceiter_sched_dl_server_stop_tp` | 1 | 0 | 0 |
| `__traceiter_sched_dl_throttle_tp` | 1 | 0 | 0 |
| `__traceiter_sched_dl_update_tp` | 1 | 0 | 0 |
| `__traceiter_sched_entry_tp` | 1 | 0 | 0 |
| `__traceiter_sched_exit_tp` | 1 | 0 | 0 |
| `__traceiter_sched_kthread_stop` | 1 | 0 | 0 |
| `__traceiter_sched_kthread_stop_ret` | 1 | 0 | 0 |
| `__traceiter_sched_kthread_work_execute_end` | 1 | 0 | 0 |
| `__traceiter_sched_kthread_work_execute_start` | 1 | 0 | 0 |
| `__traceiter_sched_kthread_work_queue_work` | 1 | 0 | 0 |
| `__traceiter_sched_migrate_task` | 1 | 0 | 0 |
| `__traceiter_sched_overutilized_tp` | 1 | 0 | 0 |
| `__traceiter_sched_pi_setprio` | 1 | 0 | 0 |
| `__traceiter_sched_prepare_exec` | 1 | 0 | 0 |
| `__traceiter_sched_process_exec` | 1 | 0 | 0 |
| `__traceiter_sched_process_exit` | 1 | 0 | 0 |
| `__traceiter_sched_process_fork` | 1 | 0 | 0 |
| `__traceiter_sched_process_free` | 1 | 0 | 0 |
| `__traceiter_sched_process_wait` | 1 | 0 | 0 |
| `__traceiter_sched_set_need_resched_tp` | 1 | 0 | 0 |
| `__traceiter_sched_set_state_tp` | 1 | 0 | 0 |
| `__traceiter_sched_stat_runtime` | 1 | 0 | 0 |
| `__traceiter_sched_switch` | 1 | 0 | 0 |
| `__traceiter_sched_update_nr_running_tp` | 1 | 0 | 0 |
| `__traceiter_sched_util_est_cfs_tp` | 1 | 0 | 0 |
| `__traceiter_sched_util_est_se_tp` | 1 | 0 | 0 |
| `__traceiter_sched_wait_task` | 1 | 0 | 0 |
| `__traceiter_sched_wake_idle_without_ipi` | 1 | 0 | 0 |
| `__traceiter_sched_wakeup` | 1 | 0 | 0 |
| `__traceiter_sched_wakeup_new` | 1 | 0 | 0 |
| `__traceiter_sched_waking` | 1 | 0 | 0 |
| `__traceiter_set_migration_pte` | 1 | 0 | 0 |
| `__traceiter_signal_deliver` | 1 | 0 | 0 |
| `__traceiter_signal_generate` | 1 | 0 | 0 |
| `__traceiter_skip_task_reaping` | 1 | 0 | 0 |
| `__traceiter_softirq_entry` | 1 | 0 | 0 |
| `__traceiter_softirq_exit` | 1 | 0 | 0 |
| `__traceiter_softirq_raise` | 1 | 0 | 0 |
| `__traceiter_spurious_apic_entry` | 1 | 0 | 0 |
| `__traceiter_spurious_apic_exit` | 1 | 0 | 0 |
| `__traceiter_start_task_reaping` | 1 | 0 | 0 |
| `__traceiter_suspend_resume` | 1 | 0 | 0 |
| `__traceiter_swiotlb_bounced` | 1 | 0 | 0 |
| `__traceiter_sys_enter` | 1 | 0 | 0 |
| `__traceiter_sys_exit` | 1 | 0 | 0 |
| `__traceiter_task_newtask` | 1 | 0 | 0 |
| `__traceiter_task_prctl_unknown` | 1 | 0 | 0 |
| `__traceiter_task_rename` | 1 | 0 | 0 |
| `__traceiter_tasklet_entry` | 1 | 0 | 0 |
| `__traceiter_tasklet_exit` | 1 | 0 | 0 |
| `__traceiter_thermal_apic_entry` | 1 | 0 | 0 |
| `__traceiter_thermal_apic_exit` | 1 | 0 | 0 |
| `__traceiter_thermal_temperature` | 1 | 0 | 0 |
| `__traceiter_thermal_zone_trip` | 1 | 0 | 0 |
| `__traceiter_timer_base_idle` | 1 | 0 | 0 |
| `__traceiter_timer_cancel` | 1 | 0 | 0 |
| `__traceiter_timer_expire_entry` | 1 | 0 | 0 |
| `__traceiter_timer_expire_exit` | 1 | 0 | 0 |
| `__traceiter_timer_init` | 1 | 0 | 0 |
| `__traceiter_timer_start` | 1 | 0 | 0 |
| `__traceiter_tlb_flush` | 1 | 0 | 0 |
| `__traceiter_vector_activate` | 1 | 0 | 0 |
| `__traceiter_vector_alloc` | 1 | 0 | 0 |
| `__traceiter_vector_alloc_managed` | 1 | 0 | 0 |
| `__traceiter_vector_clear` | 1 | 0 | 0 |
| `__traceiter_vector_config` | 1 | 0 | 0 |
| `__traceiter_vector_deactivate` | 1 | 0 | 0 |
| `__traceiter_vector_free_moved` | 1 | 0 | 0 |
| `__traceiter_vector_reserve` | 1 | 0 | 0 |
| `__traceiter_vector_reserve_managed` | 1 | 0 | 0 |
| `__traceiter_vector_setup` | 1 | 0 | 0 |
| `__traceiter_vector_teardown` | 1 | 0 | 0 |
| `__traceiter_vector_update` | 1 | 0 | 0 |
| `__traceiter_vm_unmapped_area` | 1 | 0 | 0 |
| `__traceiter_wake_reaper` | 1 | 0 | 0 |
| `__traceiter_wakeup_source_activate` | 1 | 0 | 0 |
| `__traceiter_wakeup_source_deactivate` | 1 | 0 | 0 |
| `__traceiter_wbc_writepage` | 1 | 0 | 0 |
| `__traceiter_workqueue_activate_work` | 1 | 0 | 0 |
| `__traceiter_workqueue_execute_end` | 1 | 0 | 0 |
| `__traceiter_workqueue_execute_start` | 1 | 0 | 0 |
| `__traceiter_workqueue_queue_work` | 1 | 0 | 0 |
| `__traceiter_write_msr` | 1 | 0 | 0 |
| `__traceiter_writeback_bdi_register` | 1 | 0 | 0 |
| `__traceiter_writeback_dirty_folio` | 1 | 0 | 0 |
| `__traceiter_writeback_dirty_inode` | 1 | 0 | 0 |
| `__traceiter_writeback_dirty_inode_enqueue` | 1 | 0 | 0 |
| `__traceiter_writeback_dirty_inode_start` | 1 | 0 | 0 |
| `__traceiter_writeback_exec` | 1 | 0 | 0 |
| `__traceiter_writeback_lazytime` | 1 | 0 | 0 |
| `__traceiter_writeback_mark_inode_dirty` | 1 | 0 | 0 |
| `__traceiter_writeback_pages_written` | 1 | 0 | 0 |
| `__traceiter_writeback_queue` | 1 | 0 | 0 |
| `__traceiter_writeback_queue_io` | 1 | 0 | 0 |
| `__traceiter_writeback_sb_inodes_requeue` | 1 | 0 | 0 |
| `__traceiter_writeback_single_inode` | 1 | 0 | 0 |
| `__traceiter_writeback_single_inode_start` | 1 | 0 | 0 |
| `__traceiter_writeback_start` | 1 | 0 | 0 |
| `__traceiter_writeback_wait` | 1 | 0 | 0 |
| `__traceiter_writeback_wake_background` | 1 | 0 | 0 |
| `__traceiter_writeback_write_inode` | 1 | 0 | 0 |
| `__traceiter_writeback_write_inode_start` | 1 | 0 | 0 |
| `__traceiter_writeback_written` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_after_save` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_before_save` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_copy_dst` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_dropped` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_regs_activated` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_regs_deactivated` | 1 | 0 | 0 |
| `__traceiter_x86_fpu_xstate_check_failed` | 1 | 0 | 0 |
| `__traceiter_x86_platform_ipi_entry` | 1 | 0 | 0 |
| `__traceiter_x86_platform_ipi_exit` | 1 | 0 | 0 |
| `__traceiter_xdp_bulk_tx` | 1 | 0 | 0 |
| `__traceiter_xdp_cpumap_enqueue` | 1 | 0 | 0 |
| `__traceiter_xdp_cpumap_kthread` | 1 | 0 | 0 |
| `__traceiter_xdp_devmap_xmit` | 1 | 0 | 0 |
| `__traceiter_xdp_exception` | 1 | 0 | 0 |
| `__traceiter_xdp_redirect` | 1 | 0 | 0 |
| `__traceiter_xdp_redirect_err` | 1 | 0 | 0 |
| `__tracing_open` | 1 | 1 | 0 |
| `__traverse_mounts` | 2 | 2 | 0 |
| `__tty_hangup` | 2 | 2 | 0 |
| `__tty_perform_flush` | 3 | 3 | 0 |
| `__uart_read_properties` | 1 | 1 | 0 |
| `__uart_start` | 1 | 0 | 0 |
| `__unzstd` | 11 | 0 | 0 |
| `__uprobe_perf_func` | 2 | 0 | 0 |
| `__vfs_getxattr` | 1 | 1 | 0 |
| `__vfs_removexattr` | 1 | 1 | 0 |
| `__vfs_setxattr` | 1 | 1 | 0 |
| `__wait_on_bit` | 1 | 0 | 0 |
| `__wait_on_bit_lock` | 1 | 0 | 0 |
| `__wait_rcu_gp` | 1 | 0 | 0 |
| `__wake_up_common` | 1 | 0 | 0 |
| `__walk_page_range` | 2 | 2 | 0 |
| `__writeback_single_inode` | 1 | 1 | 0 |
| `__x64_sys_fcntl` | 2 | 0 | 0 |
| `__x64_sys_file_getattr` | 1 | 0 | 0 |
| `__x64_sys_ioctl` | 6 | 0 | 0 |
| `__x64_sys_listns` | 6 | 6 | 0 |
| `__x64_sys_lseek` | 1 | 0 | 0 |
| `__x64_sys_msync` | 1 | 0 | 0 |
| `__x64_sys_restart_syscall` | 1 | 0 | 0 |
| `__x64_sys_sched_rr_get_interval` | 1 | 1 | 0 |
| `__x64_sys_setns` | 2 | 2 | 0 |
| `__x86_pmu_enable_event` | 1 | 1 | 0 |
| `__x86_pmu_enable_event.422` | 1 | 1 | 0 |
| `_perf_event_period` | 1 | 1 | 0 |
| `_store_and_notify` | 1 | 1 | 0 |
| `acpi_apd_create_device` | 1 | 0 | 0 |
| `acpi_bus_attach` | 2 | 2 | 0 |
| `acpi_bus_post_eject` | 1 | 1 | 0 |
| `acpi_check_wakeup_handlers` | 1 | 0 | 0 |
| `acpi_data_node_attr_show` | 1 | 0 | 0 |
| `acpi_dev_for_one_check` | 1 | 0 | 0 |
| `acpi_dev_get_irqresource` | 1 | 0 | 0 |
| `acpi_dev_process_resource` | 1 | 0 | 0 |
| `acpi_device_del_work_fn` | 1 | 0 | 0 |
| `acpi_device_hotplug` | 1 | 1 | 0 |
| `acpi_device_notify` | 4 | 4 | 0 |
| `acpi_device_notify_remove` | 1 | 1 | 0 |
| `acpi_device_probe` | 2 | 0 | 0 |
| `acpi_device_remove` | 1 | 0 | 0 |
| `acpi_ds_call_control_method` | 1 | 0 | 0 |
| `acpi_ds_exec_end_op` | 1 | 0 | 0 |
| `acpi_ds_method_error` | 1 | 0 | 0 |
| `acpi_ec_event_processor` | 1 | 1 | 0 |
| `acpi_ev_address_space_dispatch` | 3 | 3 | 0 |
| `acpi_ev_detach_region` | 1 | 1 | 0 |
| `acpi_ev_detect_gpe` | 2 | 0 | 0 |
| `acpi_ev_fixed_event_detect` | 2 | 0 | 0 |
| `acpi_ev_gpe_dispatch` | 1 | 0 | 0 |
| `acpi_ev_notify_dispatch` | 2 | 2 | 0 |
| `acpi_ev_sci_dispatch` | 1 | 1 | 0 |
| `acpi_ev_walk_gpe_list` | 1 | 0 | 0 |
| `acpi_fwnode_get_name` | 2 | 1 | 0 |
| `acpi_fwnode_get_name_prefix` | 2 | 2 | 0 |
| `acpi_fwnode_graph_parse_endpoint` | 2 | 1 | 0 |
| `acpi_get_data_full` | 1 | 0 | 0 |
| `acpi_graph_get_next_endpoint` | 1 | 1 | 0 |
| `acpi_gsi_to_irq` | 1 | 0 | 0 |
| `acpi_hw_extended_sleep` | 1 | 0 | 0 |
| `acpi_hw_legacy_sleep` | 1 | 0 | 0 |
| `acpi_initialize_tables` | 1 | 1 | 0 |
| `acpi_irq` | 1 | 0 | 0 |
| `acpi_match_madt` | 2 | 1 | 0 |
| `acpi_mipi_init_crs_csi2_swnodes` | 2 | 1 | 0 |
| `acpi_notify_device` | 1 | 0 | 0 |
| `acpi_ns_complex_repairs` | 1 | 1 | 0 |
| `acpi_ns_delete_node` | 1 | 1 | 0 |
| `acpi_ns_get_device_callback` | 1 | 0 | 0 |
| `acpi_ns_init_one_device` | 1 | 0 | 0 |
| `acpi_ns_simple_repair` | 1 | 1 | 0 |
| `acpi_ns_walk_namespace` | 1 | 0 | 0 |
| `acpi_nvs_for_each_region` | 1 | 0 | 0 |
| `acpi_os_enter_sleep` | 1 | 0 | 0 |
| `acpi_os_execute_deferred` | 1 | 0 | 0 |
| `acpi_os_get_root_pointer` | 1 | 1 | 0 |
| `acpi_os_prepare_sleep` | 1 | 0 | 0 |
| `acpi_parse_entries_array` | 2 | 0 | 0 |
| `acpi_pm_resume` | 1 | 0 | 0 |
| `acpi_pm_suspend` | 1 | 0 | 0 |
| `acpi_processor_get_throttling` | 1 | 1 | 0 |
| `acpi_processor_throttling_fn` | 1 | 1 | 0 |
| `acpi_ps_build_named_op` | 1 | 1 | 0 |
| `acpi_ps_complete_final_op` | 1 | 1 | 0 |
| `acpi_ps_complete_op` | 2 | 2 | 0 |
| `acpi_ps_create_op` | 1 | 1 | 0 |
| `acpi_ps_execute_method` | 1 | 0 | 0 |
| `acpi_ps_parse_loop` | 1 | 1 | 0 |
| `acpi_register_gsi` | 1 | 0 | 0 |
| `acpi_scan_check_and_detach` | 1 | 1 | 0 |
| `acpi_scan_match_handler` | 1 | 1 | 0 |
| `acpi_scan_rescan_bus` | 1 | 1 | 0 |
| `acpi_sysfs_init` | 1 | 0 | 0 |
| `acpi_table_parse` | 1 | 0 | 0 |
| `acpi_tb_install_standard_table` | 1 | 0 | 0 |
| `acpi_tb_load_table` | 1 | 0 | 0 |
| `acpi_tb_notify_table` | 1 | 0 | 0 |
| `acpi_tb_unload_table` | 1 | 0 | 0 |
| `acpi_unregister_gsi` | 1 | 0 | 0 |
| `acpi_ut_osi_implementation` | 1 | 0 | 0 |
| `acpi_ut_update_ref_count` | 1 | 1 | 0 |
| `acpi_ut_walk_aml_resources` | 2 | 0 | 0 |
| `acpi_ut_walk_package_tree` | 2 | 0 | 0 |
| `acpi_walk_dep_device_list` | 1 | 0 | 1 |
| `acpi_walk_resource_buffer` | 1 | 0 | 0 |
| `activate_task` | 1 | 1 | 0 |
| `add_softcursor` | 2 | 2 | 0 |
| `add_to_pipe` | 1 | 1 | 0 |
| `alarm_expires_remaining` | 1 | 0 | 0 |
| `alarm_forward_now` | 1 | 0 | 0 |
| `alarm_start` | 1 | 0 | 0 |
| `alarm_start_relative` | 1 | 0 | 0 |
| `alarm_try_to_cancel` | 1 | 0 | 0 |
| `alarmtimer_fired` | 3 | 0 | 0 |
| `alloc_fs_context` | 1 | 0 | 0 |
| `alloc_inode` | 1 | 1 | 0 |
| `alps_flush_packet` | 1 | 0 | 0 |
| `alps_init` | 2 | 2 | 0 |
| `alps_process_byte` | 2 | 2 | 0 |
| `alps_process_packet_ss4_v2` | 2 | 2 | 0 |
| `alps_process_packet_v7` | 1 | 1 | 0 |
| `alps_process_touchpad_packet_v3_v5` | 2 | 2 | 0 |
| `alps_reconnect` | 1 | 1 | 0 |
| `amd_pmu_disable_event` | 1 | 1 | 0 |
| `amd_pmu_test_overflow_topbit` | 1 | 1 | 0 |
| `amd_pmu_v2_enable_event` | 1 | 1 | 0 |
| `amd_pstate_register_driver` | 1 | 0 | 0 |
| `amd_pstate_update_status` | 1 | 0 | 0 |
| `anon_pipe_read` | 2 | 1 | 0 |
| `anon_pipe_write` | 1 | 0 | 0 |
| `apic_free_vector` | 1 | 1 | 0 |
| `apic_intr_mode_init` | 1 | 1 | 0 |
| `apic_read_boot_cpu_id` | 1 | 1 | 0 |
| `apic_send_nmi_to_offline_cpu` | 1 | 1 | 0 |
| `apic_update_irq_cfg` | 2 | 2 | 0 |
| `arch_cpu_idle_dead` | 1 | 1 | 0 |
| `arch_cpuhp_cleanup_dead_cpu` | 1 | 1 | 0 |
| `arch_cpuhp_kick_ap_alive` | 1 | 1 | 0 |
| `arch_cpuhp_sync_state_poll` | 1 | 1 | 0 |
| `arch_ftrace_ops_list_func` | 1 | 0 | 0 |
| `arch_probe_nr_irqs` | 1 | 1 | 0 |
| `arch_ptrace` | 2 | 2 | 0 |
| `arch_stack_walk` | 2 | 0 | 0 |
| `arch_stack_walk_reliable` | 1 | 0 | 0 |
| `arch_stack_walk_user` | 2 | 0 | 0 |
| `arch_uprobe_abort_xol` | 1 | 1 | 0 |
| `arch_uprobe_post_xol` | 1 | 1 | 0 |
| `arch_uprobe_pre_xol` | 1 | 1 | 0 |
| `arch_uprobe_skip_sstep` | 1 | 1 | 0 |
| `async_run_entry_fn` | 1 | 0 | 0 |
| `async_schedule_node_domain` | 1 | 0 | 0 |
| `atkbd_attr_set_helper` | 1 | 0 | 1 |
| `atomic_open` | 1 | 1 | 0 |
| `attach_entity_load_avg` | 1 | 0 | 0 |
| `attribute_container_add_device` | 2 | 1 | 0 |
| `attribute_container_device_trigger` | 3 | 1 | 0 |
| `attribute_container_device_trigger_safe` | 2 | 2 | 0 |
| `attribute_container_remove_device` | 2 | 1 | 0 |
| `autoconfig_read_divisor_id` | 7 | 7 | 0 |
| `auxiliary_bus_probe` | 1 | 0 | 0 |
| `auxiliary_bus_remove` | 1 | 0 | 0 |
| `auxiliary_bus_shutdown` | 1 | 0 | 0 |
| `balance_callbacks` | 1 | 0 | 0 |
| `battery_hook_register` | 1 | 1 | 0 |
| `battery_hook_unregister_unlocked` | 1 | 1 | 0 |
| `bind_store` | 1 | 1 | 0 |
| `bpf_check_cfg` | 1 | 1 | 0 |
| `bpf_convert_ctx_accesses` | 3 | 3 | 0 |
| `bpf_copy_insn_array_uniq` | 1 | 1 | 0 |
| `bpf_dispatcher_nop_func` | 1 | 0 | 0 |
| `bpf_do_misc_fixups` | 5 | 3 | 0 |
| `bpf_ebpfos_component_pointer_result` | 1 | 0 | 0 |
| `bpf_ebpfos_effect_poll` | 1 | 1 | 0 |
| `bpf_ebpfos_effect_tty_emit` | 1 | 1 | 0 |
| `bpf_ebpfos_executor_root_call_impl` | 2 | 0 | 0 |
| `bpf_fd_array_map_lookup_elem` | 1 | 1 | 0 |
| `bpf_fd_array_map_update_elem` | 3 | 3 | 0 |
| `bpf_fd_htab_map_lookup_elem` | 1 | 1 | 0 |
| `bpf_fd_htab_map_update_elem` | 2 | 2 | 0 |
| `bpf_fill_super` | 1 | 1 | 0 |
| `bpf_find_vma` | 1 | 0 | 0 |
| `bpf_for_each_array_elem` | 1 | 0 | 0 |
| `bpf_for_each_hash_elem` | 1 | 0 | 0 |
| `bpf_for_each_map_elem` | 1 | 0 | 0 |
| `bpf_get_call_summary` | 1 | 1 | 0 |
| `bpf_get_helper_proto` | 1 | 1 | 0 |
| `bpf_get_unmapped_area` | 1 | 0 | 0 |
| `bpf_helper_stack_access_bytes` | 1 | 1 | 0 |
| `bpf_insn_prepare_dump` | 1 | 0 | 0 |
| `bpf_iter_get_func_proto` | 1 | 0 | 0 |
| `bpf_iter_link_attach` | 1 | 0 | 0 |
| `bpf_iter_link_fill_link_info` | 1 | 0 | 0 |
| `bpf_iter_link_release` | 1 | 0 | 0 |
| `bpf_iter_link_show_fdinfo` | 1 | 0 | 0 |
| `bpf_iter_run_prog` | 4 | 4 | 0 |
| `bpf_jit_binary_alloc` | 1 | 0 | 0 |
| `bpf_jit_binary_pack_alloc` | 1 | 0 | 0 |
| `bpf_jit_subprogs` | 1 | 0 | 0 |
| `bpf_link_dealloc` | 1 | 1 | 0 |
| `bpf_link_free` | 1 | 1 | 0 |
| `bpf_link_poll` | 1 | 0 | 0 |
| `bpf_link_show_fdinfo` | 1 | 0 | 0 |
| `bpf_local_storage_alloc` | 3 | 3 | 0 |
| `bpf_local_storage_update` | 3 | 3 | 0 |
| `bpf_loop` | 1 | 0 | 0 |
| `bpf_lru_pop_free` | 1 | 1 | 0 |
| `bpf_map_copy_value` | 2 | 2 | 0 |
| `bpf_map_delete_elem` | 1 | 0 | 0 |
| `bpf_map_direct_read` | 1 | 1 | 0 |
| `bpf_map_do_batch` | 4 | 0 | 0 |
| `bpf_map_fd_get_ptr` | 1 | 1 | 0 |
| `bpf_map_free` | 1 | 1 | 0 |
| `bpf_map_lookup_elem` | 1 | 0 | 0 |
| `bpf_map_lookup_percpu_elem` | 1 | 0 | 0 |
| `bpf_map_mmap` | 1 | 0 | 0 |
| `bpf_map_peek_elem` | 1 | 0 | 0 |
| `bpf_map_poll` | 1 | 0 | 0 |
| `bpf_map_pop_elem` | 1 | 0 | 0 |
| `bpf_map_push_elem` | 1 | 0 | 0 |
| `bpf_map_put_with_uref` | 1 | 1 | 0 |
| `bpf_map_release` | 1 | 0 | 0 |
| `bpf_map_show_fdinfo` | 1 | 0 | 0 |
| `bpf_map_update_elem` | 1 | 0 | 0 |
| `bpf_map_update_value` | 3 | 3 | 0 |
| `bpf_obj_free_fields` | 1 | 0 | 0 |
| `bpf_obj_get_info_by_fd` | 2 | 0 | 0 |
| `bpf_obj_pin_user` | 1 | 0 | 1 |
| `bpf_prog_kop_requirements` | 1 | 1 | 0 |
| `bpf_prog_pack_alloc` | 2 | 0 | 0 |
| `bpf_prog_test_run` | 1 | 1 | 0 |
| `bpf_rbtree_add` | 1 | 0 | 0 |
| `bpf_selem_alloc` | 2 | 2 | 0 |
| `bpf_selem_unlink_storage_nolock_misc` | 2 | 2 | 0 |
| `bpf_seq_read` | 10 | 9 | 0 |
| `bpf_struct_ops_desc_init` | 1 | 1 | 0 |
| `bpf_struct_ops_link_create` | 1 | 0 | 0 |
| `bpf_struct_ops_map_delete_elem` | 1 | 0 | 0 |
| `bpf_struct_ops_map_link_dealloc` | 1 | 1 | 0 |
| `bpf_struct_ops_map_link_detach` | 1 | 1 | 0 |
| `bpf_struct_ops_map_link_poll` | 1 | 1 | 0 |
| `bpf_struct_ops_map_link_update` | 1 | 0 | 0 |
| `bpf_struct_ops_map_update_elem` | 3 | 0 | 0 |
| `bpf_task_work_callback` | 1 | 0 | 0 |
| `bpf_throw` | 1 | 0 | 0 |
| `bpf_timer_cb` | 1 | 0 | 0 |
| `bpf_trace_run1` | 2 | 2 | 0 |
| `bpf_trace_run10` | 2 | 2 | 0 |
| `bpf_trace_run11` | 2 | 2 | 0 |
| `bpf_trace_run12` | 2 | 2 | 0 |
| `bpf_trace_run2` | 2 | 2 | 0 |
| `bpf_trace_run3` | 2 | 2 | 0 |
| `bpf_trace_run4` | 2 | 2 | 0 |
| `bpf_trace_run5` | 2 | 2 | 0 |
| `bpf_trace_run6` | 2 | 2 | 0 |
| `bpf_trace_run7` | 2 | 2 | 0 |
| `bpf_trace_run8` | 2 | 2 | 0 |
| `bpf_trace_run9` | 2 | 2 | 0 |
| `bpf_uprobe_multi_link_attach` | 1 | 0 | 0 |
| `bpf_user_ringbuf_drain` | 1 | 0 | 0 |
| `bpf_wq_work` | 1 | 0 | 0 |
| `bprm_execve` | 1 | 0 | 0 |
| `bsearch` | 1 | 0 | 0 |
| `btf_check_all_metas` | 1 | 0 | 0 |
| `btf_datasec_show` | 1 | 1 | 0 |
| `btf_generic_check_kflag_member` | 1 | 1 | 0 |
| `btf_kfunc_is_allowed` | 1 | 0 | 0 |
| `btf_kfunc_is_modify_return` | 1 | 0 | 0 |
| `btf_modifier_check_kflag_member` | 1 | 1 | 0 |
| `btf_modifier_check_member` | 1 | 1 | 0 |
| `btf_modifier_show` | 1 | 1 | 0 |
| `btf_resolve` | 1 | 1 | 0 |
| `btf_show` | 1 | 1 | 0 |
| `btf_struct_resolve` | 2 | 0 | 0 |
| `btf_type_show` | 1 | 1 | 0 |
| `btf_var_show` | 1 | 1 | 0 |
| `buffer_ftrace_now` | 1 | 0 | 0 |
| `build_attr` | 1 | 1 | 0 |
| `build_sched_domains` | 5 | 2 | 0 |
| `bunzip2` | 4 | 0 | 0 |
| `bus_attr_show` | 1 | 0 | 0 |
| `bus_attr_store` | 1 | 0 | 0 |
| `bus_find_device` | 1 | 0 | 0 |
| `bus_find_device_reverse` | 1 | 0 | 0 |
| `bus_for_each_dev` | 1 | 0 | 0 |
| `bus_for_each_drv` | 1 | 0 | 0 |
| `bus_probe_device` | 1 | 0 | 0 |
| `bus_remove_device` | 1 | 0 | 0 |
| `bus_sort_breadthfirst` | 1 | 0 | 0 |
| `calibrate_delay` | 2 | 0 | 0 |
| `call_proc_get_link` | 1 | 0 | 0 |
| `call_timer_fn` | 1 | 0 | 0 |
| `call_usermodehelper_exec` | 2 | 2 | 0 |
| `call_usermodehelper_exec_async` | 1 | 1 | 0 |
| `can_request_irq` | 1 | 1 | 0 |
| `card_probe` | 1 | 1 | 0 |
| `card_remove_first` | 1 | 0 | 0 |
| `card_resume` | 1 | 1 | 0 |
| `card_suspend` | 1 | 1 | 0 |
| `change_clocksource` | 2 | 2 | 0 |
| `check_and_resolve_insns` | 1 | 0 | 0 |
| `check_attach_btf_id` | 1 | 0 | 0 |
| `check_bpf_snprintf_call` | 1 | 0 | 0 |
| `check_ctx_access` | 1 | 1 | 0 |
| `check_helper_call` | 2 | 1 | 0 |
| `check_hw_exists` | 2 | 2 | 0 |
| `check_irq_resend` | 2 | 2 | 0 |
| `check_ptr_to_btf_access` | 1 | 1 | 0 |
| `check_reg_const_str` | 1 | 0 | 0 |
| `check_timer` | 9 | 9 | 0 |
| `chrdev_open` | 1 | 1 | 0 |
| `class_attr_show` | 1 | 0 | 0 |
| `class_attr_store` | 1 | 0 | 0 |
| `class_find_device` | 1 | 0 | 0 |
| `class_for_each_device` | 1 | 0 | 0 |
| `class_interface_register` | 1 | 1 | 0 |
| `class_interface_unregister` | 1 | 1 | 0 |
| `class_release` | 1 | 0 | 0 |
| `clear_event_triggers` | 1 | 1 | 0 |
| `clockevents_exchange_device` | 1 | 1 | 0 |
| `clockevents_program_event` | 3 | 3 | 0 |
| `clockevents_program_min_delta` | 1 | 1 | 0 |
| `clockevents_resume` | 1 | 0 | 0 |
| `clockevents_shutdown` | 1 | 1 | 0 |
| `clockevents_suspend` | 1 | 0 | 0 |
| `clockevents_switch_state` | 1 | 1 | 0 |
| `clockevents_tick_resume` | 1 | 1 | 0 |
| `clocksource_resume` | 1 | 0 | 0 |
| `clocksource_start_suspend_timing` | 2 | 1 | 0 |
| `clocksource_stop_suspend_timing` | 2 | 2 | 0 |
| `clocksource_suspend` | 1 | 0 | 0 |
| `clocksource_watchdog` | 4 | 2 | 0 |
| `close_pdeo` | 1 | 1 | 0 |
| `commit_echoes` | 1 | 1 | 0 |
| `compat_vma_mmap` | 1 | 1 | 0 |
| `complement_pos` | 4 | 4 | 0 |
| `complete_walk` | 1 | 1 | 0 |
| `component_bind_all` | 1 | 1 | 0 |
| `component_unbind` | 1 | 1 | 0 |
| `con_font_op` | 3 | 3 | 0 |
| `con_init` | 2 | 2 | 0 |
| `con_scroll` | 1 | 1 | 0 |
| `con_set_cmap` | 1 | 1 | 0 |
| `console_call_setup` | 1 | 1 | 0 |
| `console_callback` | 1 | 1 | 0 |
| `console_device` | 1 | 1 | 0 |
| `console_flush_all` | 1 | 1 | 0 |
| `console_init` | 1 | 0 | 0 |
| `console_unblank` | 1 | 1 | 0 |
| `container_offline` | 1 | 0 | 0 |
| `copy_splice_read` | 1 | 1 | 0 |
| `copy_vma` | 2 | 2 | 0 |
| `core_guest_get_msrs` | 1 | 1 | 0 |
| `cpu_stopper_thread` | 1 | 0 | 0 |
| `cpufreq_driver_adjust_perf` | 1 | 1 | 0 |
| `cpufreq_driver_fast_switch` | 1 | 1 | 0 |
| `cpufreq_init_governor` | 1 | 1 | 0 |
| `cpufreq_online` | 8 | 8 | 0 |
| `cpufreq_quick_get` | 1 | 1 | 0 |
| `cpufreq_remove_dev` | 1 | 1 | 0 |
| `cpufreq_resume` | 1 | 1 | 0 |
| `cpufreq_set_policy` | 7 | 7 | 0 |
| `cpufreq_start_governor` | 2 | 2 | 0 |
| `cpufreq_stop_governor` | 1 | 1 | 0 |
| `cpufreq_suspend` | 2 | 2 | 0 |
| `cpufreq_update_limits` | 1 | 1 | 0 |
| `cpufreq_verify_current_freq` | 1 | 1 | 0 |
| `cpuhp_invoke_callback` | 4 | 0 | 0 |
| `cpuhp_kick_ap_alive` | 1 | 1 | 0 |
| `cpuhp_wait_for_sync_state` | 1 | 1 | 0 |
| `cpuidle_disable_device` | 1 | 1 | 0 |
| `cpuidle_enable_device` | 1 | 1 | 0 |
| `cpuidle_enter_state` | 1 | 1 | 0 |
| `cpuidle_play_dead` | 1 | 0 | 0 |
| `cpuidle_reflect` | 1 | 1 | 0 |
| `cpuidle_select` | 1 | 1 | 0 |
| `cpuidle_show` | 1 | 0 | 0 |
| `cpuidle_state_show` | 1 | 0 | 0 |
| `cpuidle_state_store` | 1 | 0 | 0 |
| `cpuidle_store` | 1 | 0 | 0 |
| `cpupri_find_fitness` | 1 | 0 | 0 |
| `crash_nmi_callback` | 2 | 1 | 0 |
| `crash_smp_send_stop` | 1 | 1 | 0 |
| `create_dyn_event` | 1 | 1 | 0 |
| `csi_ECMA` | 1 | 1 | 0 |
| `csi_J` | 1 | 1 | 0 |
| `ctx_resched` | 4 | 4 | 0 |
| `cur_state_show` | 1 | 1 | 0 |
| `cur_state_store` | 1 | 1 | 0 |
| `d_hash_and_lookup` | 1 | 1 | 0 |
| `d_path` | 1 | 1 | 0 |
| `d_same_name` | 1 | 1 | 0 |
| `d_walk` | 2 | 0 | 2 |
| `dcache_readdir` | 3 | 3 | 0 |
| `deactivate_locked_super` | 1 | 1 | 0 |
| `deactivate_task` | 1 | 1 | 0 |
| `decompress_single` | 2 | 0 | 0 |
| `default_acpi_madt_oem_check` | 1 | 1 | 0 |
| `default_do_nmi` | 1 | 1 | 0 |
| `default_serial_dl_read` | 2 | 2 | 0 |
| `default_serial_dl_write` | 2 | 2 | 0 |
| `delay_halt` | 1 | 0 | 0 |
| `dentry_unlink_inode` | 1 | 1 | 0 |
| `dequeue_dl_entity` | 1 | 0 | 0 |
| `dequeue_entities` | 2 | 0 | 0 |
| `dequeue_task` | 1 | 1 | 0 |
| `destroy_inode` | 1 | 1 | 0 |
| `detach_entity_load_avg` | 1 | 0 | 0 |
| `detach_task` | 1 | 1 | 0 |
| `determine_cpu_tsc_frequencies` | 2 | 2 | 0 |
| `dev_attr_show` | 1 | 0 | 0 |
| `dev_attr_store` | 1 | 0 | 0 |
| `dev_uevent` | 3 | 1 | 0 |
| `device_add` | 1 | 0 | 0 |
| `device_del` | 1 | 0 | 0 |
| `device_dma_supported` | 1 | 1 | 0 |
| `device_find_child` | 1 | 0 | 0 |
| `device_for_each_child` | 1 | 0 | 0 |
| `device_for_each_child_reverse` | 1 | 0 | 0 |
| `device_for_each_child_reverse_from` | 1 | 0 | 0 |
| `device_get_devnode` | 2 | 2 | 0 |
| `device_get_dma_attr` | 1 | 1 | 0 |
| `device_get_match_data` | 1 | 1 | 0 |
| `device_get_named_child_node` | 1 | 1 | 0 |
| `device_get_ownership` | 1 | 0 | 0 |
| `device_links_flush_sync_list` | 2 | 0 | 0 |
| `device_namespace` | 1 | 0 | 0 |
| `device_offline` | 1 | 1 | 0 |
| `device_online` | 1 | 1 | 0 |
| `device_release` | 1 | 1 | 0 |
| `device_release_driver_internal` | 1 | 1 | 0 |
| `device_remove` | 2 | 2 | 0 |
| `device_shutdown` | 2 | 0 | 0 |
| `device_unbind_cleanup` | 2 | 2 | 0 |
| `devkmsg_poll` | 1 | 1 | 0 |
| `devm_action_release` | 1 | 0 | 0 |
| `devm_component_match_release` | 1 | 0 | 0 |
| `devm_device_add_group` | 1 | 0 | 0 |
| `devm_free_irq` | 1 | 0 | 0 |
| `devm_free_pages` | 1 | 0 | 0 |
| `devm_input_allocate_device` | 1 | 0 | 0 |
| `devm_ioport_map` | 1 | 0 | 0 |
| `devm_ioport_unmap` | 1 | 0 | 0 |
| `devm_iounmap` | 1 | 0 | 0 |
| `devm_irq_domain_instantiate` | 1 | 0 | 0 |
| `devm_kasprintf_strarray` | 1 | 0 | 0 |
| `devm_kfree` | 1 | 0 | 0 |
| `devm_krealloc` | 2 | 2 | 0 |
| `devm_mbox_controller_register` | 1 | 0 | 0 |
| `devm_memremap` | 1 | 0 | 0 |
| `devm_memunmap` | 1 | 0 | 0 |
| `devm_platform_get_irqs_affinity` | 1 | 0 | 0 |
| `devm_platform_profile_register` | 1 | 0 | 0 |
| `devm_power_supply_get_by_reference` | 1 | 0 | 0 |
| `devm_power_supply_register` | 1 | 0 | 0 |
| `devm_register_reboot_notifier` | 1 | 0 | 0 |
| `devm_release_action` | 1 | 1 | 0 |
| `devm_release_resource` | 1 | 0 | 0 |
| `devm_request_any_context_irq` | 1 | 0 | 0 |
| `devm_request_resource` | 1 | 0 | 0 |
| `devm_request_threaded_irq` | 1 | 0 | 0 |
| `devm_thermal_of_cooling_device_register` | 1 | 0 | 0 |
| `devres_destroy` | 1 | 0 | 0 |
| `devres_for_each_res` | 2 | 0 | 0 |
| `devres_free` | 1 | 0 | 0 |
| `devres_get` | 1 | 0 | 0 |
| `devres_release` | 2 | 0 | 0 |
| `direct_file_splice_eof` | 1 | 0 | 0 |
| `direct_splice_actor` | 1 | 0 | 0 |
| `disable_local_APIC` | 1 | 1 | 0 |
| `disable_percpu_irq` | 2 | 2 | 0 |
| `dl_rq_change_utilization` | 1 | 0 | 0 |
| `dl_server_start` | 1 | 1 | 0 |
| `dl_task_offline_migration` | 2 | 0 | 0 |
| `dl_task_timer` | 1 | 1 | 0 |
| `dmam_alloc_attrs` | 1 | 0 | 0 |
| `dmam_free_coherent` | 1 | 0 | 0 |
| `dmam_pool_create` | 1 | 0 | 0 |
| `dmam_pool_destroy` | 1 | 0 | 0 |
| `do_attribute_container_device_trigger_safe` | 3 | 0 | 0 |
| `do_blank_screen` | 6 | 5 | 0 |
| `do_con_write` | 6 | 6 | 0 |
| `do_dentry_open` | 1 | 0 | 0 |
| `do_early_param` | 1 | 1 | 0 |
| `do_emergency_remount_callback` | 1 | 1 | 0 |
| `do_idle` | 3 | 3 | 0 |
| `do_iter_readv_writev` | 1 | 0 | 0 |
| `do_jit` | 2 | 2 | 0 |
| `do_loop_readv_writev` | 2 | 2 | 0 |
| `do_mprotect_pkey` | 1 | 0 | 0 |
| `do_new_mount` | 1 | 1 | 0 |
| `do_one_initcall` | 1 | 0 | 0 |
| `do_output_char` | 4 | 4 | 0 |
| `do_page_mkwrite` | 1 | 1 | 0 |
| `do_proc_dointvec` | 2 | 0 | 0 |
| `do_proc_douintvec` | 2 | 0 | 0 |
| `do_sched_yield` | 1 | 1 | 0 |
| `do_select` | 1 | 0 | 0 |
| `do_set_cpus_allowed` | 1 | 1 | 0 |
| `do_splice` | 2 | 2 | 0 |
| `do_splice_read` | 1 | 1 | 0 |
| `do_swap` | 2 | 0 | 0 |
| `do_sys_poll` | 1 | 0 | 0 |
| `do_take_over_console` | 4 | 4 | 0 |
| `do_tee` | 1 | 1 | 0 |
| `do_unblank_screen` | 3 | 2 | 0 |
| `do_update_region` | 2 | 2 | 0 |
| `do_writepages` | 1 | 1 | 0 |
| `dr_node_release` | 1 | 0 | 0 |
| `driver_find_device` | 1 | 0 | 0 |
| `driver_for_each_device` | 1 | 0 | 0 |
| `drop_links` | 1 | 0 | 0 |
| `drv_attr_show` | 1 | 0 | 0 |
| `drv_attr_store` | 1 | 0 | 0 |
| `drvctl_store` | 1 | 0 | 0 |
| `dup_mmap` | 1 | 1 | 0 |
| `dyn_event_create` | 1 | 1 | 0 |
| `dyn_event_release` | 2 | 1 | 0 |
| `dyn_event_seq_show` | 1 | 0 | 0 |
| `dyn_events_release_all` | 2 | 2 | 0 |
| `dynevent_arg_add` | 1 | 0 | 0 |
| `dynevent_arg_pair_add` | 1 | 0 | 0 |
| `dynevent_create` | 1 | 1 | 0 |
| `e820__memory_setup` | 1 | 1 | 0 |
| `early_acpi_boot_init` | 1 | 1 | 0 |
| `early_identify_cpu` | 2 | 2 | 0 |
| `ebpfos_component_call_slot` | 2 | 2 | 0 |
| `ebpfos_component_call_slot64` | 2 | 2 | 0 |
| `ebpfos_component_call_slot_rcu` | 2 | 2 | 0 |
| `ebpfos_component_context_call` | 1 | 0 | 0 |
| `ebpfos_effect_poll` | 1 | 1 | 0 |
| `ebpfos_fops_route_attach_flags` | 1 | 0 | 0 |
| `ebpfos_fops_route_call` | 2 | 0 | 0 |
| `ebpfos_fops_route_iter` | 2 | 0 | 0 |
| `ebpfos_fops_route_llseek` | 2 | 0 | 0 |
| `ebpfos_fops_route_poll` | 2 | 0 | 0 |
| `ebpfos_fops_route_read` | 2 | 0 | 0 |
| `ebpfos_fops_route_release` | 1 | 0 | 0 |
| `ebpfos_fops_route_write` | 2 | 0 | 0 |
| `ebpfos_function_route_call` | 7 | 5 | 0 |
| `ebpfos_function_route_call_field` | 7 | 5 | 0 |
| `ebpfos_function_route_call_inout` | 7 | 5 | 0 |
| `ebpfos_function_route_call_writeback` | 7 | 5 | 0 |
| `ebpfos_irq_route_call_slot` | 6 | 4 | 0 |
| `ebpfos_native_call` | 2 | 2 | 0 |
| `ebpfos_restricted_completion` | 4 | 2 | 0 |
| `ebpfos_restricted_irq_event` | 3 | 0 | 0 |
| `ebpfos_restricted_irq_wake` | 3 | 2 | 0 |
| `ebpfos_restricted_pm_work` | 3 | 2 | 0 |
| `ebpfos_restricted_work` | 3 | 2 | 0 |
| `ebpfos_step_pointer_clear` | 1 | 0 | 0 |
| `ebpfos_step_result_reset` | 1 | 0 | 0 |
| `emergency_restart` | 1 | 1 | 0 |
| `empty_dir_readdir` | 2 | 2 | 0 |
| `enable_irq` | 1 | 1 | 0 |
| `enable_percpu_irq` | 2 | 2 | 0 |
| `enqueue_dl_entity` | 1 | 0 | 0 |
| `enqueue_task` | 1 | 1 | 0 |
| `enqueue_task_fair` | 4 | 0 | 0 |
| `enqueue_top_rt_rq` | 1 | 0 | 0 |
| `erase_effect` | 2 | 2 | 0 |
| `event_define_fields` | 3 | 2 | 0 |
| `event_enable_register_trigger` | 1 | 1 | 0 |
| `event_enable_trigger_parse` | 4 | 4 | 0 |
| `event_enable_unregister_trigger` | 1 | 1 | 0 |
| `event_function.11313` | 1 | 1 | 0 |
| `event_function_call` | 1 | 0 | 1 |
| `event_init` | 1 | 1 | 0 |
| `event_sched_in` | 3 | 3 | 0 |
| `event_sched_out` | 3 | 3 | 0 |
| `event_trigger_open` | 1 | 1 | 0 |
| `event_trigger_parse` | 4 | 4 | 0 |
| `event_trigger_register` | 1 | 1 | 0 |
| `event_trigger_reset_filter` | 1 | 1 | 0 |
| `event_trigger_set_filter` | 1 | 1 | 0 |
| `event_trigger_unregister` | 1 | 1 | 0 |
| `event_triggers_call` | 4 | 4 | 0 |
| `event_triggers_post_call` | 2 | 2 | 0 |
| `eventfs_create_dir` | 1 | 0 | 0 |
| `eventfs_create_events_dir` | 1 | 0 | 0 |
| `eventfs_d_release` | 1 | 0 | 0 |
| `eventfs_iterate` | 5 | 4 | 0 |
| `eventfs_remove_rec` | 1 | 0 | 0 |
| `eventfs_root_lookup` | 1 | 0 | 0 |
| `events_sysfs_show` | 2 | 2 | 0 |
| `evict` | 1 | 1 | 0 |
| `execute_in_process_context` | 1 | 0 | 0 |
| `execute_with_initialized_rng` | 1 | 1 | 0 |
| `f_next` | 1 | 1 | 0 |
| `fast_dput` | 1 | 1 | 0 |
| `faux_probe` | 2 | 0 | 0 |
| `faux_remove` | 1 | 0 | 0 |
| `fgraph_pid_func` | 1 | 1 | 0 |
| `file_tty_write` | 1 | 1 | 0 |
| `file_update_time_flags` | 1 | 1 | 0 |
| `filemap_free_folio` | 1 | 1 | 0 |
| `filemap_get_pages` | 1 | 1 | 0 |
| `filemap_read_folio` | 1 | 0 | 0 |
| `filemap_release_folio` | 1 | 0 | 0 |
| `filename_symlinkat` | 1 | 0 | 0 |
| `filesystems_freeze_callback` | 1 | 1 | 0 |
| `filesystems_thaw_callback` | 1 | 1 | 0 |
| `filp_flush` | 1 | 1 | 0 |
| `filter_chain` | 1 | 0 | 0 |
| `filter_match_preds` | 6 | 6 | 0 |
| `find_dr` | 1 | 0 | 0 |
| `find_inode` | 1 | 0 | 0 |
| `find_inode_nowait` | 1 | 0 | 0 |
| `find_inode_rcu` | 1 | 0 | 0 |
| `finish_clean_context` | 1 | 1 | 0 |
| `finish_dput` | 1 | 1 | 0 |
| `finish_task_switch` | 2 | 1 | 0 |
| `fixup_irqs` | 1 | 1 | 0 |
| `flush_buffer` | 1 | 0 | 0 |
| `flush_to_ldisc` | 2 | 1 | 0 |
| `folio_batch_move_lru` | 1 | 0 | 1 |
| `folio_invalidate` | 1 | 0 | 0 |
| `folio_mark_dirty` | 1 | 0 | 0 |
| `folio_unmap_invalidate` | 2 | 2 | 0 |
| `for_each_kernel_tracepoint` | 1 | 0 | 0 |
| `for_each_thermal_cooling_device` | 1 | 0 | 0 |
| `for_each_thermal_governor` | 1 | 0 | 0 |
| `for_each_thermal_trip` | 1 | 0 | 0 |
| `for_each_thermal_zone` | 1 | 0 | 0 |
| `free_all` | 1 | 1 | 0 |
| `free_ftrace_func_mapper` | 1 | 0 | 0 |
| `free_htab_elem` | 1 | 1 | 0 |
| `free_irq` | 6 | 6 | 0 |
| `free_mem_alloc_no_barrier` | 1 | 1 | 0 |
| `free_nmi` | 1 | 1 | 0 |
| `free_percpu_irq` | 2 | 2 | 0 |
| `free_pipe_info` | 1 | 1 | 0 |
| `freeze_super` | 1 | 1 | 0 |
| `fserror_worker` | 1 | 0 | 0 |
| `ftrace_exports` | 1 | 1 | 0 |
| `ftrace_ops_assist_func` | 1 | 1 | 0 |
| `ftrace_pid_func` | 1 | 1 | 0 |
| `ftrace_process_regex` | 1 | 0 | 0 |
| `ftrace_return_to_handler` | 1 | 1 | 0 |
| `function_graph_enter_regs` | 1 | 0 | 0 |
| `function_no_repeats_trace_call` | 1 | 1 | 0 |
| `function_stack_no_repeats_trace_call` | 1 | 1 | 0 |
| `function_trace_probe_call` | 1 | 0 | 0 |
| `futex_requeue` | 1 | 0 | 0 |
| `futex_wake` | 1 | 0 | 0 |
| `futex_wake_op` | 2 | 0 | 0 |
| `fw_devlink_create_devlink` | 2 | 1 | 0 |
| `fw_devlink_parse_fwtree` | 1 | 1 | 0 |
| `fw_devlink_refresh_fwnode` | 2 | 1 | 0 |
| `fwnode_count_parents` | 1 | 1 | 0 |
| `fwnode_devcon_matches` | 2 | 0 | 0 |
| `fwnode_device_is_available` | 1 | 1 | 0 |
| `fwnode_full_name_string` | 3 | 0 | 0 |
| `fwnode_get_name` | 1 | 1 | 0 |
| `fwnode_get_name_prefix` | 1 | 1 | 0 |
| `fwnode_get_named_child_node` | 1 | 1 | 0 |
| `fwnode_get_next_available_child_node` | 1 | 1 | 0 |
| `fwnode_get_next_child_node` | 2 | 2 | 0 |
| `fwnode_get_next_parent` | 2 | 1 | 0 |
| `fwnode_get_next_parent_dev` | 2 | 1 | 0 |
| `fwnode_get_nth_parent` | 2 | 2 | 0 |
| `fwnode_get_parent` | 1 | 1 | 0 |
| `fwnode_graph_devcon_matches` | 5 | 3 | 0 |
| `fwnode_graph_get_endpoint_by_id` | 4 | 0 | 0 |
| `fwnode_graph_get_next_endpoint` | 2 | 0 | 0 |
| `fwnode_graph_get_port_parent` | 3 | 1 | 0 |
| `fwnode_graph_get_remote_endpoint` | 1 | 1 | 0 |
| `fwnode_graph_get_remote_port` | 1 | 1 | 0 |
| `fwnode_graph_get_remote_port_parent` | 2 | 1 | 0 |
| `fwnode_graph_parse_endpoint` | 1 | 1 | 0 |
| `fwnode_graph_remote_available` | 2 | 1 | 0 |
| `fwnode_handle_get` | 1 | 1 | 0 |
| `fwnode_iomap` | 1 | 1 | 0 |
| `fwnode_irq_get` | 1 | 1 | 0 |
| `fwnode_irq_get_byname` | 1 | 1 | 0 |
| `fwnode_is_ancestor_of` | 2 | 2 | 0 |
| `fwnode_name_eq` | 1 | 1 | 0 |
| `fwnode_property_get_reference_args` | 2 | 2 | 0 |
| `fwnode_property_present` | 2 | 2 | 0 |
| `fwnode_property_read_bool` | 2 | 2 | 0 |
| `fwnode_property_read_int_array` | 2 | 2 | 0 |
| `fwnode_property_read_string_array` | 2 | 2 | 0 |
| `fwnode_string` | 1 | 1 | 0 |
| `generic_exec_single` | 1 | 1 | 0 |
| `generic_fh_to_dentry` | 1 | 0 | 0 |
| `generic_fh_to_parent` | 1 | 0 | 0 |
| `generic_file_direct_write` | 1 | 1 | 0 |
| `generic_file_read_iter` | 1 | 1 | 0 |
| `generic_handle_demux_domain_irq` | 2 | 2 | 0 |
| `generic_handle_domain_irq` | 1 | 1 | 0 |
| `generic_handle_domain_irq_safe` | 1 | 1 | 0 |
| `generic_handle_domain_nmi` | 1 | 1 | 0 |
| `generic_handle_irq` | 1 | 1 | 0 |
| `generic_handle_irq_safe` | 1 | 1 | 0 |
| `generic_listxattr` | 1 | 1 | 0 |
| `generic_map_delete_batch` | 1 | 1 | 0 |
| `generic_map_lookup_batch` | 1 | 1 | 0 |
| `generic_perform_write` | 2 | 2 | 0 |
| `generic_shutdown_super` | 1 | 1 | 0 |
| `get_bits` | 1 | 1 | 0 |
| `get_class_profile` | 1 | 1 | 0 |
| `get_data_src` | 1 | 1 | 0 |
| `get_device_system_crosststamp` | 2 | 1 | 0 |
| `get_tz_trend` | 1 | 1 | 0 |
| `get_vma_name` | 1 | 1 | 0 |
| `getkeycode_helper` | 1 | 1 | 0 |
| `governor_show` | 1 | 0 | 0 |
| `governor_store` | 1 | 0 | 0 |
| `handle_edge_irq` | 6 | 6 | 0 |
| `handle_fasteoi_irq` | 8 | 8 | 0 |
| `handle_fasteoi_nmi` | 2 | 2 | 0 |
| `handle_irq_desc` | 1 | 1 | 0 |
| `handle_level_irq` | 4 | 4 | 0 |
| `handle_mm_fault` | 2 | 0 | 0 |
| `handle_nested_irq` | 1 | 1 | 0 |
| `handle_percpu_devid_irq` | 4 | 3 | 0 |
| `handle_percpu_irq` | 2 | 2 | 0 |
| `handle_softirqs` | 1 | 0 | 0 |
| `handle_zstd_error` | 1 | 0 | 0 |
| `handler_chain` | 1 | 0 | 0 |
| `hid_add_device` | 1 | 1 | 0 |
| `hid_connect` | 2 | 2 | 0 |
| `hid_device_probe` | 2 | 0 | 0 |
| `hid_device_remove` | 1 | 1 | 0 |
| `hid_disconnect` | 1 | 1 | 0 |
| `hid_hw_close` | 2 | 2 | 0 |
| `hid_hw_open` | 2 | 2 | 0 |
| `hid_hw_output_report` | 1 | 1 | 0 |
| `hid_hw_raw_request` | 1 | 1 | 0 |
| `hid_hw_request` | 1 | 1 | 0 |
| `hid_hw_start` | 2 | 2 | 0 |
| `hid_hw_stop` | 1 | 1 | 0 |
| `hid_open_report` | 2 | 1 | 0 |
| `hid_process_event` | 2 | 2 | 0 |
| `hid_report_raw_event` | 2 | 2 | 0 |
| `hid_set_group` | 1 | 0 | 0 |
| `hide_cursor` | 3 | 3 | 0 |
| `hidinput_configure_usage` | 2 | 2 | 0 |
| `hidinput_connect` | 2 | 2 | 0 |
| `hidinput_led_worker` | 3 | 3 | 0 |
| `htab_map_update_elem_in_place` | 1 | 1 | 0 |
| `htab_of_map_free` | 1 | 1 | 0 |
| `hw_failure_emergency_action_func` | 1 | 1 | 0 |
| `i8042_handle_data` | 1 | 0 | 0 |
| `i8042_probe` | 1 | 0 | 1 |
| `i_callback` | 1 | 0 | 0 |
| `ident_p4d_init` | 1 | 1 | 0 |
| `ident_pud_init` | 1 | 1 | 0 |
| `identify_boot_cpu` | 1 | 1 | 0 |
| `identify_cpu` | 2 | 2 | 0 |
| `idr_for_each` | 1 | 0 | 0 |
| `ignore_event` | 1 | 1 | 0 |
| `inactive_task_timer` | 2 | 0 | 0 |
| `inhibited_store` | 3 | 0 | 0 |
| `init_IRQ` | 1 | 1 | 0 |
| `init_ISA_irqs` | 1 | 1 | 0 |
| `init_acpi_pm_clocksource` | 2 | 2 | 0 |
| `init_hw_perf_events` | 1 | 0 | 0 |
| `init_hybrid_pmu` | 1 | 1 | 0 |
| `init_mem_mapping` | 1 | 1 | 0 |
| `init_pod_type` | 1 | 0 | 1 |
| `inode_insert5` | 1 | 0 | 0 |
| `inode_permission` | 1 | 1 | 0 |
| `input_attach_handler` | 2 | 2 | 0 |
| `input_close_device` | 1 | 1 | 0 |
| `input_dev_poller_start` | 1 | 1 | 0 |
| `input_dev_poller_work` | 1 | 0 | 0 |
| `input_dev_toggle` | 4 | 4 | 0 |
| `input_event_dispose` | 1 | 1 | 0 |
| `input_ff_destroy` | 1 | 1 | 0 |
| `input_ff_event` | 3 | 3 | 0 |
| `input_ff_upload` | 1 | 1 | 0 |
| `input_flush_device` | 1 | 1 | 0 |
| `input_free_device` | 1 | 0 | 0 |
| `input_get_keycode` | 1 | 1 | 0 |
| `input_handle_events_default` | 1 | 1 | 0 |
| `input_handle_events_filter` | 1 | 1 | 0 |
| `input_handler_for_each_handle` | 1 | 0 | 0 |
| `input_open_device` | 2 | 2 | 0 |
| `input_pass_values` | 2 | 1 | 0 |
| `input_proc_devices_poll` | 1 | 1 | 0 |
| `input_register_device` | 1 | 0 | 0 |
| `input_register_handle` | 1 | 1 | 0 |
| `input_set_keycode` | 1 | 1 | 0 |
| `input_unregister_device` | 1 | 0 | 0 |
| `input_unregister_handler` | 1 | 1 | 0 |
| `insert_stat` | 1 | 0 | 0 |
| `intel_cpufreq_update_pstate` | 2 | 0 | 0 |
| `intel_get_event_constraints` | 1 | 1 | 0 |
| `intel_pmu_bts_config` | 1 | 1 | 0 |
| `intel_pmu_check_period` | 1 | 1 | 0 |
| `intel_pmu_config_acr` | 1 | 1 | 0 |
| `intel_pmu_disable_event` | 1 | 1 | 0 |
| `intel_pmu_disable_event_ext` | 1 | 1 | 0 |
| `intel_pmu_enable_event_ext` | 1 | 1 | 0 |
| `intel_pmu_handle_irq` | 3 | 3 | 0 |
| `intel_pmu_hw_config` | 3 | 3 | 0 |
| `intel_pmu_lbr_read` | 1 | 1 | 0 |
| `intel_pmu_lbr_reset` | 1 | 1 | 0 |
| `intel_pmu_lbr_sched_task` | 2 | 2 | 0 |
| `intel_pstate_msrs_not_valid` | 3 | 0 | 0 |
| `intel_pstate_set_pstate` | 1 | 0 | 0 |
| `intel_pstate_update_util` | 1 | 0 | 0 |
| `intel_thermal_interrupt` | 5 | 0 | 0 |
| `internal_create_group` | 6 | 4 | 0 |
| `invert_screen` | 1 | 1 | 0 |
| `io_apic_level_ack_pending` | 1 | 1 | 0 |
| `ioapic_irq_get_chip_state` | 2 | 2 | 0 |
| `ioapic_read_entry` | 2 | 2 | 0 |
| `ioapic_resume` | 1 | 1 | 0 |
| `ioapic_set_affinity` | 1 | 1 | 0 |
| `ioctl_fsgetxattr` | 1 | 0 | 0 |
| `ioctl_getflags` | 1 | 0 | 0 |
| `iput` | 1 | 1 | 0 |
| `irq_affinity_notify` | 2 | 0 | 0 |
| `irq_affinity_schedule_notify_work` | 1 | 1 | 0 |
| `irq_chip_ack_parent` | 1 | 1 | 0 |
| `irq_chip_compose_msi_msg` | 1 | 1 | 0 |
| `irq_chip_disable_parent` | 1 | 1 | 0 |
| `irq_chip_enable_parent` | 1 | 1 | 0 |
| `irq_chip_eoi_parent` | 1 | 1 | 0 |
| `irq_chip_get_parent_state` | 1 | 1 | 0 |
| `irq_chip_mask_ack_parent` | 1 | 1 | 0 |
| `irq_chip_mask_parent` | 1 | 1 | 0 |
| `irq_chip_pre_redirect_parent` | 1 | 1 | 0 |
| `irq_chip_release_resources_parent` | 1 | 1 | 0 |
| `irq_chip_request_resources_parent` | 1 | 1 | 0 |
| `irq_chip_retrigger_hierarchy` | 1 | 1 | 0 |
| `irq_chip_set_affinity_parent` | 1 | 1 | 0 |
| `irq_chip_set_parent_state` | 1 | 1 | 0 |
| `irq_chip_set_type_parent` | 1 | 1 | 0 |
| `irq_chip_set_vcpu_affinity_parent` | 1 | 1 | 0 |
| `irq_chip_set_wake_parent` | 1 | 1 | 0 |
| `irq_chip_shutdown_parent` | 1 | 1 | 0 |
| `irq_chip_startup_parent` | 2 | 2 | 0 |
| `irq_chip_unmask_parent` | 1 | 1 | 0 |
| `irq_create_affinity_masks` | 1 | 1 | 0 |
| `irq_create_fwspec_mapping` | 2 | 2 | 0 |
| `irq_dispose_mapping` | 1 | 1 | 0 |
| `irq_do_set_affinity` | 2 | 2 | 0 |
| `irq_domain_alloc_irqs_locked` | 1 | 1 | 0 |
| `irq_domain_alloc_irqs_parent` | 1 | 1 | 0 |
| `irq_domain_associate_locked` | 1 | 1 | 0 |
| `irq_domain_deactivate_irq` | 1 | 1 | 0 |
| `irq_domain_free` | 1 | 0 | 0 |
| `irq_domain_free_irqs_hierarchy` | 1 | 1 | 0 |
| `irq_domain_push_irq` | 1 | 1 | 0 |
| `irq_domain_remove` | 1 | 1 | 0 |
| `irq_enable` | 1 | 1 | 0 |
| `irq_finalize_oneshot` | 3 | 3 | 0 |
| `irq_find_matching_fwspec` | 2 | 2 | 0 |
| `irq_force_complete_move` | 1 | 1 | 0 |
| `irq_get_irqchip_state` | 2 | 2 | 0 |
| `irq_migrate_all_off_this_cpu` | 3 | 3 | 0 |
| `irq_percpu_disable` | 1 | 1 | 0 |
| `irq_percpu_enable` | 1 | 1 | 0 |
| `irq_percpu_is_enabled` | 1 | 1 | 0 |
| `irq_populate_fwspec_info` | 1 | 1 | 0 |
| `irq_redirect_work` | 1 | 0 | 0 |
| `irq_set_affinity_notifier` | 2 | 2 | 0 |
| `irq_set_chained_handler_and_data` | 1 | 1 | 0 |
| `irq_set_irq_type` | 1 | 1 | 0 |
| `irq_set_irq_wake` | 1 | 1 | 0 |
| `irq_set_irqchip_state` | 2 | 2 | 0 |
| `irq_set_msi_desc_off` | 1 | 1 | 0 |
| `irq_set_vcpu_affinity` | 1 | 1 | 0 |
| `irq_shutdown` | 1 | 1 | 0 |
| `irq_thread` | 1 | 0 | 1 |
| `irq_thread_fn` | 1 | 1 | 0 |
| `irq_work_single` | 1 | 0 | 0 |
| `is_visible` | 1 | 1 | 0 |
| `isig` | 1 | 1 | 0 |
| `iter_file_splice_write` | 3 | 2 | 0 |
| `iter_release` | 1 | 0 | 0 |
| `iterate_dir` | 1 | 1 | 0 |
| `iterate_fd` | 1 | 0 | 0 |
| `iterate_supers_type` | 1 | 0 | 0 |
| `k_spec` | 1 | 0 | 0 |
| `kallsyms_on_each_match_symbol` | 1 | 0 | 0 |
| `kallsyms_on_each_symbol` | 1 | 0 | 0 |
| `kbd_event` | 2 | 1 | 0 |
| `kern_sys_bpf` | 2 | 2 | 0 |
| `kernel_halt` | 1 | 1 | 0 |
| `kernel_ident_mapping_free` | 5 | 5 | 0 |
| `kernel_ident_mapping_init` | 1 | 1 | 0 |
| `kernel_init_freeable` | 1 | 1 | 0 |
| `kernel_power_off` | 1 | 1 | 0 |
| `kernel_restart` | 2 | 2 | 0 |
| `kernfs_drain_open_files` | 1 | 0 | 0 |
| `kernfs_fop_llseek` | 1 | 0 | 0 |
| `kernfs_fop_mmap` | 1 | 0 | 0 |
| `kernfs_fop_open` | 1 | 0 | 0 |
| `kernfs_fop_poll` | 2 | 1 | 0 |
| `kernfs_fop_read_iter` | 1 | 0 | 0 |
| `kernfs_fop_readdir` | 3 | 3 | 0 |
| `kernfs_fop_release` | 1 | 0 | 0 |
| `kernfs_fop_write_iter` | 1 | 0 | 0 |
| `kernfs_generic_poll` | 1 | 1 | 0 |
| `kernfs_iop_mkdir` | 1 | 1 | 0 |
| `kernfs_iop_rename` | 1 | 1 | 0 |
| `kernfs_iop_rmdir` | 1 | 1 | 0 |
| `kernfs_seq_next` | 2 | 0 | 0 |
| `kernfs_seq_show` | 1 | 0 | 0 |
| `kernfs_seq_start` | 2 | 0 | 0 |
| `kernfs_seq_stop` | 1 | 0 | 0 |
| `kernfs_sop_show_options` | 1 | 1 | 0 |
| `kernfs_sop_show_path` | 1 | 1 | 0 |
| `kernfs_vma_access` | 1 | 0 | 0 |
| `kernfs_vma_fault` | 1 | 0 | 0 |
| `kernfs_vma_open` | 1 | 0 | 0 |
| `kernfs_vma_page_mkwrite` | 1 | 0 | 0 |
| `kick_process` | 1 | 1 | 0 |
| `klist_add_before` | 1 | 1 | 0 |
| `klist_add_behind` | 1 | 1 | 0 |
| `klist_add_head` | 1 | 1 | 0 |
| `klist_add_tail` | 1 | 1 | 0 |
| `klist_next` | 1 | 1 | 0 |
| `klist_prev` | 1 | 1 | 0 |
| `klist_put` | 1 | 1 | 0 |
| `kmsg_dump_desc` | 1 | 1 | 0 |
| `kmsg_poll` | 1 | 1 | 0 |
| `kobj_attr_show` | 1 | 0 | 0 |
| `kobj_attr_store` | 1 | 0 | 0 |
| `kobj_child_ns_ops` | 1 | 1 | 0 |
| `kobj_lookup` | 2 | 2 | 0 |
| `kobj_ns_current_may_mount` | 1 | 0 | 0 |
| `kobj_ns_drop` | 1 | 0 | 0 |
| `kobj_ns_grab_current` | 1 | 0 | 0 |
| `kobj_ns_ops` | 1 | 1 | 0 |
| `kobject_add_internal` | 1 | 1 | 0 |
| `kobject_get_ownership` | 1 | 1 | 0 |
| `kobject_namespace` | 2 | 2 | 0 |
| `kobject_put` | 1 | 0 | 0 |
| `kobject_uevent_env` | 3 | 2 | 0 |
| `kset_get_ownership` | 1 | 1 | 0 |
| `ksys_readahead` | 1 | 0 | 0 |
| `kthread` | 1 | 1 | 0 |
| `kthread_worker_fn` | 1 | 0 | 0 |
| `ktime_get` | 1 | 1 | 0 |
| `ktime_get_mono_fast_ns` | 1 | 0 | 0 |
| `ktime_get_raw` | 1 | 1 | 0 |
| `ktime_get_raw_fast_ns` | 1 | 0 | 0 |
| `ktime_get_raw_ts64` | 1 | 1 | 0 |
| `ktime_get_real_fast_ns` | 1 | 0 | 0 |
| `ktime_get_real_ts64` | 1 | 1 | 0 |
| `ktime_get_real_ts64_mg` | 1 | 1 | 0 |
| `ktime_get_snapshot` | 1 | 1 | 0 |
| `ktime_get_ts64` | 1 | 1 | 0 |
| `ktime_get_update_offsets_now` | 1 | 1 | 0 |
| `ktime_get_with_offset` | 1 | 1 | 0 |
| `lapic_shutdown` | 1 | 1 | 0 |
| `legacy_pm_power_off` | 1 | 0 | 0 |
| `link_detach` | 1 | 1 | 0 |
| `link_path_walk` | 1 | 1 | 0 |
| `link_update` | 2 | 2 | 0 |
| `list_sort` | 3 | 0 | 0 |
| `listxattr` | 1 | 1 | 0 |
| `lookup_dcache` | 1 | 1 | 0 |
| `lookup_fast` | 3 | 3 | 0 |
| `lookup_noperm_common` | 1 | 1 | 0 |
| `lookup_one_qstr_excl` | 1 | 1 | 0 |
| `lookup_open` | 3 | 2 | 0 |
| `lower_kop_proof_regions` | 1 | 1 | 0 |
| `m_show` | 1 | 1 | 0 |
| `machine_emergency_restart` | 1 | 1 | 0 |
| `machine_halt` | 1 | 1 | 0 |
| `machine_kexec_mask_interrupts` | 1 | 1 | 0 |
| `machine_power_off` | 1 | 1 | 0 |
| `machine_restart` | 1 | 1 | 0 |
| `machine_shutdown` | 1 | 1 | 0 |
| `map_check_btf` | 1 | 1 | 0 |
| `map_create` | 2 | 0 | 0 |
| `map_delete_elem` | 2 | 0 | 0 |
| `map_get_next_key` | 1 | 0 | 0 |
| `map_lookup_and_delete_elem` | 2 | 0 | 0 |
| `map_seq_next` | 1 | 0 | 0 |
| `map_seq_show` | 1 | 0 | 0 |
| `mapping_seek_hole_data` | 1 | 1 | 0 |
| `mask_irq` | 1 | 1 | 0 |
| `mbox_chan_received_data` | 1 | 1 | 0 |
| `mbox_client_peek_data` | 1 | 1 | 0 |
| `mbox_flush` | 1 | 1 | 0 |
| `mbox_free_channel` | 1 | 1 | 0 |
| `mbox_request_channel` | 3 | 0 | 0 |
| `mc146818_avoid_UIP` | 1 | 0 | 0 |
| `mc_cpu_down_prep` | 1 | 1 | 0 |
| `mc_cpu_online` | 1 | 1 | 0 |
| `mem_init` | 1 | 1 | 0 |
| `memory_open` | 1 | 0 | 0 |
| `mempool_alloc_bulk_noprof` | 1 | 1 | 0 |
| `mempool_alloc_noprof` | 1 | 1 | 0 |
| `mempool_exit` | 1 | 1 | 0 |
| `mempool_free` | 1 | 1 | 0 |
| `mempool_init_node` | 1 | 1 | 0 |
| `mempool_resize` | 3 | 3 | 0 |
| `memtype_reserve_io` | 1 | 1 | 0 |
| `microcode_bsp_resume` | 1 | 1 | 0 |
| `migrate_task_rq_dl` | 1 | 0 | 0 |
| `misc_open` | 1 | 0 | 0 |
| `mm_core_init` | 1 | 1 | 0 |
| `mmap_action_complete` | 3 | 3 | 0 |
| `mmap_region` | 3 | 2 | 0 |
| `module_attr_show` | 1 | 0 | 0 |
| `module_attr_store` | 1 | 0 | 0 |
| `mounts_poll` | 1 | 1 | 0 |
| `move_queued_task` | 1 | 1 | 0 |
| `move_queued_task_locked` | 1 | 1 | 0 |
| `move_vma` | 3 | 2 | 0 |
| `mp_irqdomain_alloc` | 2 | 2 | 0 |
| `mp_register_ioapic` | 7 | 7 | 0 |
| `msg_submit` | 2 | 2 | 0 |
| `multi_cpu_stop` | 1 | 0 | 0 |
| `n_tty_ioctl` | 1 | 1 | 0 |
| `n_tty_ioctl_helper` | 1 | 1 | 0 |
| `n_tty_poll` | 4 | 4 | 0 |
| `n_tty_receive_buf_common` | 1 | 1 | 0 |
| `n_tty_write` | 5 | 5 | 0 |
| `native_init_IRQ` | 1 | 1 | 0 |
| `native_kick_ap` | 6 | 6 | 0 |
| `native_machine_halt` | 1 | 1 | 0 |
| `native_machine_power_off` | 1 | 1 | 0 |
| `native_machine_restart` | 2 | 2 | 0 |
| `native_machine_shutdown` | 3 | 3 | 0 |
| `native_restore_boot_irq_mode` | 1 | 1 | 0 |
| `native_smp_prepare_cpus` | 2 | 2 | 0 |
| `native_stop_other_cpus` | 1 | 1 | 0 |
| `nbcon_emit_next_record` | 1 | 0 | 0 |
| `nbcon_emit_one` | 2 | 2 | 0 |
| `new_slab` | 2 | 2 | 0 |
| `nmi_handle` | 2 | 1 | 0 |
| `nmi_trigger_cpumask_backtrace` | 1 | 0 | 0 |
| `notifier_call_chain` | 1 | 0 | 0 |
| `notify_change` | 1 | 1 | 0 |
| `ns_get_name` | 2 | 2 | 0 |
| `ns_get_path` | 1 | 1 | 0 |
| `ns_get_path_cb` | 1 | 0 | 0 |
| `ns_ioctl` | 1 | 1 | 0 |
| `ns_owner` | 1 | 1 | 0 |
| `ns_tree_node_add` | 1 | 0 | 0 |
| `nsfs_evict` | 1 | 1 | 0 |
| `nsfs_fh_to_dentry` | 1 | 1 | 0 |
| `nsfs_put_data` | 1 | 1 | 0 |
| `objpool_free` | 1 | 1 | 0 |
| `objpool_init` | 1 | 0 | 0 |
| `obsolete_checksetup` | 1 | 1 | 0 |
| `offset_dir_lookup` | 1 | 1 | 0 |
| `offset_readdir` | 3 | 3 | 0 |
| `open_related_ns` | 1 | 0 | 0 |
| `p4_pmu_init` | 1 | 1 | 0 |
| `page_readlink` | 1 | 0 | 0 |
| `page_symlink` | 3 | 3 | 0 |
| `param_array_free` | 1 | 0 | 0 |
| `param_array_get` | 1 | 0 | 0 |
| `param_array_set` | 1 | 0 | 0 |
| `param_attr_show` | 1 | 0 | 0 |
| `param_attr_store` | 1 | 0 | 0 |
| `parse_args` | 2 | 0 | 0 |
| `parse_monolithic_mount_data` | 1 | 1 | 0 |
| `parse_probe_arg` | 1 | 1 | 0 |
| `parse_topology` | 1 | 1 | 0 |
| `pat_pfn_immune_to_uc_mtrr` | 1 | 1 | 0 |
| `path_from_stashed` | 4 | 3 | 0 |
| `path_mount` | 1 | 1 | 0 |
| `path_openat` | 2 | 0 | 0 |
| `path_umount` | 2 | 2 | 0 |
| `pcc_mbox_irq` | 1 | 1 | 0 |
| `pcc_mbox_probe` | 1 | 0 | 0 |
| `pci_iommu_init` | 1 | 1 | 0 |
| `pcpu_build_alloc_info` | 2 | 0 | 0 |
| `percpu_ref_kill_and_confirm` | 1 | 1 | 0 |
| `percpu_ref_switch_to_atomic_rcu` | 2 | 0 | 0 |
| `perf_adjust_freq_unthr_context` | 2 | 2 | 0 |
| `perf_adjust_freq_unthr_events` | 2 | 2 | 0 |
| `perf_adjust_period` | 2 | 2 | 0 |
| `perf_check_microcode` | 1 | 1 | 0 |
| `perf_clear_dirty_counters` | 2 | 2 | 0 |
| `perf_ctx_disable` | 1 | 1 | 0 |
| `perf_ctx_enable` | 1 | 1 | 0 |
| `perf_ctx_sched_task_cb` | 1 | 1 | 0 |
| `perf_event_addr_filters_sync` | 1 | 1 | 0 |
| `perf_event_aux_pause` | 1 | 0 | 0 |
| `perf_event_for_each_child` | 2 | 0 | 2 |
| `perf_event_mmap` | 1 | 1 | 0 |
| `perf_event_print_debug` | 3 | 3 | 0 |
| `perf_event_read_local` | 1 | 1 | 0 |
| `perf_event_sync_stat` | 1 | 1 | 0 |
| `perf_event_task_output` | 1 | 1 | 0 |
| `perf_event_throttle` | 1 | 1 | 0 |
| `perf_event_unthrottle` | 1 | 1 | 0 |
| `perf_event_update_userpage` | 1 | 1 | 0 |
| `perf_get_aux_event` | 1 | 1 | 0 |
| `perf_get_hw_event_config` | 1 | 1 | 0 |
| `perf_ibs_event_update` | 2 | 2 | 0 |
| `perf_ioctl` | 1 | 1 | 0 |
| `perf_iterate_sb` | 3 | 0 | 3 |
| `perf_log_throttle` | 1 | 1 | 0 |
| `perf_mmap` | 2 | 2 | 0 |
| `perf_mmap_close` | 1 | 1 | 0 |
| `perf_mmap_open` | 1 | 1 | 0 |
| `perf_msr_probe` | 1 | 0 | 0 |
| `perf_mux_hrtimer_handler` | 2 | 2 | 0 |
| `perf_output_read` | 2 | 2 | 0 |
| `perf_output_sample` | 2 | 2 | 0 |
| `perf_pmu_cancel_txn` | 1 | 1 | 0 |
| `perf_pmu_commit_txn` | 1 | 1 | 0 |
| `perf_pmu_disable` | 1 | 1 | 0 |
| `perf_pmu_enable` | 1 | 1 | 0 |
| `perf_pmu_sched_task` | 3 | 3 | 0 |
| `perf_pmu_start_txn` | 1 | 1 | 0 |
| `perf_pmu_unregister` | 1 | 0 | 0 |
| `perf_poll` | 1 | 1 | 0 |
| `perf_swevent_hrtimer` | 1 | 1 | 0 |
| `perf_trace_add` | 1 | 1 | 0 |
| `perf_trace_del` | 1 | 1 | 0 |
| `perf_trace_destroy` | 1 | 1 | 0 |
| `perf_trace_event_init` | 3 | 3 | 0 |
| `perf_trace_event_unreg` | 1 | 0 | 0 |
| `perf_try_init_event` | 2 | 2 | 0 |
| `perf_uprobe_destroy` | 1 | 1 | 0 |
| `pick_link` | 3 | 2 | 0 |
| `pick_next_task_fair` | 2 | 2 | 0 |
| `pick_task_dl` | 1 | 0 | 0 |
| `pidfd_poll` | 1 | 1 | 0 |
| `pin_kill` | 1 | 1 | 0 |
| `pipe_poll` | 2 | 2 | 0 |
| `platform_power_off_notify` | 1 | 0 | 0 |
| `platform_probe` | 1 | 0 | 0 |
| `platform_profile_register` | 2 | 2 | 0 |
| `platform_remove` | 1 | 0 | 0 |
| `platform_shutdown` | 1 | 0 | 0 |
| `pnp_bus_resume` | 3 | 3 | 0 |
| `pnp_device_probe` | 1 | 0 | 0 |
| `pnp_device_remove` | 1 | 1 | 0 |
| `pnp_device_shutdown` | 1 | 1 | 0 |
| `pnp_fixup_device` | 1 | 0 | 0 |
| `pnp_start_dev` | 1 | 1 | 0 |
| `pnp_stop_dev` | 1 | 1 | 0 |
| `policy_set_boost` | 2 | 2 | 0 |
| `power_supply_external_power_changed` | 1 | 1 | 0 |
| `power_supply_get_battery_info` | 1 | 0 | 0 |
| `power_supply_get_by_reference` | 1 | 0 | 0 |
| `power_supply_property_is_writeable` | 2 | 2 | 0 |
| `power_supply_set_property` | 2 | 2 | 0 |
| `power_supply_set_property_direct` | 1 | 1 | 0 |
| `prepare_percpu_nmi` | 2 | 2 | 0 |
| `prepare_seq_file` | 1 | 0 | 0 |
| `print_IO_APIC` | 4 | 4 | 0 |
| `print_bpf_insn` | 34 | 34 | 0 |
| `print_event_fields` | 1 | 1 | 0 |
| `print_graph_function_flags` | 1 | 1 | 0 |
| `print_hex_fmt` | 1 | 1 | 0 |
| `print_local_APIC` | 1 | 1 | 0 |
| `print_raw_fmt` | 1 | 1 | 0 |
| `print_trace_fmt` | 1 | 1 | 0 |
| `print_trace_line` | 2 | 2 | 0 |
| `probe_event_enable` | 1 | 0 | 0 |
| `probe_irq_on` | 1 | 1 | 0 |
| `proc_fill_cache` | 2 | 1 | 0 |
| `proc_int_conv` | 3 | 0 | 0 |
| `proc_int_k2u_conv_kop` | 2 | 0 | 0 |
| `proc_int_u2k_conv_uop` | 1 | 0 | 0 |
| `proc_lookupfd_common` | 1 | 0 | 1 |
| `proc_map_files_readdir` | 2 | 2 | 0 |
| `proc_ns_dir_readdir` | 2 | 2 | 0 |
| `proc_ns_get_link` | 1 | 1 | 0 |
| `proc_pid_readdir` | 2 | 2 | 0 |
| `proc_pident_readdir` | 2 | 2 | 0 |
| `proc_readdir_de` | 3 | 3 | 0 |
| `proc_readfd_common` | 2 | 2 | 0 |
| `proc_reg_get_unmapped_area` | 2 | 2 | 0 |
| `proc_reg_llseek` | 2 | 2 | 0 |
| `proc_reg_mmap` | 2 | 2 | 0 |
| `proc_reg_open` | 3 | 3 | 0 |
| `proc_reg_poll` | 2 | 2 | 0 |
| `proc_reg_read` | 2 | 2 | 0 |
| `proc_reg_read_iter` | 2 | 2 | 0 |
| `proc_reg_release` | 1 | 1 | 0 |
| `proc_reg_unlocked_ioctl` | 2 | 2 | 0 |
| `proc_reg_write` | 2 | 2 | 0 |
| `proc_simple_write` | 1 | 1 | 0 |
| `proc_single_show` | 1 | 0 | 0 |
| `proc_sys_call_handler` | 1 | 1 | 0 |
| `proc_sys_compare` | 1 | 1 | 0 |
| `proc_sys_fill_cache` | 1 | 1 | 0 |
| `proc_sys_make_inode` | 1 | 1 | 0 |
| `proc_sys_poll` | 1 | 1 | 0 |
| `proc_sys_readdir` | 2 | 2 | 0 |
| `proc_task_readdir` | 2 | 2 | 0 |
| `proc_uint_conv` | 3 | 0 | 0 |
| `proc_uint_u2k_conv_uop` | 1 | 0 | 0 |
| `process_echoes` | 1 | 1 | 0 |
| `process_scheduled_works` | 1 | 1 | 0 |
| `process_unwind_deferred` | 1 | 1 | 0 |
| `procfs_procmap_ioctl` | 1 | 1 | 0 |
| `profile_store` | 1 | 1 | 0 |
| `ps2_do_sendbyte` | 1 | 1 | 0 |
| `ps2_interrupt` | 3 | 3 | 0 |
| `psmouse_attr_set_helper` | 1 | 0 | 0 |
| `psmouse_attr_set_protocol` | 4 | 3 | 0 |
| `psmouse_attr_set_rate` | 1 | 1 | 0 |
| `psmouse_attr_set_resolution` | 1 | 1 | 0 |
| `psmouse_attr_show_helper` | 1 | 0 | 0 |
| `psmouse_cleanup` | 2 | 1 | 0 |
| `psmouse_connect` | 2 | 2 | 0 |
| `psmouse_disconnect` | 2 | 1 | 0 |
| `psmouse_handle_byte` | 1 | 1 | 0 |
| `psmouse_initialize` | 3 | 3 | 0 |
| `psmouse_resync` | 2 | 0 | 0 |
| `psmouse_switch_protocol` | 3 | 3 | 0 |
| `psmouse_try_protocol` | 3 | 0 | 0 |
| `psy_for_each_psy_cb` | 1 | 0 | 0 |
| `ptmx_open` | 1 | 1 | 0 |
| `ptrace_regset` | 1 | 0 | 0 |
| `push_callback_call` | 1 | 0 | 1 |
| `push_cpu_stop` | 2 | 2 | 0 |
| `push_dl_task` | 1 | 1 | 0 |
| `push_rt_task` | 1 | 1 | 0 |
| `put_fs_context` | 1 | 1 | 0 |
| `put_link` | 1 | 0 | 0 |
| `put_prev_set_next_task` | 2 | 2 | 0 |
| `put_prev_task_fair` | 1 | 0 | 0 |
| `random_get_entropy_fallback` | 1 | 1 | 0 |
| `random_poll` | 1 | 1 | 0 |
| `rb_alloc_aux` | 1 | 1 | 0 |
| `rb_get_reader_page` | 1 | 1 | 0 |
| `rb_simple_write` | 2 | 2 | 0 |
| `rc_do_normalize` | 2 | 2 | 0 |
| `rcu_core` | 1 | 0 | 0 |
| `rcu_gp_fqs_loop` | 1 | 0 | 1 |
| `rcu_tasks_invoke_cbs` | 1 | 0 | 0 |
| `rcu_tasks_one_gp` | 1 | 1 | 0 |
| `rcu_tasks_wait_gp` | 5 | 5 | 0 |
| `read_pages` | 2 | 2 | 0 |
| `read_persistent_clock64` | 1 | 1 | 0 |
| `read_persistent_wall_and_boot_offset` | 1 | 1 | 0 |
| `really_probe` | 5 | 5 | 0 |
| `reconfigure_super` | 1 | 1 | 0 |
| `redraw_screen` | 3 | 3 | 0 |
| `register_console` | 2 | 2 | 0 |
| `register_earlycon` | 1 | 1 | 0 |
| `register_for_each_vma` | 1 | 1 | 0 |
| `register_ftrace_function` | 1 | 1 | 0 |
| `register_ftrace_function_probe` | 3 | 3 | 0 |
| `register_trace_uprobe` | 4 | 3 | 0 |
| `register_trigger` | 1 | 1 | 0 |
| `release_nodes` | 2 | 2 | 0 |
| `release_one_tty` | 1 | 1 | 0 |
| `release_probe` | 1 | 1 | 0 |
| `release_tty` | 2 | 2 | 0 |
| `remote_function` | 1 | 0 | 0 |
| `remove_vma` | 1 | 1 | 0 |
| `replace_page_cache_folio` | 1 | 0 | 0 |
| `request_nmi` | 1 | 1 | 0 |
| `requeue_delayed_entity` | 1 | 0 | 0 |
| `resend_irqs` | 1 | 0 | 0 |
| `reset_disabled_cpu_buffer` | 1 | 1 | 0 |
| `reset_palette` | 1 | 1 | 0 |
| `resources_store` | 1 | 1 | 0 |
| `restore_boot_irq_mode` | 1 | 1 | 0 |
| `ret_from_fork` | 1 | 0 | 0 |
| `rhashtable_free_and_destroy` | 2 | 0 | 0 |
| `rhashtable_insert_slow` | 3 | 3 | 0 |
| `rht_deferred_worker` | 2 | 0 | 0 |
| `ring_buffer_poll_wait` | 2 | 2 | 0 |
| `ring_buffer_time_stamp` | 1 | 1 | 0 |
| `ring_buffer_wait` | 3 | 0 | 0 |
| `ringbuf_map_poll_kern` | 1 | 1 | 0 |
| `ringbuf_map_poll_user` | 1 | 1 | 0 |
| `rmap_walk_anon` | 4 | 4 | 0 |
| `rt_mutex_setprio` | 1 | 0 | 0 |
| `rx_trig_bytes_store` | 1 | 1 | 0 |
| `s_show.7593` | 1 | 1 | 0 |
| `s_start.7590` | 2 | 2 | 0 |
| `sched_cgroup_fork` | 1 | 1 | 0 |
| `sched_change_begin` | 5 | 5 | 0 |
| `sched_change_end` | 6 | 6 | 0 |
| `sched_exec` | 1 | 1 | 0 |
| `sched_tick` | 1 | 1 | 0 |
| `select_task_rq` | 1 | 1 | 0 |
| `send_break` | 3 | 3 | 0 |
| `seq_read_iter` | 9 | 7 | 0 |
| `seq_show` | 1 | 0 | 0 |
| `serial8250_backup_timeout` | 5 | 0 | 0 |
| `serial8250_break_ctl` | 1 | 1 | 0 |
| `serial8250_clear_and_reinit_fifos` | 1 | 1 | 0 |
| `serial8250_clear_fifos` | 3 | 3 | 0 |
| `serial8250_config_port` | 85 | 83 | 0 |
| `serial8250_console_setup` | 5 | 5 | 0 |
| `serial8250_console_write` | 11 | 11 | 0 |
| `serial8250_default_handle_irq` | 1 | 1 | 0 |
| `serial8250_do_pm` | 9 | 9 | 0 |
| `serial8250_do_set_divisor` | 2 | 1 | 0 |
| `serial8250_do_set_ldisc` | 2 | 2 | 0 |
| `serial8250_do_set_mctrl` | 1 | 1 | 0 |
| `serial8250_do_set_termios` | 7 | 7 | 0 |
| `serial8250_do_shutdown` | 5 | 5 | 0 |
| `serial8250_do_startup` | 47 | 46 | 0 |
| `serial8250_em485_config` | 1 | 0 | 0 |
| `serial8250_em485_handle_start_tx` | 5 | 5 | 0 |
| `serial8250_em485_handle_stop_tx` | 1 | 1 | 0 |
| `serial8250_em485_start_tx` | 3 | 3 | 0 |
| `serial8250_em485_stop_tx` | 4 | 4 | 0 |
| `serial8250_enable_ms` | 1 | 1 | 0 |
| `serial8250_get_divisor` | 1 | 1 | 0 |
| `serial8250_get_mctrl` | 1 | 1 | 0 |
| `serial8250_handle_irq_locked` | 2 | 2 | 0 |
| `serial8250_interrupt` | 1 | 0 | 0 |
| `serial8250_modem_status` | 1 | 1 | 0 |
| `serial8250_pm` | 1 | 1 | 0 |
| `serial8250_read_char` | 1 | 1 | 0 |
| `serial8250_register_8250_port` | 1 | 0 | 0 |
| `serial8250_resume_port` | 4 | 4 | 0 |
| `serial8250_rx_chars` | 1 | 1 | 0 |
| `serial8250_set_divisor` | 3 | 2 | 0 |
| `serial8250_set_ldisc` | 1 | 1 | 0 |
| `serial8250_set_mctrl` | 2 | 2 | 0 |
| `serial8250_set_termios` | 1 | 1 | 0 |
| `serial8250_shutdown` | 1 | 1 | 0 |
| `serial8250_start_tx` | 6 | 4 | 0 |
| `serial8250_startup` | 1 | 1 | 0 |
| `serial8250_stop_rx` | 1 | 1 | 0 |
| `serial8250_stop_tx` | 2 | 2 | 0 |
| `serial8250_suspend_port` | 2 | 2 | 0 |
| `serial8250_throttle` | 1 | 1 | 0 |
| `serial8250_timeout` | 1 | 0 | 0 |
| `serial8250_tx_chars` | 6 | 6 | 0 |
| `serial8250_tx_empty` | 1 | 1 | 0 |
| `serial8250_tx_threshold_handle_irq` | 2 | 2 | 0 |
| `serial8250_unthrottle` | 1 | 1 | 0 |
| `serial_8250_overrun_backoff_work` | 1 | 0 | 0 |
| `serial_base_ctrl_release` | 1 | 1 | 0 |
| `serial_base_device_init` | 1 | 1 | 0 |
| `serial_base_port_release` | 1 | 1 | 0 |
| `serial_core_register_port` | 5 | 5 | 0 |
| `serial_core_unregister_port` | 1 | 1 | 0 |
| `serial_icr_read` | 6 | 6 | 0 |
| `serio_close` | 1 | 1 | 0 |
| `serio_destroy_port` | 1 | 1 | 0 |
| `serio_disconnect_driver` | 1 | 1 | 0 |
| `serio_driver_probe` | 1 | 0 | 0 |
| `serio_handle_event` | 1 | 1 | 0 |
| `serio_interrupt` | 1 | 1 | 0 |
| `serio_open` | 1 | 1 | 0 |
| `serio_reconnect_port` | 1 | 1 | 0 |
| `serio_shutdown` | 1 | 1 | 0 |
| `serport_ldisc_write_wakeup` | 1 | 1 | 0 |
| `serport_serio_write` | 1 | 1 | 0 |
| `set_cpus_allowed_force` | 1 | 1 | 0 |
| `set_cursor` | 1 | 1 | 0 |
| `set_irq_wake_real` | 1 | 1 | 0 |
| `set_load_weight` | 1 | 1 | 0 |
| `set_map_elem_callback_state` | 1 | 0 | 0 |
| `set_next_task_fair` | 1 | 0 | 0 |
| `set_origin` | 1 | 1 | 0 |
| `set_pgdat_percpu_threshold` | 1 | 0 | 0 |
| `set_rq_offline` | 1 | 1 | 0 |
| `set_rq_online` | 1 | 1 | 0 |
| `set_task_cpu` | 1 | 1 | 0 |
| `set_termios` | 6 | 6 | 0 |
| `set_tracer_flag` | 1 | 1 | 0 |
| `setup_APIC_timer` | 1 | 1 | 0 |
| `setup_IO_APIC` | 2 | 2 | 0 |
| `setup_arch` | 12 | 12 | 0 |
| `setup_func_entry` | 1 | 0 | 1 |
| `setup_local_APIC` | 2 | 2 | 0 |
| `sget` | 2 | 0 | 0 |
| `sget_fc` | 2 | 0 | 0 |
| `show` | 1 | 0 | 0 |
| `show_bios_limit` | 1 | 1 | 0 |
| `show_cons_active` | 1 | 1 | 0 |
| `show_console_dev` | 1 | 1 | 0 |
| `show_interrupts` | 1 | 1 | 0 |
| `show_mountinfo` | 3 | 3 | 0 |
| `show_path` | 1 | 1 | 0 |
| `show_scaling_cur_freq` | 1 | 1 | 0 |
| `show_scaling_setspeed` | 1 | 1 | 0 |
| `show_smap` | 1 | 0 | 0 |
| `show_vfsmnt` | 2 | 2 | 0 |
| `show_vfsstat` | 2 | 2 | 0 |
| `shrink_folio_list` | 1 | 0 | 0 |
| `shrink_slab` | 2 | 0 | 0 |
| `simple_attr_read` | 1 | 0 | 0 |
| `simple_attr_write_xsigned` | 1 | 1 | 0 |
| `simple_offset_rename` | 2 | 2 | 0 |
| `simple_offset_rename_exchange` | 2 | 2 | 0 |
| `size_fifo` | 19 | 19 | 0 |
| `smp_call_function_many_cond` | 5 | 2 | 0 |
| `smp_call_on_cpu_callback` | 3 | 2 | 0 |
| `smp_init` | 1 | 1 | 0 |
| `smp_prepare_boot_cpu` | 1 | 1 | 0 |
| `smpboot_thread_fn` | 6 | 0 | 0 |
| `software_node_get_name_prefix` | 4 | 1 | 0 |
| `software_node_get_next_child` | 3 | 2 | 0 |
| `software_node_get_parent` | 1 | 1 | 0 |
| `software_node_get_reference_args` | 1 | 0 | 0 |
| `software_node_graph_get_next_endpoint` | 2 | 0 | 0 |
| `special_mapping_close` | 1 | 1 | 0 |
| `special_mapping_fault` | 1 | 1 | 0 |
| `special_mapping_mremap` | 1 | 1 | 0 |
| `splice_direct_to_actor` | 3 | 2 | 0 |
| `splice_file_range_actor` | 1 | 0 | 0 |
| `splice_from_pipe_next` | 1 | 1 | 0 |
| `splice_to_pipe` | 1 | 1 | 0 |
| `srcu_invoke_callbacks` | 1 | 0 | 0 |
| `start_kernel` | 2 | 1 | 0 |
| `start_secondary` | 3 | 3 | 0 |
| `startup_ioapic_irq` | 2 | 2 | 0 |
| `stat_seq_show` | 2 | 2 | 0 |
| `state_synced_store` | 1 | 1 | 0 |
| `statfs_by_dentry` | 1 | 1 | 0 |
| `statmount_string` | 4 | 4 | 0 |
| `step_wise_manage` | 1 | 1 | 0 |
| `stop_machine_cpuslocked` | 1 | 0 | 0 |
| `stop_this_cpu` | 2 | 2 | 0 |
| `stop_tty` | 1 | 1 | 0 |
| `store` | 1 | 0 | 0 |
| `store_energy_performance_preference.24395` | 1 | 1 | 0 |
| `store_scaling_setspeed` | 1 | 1 | 0 |
| `stub_0` | 1 | 0 | 0 |
| `subsys_interface_register` | 1 | 1 | 0 |
| `subsys_interface_unregister` | 1 | 1 | 0 |
| `sugov_update_single_perf` | 1 | 1 | 0 |
| `super_cache_count` | 1 | 0 | 0 |
| `super_cache_scan` | 2 | 0 | 0 |
| `swiotlb_init_late` | 1 | 0 | 0 |
| `swiotlb_memblock_alloc` | 1 | 0 | 0 |
| `switched_from_dl` | 1 | 0 | 0 |
| `switched_from_fair` | 1 | 0 | 0 |
| `switching_from_fair` | 1 | 1 | 0 |
| `sync_filesystem` | 2 | 2 | 0 |
| `sync_fs_one_sb` | 1 | 1 | 0 |
| `sync_hw_clock` | 1 | 1 | 0 |
| `sync_lazytime` | 1 | 1 | 0 |
| `sys_off_notify` | 1 | 0 | 0 |
| `syscore_shutdown` | 1 | 1 | 0 |
| `sysctl_follow_link` | 1 | 1 | 0 |
| `sysctl_perm` | 1 | 1 | 0 |
| `sysfs_add_battery` | 1 | 0 | 0 |
| `sysfs_add_file_to_group` | 1 | 1 | 0 |
| `sysfs_create_bin_file` | 1 | 1 | 0 |
| `sysfs_create_dir_ns` | 1 | 1 | 0 |
| `sysfs_create_file_ns` | 1 | 1 | 0 |
| `sysfs_group_change_owner` | 2 | 1 | 0 |
| `sysfs_kf_bin_llseek` | 1 | 0 | 0 |
| `sysfs_kf_bin_mmap` | 1 | 0 | 0 |
| `sysfs_kf_bin_open` | 1 | 0 | 0 |
| `sysfs_kf_bin_read` | 1 | 0 | 0 |
| `sysfs_kf_bin_write` | 1 | 0 | 0 |
| `sysfs_kf_read` | 1 | 1 | 0 |
| `sysfs_kf_seq_show` | 1 | 1 | 0 |
| `sysfs_kf_write` | 1 | 1 | 0 |
| `sysfs_merge_group` | 1 | 1 | 0 |
| `sysfs_remove_battery` | 1 | 0 | 0 |
| `t_show` | 1 | 1 | 0 |
| `t_show_triggers` | 1 | 1 | 0 |
| `take_cpu_down` | 1 | 1 | 0 |
| `take_down_aggregate_device` | 1 | 1 | 0 |
| `takedown_cpu` | 2 | 2 | 0 |
| `task_call_func` | 2 | 0 | 0 |
| `task_contending` | 1 | 0 | 0 |
| `task_non_contending` | 2 | 0 | 0 |
| `task_sched_runtime` | 1 | 1 | 0 |
| `task_tick_fair` | 1 | 0 | 0 |
| `task_work_cancel_match` | 1 | 0 | 0 |
| `task_work_run` | 1 | 0 | 0 |
| `tasklet_action_common` | 2 | 0 | 0 |
| `teardown_percpu_nmi` | 2 | 2 | 0 |
| `thaw_super_locked` | 1 | 1 | 0 |
| `thermal_cooling_device_update` | 2 | 2 | 0 |
| `thermal_governor_update_tz` | 1 | 1 | 0 |
| `thermal_release` | 1 | 0 | 0 |
| `thermal_set_governor` | 3 | 3 | 0 |
| `thermal_thresholds_for_each` | 1 | 0 | 0 |
| `thermal_unregister_governor` | 1 | 0 | 0 |
| `thermal_zone_device_register_with_trips` | 1 | 1 | 0 |
| `thermal_zone_device_resume` | 1 | 0 | 0 |
| `thermal_zone_device_set_mode` | 1 | 1 | 0 |
| `thermal_zone_for_each_trip` | 1 | 0 | 0 |
| `thermal_zone_get_crit_temp` | 1 | 1 | 0 |
| `thermal_zone_get_temp` | 1 | 1 | 0 |
| `thermal_zone_set_trip_temp` | 1 | 0 | 0 |
| `thermal_zone_set_trips` | 1 | 1 | 0 |
| `tick_handle_periodic_broadcast` | 2 | 1 | 0 |
| `tick_receive_broadcast` | 1 | 0 | 0 |
| `tick_resume_broadcast` | 1 | 1 | 0 |
| `tick_resume_local` | 1 | 1 | 0 |
| `timecounter_init` | 1 | 1 | 0 |
| `timecounter_read` | 1 | 1 | 0 |
| `timekeeping_forward_now` | 1 | 1 | 0 |
| `timekeeping_init` | 1 | 1 | 0 |
| `timekeeping_resume` | 4 | 2 | 0 |
| `timekeeping_suspend` | 4 | 2 | 0 |
| `timer_interrupt` | 1 | 1 | 0 |
| `timer_irq_works` | 1 | 0 | 0 |
| `tk_setup_internals` | 1 | 1 | 0 |
| `touch_atime` | 1 | 1 | 0 |
| `touch_overlay_map` | 3 | 1 | 0 |
| `trace_call_bpf` | 2 | 0 | 0 |
| `trace_define_field` | 1 | 1 | 0 |
| `trace_event_buffer_commit` | 1 | 1 | 0 |
| `trace_event_get_offsets` | 1 | 1 | 0 |
| `trace_find_event_field` | 1 | 1 | 0 |
| `trace_init_iter` | 1 | 1 | 0 |
| `trace_parse_run_command` | 1 | 0 | 0 |
| `trace_probe_create` | 1 | 0 | 0 |
| `trace_probe_print_args` | 2 | 2 | 0 |
| `trace_remove_event_call` | 1 | 1 | 0 |
| `trace_user_fault_read` | 1 | 0 | 0 |
| `tracefs_syscall_mkdir` | 1 | 0 | 0 |
| `tracefs_syscall_rmdir` | 1 | 0 | 0 |
| `tracepoint_add_func` | 2 | 2 | 0 |
| `tracepoint_probe_unregister` | 1 | 1 | 0 |
| `tracer_init` | 1 | 1 | 0 |
| `tracing_event_time_stamp` | 1 | 1 | 0 |
| `tracing_open_pipe` | 1 | 1 | 0 |
| `tracing_read_pipe` | 1 | 1 | 0 |
| `tracing_release` | 1 | 1 | 0 |
| `tracing_release_pipe` | 1 | 1 | 0 |
| `tracing_set_tracer` | 2 | 2 | 0 |
| `tracing_splice_read_pipe` | 1 | 1 | 0 |
| `tracing_stat_open` | 3 | 3 | 0 |
| `tracing_stats_read` | 2 | 2 | 0 |
| `tracing_thresh_write` | 1 | 1 | 0 |
| `transport_add_class_device` | 1 | 0 | 0 |
| `transport_configure` | 1 | 0 | 0 |
| `transport_remove_classdev` | 1 | 0 | 0 |
| `transport_setup_classdev` | 1 | 0 | 0 |
| `traverse` | 5 | 5 | 0 |
| `trigger_data_free` | 1 | 1 | 0 |
| `trigger_data_free_queued_locked` | 1 | 0 | 0 |
| `trigger_kthread_fn` | 1 | 0 | 0 |
| `trigger_process_regex` | 1 | 1 | 0 |
| `trigger_show` | 1 | 1 | 0 |
| `trip_point_temp_store` | 1 | 0 | 0 |
| `truncate_cleanup_folio` | 1 | 0 | 0 |
| `truncate_inode_partial_folio` | 1 | 0 | 0 |
| `try_enable_preferred_console` | 1 | 1 | 0 |
| `try_to_bring_up_aggregate_device` | 3 | 1 | 0 |
| `try_to_wake_up` | 1 | 1 | 0 |
| `ttwu_do_activate` | 1 | 1 | 0 |
| `tty_buffer_flush` | 1 | 1 | 0 |
| `tty_change_softcar` | 1 | 1 | 0 |
| `tty_chars_in_buffer` | 1 | 1 | 0 |
| `tty_driver_flush_buffer` | 1 | 1 | 0 |
| `tty_driver_lookup_tty` | 1 | 1 | 0 |
| `tty_get_icount` | 1 | 1 | 0 |
| `tty_get_tiocm` | 1 | 1 | 0 |
| `tty_init_dev` | 1 | 1 | 0 |
| `tty_ioctl` | 11 | 11 | 0 |
| `tty_ldisc_failto` | 1 | 1 | 0 |
| `tty_ldisc_hangup` | 4 | 4 | 0 |
| `tty_ldisc_kill` | 1 | 1 | 0 |
| `tty_ldisc_receive_buf` | 2 | 2 | 0 |
| `tty_ldisc_reinit` | 2 | 2 | 0 |
| `tty_ldisc_setup` | 3 | 3 | 0 |
| `tty_open` | 1 | 1 | 0 |
| `tty_poll` | 1 | 1 | 0 |
| `tty_port_block_til_ready` | 3 | 3 | 0 |
| `tty_port_carrier_raised` | 1 | 1 | 0 |
| `tty_port_close_start` | 1 | 1 | 0 |
| `tty_port_default_lookahead_buf` | 1 | 1 | 0 |
| `tty_port_lower_dtr_rts` | 1 | 1 | 0 |
| `tty_port_open` | 1 | 1 | 0 |
| `tty_port_put` | 1 | 1 | 0 |
| `tty_port_raise_dtr_rts` | 1 | 1 | 0 |
| `tty_port_shutdown` | 2 | 2 | 0 |
| `tty_port_tty_wakeup` | 1 | 1 | 0 |
| `tty_put_char` | 2 | 2 | 0 |
| `tty_read` | 1 | 1 | 0 |
| `tty_release` | 1 | 1 | 0 |
| `tty_send_xchar` | 3 | 3 | 0 |
| `tty_set_ldisc` | 4 | 4 | 0 |
| `tty_set_termios` | 2 | 2 | 0 |
| `tty_show_fdinfo` | 1 | 1 | 0 |
| `tty_throttle_safe` | 1 | 1 | 0 |
| `tty_unthrottle` | 1 | 1 | 0 |
| `tty_unthrottle_safe` | 1 | 1 | 0 |
| `tty_wait_until_sent` | 4 | 4 | 0 |
| `tty_wakeup` | 1 | 1 | 0 |
| `tty_write_room` | 1 | 1 | 0 |
| `tx_tick` | 1 | 1 | 0 |
| `txdone_hrtimer` | 1 | 1 | 0 |
| `uart_break_ctl` | 1 | 1 | 0 |
| `uart_carrier_raised` | 2 | 1 | 0 |
| `uart_change_line_settings` | 3 | 3 | 0 |
| `uart_change_port` | 3 | 3 | 0 |
| `uart_console_write` | 2 | 0 | 0 |
| `uart_flush_buffer` | 2 | 2 | 0 |
| `uart_get_lsr_info` | 1 | 1 | 0 |
| `uart_handle_break` | 1 | 1 | 0 |
| `uart_handle_cts_change` | 3 | 3 | 0 |
| `uart_handle_dcd_change` | 1 | 1 | 0 |
| `uart_hangup` | 1 | 1 | 0 |
| `uart_ioctl` | 4 | 4 | 0 |
| `uart_port_shutdown` | 1 | 1 | 0 |
| `uart_proc_show` | 4 | 4 | 0 |
| `uart_resume_port` | 8 | 8 | 0 |
| `uart_rs485_config` | 1 | 1 | 0 |
| `uart_send_xchar` | 2 | 2 | 0 |
| `uart_set_info_user` | 1 | 1 | 0 |
| `uart_set_iso7816_config` | 1 | 1 | 0 |
| `uart_set_ldisc` | 1 | 1 | 0 |
| `uart_set_options` | 1 | 1 | 0 |
| `uart_set_rs485_config` | 2 | 2 | 0 |
| `uart_startup` | 2 | 2 | 0 |
| `uart_stop` | 1 | 1 | 0 |
| `uart_suspend_port` | 8 | 8 | 0 |
| `uart_throttle` | 1 | 1 | 0 |
| `uart_tiocmget` | 1 | 1 | 0 |
| `uart_tty_port_shutdown` | 2 | 2 | 0 |
| `uart_unthrottle` | 1 | 1 | 0 |
| `uart_update_mctrl` | 1 | 1 | 0 |
| `uart_wait_until_sent` | 2 | 2 | 0 |
| `uart_write_wakeup` | 1 | 1 | 0 |
| `uart_xchar_out` | 1 | 1 | 0 |
| `uevent_show` | 2 | 1 | 0 |
| `umh_complete` | 1 | 1 | 0 |
| `unlock_ExtINT_logic` | 1 | 1 | 0 |
| `unlz4` | 10 | 0 | 0 |
| `unlzma` | 9 | 1 | 0 |
| `unlzo` | 17 | 0 | 0 |
| `unmask_irq` | 1 | 1 | 0 |
| `unmask_threaded_irq` | 2 | 2 | 0 |
| `unpack_to_rootfs` | 2 | 1 | 0 |
| `unregister_console_locked` | 3 | 3 | 0 |
| `unregister_ftrace_function` | 1 | 1 | 0 |
| `unregister_ftrace_function_probe_func` | 1 | 1 | 0 |
| `unregister_trigger` | 1 | 1 | 0 |
| `unxz` | 3 | 0 | 0 |
| `update_event_fields` | 1 | 1 | 0 |
| `update_load_avg` | 1 | 0 | 0 |
| `update_persistent_clock64` | 1 | 1 | 0 |
| `uprobe_handle_trampoline` | 1 | 0 | 0 |
| `uprobe_prog_run` | 2 | 2 | 0 |
| `uprobe_write` | 1 | 0 | 0 |
| `vc_allocate` | 1 | 1 | 0 |
| `vc_deallocate` | 1 | 1 | 0 |
| `vc_do_resize` | 2 | 2 | 0 |
| `vc_t416_color` | 1 | 0 | 1 |
| `vcs_poll` | 1 | 1 | 0 |
| `vfs_clean_context` | 1 | 1 | 0 |
| `vfs_clone_file_range` | 1 | 1 | 0 |
| `vfs_copy_file_range` | 2 | 2 | 0 |
| `vfs_create` | 1 | 1 | 0 |
| `vfs_dedupe_file_range_one` | 1 | 1 | 0 |
| `vfs_dup_fs_context` | 1 | 1 | 0 |
| `vfs_fadvise` | 1 | 1 | 0 |
| `vfs_fallocate` | 1 | 1 | 0 |
| `vfs_fileattr_get` | 1 | 1 | 0 |
| `vfs_fileattr_set` | 2 | 2 | 0 |
| `vfs_fsconfig_locked` | 1 | 1 | 0 |
| `vfs_fsync_range` | 1 | 1 | 0 |
| `vfs_get_link` | 1 | 1 | 0 |
| `vfs_get_super` | 1 | 0 | 0 |
| `vfs_get_tree` | 1 | 1 | 0 |
| `vfs_getattr_nosec` | 1 | 1 | 0 |
| `vfs_getxattr_alloc` | 2 | 2 | 0 |
| `vfs_iocb_iter_read` | 1 | 1 | 0 |
| `vfs_iocb_iter_write` | 1 | 1 | 0 |
| `vfs_kern_mount` | 1 | 1 | 0 |
| `vfs_link` | 1 | 1 | 0 |
| `vfs_listxattr` | 1 | 1 | 0 |
| `vfs_llseek` | 1 | 1 | 0 |
| `vfs_mkdir` | 1 | 1 | 0 |
| `vfs_mknod` | 1 | 1 | 0 |
| `vfs_mkobj` | 1 | 0 | 0 |
| `vfs_parse_fs_param` | 1 | 1 | 0 |
| `vfs_parse_monolithic_sep` | 1 | 0 | 0 |
| `vfs_read` | 2 | 2 | 0 |
| `vfs_readlink` | 3 | 2 | 0 |
| `vfs_rename` | 1 | 1 | 0 |
| `vfs_rmdir` | 1 | 1 | 0 |
| `vfs_symlink` | 1 | 1 | 0 |
| `vfs_tmpfile` | 1 | 1 | 0 |
| `vfs_unlink` | 1 | 1 | 0 |
| `vfs_write` | 2 | 2 | 0 |
| `visit_groups_merge` | 4 | 4 | 0 |
| `visual_init` | 1 | 1 | 0 |
| `vma_mmu_pagesize` | 1 | 1 | 0 |
| `vpanic` | 4 | 2 | 0 |
| `vt_console_print` | 2 | 2 | 0 |
| `wait_for_lsr` | 2 | 2 | 0 |
| `wait_for_xmitr` | 1 | 1 | 0 |
| `wait_task_inactive` | 1 | 1 | 0 |
| `wake_up_new_task` | 1 | 1 | 0 |
| `wakeup_preempt` | 2 | 2 | 0 |
| `walk_page_range_mm_unsafe` | 2 | 2 | 0 |
| `walk_page_test` | 2 | 2 | 0 |
| `walk_pgd_range` | 8 | 8 | 0 |
| `walk_process_tree` | 1 | 0 | 0 |
| `walk_pte_range_inner` | 2 | 2 | 0 |
| `walk_res_desc` | 1 | 0 | 0 |
| `walk_system_ram_range` | 1 | 0 | 0 |
| `walk_system_ram_res_rev` | 1 | 0 | 0 |
| `walk_zones_in_node` | 1 | 0 | 1 |
| `watchdog_check_skew` | 2 | 2 | 0 |
| `weight_store` | 1 | 0 | 0 |
| `work_for_cpu_fn` | 1 | 0 | 0 |
| `wrap_directory_iterator` | 1 | 0 | 0 |
| `write_byte` | 1 | 1 | 0 |
| `x64_sys_call` | 1 | 0 | 0 |
| `x86_64_probe_apic` | 1 | 1 | 0 |
| `x86_early_init_platform_quirks` | 1 | 1 | 0 |
| `x86_late_time_init` | 3 | 3 | 0 |
| `x86_perf_event_set_period` | 1 | 1 | 0 |
| `x86_pmu_aux_output_match` | 1 | 1 | 0 |
| `x86_pmu_cancel_txn` | 1 | 1 | 0 |
| `x86_pmu_check_period` | 2 | 2 | 0 |
| `x86_pmu_commit_txn` | 1 | 1 | 0 |
| `x86_pmu_dead_cpu` | 1 | 1 | 0 |
| `x86_pmu_disable_all` | 3 | 3 | 0 |
| `x86_pmu_disable_event` | 1 | 1 | 0 |
| `x86_pmu_dying_cpu` | 1 | 1 | 0 |
| `x86_pmu_enable` | 4 | 4 | 0 |
| `x86_pmu_event_init` | 5 | 5 | 0 |
| `x86_pmu_hw_config` | 1 | 1 | 0 |
| `x86_pmu_prepare_cpu` | 1 | 1 | 0 |
| `x86_pmu_start_txn` | 1 | 1 | 0 |
| `x86_pmu_starting_cpu` | 1 | 1 | 0 |
| `x86_release_hardware` | 2 | 2 | 0 |
| `x86_reserve_hardware` | 4 | 4 | 0 |
| `x86_setup_perfctr` | 1 | 1 | 0 |
| `xas_alloc` | 1 | 1 | 0 |
| `xas_create` | 1 | 1 | 0 |
| `xas_free_nodes` | 1 | 1 | 0 |
| `xas_store` | 3 | 3 | 0 |
| `yield_to` | 1 | 1 | 0 |
| `zhaoxin_pmu_disable_event` | 1 | 1 | 0 |
| `zhaoxin_pmu_enable_event` | 1 | 1 | 0 |
| `zstd_free_ddict` | 2 | 2 | 0 |

Reproduce:

```sh
sh tools/componentizer/static_calls/build.sh results/sc-object-effects-20261007/lower.so
EBPFOS_STATIC_CALL_BTF=/workspaces/canonical/20261006-2d3e88d9f/vmlinux.btf \
EBPFOS_INDIRECT_OUT=results/sc-object-effects-20261007/discovery-final.json \
opt -load-pass-plugin=results/sc-object-effects-20261007/lower.so \
  -passes=ebpfos-indirect-discovery,verify -disable-output \
  /workspaces/canonical/20261006-2d3e88d9f/linked-ir.bc
python3 archive/experiments/sc-static-calls/indirect.py \
  --data results/sc-object-effects-20261007/discovery-final.json
```

<a id="ops-closure-test"></a>

## Original report: `archive/experiments/sc-static-calls/OPS-CLOSURE-TEST.md`

<a id="ops-closure-test-ops-table-closure-test"></a>
# Ops-table closure test

**Stock KVM admission succeeds; 7,168 separate native/eBPF cases match with
zero differences.** This synthetic source closure adds zero configured-image
admissions. No pipe subsystem closure or live component switch is claimed.

The source defines `struct operations.run`, two compatible `long (long)`
methods, immutable tables for either method and NULL, a mutable table and a
stack initializer. The caller preserves its source NULL guard and multiplies
the method result by three. A source helper passes either method or NULL to
a private callback constructor, which stores it in the mutable table before
calling it. A second source export passes the same choices through two
private helpers to another callback call. Two more source fields copy
callbacks to one another, forming a cycle seeded by both methods and NULL.
The caller exercises the copied value after both source copies.
Another private helper copies from one named object into a different source
field. Two objects of its input type hold the two methods; this copy reads
only the add object. Its destination set is the add method alone and its
call lowers directly to that method. The original source field retains both
methods. Source and destination fields use consistent entry identities.
Discovery includes those global
initializers, the helper store and Clang's full-width pointer-to-integer
stack store. Its closed set is exactly both methods plus NULL; a different
record with the same prototype remains separate.

The C++ pass encodes stored function values and compiles the method call as
a switch with direct calls to both methods. It encodes three private callback
parameters, including the constructor and forwarding helper, with all their
actual producer arguments. Both copied fields use the same identities, and
their load/store positions and ordering remain. The field registry records its
prototype, target code, store writers, initializer objects, readers and
dispatch code. The eBPF
driver, caller, dispatch and targets are extracted with product
`whole_kernel/split --closure`. LLVM internalization and dead-code elimination
retain referenced source data. The existing component-subprogram pass marks
helpers private in BTF so the stock verifier checks them in caller context.
No function body is supplied by extraction or by a native call import.

Both loaded programs report these twenty executable bodies through kernel
function information: `ops_driver`, `get_operations`,
`get_mutable_operations`, `stack_ops_caller`, `ops_caller`,
`store_callback`, `callback_caller`, `callback_relay`, `callback_invoke`,
`get_copied_operations`, `copy_forward`, `copy_back`, `copy_ops_caller`,
`copy_object`, `object_copy_caller`,
`__ebpfos_dispatch_0`, `__ebpfos_dispatch_1`, `__ebpfos_dispatch_2`,
`target_add` and `target_xor`. JIT length is 1,167 bytes.
Both verifier logs report 311 processed instructions, unchanged 1,000,000
limit, maximum states per instruction 2, total states 36 and peak states 36.
The selector and every target belong to the same admitted closure.

Native Linux runs the original C fixture in a separate four-vCPU KVM guest.
Another guest runs the compiled eBPF driver through `BPF_PROG_TEST_RUN`.
For each integer -256 through 255, fourteen cases exercise immutable add, xor
and NULL; source-stored add, xor and NULL; stack-initialized xor; and
forwarded callback arguments selecting add, xor and NULL; and callbacks
copied through both fields selecting add, xor and NULL; and a copy from the
named add object. All
four observation words (input, caller result and both method results) match.
Report arithmetic independently checks those results. Ordinary source stores
selecting the two already-compiled methods execute in one admitted program;
they are not live publication of a new component or target.

LLVM/Clang is 18.1.3. Execution guests identify as Linux `7.1.8+ #9`, built
2026-10-07 01:15:52 UTC; fresh admission of the exact object in the saved
canonical image identifies as Linux `7.1.8 #10`, built 2026-10-06 18:08:32 UTC.
`images.json` retains image paths and hashes. Source and driver IR have
different target triples/data layouts; link warnings are preserved. This
fixture's pointers and longs are 64 bits and its method slot is eight bytes.
The run does not establish general source/BPF layout compatibility. Libbpf's
skipped `.eh_frame` diagnostics are retained as well.

Earlier raw failures remain under `results/`: `sc-ops-kvm-20261007` exposed
missing mutable source data after function-only extraction;
`sc-ops-kvm-data-20261007` rejected unnamed dispatch BTF parameters;
`sc-ops-kvm-parameters-20261007` had no loadable program after extraction
lost the entry section; `sc-ops-kvm-entry-20261007` rejected a pointer-returning
helper described as a global BTF function. The final path retains source
data and entry sections, emits named dispatch parameters and uses the
existing private helper compilation rule. Stock verifier semantics and
budgets are unchanged.

Canonical fields remain open because alias/span effects, unknown callback
values and registration effects are unresolved. The typed registry supplies
compiler publication dependencies. A compiled runtime that admits and
republishes affected code together, drains old calls, preserves object/view
ownership and rolls back is not implemented or tested here. Stable entry
identities across live versions and retirement of saved callable values
remain obligations of that runtime.

Reproduce:

```sh
python3 archive/experiments/sc-static-calls/run-ops.py \
  --image .build/u-endstate-kernel/arch/x86/boot/bzImage \
  --out results/sc-object-effects-kvm-20261007
```

Raw: `results/sc-object-effects-kvm-20261007/`: build commands, compiler logs,
product closure units, BPF object, separate native oracle, three KVM serial
logs, typed publication dependencies, two verifier logs and summary. Compiler controls and canonical discovery:
`results/sc-object-effects-20261007/`. The earlier thirteen-case run remains
under `results/sc-field-effects-kvm-final-20261007/` (6,656 matches, eighteen
bodies, 296 verifier instructions). The earlier ten-case run remains under
`results/sc-source-effects-kvm-20261007/` (5,120 matches, thirteen bodies,
220 verifier instructions). The earlier seven-case run remains
under `results/sc-ops-kvm-publication-20261007/` (3,584 matches, eight bodies,
151 verifier instructions).
[Discovery](#indirect), [M2 measurement](../archive/experiments/sc-static-calls/INDIRECT-MEASUREMENT.md),
[compiler argument](../idioms/function-pointer-calls.md).


## Key escape priority before condensation

# SC call barriers, ranked against CORE.md

WK 212020 graph: **2,081 core image members / 21,462 image roots**.
M2's existing reachability tool counted distinct roots reaching recorded open
owners. Sets overlap; earlier C++ site projections can overcount owners with
mixed open/closed calls. These are priorities, not predicted admissions.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,491 | 14,389 |
| `struct fwnode_operations.get_parent` | 1,490 | 14,367 |
| `struct fwnode_operations.put` | 1,490 | 14,364 |
| `struct pmu.pmu_enable` | 1,489 | 14,353 |
| `struct pmu.pmu_disable` | 1,489 | 14,352 |
| `struct regex.match` | 1,489 | 14,349 |
| `struct fwnode_operations.get` | 1,488 | 14,352 |
| `struct event_command.count_func` | 1,488 | 14,348 |
| `struct event_command.trigger` | 1,488 | 14,348 |
| `struct pmu.del` | 1,488 | 14,348 |
| `struct wait_queue_entry.func` | 1,486 | 14,349 |
| `__SCK__apic_call_read` | 1,485 | 14,368 |

**First priority:** APIC read blocks **8,923 compiled closures**;
`ktime_get_with_offset` blocks **8,918** through open clock read.
No SC-owned admission regressions in WK 212020.

| Observed target | WK 212020 next barrier |
| --- | --- |
| `native_apic_mem_read`, `noop_apic_read` | Closure-complete |
| `read_tsc` | Closure-complete |
| `acpi_pm_read` | Port I/O `IN32rr` lowering (P) |
| `read_hpet` | Linked compilation needs segmented `MOV32rm` storage (P) |
| `dummy_clock_read` | Unresolved `local_clock` dependency |
| `jiffies_read` | External `.data..cacheline_aligned` section |

Unknown update destinations, unknown writes and NULL initialization keep APIC
open despite its two observed targets being admitted. Closing clock's target
set still leaves four target dependencies unfinished. APIC NULL definitions
require initialization before use; they supply no return-zero target.

Focused source-effect checks preserve **217 store / 587 pointer-value rows**,
including **126 nonzero native identities**. Unresolved stores: scheduler 19,
reclaim 16, page free 12, allocator 11/9/10 (**77 total**). Requiring source
array-index bounds reopens nine unsafe data exclusions. Complete native
alternatives, source bounds and empty intervals constrain effects; unknown
inputs, changed layouts/strides, overruns and unguarded NULL arms supply no
pointer authority. Both leading target sets remain open.

Active WK 001808 ranks APIC at **8,737 compiled roots**; full admission and
closure verdicts are pending. These counts use a different compiled cohort
from completed WK 212020.

The updater's two local pointer-slot stores no longer contribute global
callback effects: their merged addresses have only bounded, noncapturing
readers. All other **65 hub/update rows** and **804 core rows** are unchanged.
Remaining unknown updates/writes keep both leading bindings open; no immediate
closure gain is predicted. Compiler controls cover foreign domains, writes,
capture, overruns, callback views and advancing cycles. Acceptance awaits WK.
Raw: `results/sc-key-escape-20261010.tar.gz` (`key-delta.json`, `stores-delta.json`,
`summary.json`, compiler-control logs). The externally visible APIC key remains
subject to unknown writers; its IR users alone do not prove exclusivity
(`uses.json`). No KVM differential or admission credit.

Raw ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target replay: `results/sc-hub-verdicts-20261010.tar.gz`
(`bindings.json`, `verdicts.json`, `hubs.json`, `checks.json`, `check.py`).
Source checks: `results/sc-integer-address-erasure-20261010.tar.gz`
(numeric address-origin repair; all 804 focused rows unchanged);
`results/sc-array-index-effects-20261010.tar.gz`;
`results/sc-indexed-code-erasure-20261010.tar.gz`;
`results/sc-array-member-effects-20261010.tar.gz`.
Earlier immutable-array specialization and compiler controls: [STATUS.md](../archive/experiments/sc-static-calls/STATUS.md),
`results/sc-private-callback-dependencies-20261009.tar.gz`.


## Callback producer priority before condensation

# SC call barriers, ranked against CORE.md

WK 212020 graph: **2,081 core image members / 21,462 image roots**.
M2's existing reachability tool counted distinct roots reaching recorded open
owners. Sets overlap; earlier C++ site projections can overcount owners with
mixed open/closed calls. These are priorities, not predicted admissions.

| Binding / value source | Core roots | Image roots |
| --- | ---: | ---: |
| `struct clocksource.read` | 1,491 | 14,389 |
| `struct fwnode_operations.get_parent` | 1,490 | 14,367 |
| `struct fwnode_operations.put` | 1,490 | 14,364 |
| `struct pmu.pmu_enable` | 1,489 | 14,353 |
| `struct pmu.pmu_disable` | 1,489 | 14,352 |
| `struct regex.match` | 1,489 | 14,349 |
| `struct fwnode_operations.get` | 1,488 | 14,352 |
| `struct event_command.count_func` | 1,488 | 14,348 |
| `struct event_command.trigger` | 1,488 | 14,348 |
| `struct pmu.del` | 1,488 | 14,348 |
| `struct wait_queue_entry.func` | 1,486 | 14,349 |
| `__SCK__apic_call_read` | 1,485 | 14,368 |

**First priority:** APIC read blocks **8,895 compiled closures**;
`ktime_get_with_offset` blocks **8,890** through open clock read.
No SC-owned admission regressions in completed WK 001808.

| Observed target | WK 001808 next barrier |
| --- | --- |
| `native_apic_mem_read`, `noop_apic_read` | Closure-complete |
| `read_tsc` | Closure-complete |
| `acpi_pm_read` | Port I/O `IN32rr` lowering (P) |
| `read_hpet` | Segmented `MOV32rm` needs typed CPU/context storage (U) |
| `dummy_clock_read` | Unresolved `local_clock` dependency |
| `jiffies_read` | External `.data..cacheline_aligned` section |

Unknown update destinations, unknown writes and NULL initialization keep APIC
open despite its two observed targets being admitted. Closing clock's target
set still leaves four target dependencies unfinished. APIC NULL definitions
require initialization before use; they supply no return-zero target.

Focused source-effect checks preserve **217 store / 587 pointer-value rows**,
including **126 nonzero native identities**. Unresolved stores: scheduler 19,
reclaim 16, page free 12, allocator 11/9/10 (**77 total**). Requiring source
array-index bounds reopens nine unsafe data exclusions. Complete native
alternatives, source bounds and empty intervals constrain effects; unknown
inputs, changed layouts/strides, overruns and unguarded NULL arms supply no
pointer authority. Both leading target sets remain open.

Completed WK 001808: **2,813 own-body / 2,605 closure-complete**. Its
53 admission losses classify as U/V under WK's cause tool; none is SC-owned.
The new producer rule awaits the next round. Raw replay:
`results/sc-wk-hubs-20261010.tar.gz` (summary, losses, target verdicts).

Two RCU callback stores in the tracepoint registration writer now resolve to
`struct callback_head.func`, with compatible target prototypes; eight other
stores are unchanged. The type walk follows the first flexible-tail record
without inferring capacity. Raw: `results/sc-hub-source-20261010.tar.gz`
(`delta.json`, `summary.json`, controls). Both leading bindings remain open;
no predicted immediate gain, WK acceptance and KVM differential pending.
Earlier local-address repair: `results/sc-key-escape-20261010.tar.gz` (two of
67 hub rows changed; 804 core rows unchanged). APIC's external key's visible
users do not prove exclusivity.

Raw ranking: `results/sc-core-container-effects-20261010.tar.gz` (`priority/`).
Target replay: `results/sc-hub-verdicts-20261010.tar.gz`
(`bindings.json`, `verdicts.json`, `hubs.json`, `checks.json`, `check.py`).
Source checks: `results/sc-integer-address-erasure-20261010.tar.gz`
(numeric address-origin repair; all 804 focused rows unchanged);
`results/sc-array-index-effects-20261010.tar.gz`;
`results/sc-indexed-code-erasure-20261010.tar.gz`;
`results/sc-array-member-effects-20261010.tar.gz`.
Earlier immutable-array specialization and compiler controls: [STATUS.md](../archive/experiments/sc-static-calls/STATUS.md),
`results/sc-private-callback-dependencies-20261009.tar.gz`.

[Full report](2026-10-10-sc-static-calls-rounds.md#key-escape-priority-before-condensation). [Audit](../../results/docs-cleanup-sc-key-escape-priority-20261010.tar.gz).
