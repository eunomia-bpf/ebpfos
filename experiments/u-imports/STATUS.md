# U status — 2026-10-07
- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup: kfifo arena/Python IR adapters removed; compiler recipes use
  C++ passes. Six codegen diagnostics/137 M2 tests pass; retired Python 0/82.
  Raw: `results/u-kfifo-compiler-removal-20261007.tar.gz`.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer/NULL writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null | 10 | 10 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Complete zero pointer-field writes now retain original stores/memsets;
  partial/nonzero/copy/atomic pointer writes stay refused. No ownership grant.
- New pair: 2 compiled/2 admitted/2 running; all 1,024 paired cases identical,
  including guards, unrelated bytes and the live non-owning borrowed pointee.
- Fresh canonical stock load: 5,977 analyzed instructions, 3 JIT subprograms;
  loader records both original bodies from the actual admitted kernel BTF.
- Separate four-vCPU native/BPF KVM execution test bed `e5604910b` differs
  explicitly from canonical `2d3e88d9f`; source uses saved raw BTF.
- All 53 host contract cases and remaining ELF/entrypoint checks pass.
- Distinct U source pilots: compiled/admitted/running 12->14 (+2 each).
- [Pointer-clear result](NULL-WRITE-CLOSURES.md):
  `results/u-null-writes-closures-20261007.tar.gz`; large IR/objects in
  `.build/u-null-writes-closures/`. No kernel change or broad rollout.
- [32-bit counters](REFCOUNT32-CLOSURES.md), [min/max](MINMAX-CLOSURES.md),
  [HChaCha](HCHACHA-CLOSURES.md), [counters](COUNTER-CLOSURES.md),
  [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md) retain prior evidence.
- Scope: private checked caller contexts; shared authority, ownership transfer,
  SMP synchronization and all-eBPF boot remain unproven.
- M2's [latest headline](../m2-busybox-set/STATUS.md): 24/21,462 (`80999f7d`);
  the new pair awaits its independent join. Full-subsystem/switching remain 0.
- Remaining cleanup: 12 foreign dirty performance recipes are inventoried
  and preserved. Next: compiled ownership/lock producers and shared writes.
