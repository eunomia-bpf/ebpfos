# U status — 2026-10-07

- Transitional removal: inventory `35b261db`, kernel `29b9b93fd` pushed first,
  parent `de120ad5`; full kernel and retained host tests pass.
- Follow-ups remove native storage, route reports and differential takeovers;
  compiled-link/BTF/migration and six comparator controls/mutations pass.
- Kernel `e5604910b` pushed first: remaining FENTRY admission/permission removed.
  Orphan generator/report deleted; stale native-boundary documentation archived.
  Full LLVM18 image and runtime/ELF/closure-entrypoint host checks pass.
  Raw: `results/u-fentry-removal-20261007/` (compressed build log, host logs).
- [Removal record and earlier raw evidence](../../docs/history/2026-10-06-transitional-removal.md).
- Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations remain. Runtime still needs eBPF compilation. Native helper dropped.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic | 4 | 4 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval | 2 | 2 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Counter regression on rebuilt `e5604910b`: 2 compiled/2 admitted/2 running,
  1,024 identical cases in separate four-vCPU BPF/native KVM guests; 182 stock
  verifier instructions. Source pin `2d3e88d9f`; test bed differs explicitly.
  Raw: `results/u-fentry-removal-20261007/counter-regression/`.
- Twenty-four host contract cases pass, including atomic memory-order retention,
  natural alignment, source typedefs, unknown extents and overflow.
  C++ source facts grant no authority or reference ownership.
- Total distinct U source pilots: compiled/admitted/running 6->6, +0 this cleanup.
- [Counter design](../../docs/idioms/reference-counts.md), [result](COUNTER-CLOSURES.md).
  Raw: `results/u-reference-closures-20261007/`; images/IR stay in `.build/`.
- Prior: [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md).
  Raw: `results/u-field-closures-20261007/`, `results/u-buffer-closures-20261007/`.
- Scope: private fixtures in checked caller contexts. Shared-object authority,
  ownership transfer, SMP synchronization, migration and all-eBPF boot unproven.
- M2's [canonical headline/join](../m2-busybox-set/STATUS.md) includes the counter
  pair: 13/21,462 confirmed closures. Full subsystem/switching admissions remain 0.
- Next: shared-object authority and compiled ownership/lock producer designs;
  M2 owns switching safety. Native Linux stays a separate oracle.
