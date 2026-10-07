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
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic, hchacha_block_generic | 5 | 5 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval | 2 | 2 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Integer-buffer rule: HChaCha pair 2 compiled/2 admitted/2 running,
  1,024 identical cases in separate four-vCPU BPF/native KVM guests; 13,118 stock
  verifier instructions. Fresh exact-object load in canonical `2d3e88d9f` passes;
  execution test bed `e5604910b` differs explicitly. Earlier buffer pair rerun passes.
- Thirty-one host contract cases pass, including integer elements, gaps, fixed
  extents, atomic memory-order retention and void/unknown-extent refusal.
  C++ source facts grant no authority or reference ownership.
- Total distinct U source pilots: compiled/admitted/running 6->7, +1 each.
- [HChaCha result](HCHACHA-CLOSURES.md): `results/u-hchacha-closures-20261007.tar.gz`.
  [Counter result](COUNTER-CLOSURES.md): `results/u-reference-closures-20261007/`; IR/images `.build/`.
- Prior: [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md).
  Raw: `results/u-field-closures-20261007/`, `results/u-buffer-closures-20261007/`.
- Scope: private fixtures in checked caller contexts. Shared-object authority,
  ownership transfer, SMP synchronization, migration and all-eBPF boot unproven.
- M2's [canonical headline/join](../m2-busybox-set/STATUS.md): 13/21,462 before the
  HChaCha join. Full subsystem/switching admissions remain 0.
- Next: shared-object authority and compiled ownership/lock producer designs;
  M2 owns switching safety. Native Linux stays a separate oracle.
