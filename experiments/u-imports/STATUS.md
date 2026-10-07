# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `f8a56e728`: libbpf arena adapter removed; static/shared build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure, __kfifo_init, __kfifo_in, __kfifo_out, __kfifo_out_peek, __kfifo_in_r, __kfifo_out_r, __kfifo_out_peek_r, __kfifo_len_r, __kfifo_skip_r, kfifo_out_copy_r | 66 | 66 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Removal audit found libbpf's component-specific arena-unmapping adapter.
  It is removed; ordinary upstream mappings/loading and L1 authority tables stay.
- Static/shared libbpf builds before/after; fresh standard loader compiles
  with -Wall -Wextra -Werror. No in-kernel or verifier code changed.
- New loader repeats the unchanged seven-body original FIFO record proof:
  7 compiled / 7 admitted / 7 running. U stays 71/71/71 (+0 cleanup).
- Separate four-vCPU native/BPF guests: 1,024 identical paired cases;
  fresh canonical stock admission: 39,939 insns, unchanged 1M limit.
- Independent record review checks 51,200 values per guest, including header
  wrapping, truncation, rejection, empty payloads and whole-record skips.
- Same eight JIT functions / 3,130 bytes and six source FUNC bodies plus
  constructor scopes. All guards/bytes agree; 322 M2 host tests pass.
- Complete traced file_close_fd_locked→__put_unused_fd closure examined:
  two non-LOCK btrq updates and a btq read remain unlifted. No partial
  compilation/admission/runtime credit; instructions need faithful caller context.
- General locks, allocation/ownership and lifetime references stay zero.
  Shared publication/concurrency, arbitrary extents and element sizes open.
- [Removal/result](../../docs/history/2026-10-06-transitional-removal.md#residual-component-arena-loader-adaptation--2026-10-07).
  [Latest source proof](KFIFO-RECORD-CLOSURES.md); 16-byte normal FIFO still rejects.
- Raw: results/u-libbpf-removal-20261007.tar.gz; fresh library/loader retained
  in .build/u-clean-libbpf/; 34MB completed build outputs pruned.
- Latest M2: 92/21,462 (`84b724b3`), +1 from that lane's original copy proof,
  +0 cleanup. Record proof awaits independent join; zero new traced credit.
- Complete subsystem/switch/views/boot: 0. Next: faithful bitmap instructions,
  shared field authority, owned producer/destructor and lock closures.
