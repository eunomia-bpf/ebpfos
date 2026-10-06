# U status (2026-10-06)

- Pin 6531fb1b5; 1,006 BusyBox-executed functions, LLVM 18.1.3,
  per-function native cut, standard kfunc registration and stock verifier.
- Latest full KVM round: 824 compiled /24 admitted and bound /22 clean
  running, versus previous 791 /24 /21. No new or lost admission.
  Full rebuild applies earlier ABI cut work to previously retained roots:
  +23 argument-limit, +9 return-limit, +1 no-CFI compile cases.
  kernfs_active is newly exercised (32 calls); this is workload coverage.
- C++ split emits bounded scalar argument stores; C++ authority checks
  BTF bounds and excludes pointer overlap, atomics, volatile/unknown effects.
  830 records /277 native bodies; 20 selected mutators. No Python generator.
- Three native permission failures clear, then fail upstream pointer trust:
  __d_instantiate, place_entity, tracefs_permission. Zero move past load.
  These typed-but-untrusted arguments belong to V; no checker weakened.
- Permission 234->242 (three cleared, eleven newly exposed); container
  offsets 120->121; distinct-kfunc limit 18 and KOperation permission 3.
  Remaining permission classes: mutation 143, return lifetime 70, buffers
  13, rejected scalar-write contracts 3, other classes 13.
- Final image/manifest agree: 175 native +4 context +77 other COMMON =256.
  Ordinary struct kfunc arguments require trust by default on this pin;
  KF_TRUSTED_ARGS no longer exists. Full native coverage remains incomplete.
- All 824 objects stock-loaded; all 24 admissions composed together.
  5,890 compiled calls, zero fallback, equal stdout, no first divergence.
  82 provider edges; static native edges 42,972->51,370 after full cut.
  Per-root static counts retained; dynamic native-call D_L unmeasured.
- Raw: results/u-argument-writes-6531-20261006.tar.gz;
  ARGUMENT-WRITES-6531.md. Host effect/storage and runtime regressions pass.
  Excluded trials: removed trusted flag; shared ABI overwritten by e8e.
  Final objects rebuilt using a private 6531 C++ ABI dictionary.
- One own kernel build; completed IR/results compressed, unused cuts removed.
  Shared kernel/LTO and KVM locks, four workers, guests at 2 GiB.
- Next: mutation and reference-lifetime contracts for denied native imports;
  V entry pointer trust; bind new admissions as providers, then containers.
