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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3 | 55 | 55 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest ALPS masked-write closure: 3 compiled/3 admitted/3 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- C++ declares ten whole bitfield updates and twelve scalar writes,
  with bit ranges separate from physical byte stores. Instructions unchanged.
- Private 40-byte record; both decoder orders, all flag bytes, 512 aliased
  packet cases, full intermediate/final state and guards observed.
  Shared packed-field authority, synchronization and driver lifetime unproved.
- Canonical: 1,759 analyzed insns, unchanged limits; 4 JIT/1,995 bytes.
  All three source bodies have actually loaded FUNC BTF records.
- Host: 93 existing write/12 bitfield/12 register-result/8 borrow checks
  and 289 current M2 tests pass. Old compiler refuses this masked source.
- U 56→59 compiled/admitted/running, private write/consumer coverage 52→55;
  two new image bodies, buttons repeats V. Two queue diagnostics included.
  [Result](MASKED-WRITE-CLOSURES.md); no rollout or kernel change.
- Raw: results/u-masked-write-closures-20261007.tar.gz; cited source/prepared
  oracle/final/objects stay in .build/u-masked-write-closures/.
- Bed e5604910b/canonical 2d3e88d9f; removal delivered; producers 0/82.
- M2 published 77/21,462; new arithmetic/accounting/ALPS proofs await its join.
  No inferred traced credit. Complete subsystem/switching admissions/boot: 0.
- Next: prove shared authority/ownership/context producer/consumer closures;
  [preemption diagnostic](CONTEXT-DIAGNOSTIC.md) grants no context/admission.
