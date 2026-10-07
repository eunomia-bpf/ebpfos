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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load, calc_global_load_tick, calc_load_fold_active, get_avenrun, calc_load_n, __init_waitqueue_head, __init_swait_queue_head, __bitmap_and, __bitmap_or, __bitmap_xor, __bitmap_set, __bitmap_clear, __bitmap_shift_left, __bitmap_shift_right, __bitmap_complement, bitmap_from_arr32, bitmap_to_arr32, memory_read_from_buffer, timespec64_add_safe, ns_to_timespec64 | 50 | 50 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Latest time-arithmetic closure: 3 compiled/3 admitted/3 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- Generic C++ inlines local register-aggregate calls using the original
  LLVM ABI; complete bodies, source scopes and write declarations remain.
- Baseline codegen rejects aggregate returns; map-backed operands hit the
  unchanged instruction budget. Caller-owned stack operands admit.
  All 64 operand/result/guard bytes and saturation/carry are observed.
- Canonical: 650 analyzed insns, unchanged limits; 2 JIT/1,962 bytes.
  Normalizer has loaded FUNC BTF; both new bodies have inlined source scopes.
- Host: 12 register-result controls (1,024 semantic cases), 8 stack-borrow
  controls and 279 current M2 tests pass; these are bounded diagnostics.
- Two new arithmetic bodies move completed U 52→54 each, private write/
  consumer coverage 48→50; normalizer repeats. Two queue diagnostics included.
  [Result](TIMESPEC-ARITHMETIC-CLOSURES.md); no rollout or kernel change.
- Raw: results/u-timespec-arithmetic-closures-20261007.tar.gz; cited source/
  original oracle/final/objects stay in .build/u-timespec-arithmetic-closures/.
- Bed e5604910b/canonical 2d3e88d9f; removal delivered; producers 0/82.
- M2 published 73/21,462; two new source admissions await its evidence join.
  No inferred traced credit. Complete subsystem/switching admissions/boot: 0.
- Next: prove shared authority/ownership/context producer/consumer closures;
  [preemption diagnostic](CONTEXT-DIAGNOSTIC.md) grants no context/admission.
