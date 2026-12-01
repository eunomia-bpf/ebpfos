# Ready complete-dependency compilation gains: selected L1 KVM feedback

Raw: `results/wk-ready-gains-20261011T0709/`; [CSV extract](wk-ready-gains-20261011T0709.csv). Parent: `results/wk-20261011T052645Z/`; prior audited compilation/verdicts: `results/wk-20261011T020934Z/`. The [complete compiler checkpoint](wk-20261011T052645Z-compiler-checkpoint.md) emits 451 newly compiled originals with zero compilation losses. Original/debug-name joins define that population; numeric ID prefixes are not used. The selection checks every gain's complete source graph and prepared-object availability before seeing outcomes.

At selection, **182** gains are not yet prepared, **241** prepared gains have an uncompiled source callee, **one** has an unavailable binding, and **27** have ready objects with all source dependencies compiled and no unavailable/indirect edge. Only those 27 are loaded in this bounded control; the other 424 are explicitly outside its verifier denominator. The earlier census had 183 unprepared/240 missing-callee roots; the live sole controller completed one more before this recorded selection. No outcome-based filtering occurs. Missing bodies stay **dependency not compiled**, with no placeholders or synthetic replacement bodies. Excluded graph statuses are source/preparation observations, not verifier rejections or a forecast of gains.

The 27-root cohort measures **27 compiled / seven own-body admitted / seven selected closure-complete lower bound**; 20 roots have named rejections. The admitted roots are `cpuhp_should_run`, `intel_get_arch_pebs_data_config`, `intel_perf_event_update_pmc`, `rcu_cpu_kthread_should_run`, `rcu_is_cpu_rrupt_from_idle`, `single_task_running`, `tick_is_oneshot_available`. Actual named source-member checks satisfy this selected fixed point; the rest of the image remains unknown. Each selected root previously failed compilation at the CPU/context-storage binding requirement. The parent changes multiple compiler artifacts, descriptor image and metadata, so the seven admissions cannot be assigned to a single rule or called a whole-image delta. Full headline remains 15,578 compiled / 2,545 admitted / 2,398 closed pending the sole parent's audit. Entries are never executed and no BusyBox/boot evidence follows.

The existing whole BPF ELFs contain real compiled callees as global subprograms, except compiler-retained static helpers checked in caller context. Frozen loader/result codec, exact field authority and original/debug names come from the parent. No compiler, IR reader or preparation call repeats; parent rows remain untouched. Whole-load return codes and per-subprogram named verdicts are kept separately. All **27 loads are fresh KVM**, zero verdict reuse, in one ordinary four-vCPU, 4,096-MiB batch. Actual image SHA256 `02f0344391264e5dd7de3d15a8ed600074cfe9f6887c734bbeaa8481accb4e89`, BTF `e2bce75af19bc3c3f5614db6e28880e7da0c72183748aef5f455a2a3537abea3`, loader `a0c3a1241da90f396f2a8dcc2fe281286b0823d511422cc6d6a29d46aa191680` are retained; configuration and verifier limits match the [image readback](wk-typed-store-image-9aa2fda47.md).

The load protocol mounts sysfs before loading, matching the recent mounted regression controls but differing from the still-running parent's frozen unmounted protocol. Its exact receipts enter the experiment cache with that protocol; the old parent or different descriptor image cannot reuse them. Load/transport/cache phase takes **7.984864s**; broader selected census/control **51.667353s**, before serialization/audit/publication. Neither is a whole-image incremental rerun clock. The last complete one-plugin replay remains 34.37 minutes, target unmet.

Independent readback reparses **27 complete raw triplets**, **30 named subprogram records**, actual parent object bytes and exact object/image/BTF/loader/protocol keys, ten own-body/load fields and the partial fixed point. It also reproduces all **451** selection records and the excluded blocker ranking from the complete source graph. All match in **34.774259s** without new compiler/KVM calls. Executed control/audit/publication recipes, runner source, compressed tables and actual serial/archive output retain evidence.

Selected normalized causes rank alone; idiom sets and raw diagnostic breakdowns remain in `result.json.gz`. Eleven roots stop at a memory store with no diagnostic; this is no evidence of a common semantic cause beyond that observed stop.

| Normalized cause | Selected functions | Owner |
|---|---:|---|
| verifier stopped at memory store without diagnostic | 11 | U |
| memory_bounds: access beyond BTF type bounds | 2 | V |
| memory_bounds: invalid access to memory, mem_size=# off=# size=# | 1 | V |
| offset_bounds: value -# makes ptr_ pointer be out of bounds | 1 | V |
| other: cannot access ptr member events with moff # in struct cpu_hw_events with off # size # | 1 | V |
| pointer_provenance: # invalid mem access '<symbol>' | 1 | V |
| pointer_provenance: # invalid mem access 'mem_or_null' | 1 | V |
| return_abi: At subprogram exit the register # is not a scalar value (ptr_or_null_) | 1 | V |
| return_abi: At subprogram exit the register # is not a scalar value (rdonly_mem) | 1 | V |
| inline assembly (explicit total) | 0 | P/U |
| codegen: unimplemented opcode | 0 | U |
| dependency not compiled | 0 | callees |

The source-selection population separately records 241 prepared roots with **dependency not compiled** and one with **unavailable body or binding**. Their highest blocking callees/bindings are ranked by functions blocked, with overlapping sets; counts cannot be summed or interpreted as predicted admissions. Complete ranks remain in `selection.json.gz`; top 25 are in the CSV.

| Blocking callee/binding | Prepared gains blocked | State |
|---|---:|---|
| `clockevents_shutdown` | 234 | not compiled |
| `__ebpfos_bound_apic_call_read` | 233 | unavailable body or binding |
| `__ebpfos_bound_apic_call_write` | 233 | unavailable body or binding |
| `clockevents_exchange_device` | 233 | not compiled |
| `event_sched_out` | 233 | not compiled |

The sole whole-image controller continues; the verified e87ba7d05 descriptor image and subsequent one-plugin timing replay remain queued. Only this diagnostic's derived load-object symlinks and private loader/codec scratch are retired after analysis and CSV publication. Parent objects, exact cache receipts and compressed raw remain. No canonical IR, BTF or image is copied.

After analysis and CSV publication `d49d7ea54` reached `origin/main`, retirement removed 27 derived load-object symlinks and two private loader/codec files (5650696 bytes). All 27 parent objects, exact verdict cache receipts, compressed per-function/named tables and raw KVM records remain. `retirement.json.gz` and its recipe retain the readback. No parent unit/object, canonical input or other workstream’s output was removed.
