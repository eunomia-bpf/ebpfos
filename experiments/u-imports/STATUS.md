# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Final stopped-lane route recipes and generated kfifo bindings removed;
  C++ linking, lifter/idiom passes and separate oracle fixtures stay.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure, __kfifo_init, __kfifo_in, __kfifo_out, __kfifo_out_peek | 60 | 60 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Original FIFO constructor/consumers: 4 compiled/4 admitted/4 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- C++ declares exact source byte paths through borrowed pointer cells, and
  ordinarily inlines private constructors into actual caller stack storage.
- Private analysis proves unsigned minimum distances across all callers;
  constant identity masks retain the bound, source copy lengths and barriers.
- Independent review: 51,200 values per guest; 338 wrapped puts and 680
  wrapped reads/peeks. Full input/backing tails, cursors and guards checked.
- Canonical: 25,368 analyzed insns, unchanged limits; 5 JIT/2,559 bytes
  include fixture functions. Constructor has 51 surviving inlined source scopes.
- Host: 12 byte-cell/10 placement/7 minimum controls, scalar-range and
  write-contract suites, 311 M2 tests pass. Failed loads retained.
- U 61→65 compiled/admitted/running; private writes 56→60. General locks,
  allocation/ownership and lifetime references stay zero. No rollout/kernel edit.
- Caller backing is 64 bytes, logical capacity 8/16; earlier 16-byte caller,
  arbitrary extents, shared publication and concurrency remain unproved.
  [Result](KFIFO-SOURCE-CLOSURES.md); independent source oracle stays separate.
- Raw: results/u-kfifo-source-closures-20261007.tar.gz; cited source/oracle/
  final IR and objects stay in .build/u-kfifo-source-closures/.
- M2 published 86/21,462 after module-store replay; new FIFO closure awaits its join.
  No inferred traced credit. Complete subsystem/switching admissions/boot: 0.
- Next: owned producer/destructor closures; retry bounds/synchronization open.
