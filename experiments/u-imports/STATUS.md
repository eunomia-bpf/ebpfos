# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.
- Latest cleanup deletes native-cut binding selectors and obsolete AST launcher;
  reports archived unchanged. Retired Python producers remain 0/82.
  Raw: `results/u-cut-selector-removal-20261007.tar.gz`.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer/NULL writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update, pidfs_prepare_pid, bpf_dynptr_set_null | 10 | 10 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval, refcount_dec_if_one, refcount_warn_saturate | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Complete zero pointer-field writes retain original stores/memsets;
  partial/nonzero/copy/atomic pointer writes stay refused. No ownership grant.
- Latest source pair: 2 compiled/2 admitted/2 running; all 1,024 cases identical,
  including guards, unrelated bytes and the live non-owning borrowed pointee.
- Fresh canonical stock load: 5,977 analyzed instructions, 3 JIT subprograms;
  loader records both original bodies from the actual admitted kernel BTF.
- Separate four-vCPU KVM execution bed `e5604910b` differs explicitly from
  canonical `2d3e88d9f`; source uses saved raw BTF. No new KVM for this cleanup.
- All 53 U contract controls, 142 M2 host tests, ELF/entrypoint checks and
  component-runtime transaction-model host tests pass after deletion.
- Distinct U source pilots remain compiled/admitted/running 14 (+0 cleanup).
- [Pointer-clear result](NULL-WRITE-CLOSURES.md):
  `results/u-null-writes-closures-20261007.tar.gz`; large IR/objects in
  `.build/u-null-writes-closures/`. No kernel change or broad rollout.
- [32-bit counters](REFCOUNT32-CLOSURES.md), [min/max](MINMAX-CLOSURES.md),
  [HChaCha](HCHACHA-CLOSURES.md), [counters](COUNTER-CLOSURES.md),
  [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md) retain prior evidence.
- Private caller contexts only; shared authority, ownership transfer, SMP
  synchronization and boot remain unproven. M2's latest headline: 24/21,462;
  the pointer-clear pair awaits its independent join. Subsystem/switching: 0.
- Remaining cleanup: 12 foreign dirty performance recipes inventoried and preserved.
