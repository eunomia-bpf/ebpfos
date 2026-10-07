# U status — 2026-10-07

- Transitional removal: inventory `35b261db`, kernel `29b9b93fd` pushed first,
  parent `de120ad5`; full kernel and retained host tests pass.
- Follow-ups `66dc8cbc`, `5e45bb35`: native storage/route reports removed;
  compiled-link/BTF/migration checks pass. Differential takeover gates,
  manifests and route drivers now removed; six comparator controls/mutations pass.
  New raw: `results/u-difftest-removal-20261007/`; no new KVM gain.
- [Removal record](../../docs/history/2026-10-06-transitional-removal.md).
  Raw: `results/u-transitional-removal-20261006.tar.gz`,
  `results/u-endstate-storage-20261007.tar.gz`, `results/u-removal-reports-20261007/`.
- Lifter, source/BTF analyses, compiled linking, epochs/migration/rollback and
  KOperations remain. Runtime still needs eBPF compilation. Native helper dropped.

| Effect idiom | Design | Complete pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Private scalar/array/buffer writes | Written | bprm_stack_limits, vm_stat_account, chacha_permute, chacha_block_generic | 4 | 4 |
| Private reference-counter protocol | Written; numeric subset only | __file_ref_put, __file_ref_put_badval | 2 | 2 |
| Locking / IRQ / mutex | Draft; producer/context mapping open | None | 0 | 0 |
| Allocation / ownership | Draft; compiled producers/slots open | None | 0 | 0 |
| Reference counts | Draft; ownership handoff open | None | 0 | 0 |

- New counter closure: 2 compiled/2 admitted/2 running, 1,024 identical cases
  in separate four-vCPU BPF/native KVM guests. Original CAS, volatile recovery
  store, barrier and direct callee retained; three actual JIT subprograms.
- Twenty-four host contract cases pass, including atomic memory-order retention,
  natural alignment, source typedefs, unknown extents and overflow.
  C++ source facts grant no authority or reference ownership.
- Total distinct U source pilots: compiled/admitted/running 4->6, +2 each.
- [Counter design](../../docs/idioms/reference-counts.md), [result](COUNTER-CLOSURES.md).
  Raw: `results/u-reference-closures-20261007/`; images/IR stay in `.build/`.
- Prior: [scalar](WRITE-CLOSURES.md), [buffers](BUFFER-CLOSURES.md).
  Raw: `results/u-field-closures-20261007/`, `results/u-buffer-closures-20261007/`.
- Scope: private fixtures in checked caller contexts. Shared-object authority,
  ownership transfer, SMP synchronization, migration and all-eBPF boot unproven.
- M2 owns the [canonical headline/join](../m2-busybox-set/STATUS.md); these two
  counter closures await its pinned-image admission. No broad rollout claimed.
- Next: shared-object authority and compiled ownership/lock producer designs;
  M2 owns switching safety. Native Linux stays a separate oracle.
