# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup deletes 11 native pointer/storage cast producers, launchers
  and replay fixtures; source/BTF and compiled-call host controls pass.
  Raw: `results/u-native-read-removal-20261007.tar.gz`; producers 0/82.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer/NULL/borrow/copy writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly, inode_set_bytes, __inode_add_bytes, __inode_sub_bytes | 19 | 19 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership; opaque copies stay private.
- Latest inode accounting: 3 compiled/3 admitted/3 running; 1,024 paired
  cases identical: carry/borrow, inverse restoration and all-byte guards.
- Fresh canonical stock load: 6,690 analyzed instructions, 4 JIT subprograms;
  loader records all three original bodies from actual admitted kernel BTF.
- Separate four-vCPU execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No kernel change.
- ELF/entrypoint, runtime model and 154 M2 host tests pass. Cleanup gain: 0.
  Completed U logs compressed; three old diagnostic build directories deleted.
- Distinct U source pilots: compiled/admitted/running 20→23 (+3 each).
  [Result](INODE-COUNT-CLOSURES.md); existing C++ rule, no kernel change.
- Raw: `results/u-inode-count-closures-20261007.tar.gz`; large artifacts in
  `.build/u-inode-count-closures/`. No broad rollout.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2 independently joined the
  descriptor pilot: 32/21,462; inode join pending. Subsystem/switching: 0.
- Next: ownership/locking producers and complete compiled caller protocols.
  Remaining cleanup: 12 foreign dirty performance recipes preserved.
