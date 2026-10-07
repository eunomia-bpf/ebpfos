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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement | 45 | 45 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest original bitmap shifts/complement: 3 compiled/3 admitted/3 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- Generic C++ restores an absolute-index exit only under a proved dominating
  unsigned bound; no new guard/permission. Existing dynamic clearing remains.
- Standard index-preserving codegen is needed; flag-only and default-codegen
  controls fail. Five stores remain; all 144 state/guard bytes are observed.
- Canonical: 3,904 analyzed insns, unchanged limits; 4 JIT/1,926 bytes,
  all three source FUNCs loaded. Native source keeps its original exits/memset.
- Host: 13 coupled-bound controls, 65,536 eight-bit pairs/257 32-bit spans
  per arm, and 271 current M2 tests pass. These are bounded diagnostics.
- This pilot compiled 3→3, admitted/running 0→3. Completed U 46→49 each;
  writes 42→45. Aggregate includes two inlined queue-body diagnostics.
  [Result](BITMAP-SHIFT-BOUNDS.md); no rollout or kernel change.
- Raw: results/u-coupled-bounds-20261007.tar.gz; cited source/final/objects
  retained in .build/u-bitmap-shift-closures/ (one active build directory).
- Bed e5604910b/canonical 2d3e88d9f; removal delivered; producers 0/82.
- M2 published 67/21,462; three new source admissions await its evidence join.
  No inferred traced credit. Complete subsystem/switching admissions/boot: 0.
- Shared authority, ownership transfer and context producers remain open;
  [preemption diagnostic](CONTEXT-DIAGNOSTIC.md) grants no context/admission.
- Next: complete shared ownership/context producer/consumer effect closures.
