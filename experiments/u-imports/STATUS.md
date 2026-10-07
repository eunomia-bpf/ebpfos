# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup deletes the native-round replay test and constant callback
  metric/name check; current linker/harness builds and host regressions pass.
  Raw: `results/u-native-replay-removal-20261007.tar.gz`; producers 0/82.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer/NULL/borrow/copy writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly, bpf_dynptr_clone, bpf_dynptr_is_null, bpf_dynptr_is_rdonly | 16 | 16 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership; opaque copies stay private.
- Latest descriptor clone: 6 compiled/6 admitted/6 running; 1,024 paired
  native/eBPF cases identical: NULL errors, flags, alias clearing and guards.
- Fresh canonical stock load: 573 analyzed instructions, 7 JIT subprograms;
  loader records all six original bodies from actual admitted kernel BTF.
- Separate four-vCPU execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No kernel change.
- ELF/entrypoint, runtime model and 149 M2 host tests pass. Cleanup gain: 0.
  Completed U logs compressed; two unused kfifo builds deleted.
- Distinct U source pilots: compiled/admitted/running 17→20 (+3 each).
  Three controls repeated, not counted again. [Result](CLONE-WRITE-CLOSURES.md).
- Raw: `results/u-dynptr-range-closures-20261007.tar.gz`; large artifacts in
  `.build/u-dynptr-range-closures/`. No broad rollout.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2 independently joined the
  descriptor pilot: 32/21,462 (`c2ba866d`). Subsystem/switching: 0.
- Next: ownership/locking producers and complete compiled caller protocols.
  Remaining cleanup: 12 foreign dirty performance recipes preserved.
