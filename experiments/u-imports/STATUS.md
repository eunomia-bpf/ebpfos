# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Raw: `results/u-fentry-removal-20261007/`.
- Latest cleanup removes kfifo arena/Python IR adapters; source recipes use
  current C++ passes. Six LLVM18 codegen diagnostics and 137 M2 host tests pass.
  Raw: `results/u-kfifo-compiler-removal-20261007.tar.gz`; no kernel change.
- Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update | 8 | 8 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Private 32-bit CAS/saturation bodies: 2 compiled/2 admitted/2 running,
  84 stock-verifier instructions; all 1,024 paired cases identical.
- Loader records actual admitted BTF function members and preserves optional
  BTF rejection diagnostics. Fresh loads in both images report all bodies.
- Min/max control still has 3 compiled/3 admitted/3 running; 1,024 eight-update
  cases identical. Four-vCPU KVM execution test bed `e5604910b` differs explicitly
  from canonical `2d3e88d9f`; source uses saved raw BTF.
- All 41 existing host contract cases and remaining ELF/entrypoint checks pass.
- Distinct U source pilots: compiled/admitted/running 10->12 (+2 each).
- [32-bit result](REFCOUNT32-CLOSURES.md): `results/u-refcount32-closures-20261007.tar.gz`.
- [Min/max result](MINMAX-CLOSURES.md): `results/u-minmax-closures-20261007.tar.gz`.
  [HChaCha](HCHACHA-CLOSURES.md), [counters](COUNTER-CLOSURES.md),
  [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md) retain prior evidence.
  Large IR/objects/images stay in the cited `.build/` directories.
- Scope: private fixtures in checked caller contexts; shared-object authority,
  ownership transfer, SMP synchronization and all-eBPF boot remain unproven.
- M2's [latest headline](../m2-busybox-set/STATUS.md): 23/21,462; the counter pair is
  independently joined (+0 from this cleanup). Full-subsystem/switching admissions remain 0.
- Remaining cleanup: 12 foreign dirty performance recipes are inventoried
  and preserved. Next: compiled ownership/lock producers and shared writes.
