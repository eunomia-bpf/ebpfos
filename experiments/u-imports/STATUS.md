# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure, __kfifo_init, __kfifo_in, __kfifo_out, __kfifo_out_peek, __kfifo_in_r, __kfifo_out_r, __kfifo_out_peek_r, __kfifo_len_r, __kfifo_skip_r, kfifo_out_copy_r | 66 | 66 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- New original record FIFO closure: 7 compiled / 7 stock admitted / 7 running;
  repeated constructor plus six new source bodies. U total 65/65/65→71/71/71.
- C++ sections/MC lifting, BTF write declarations, ordinary constructor
  inlining and private scalar facts suffice; no new compiler or kernel rule.
- One- and two-byte source headers, 8/16 logical capacity in private 64-byte
  backing. Source producer creates every record; shared copy callee stays.
- 16 original write records, including header/payload, length output and
  cursor fields. All six source subprogram FUNC records plus constructor
  source scopes survive. No native import/helper or verifier change.
- Separate four-vCPU native/BPF guests: 1,024 identical paired cases;
  fresh canonical stock admission: 39,939 insns, unchanged 1M limit.
- Independent byte-array review checks 51,200 values per guest; 261 wrapped
  puts, 18 wrapped headers, 660 rejected puts, 126 empty-payload records,
  277 truncated reads, 289 truncated peeks and 694 whole-record skips.
- Eight JIT functions / 3,130 bytes include driver/observer. All guards and
  observed bytes agree; 318 M2 host tests pass. 55MB unused outputs pruned.
- General locks, allocation/ownership and lifetime references stay zero.
  Shared publication/concurrency, arbitrary extents and element sizes open.
- [Design/result](KFIFO-RECORD-CLOSURES.md); complete separate source oracle.
  Earlier [32-byte proof](KFIFO-BOUNDS-CLOSURES.md) stays; 16-byte copy still rejects.
- Raw: results/u-kfifo-record-20261007.tar.gz; cited source/oracle/final IR
  and object stay in .build/u-kfifo-record-closures/; unused outputs pruned.
- Latest M2: 91/21,462 (`d0a17b51`), unchanged pending independent record join.
  Zero BusyBox-traced credit. Complete subsystem/switch/views/boot: 0.
- Next: shared field authority, owned producer/destructor and lock closures.
