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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure | 56 | 56 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest increment/decrement closure: 2 compiled/2 admitted/2 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- Source locked fetch-add, CAS, saturation store and ordering stay intact.
  Private numeric protocol only; ownership/destruction/concurrency unproved.
- Independent formula: 171 initial counts, 4 successful decrements,
  526 saturated final counts; intermediate state, guards and padding checked.
- Canonical: 166 analyzed insns, unchanged limits; 3 JIT/460 bytes.
  Both complete source bodies have actually loaded FUNC BTF records.
- C++ --names joins exact LLVM symbols with unambiguous debug/BTF names;
  missing/empty/duplicate names refused. Fix preserves the exact object.
- Host: 5 name and 13 parameter/global controls, 302 current M2 tests pass.
  First post-execution name-join failure retained; no suffix guessing.
- U 60→61 compiled/admitted/running; numeric counter coverage 4→5;
  one new image body, decrement repeats. Private writes stay 56.
  [Result](REFCOUNT-INC-CLOSURES.md); no rollout or kernel change.
- Raw: results/u-refcount-inc-closures-20261007.tar.gz; cited source/oracle/
  final IR and objects stay in .build/u-refcount-inc-closures/.
- Bed e5604910b/canonical 2d3e88d9f; removal delivered; producers 0/82.
- M2 published 84/21,462 after key erasure; increment awaits its own join.
  No inferred traced credit. Complete subsystem/switching admissions/boot: 0.
- Next: owned producer/destructor closures; retry bounds/synchronization open.
