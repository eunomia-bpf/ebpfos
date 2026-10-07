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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot, do_timer, calc_global_load | 31 | 31 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership; opaque copies stay private.
- Latest original global load closure: 2 compiled/2 admitted/2 running;
  1,024 paired cases identical in separate four-vCPU native/BPF guests.
- Global writes keep exact BTF leaves; aliases retain one compiled cell.
- Fresh canonical stock load: 430 analyzed instructions/3 JIT subprograms;
  actual BTF retains both source bodies. Zero undefined object symbols.
- Execution bed `e5604910b` differs from canonical `2d3e88d9f`; saved IR/raw
  BTF/config/map used. No kernel change or native binding.
- Host: 76 write + 11 global controls, 7 alias controls and caller-context
  checks pass; 197 M2 working-checkout tests pass. Producers remain 0/82.
- U source contributions: compiled/admitted/running 33→35 (+2 each).
  [Result](GLOBAL-LOAD-CLOSURES.md); writes subset 29→31. Prior VMA helpers excluded.
- Raw: `results/u-global-write-closures-20261007.tar.gz`; cited artifacts in
  `.build/u-global-write-closures/`. No broad rollout.
- Private instances only; shared authority, ownership transfer, SMP and boot
  remain unproven. M2: 53/21,462 (`b0f05cf6`), including the prior VMA writer;
  these two bodies await join. Complete subsystem/switching admissions: 0.
- Next: compiled ownership/locking protocols and remaining global-write forms.
