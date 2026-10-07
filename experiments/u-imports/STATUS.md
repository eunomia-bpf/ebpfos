# U status — 2026-10-07

- Transitional removal: inventory `35b261db`, kernel `29b9b93fd` pushed first,
  parent `de120ad5`; full kernel and retained host tests pass.
- Follow-up `66dc8cbc`: native storage facts and stale arena/binding drivers
  removed. Ten storage, BTF/KOperation and compiled-link host checks pass.
- Further audit: retired route/arena report generators and libbpf source
  patcher removed; old whole-kernel reports archived. Compiled-provider BTF,
  function-unit/closure linking and C++ migration host tests pass.
  Raw: `results/u-removal-reports-20261007/`. No kernel or admission change.
- Record: [removal](../../docs/history/2026-10-06-transitional-removal.md).
  Raw: `results/u-transitional-removal-20261006.tar.gz`,
  `results/u-endstate-storage-20261007.tar.gz`.
- Lifter, C++ source/BTF analyses, compiled export linking, epochs/migration/
  rollback reference algorithms and KOperations remain. Runtime compilation
  to eBPF is still required. Native argument-access work is dropped.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar field writes | Written | bprm_stack_limits, vm_stat_account | 2 | 2 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- Field pilot: 2 compiled/2 admitted/2 running; 1,024 identical cases in separate
  four-vCPU BPF/native KVM guests. Full source closures; no native callees.
- Correct BTF static placement moves admitted/running 0->2; compiled stays 2.
  Initial global-linkage `mem_or_null` rejection retained in raw evidence.
- C++ exact scalar write contracts; seven host cases pass. Stock checks stay.
- [Design](../../docs/idioms/kernel-writes.md), [result](WRITE-CLOSURES.md).
  Raw: `results/u-field-closures-20261007/`, successful final run in `final/`.
  Images/IR stay in `.build/`; obsolete own diagnostics removed.
- This proves private fixtures in caller context, not shared-object authority,
  ownership transfer, SMP synchronization, migration, switching or all-eBPF boot.
- Latest M2 published headline 2/21,462; these supply two more closure pilots for
  adoption, with no broad rollout or further root gains claimed.
- Next: shared-object field authority design and smallest complete effect
  closures; M2 now owns switching safety. Native Linux stays a separate oracle.
