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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor | 40 | 40 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest original bitmap writers: 3 compiled/3 admitted/3 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- C++ records argument-dependent integer-buffer writes symbolically;
  source loops, four stores and masks remain. Annotations grant no bounds.
- Full 144-byte state plus intermediate words match at 257 bit counts and
  four alias modes; fresh canonical stock load has all three source FUNCs.
- Canonical: 5,110 analyzed instructions, unchanged budget; 4 JIT/1,673 bytes.
  Oversized fixture refused at allocation boundary; unsafe native case unrun.
- Bed `e5604910b`/canonical `2d3e88d9f`; saved IR/BTF/config/map, no binding.
- Host: 118 write/placement controls and 251 current M2 tests pass.
- U source contributions: compiled/admitted/running 41→44 (+3 each).
  [Result](BITMAP-WRITE-CLOSURES.md); writes 37→40. No new traced credit.
- Raw: `results/u-bitmap-write-closures-20261007.tar.gz`; cited artifacts in
  `.build/u-bitmap-write-closures/`. Removed producers stay 0/82; no rollout.
- Private instances only; shared authority, ownership transfer, SMP and boot
  remain unproven. M2 published: 59/21,462, awaiting the bitmap evidence join;
  its join excludes two inlined queue roots. Subsystem/switching admissions: 0.
- [Preemption diagnostic](CONTEXT-DIAGNOSTIC.md) keeps opaque effects unresolved;
  it grants no context or admission. General lock/owned producers stay open.
- Next: source bitmap range setters/clearers, then shared ownership/context.
