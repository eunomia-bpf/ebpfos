# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Final stopped-lane route recipes and generated kfifo bindings removed;
  C++ linking, lifter/idiom passes and separate oracle fixtures stay.
  Raw: `results/u-final-route-removal-20261007.tar.gz`; producers 0/82.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head | 37 | 37 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Typed private borrows retain original stores; types grant no ownership.
- Latest original queue constructors: 2 compiled/2 admitted/2 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- Fresh canonical stock load: 6,430 analyzed instructions/1 JIT subprogram;
  both source bodies survive inlined in the loaded driver. No undefined symbol.
- Bed `e5604910b`/canonical `2d3e88d9f`; saved IR/BTF/config/map, no binding.
- Host: 113 write/placement controls and 237 M2 tests passed in the queue run;
  initial caller-frame spill refusals preserved.
- U source contributions: compiled/admitted/running 39→41 (+2 each).
  [Result](QUEUE-INIT-CLOSURES.md); writes subset 35→37. No new traced credit.
- Raw: `results/u-queue-init-closures-20261007.tar.gz`; cited artifacts in
  `.build/u-queue-init-closures/`. Removed producers stay 0/82; no rollout.
- Private instances only; shared authority, ownership transfer, SMP and boot
  remain unproven. M2: 59/21,462 (`b9c45460`); its current join excludes
  inlined roots. Complete subsystem/switching admissions: 0; boot untested.
- Latest: read-only preemption analysis stops assuming opaque calls/assembly
  have no effect; two real lock summaries now unresolved, source unchanged.
  [Diagnostic](CONTEXT-DIAGNOSTIC.md): 18 controls, retained ELF/entry/runtime
  checks pass. Raw: `results/u-context-diagnostic-20261007.tar.gz`.
- This step adds 0 compiled/admitted/running; latest KVM evidence stays queue.
- Next: compiled locking/ownership protocols beyond private construction.
