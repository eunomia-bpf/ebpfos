# U status — 2026-10-07

- Native imports/registrations, helpers, substitution/takeover and arena
  adapters removed. [Inventory and results](../../docs/history/2026-10-06-transitional-removal.md).
- Kernel `e5604910b`: FENTRY admission removed; full LLVM18 build passes.
  Raw: `results/u-fentry-removal-20261007/`.
- Latest cleanup removes U native-generator and M3 arena launchers; nine
  reports archived. ELF/entrypoint checks and 132 M2 host tests pass.
  Raw: `results/u-generator-recipe-removal-20261007.tar.gz`; no kernel change.
- Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations stay. The reference runtime still needs eBPF compilation.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic, minmax_running_max, minmax_running_min, minmax_subwin_update | 8 | 8 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval | 2 | 2 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Coalesced-field rule: original stores/copies retained, exact BTF leaves
  enumerated. Min/max closure 3 compiled/3 admitted/3 running; four subprograms,
  3,868 stock-verifier instructions. Fresh exact-object canonical load passes.
- Separate four-vCPU native/BPF guests match 1,024 eight-update cases including
  every return, six-word state and guards. Execution test bed `e5604910b`
  differs explicitly from canonical `2d3e88d9f`; source uses saved raw BTF.
- All 41 host contract cases pass; original scalar pair control still has
  2 compiled/2 admitted/2 running and 1,024 identical cases.
- Distinct U source pilots: 7->10 last pilot; 10->10 (+0 this cleanup).
- [Min/max result](MINMAX-CLOSURES.md): `results/u-minmax-closures-20261007.tar.gz`.
  [HChaCha](HCHACHA-CLOSURES.md), [counters](COUNTER-CLOSURES.md),
  [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md) retain prior evidence.
  Large IR/objects/images stay in the cited `.build/` directories.
- Scope: private fixtures in checked caller contexts; shared-object authority,
  ownership transfer, SMP synchronization and all-eBPF boot remain unproven.
- M2's [latest headline](../m2-busybox-set/STATUS.md): 18/21,462 pending the
  independent three-body join. Full-subsystem/switching admissions remain 0.
- Remaining cleanup: 12 foreign dirty performance recipes are inventoried
  and preserved. Next: compiled ownership/lock producer and shared writes.
