# Declared native set

Operator decision, 2026-10-12:

> “按我说的做” — “先不要上限” — “也不需要报两套数字, 最好这个 声明过的原生集合 不超过 200 个函数” — “不要改原文”

This is the plan for the current stage (operator: “补充说明这是目前的阶段性方案,
后面在思考如何进一步做”); how to go further from here will be decided later.

This page records the decision on its own; the existing documents keep their
wording. Where they say that native code and eBPF do not coexist, this page
is the operator's later decision for the functions listed below.

## What it is

- A declared list of Linux functions that stay as the original native code
  and are called from compiled eBPF through kfuncs registered by the L1
  kernel. Their source is unchanged; nothing is rewritten by hand.
- Target size: at most 200 functions. There is no hard cap.
- Every call into the set is checked by the verifier against the kfunc
  prototype (argument types, nullability, trusted pointers, reference
  acquire and release, pointer and byte-count pairs). The bodies run as the
  original Linux code and are not replaced at run time.
- Everything outside the set is unchanged: compiled automatically,
  verified, and switchable by the runtime.

## Assembly in this stage

Operator, 2026-10-12: “kprog / koperation 的要不先不急着做, 这些涉及底层汇编的先用
kfunc 替代? 顶部的系统逻辑用 ebpf”. In this stage no new KOperations are
built: functions whose bodies are low-level assembly (inline or in .S files)
are provided as kfuncs from the declared set, and the system logic above
them is compiled to eBPF. KOperations already landed stay as they are.

## How entries are chosen

- Primary candidates (operator, 2026-10-12: “有些底层的函数可以用 kfunc 代替” —
  “就是和硬件打交道的汇编的那些”): functions whose bodies talk to hardware
  through assembly: interrupt-flag changes, control and descriptor-table
  registers, MSRs, port I/O, the user-access window, trap instructions,
  TLB and cache maintenance. Take the smallest out-of-line function around
  the instruction so its callers stay eBPF; where Linux inlines the
  instruction sequence into a caller, the original sequence is emitted as a
  small native function and registered, without rewriting it.
- From WK's blocking-callee ranking: functions that block the most
  compiled functions and whose eBPF form is not admitted yet.
- Each entry records the function, the current blocking cause, and the lane
  that owns its eBPF form. An entry leaves the set when its eBPF form is
  admitted.

## Measurement

One set of numbers: WK's headline counts a kfunc call into the declared set
as a satisfied dependency.

## Entries

| Function | Blocking cause when added | Owner of the eBPF form |
|---|---|---|
| `_copy_from_user` | nullable pointer arithmetic after the access window | V / P |
| `copy_from_kernel_nofault` | maybe-NULL argument to a trusted parameter | V |
| `__mod_zone_page_state` | maybe-NULL memory access | U |
| `_prb_read_valid` | maybe-NULL pointer arithmetic | U |
| APIC read/write binding targets | target set not closed | SC |
| `__const_udelay` | 13,230 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get_with_offset` | 13,206 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_property_read_int_array` | 13,205 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `strncpy_from_user` | 13,204 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `native_write_cr4` | 13,203 compiled roots blocked: assembly: opcode=MOV64cr; control-register transfer requires its image descriptor | P |
| `ktime_get_real_ts64` | 13,201 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_get_next_child_node` | 13,200 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get` | 13,200 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `strnlen_user` | 13,200 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `__next_mem_range` | 13,199 compiled roots blocked: codegen: unsupported argument ABI | V |
| `__ns_ref_active_get` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__ns_ref_active_put` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__wake_up_common` | 13,199 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `check_zeroed_user` | 13,199 compiled roots blocked: assembly: opcode=STAC; effect instruction requires its lowering: STAC | P |
| `__irq_disable` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__irq_domain_activate_irq` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__next_mem_range_rev` | 13,198 compiled roots blocked: codegen: unsupported argument ABI | V |
| `__vfs_getxattr` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `_prb_commit` | 13,198 compiled roots blocked: assembly: opcode=STI; effect instruction requires its lowering: STI | P |
| `clockevents_shutdown` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `filter_match_preds` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `folio_mark_dirty` | 13,198 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `kallsyms_lookup_names` | 13,198 compiled roots blocked: codegen: BPF stack limit exceeded | U |
| `native_io_delay` | 13,198 compiled roots blocked: assembly: opcode=OUT8ir; function reads incoming state not bound by its caller ABI: unbound.register.0 | V |
| `__d_lookup_rcu_op_compare` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__perf_event_stop` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `__rdgsbase_inactive` | 13,197 compiled roots blocked: assembly: opcode=SWAPGS; effect instruction requires its lowering: SWAPGS | P |
| `__vfs_removexattr` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `bpf_selem_unlink_storage_nolock_misc` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `clockevents_exchange_device` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `cpuidle_play_dead` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `default_idle` | 13,197 compiled roots blocked: assembly: opcode=VERWm; memory instruction requires its lowering: VERWm | P |
| `event_sched_out` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `event_triggers_call` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `fwnode_property_present` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `hlt_play_dead` | 13,197 compiled roots blocked: assembly: opcode=VERWm; memory instruction requires its lowering: VERWm | P |
| `irq_chip_compose_msi_msg` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `ktime_get_real_ts64_mg` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `mwait_idle` | 13,197 compiled roots blocked: assembly: opcode=VERWm; memory instruction requires its lowering: VERWm | P |
| `play_dead_common` | 13,197 compiled roots blocked: assembly: opcode=CLI; effect instruction requires its lowering: CLI | P |
| `special_mapping_close` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `special_mapping_fault` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `special_mapping_mremap` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |
| `trace_init_iter` | 13,197 compiled roots blocked: types: LLVM ERROR: unresolved indirect call target set before BPF code generation | SC |

WK extends this table from its ranking, staying within the 200-function target.

The ranked extension contains 44 additional original-source functions: **50 functions total**, including the first six. Counts are overlapping compiled roots blocked in completed `wk-20261012T115821Z`; every added entry has no admitted eBPF form in that cohort. [Ranking/CSV and accounting evidence](history/wk-runs/wk-native-set-accounting-20261012.md). Native registration and admission gains remain pending; these counts are not projected gains.

APIC calls use the original `__SCT__apic_call_read` and
`__SCT__apic_call_write` dispatch entries, with BTF prototypes preserved from
`struct apic.read` and `struct apic.write`. Their register argument is checked
against `arg:max:4092` and `arg:align:16`: the complete 32-bit access stays in
the 4 KB APIC page and uses the native register stride. These are argument
checks on the original native API; no driver body or trampoline is wrapped.
The current validation configuration disables x2APIC; these MMIO bounds do
not establish the supported MSR register set for an x2APIC configuration.
