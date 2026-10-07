# U status — 2026-10-07

- Kernel native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup removes assembly-to-native-effect fallback; current
  C++ linking, lifter/idiom passes and separate oracle fixtures stay.
  Raw: `results/u-asm-effect-removal-20261007.tar.gz`; producers 0/82.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private writes and source consumers | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes, nonseekable_open, stream_open, shmem_file_open, set_normalized_timespec64, time64_to_tm, rtc_time64_to_tm, rtc_tm_to_time64, rtc_valid_tm | 27 | 27 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership; opaque copies stay private.
- Latest RTC closure: 3 compiled/3 admitted/3 running; 1,024 paired cases
  identical, including whole object/padding, table consumers and guards.
- Fresh canonical stock load: 2,949 analyzed instructions, 4 JIT subprograms;
  actual admitted BTF retains all three bodies. Source/final graphs recorded.
- Separate four-vCPU execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No kernel change.
- Round-trip/validation controls pass; no undefined object symbols.
  ELF/entrypoint, runtime and 179 M2 host tests pass. Cleanup gain: 0.
- Distinct U source pilots: compiled/admitted/running 28→31 (+3 each).
  [Result](RTC-WRITE-CLOSURES.md); exact layouts and table from source.
- Raw: `results/u-rtc-write-closures-20261007.tar.gz`; large artifacts in
  `.build/u-rtc-write-closures/`. No kernel change or broad rollout.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2: 46/21,462 configured
  functions; three RTC bodies await its join. Subsystem/switching: 0.
- Next: ownership/locking producers and complete compiled caller protocols.
  Cleanup constraint: 12 dirty performance recipes and two dirty generated-
  route consumers preserved; associated foreign runner also untouched.
