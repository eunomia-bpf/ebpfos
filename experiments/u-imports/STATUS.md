# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64, pcpu_chunk_populated, pcpu_chunk_depopulated, alps_decode_pinnacle, alps_decode_rushmore, alps_decode_buttons_v3, crng_fast_key_erasure, __kfifo_init, __kfifo_in, __kfifo_out, __kfifo_out_peek | 60 | 60 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate, refcount_inc.3570 | 5 | 5 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Same original FIFO closure, 32-byte caller: 4/0/0→4/4/4 compiled/admitted/
  running versus the recorded previous C++ plugin; original backing was 64 bytes.
- C++ exhaustively transfers source-bounded scalar domains and preserves
  selector/shift correlation. Every caller contributes; no sampled inputs,
  source clipping, runtime guards, verifier change or native dependency.
- Executable undef/poison origins excluded before ordinary inlining can erase
  them, through the connected defined call context; debug-only undef ignored.
- Source mask now ≤15. Logical capacity 8/16. Six scalar fields, one pointer
  store, two borrowed byte paths, four output paths and source barriers stay.
- Separate four-vCPU native/BPF guests: 1,024 identical paired cases;
  fresh canonical stock admission: 25,093 insns, unchanged 1M limit.
- Independent review checks 51,200 values per guest, all buffers/guards/cursors;
  338 wrapped puts, 680 wrapped reads/peeks. 5 JIT/2,547 bytes include fixtures.
- Nine finite-domain controls/1,028 host cases, existing 8,192 scalar cases,
  10,144 minimum-distance pairs and 318 M2 host tests pass. Failed controls kept.
- U distinct bodies remain 65/65/65 (+0); private writes 60. General locks,
  allocation/ownership and lifetime references stay zero. No rollout/kernel edit.
- The 16-byte caller still rejects on a split-copy offset/length relation.
  Arbitrary extents, shared authority/publication and concurrency stay open.
  [Design/result](KFIFO-BOUNDS-CLOSURES.md); separate original-source oracle.
- Raw: results/u-kfifo-tight-20261007.tar.gz; cited source/oracle/final IR
  and object stay in .build/u-kfifo-tight-closures/; unused outputs pruned.
- Latest M2: 91/21,462 (`d0a17b51`); initial FIFO independently joined (+4).
  No new distinct or traced credit here. Complete subsystem/switch/boot: 0.
- Next: producer/consumer offset relations, owned producer/destructor closures.
