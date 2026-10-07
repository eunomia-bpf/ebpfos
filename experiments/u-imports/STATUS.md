# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup deletes 19 arena/producer fixtures, launchers and suites;
  reports archived; native image refresh uses upstream LLD/pahole.
  Raw: `results/u-component-arena-removal-20261007.tar.gz`; producers 0/82.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer/NULL/borrow writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null, bpf_dynptr_init, bpf_dynptr_set_rdonly, __bpf_dynptr_is_rdonly | 13 | 13 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Direct pointer arguments retain their original store into a complete,
  compatible BTF field; the stock verifier tracks actual private borrows.
  Type records grant no lifetime or ownership. Other pointer writes refused.
- Latest descriptor lifecycle: 4 compiled/4 admitted/4 running; 1,024 paired
  native/eBPF cases identical, including NULL, flags, payload reads and guards.
- Fresh canonical stock load: 332 analyzed instructions, 5 JIT subprograms;
  loader records all four original bodies from actual admitted kernel BTF.
- Separate four-vCPU execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No kernel change.
- ELF/entrypoint, runtime model and 146 M2 host tests pass after cleanup.
  Upstream BTF diagnostics: 3 passing controls, 2 explicit unsupported cases.
- Distinct U source pilots: compiled/admitted/running 17 (+0 cleanup).
  NULL setter repeated, not counted again. [Result](BORROW-WRITE-CLOSURES.md).
- Raw: `results/u-borrow-writes-closures-20261007.tar.gz`; large artifacts in
  `.build/u-borrow-writes-closures/`. No broad rollout.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2's latest headline: 29/21,462;
  descriptor helpers independently joined (`c0c6ae4f`). Subsystem/switching: 0.
- Next: ownership/locking producers and complete compiled caller protocols.
  Remaining cleanup: 12 foreign dirty performance recipes preserved.
