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
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm, rtc_ktime_to_tm, vma_set_page_prot | 29 | 29 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership; opaque copies stay private.
- Latest VMA protection closure: 3 compiled/3 admitted/3 running;
  1,024 paired cases identical; two helpers repeat V's prior proofs.
- Fresh canonical stock load: 10,352 analyzed instructions, 5 JIT subprograms;
  actual admitted BTF retains all three bodies. Source/final graphs recorded.
- Separate four-vCPU execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No kernel change.
- All 76 write controls; 24,192 production bit comparisons/seven refusals pass.
  ELF/entrypoint, runtime and 185 M2 host tests pass; no undefined symbols.
- U source contributions: compiled/admitted/running 32→33 (+1 each).
  [Result](VMA-PROTECTION-CLOSURES.md); repeated V helpers excluded.
- Raw: `results/u-vma-protection-closures-20261007.tar.gz`; cited artifacts in
  `.build/u-vma-protection-closures/`. No kernel change or broad rollout.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2: 52/21,462 configured
  functions (`98fe0bd3`); this writer awaits join. Subsystem/switching: 0.
- Next: global-writer contracts and compiled ownership/locking protocols.
  Coordinator authorized discarding stopped S/kfifo edits; the recorded
  cleanup constraint is resolved. Other lanes' edits stay untouched.
