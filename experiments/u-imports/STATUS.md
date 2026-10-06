# U status (2026-10-06)

- Latest completed matching-image U round: 1,009 dd9ff roots, **761 BPF
  compiled / 20 stock admitted / 17 clean composed running**. Its 247 first
  native-permission and 124 typed-container-offset failures are in
  `results/u-provider-full-dd9-20261005.tar.gz` and `PROVIDER-BOUND-DD9.md`.
- The current 9acfc86b3 pin has 981 BusyBox-executed roots. A fresh cut,
  stock load and composition are running in
  `results/u-tagged-context-20261005/`; the previous partial extraction is
  archived at `results/u-tagged-context-20261005.tar.gz`. No new admission
  count is claimed yet.
- C++ cut resolution and BTF authority emit one native kfunc set per hook;
  compiled providers are substituted only after stock admission. Generated
  raw-spinlock context wrappers use `KF_ACQUIRE` and `KF_RELEASE` from BTF
  effect tags. Host evidence: `results/u-context-pairs-20261005.tar.gz` and
  `results/u-context-lowering-20261005.tar.gz`.
- The 9acf bootstrap authority table registers 164 typed native names; 4,031
  names still need a mutable-pointer effect contract and 279 pointer returns
  need a lifetime contract. Calling those opaque effects without a contract
  would lose verifier-visible pairing. The two generated raw-spinlock pairs
  are installed in the current image; their guest effect is pending.
- The instrumented image dropped the source FUNC effect tags during BTF
  encoding. C++ now checks the pinned source tags against the runtime BTF
  prototype and struct layout: final-image pairs **0→2**, four kfunc IDs.
  Raw `results/u-tagged-btf-fix-20261006.tar.gz`; see
  `EFFECT-BTF-RECONCILIATION.md`. Admission is still pending.
- The cut stores direct native calls as fixed-address dispatch records. The
  context pass checks each name, BTF struct shape and exact-image address.
  Host `list_lru_del` and post-entry `___task_rq_lock` each moved from zero
  to two wrapper calls; wrong-address controls stayed at zero. Raw
  `results/u-cut-direct-pairs-20261006.tar.gz` and
  `results/u-context-shape-20261006.tar.gz`. Guest comparison is building.
- Whole-IR extraction now takes the shared kernel-build lock to prevent
  concurrent memory-heavy splits. The native builder and KVM runner also
  hold their shared locks; guests use 2 GiB and builds use at most four jobs.
- Next: finish the 9acf baseline and corrected load/composition rounds from
  the same extracted units; report compiled/admitted/running and first permission,
  container-offset and distinct-kfunc counts. Then work the first remaining
  safe native-import or container-offset class.
