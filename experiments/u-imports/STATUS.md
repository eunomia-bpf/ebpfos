# U status — 2026-10-07

- Transitional removal: inventory `35b261db`, kernel `29b9b93fd` pushed first,
  parent `de120ad5`; full kernel and retained host tests pass.
- Follow-ups `66dc8cbc`, `5e45bb35`: native storage facts, stale route/arena
  reports and source patcher removed; compiled-link/BTF/migration checks pass.
- [Removal record](../../docs/history/2026-10-06-transitional-removal.md).
  Raw: `results/u-transitional-removal-20261006.tar.gz`,
  `results/u-endstate-storage-20261007.tar.gz`, `results/u-removal-reports-20261007/`.
- Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations remain. Runtime still needs eBPF compilation. Native helper dropped.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic | 4 | 4 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- New buffer closure: 2 compiled/2 admitted/2 running, 1,024 identical cases
  in separate four-vCPU BPF/native KVM guests. Full source bodies/direct call;
  scalar arrays, finite strided output, private memcpy/scrub and barrier retained.
- Sixteen host contract cases pass, including unknown extents and overflow.
  C++ range facts grant no authority; stock pointer/access/loop checks remain.
- Earlier field pilot rerun: 2/2/2, 1,024 identical cases; no regression.
- Total distinct U write pilots: compiled/admitted/running 2->4, +2 each.
- [Design](../../docs/idioms/kernel-writes.md), [scalar result](WRITE-CLOSURES.md),
  [buffer result](BUFFER-CLOSURES.md). Raw: `results/u-buffer-closures-20261007/`.
  Prior raw: `results/u-field-closures-20261007/`. Images/IR stay in `.build/`.
- Scope: private fixtures in checked caller contexts. Shared-object authority,
  ownership transfer, SMP synchronization, migration and all-eBPF boot unproven.
- Latest M2 published headline 6/21,462 (`3be4aaeb`); two new closures supplied
  for its next canonical join, with no broad rollout or further root gains claimed.
- Next: shared-object authority and compiled ownership/lock producer designs;
  M2 owns switching safety. Native Linux stays a separate oracle.
