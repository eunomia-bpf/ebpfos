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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear | 42 | 42 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest clearing prototype: 3 original bitmap bodies compile, 0 admitted,
  0 running. LLVM's standard dynamic memset loops expose two clearing sites;
  the original right-shift word loop loses its coupled bound at stock load.
- Four-vCPU bed and fresh canonical load reject at value_size=144/off=144;
  disabling LLVM loop strength reduction also rejects. No BPF cases execute.
- Separate native oracle: 1,024 cases; differential pairs 0, differences
  unmeasured. Eleven memory-loop controls/16,705 host cases per arm and 263
  M2 host tests pass. These host diagnostics grant no idiom coverage.
- Attempted pilot compiled 0→3, admitted/running 0→0. Completed U remains
  46/46/46; writes 42 plus four numeric reference-counter bodies.
  [Failure report](BITMAP-SHIFT-CLOSURES.md); no rollout or kernel change.
- Raw: results/u-bitmap-shift-closures-20261007.tar.gz; source/final bitcode
  and rejected objects retained in .build/u-bitmap-shift-closures/.
- Latest successful closures: [bitmap ranges](BITMAP-RANGE-CLOSURES.md), two
  compiled/admitted/running; 1,024 paired four-vCPU cases, zero differences.
- M2 published 67/21,462 (79ce14ae joins prior range/descriptor evidence).
  This failed pilot adds zero. Subsystem/switching admissions and boot: 0.
- Shared authority/ownership transfer/context producers remain unproven.
  [Preemption diagnostic](CONTEXT-DIAGNOSTIC.md) grants no context/admission.
- Next: a source-equivalent coupled loop-bound form, then complete shared
  ownership/context effect closures; no presumed counter equalities.
