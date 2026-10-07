# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `f8a56e728`: libbpf arena adapter removed; static/shared build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure, __kfifo_init, __kfifo_in, __kfifo_out, __kfifo_out_peek, __kfifo_in_r, __kfifo_out_r, __kfifo_out_peek_r, __kfifo_len_r, __kfifo_skip_r, kfifo_out_copy_r, __kfifo_out_linear, __kfifo_out_linear_r | 68 | 68 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- New complete linear-output closure: 9 compiled / 9 admitted / 9 running,
  including two new distinct source exports. U moves 71→73 in all three.
- Private writes 66→68; numeric counters five; general locking/ownership zero.
- Original producer constructs headers; both linear consumers run with tail
  cells and NULL tails before consumption, after peek and after draining.
- Separate four-vCPU native/BPF guests: 1,024 identical paired cases;
  independent review checks 75,776 values per guest and rejects five corruptions.
- 1,684 empty tails stay untouched; 90 record tails retain unmasked cursors;
  174 ordinary lengths clip at wrap; all backing, input, output and guards match.
- Exact-object fresh canonical stock admission: 59,282 insns, unchanged 1M
  limit; states13/2,098/537. Eight original FUNC bodies plus constructor scopes;
  ten JIT functions / 4,245 bytes. No external source implementation.
- Existing C++ rules: 18 writes, seven resolved assembly sites, 35 scalar facts;
  no new product compiler/L1 rule.
- Fresh delivered libbpf used; all 31 retained producer/artifact hashes agree.
  All 327 current M2 host tests pass. Own unused build outputs: 247.2MB pruned.
- [Design/result](KFIFO-LINEAR-CLOSURES.md); raw results/u-kfifo-linear-20261007.tar.gz;
  source/oracle/final IR, exact object and tools: .build/u-kfifo-linear-closures/.
- Latest published M2 remains 92/21,462 (84b724b3); two new bodies await its
  independent join. No new BusyBox-traced credit or inferred caller admissions.
- Shared authority, contiguous-view lifetime, concurrency, arbitrary sizes,
  allocation/free and synchronization remain unproved; 16-byte normal FIFO rejects.
- Complete subsystem/switch/views/boot: 0. Next: faithful caller-context
  bitmap lifting and original owned producer/destructor and lock closures.
