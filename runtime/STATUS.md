# Lane R status

- L1 admits packages, publishes epochs, drains calls, migrates state, and
  falls back to native on route failure. `make kvm-test` last passed 10/10 in
  four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Pinned f696 cohort: 1,031 BusyBox functions; latest published cut census
  **891 compiled / 222 individually stock-verifier admitted**:
  `/workspaces/canonical/20261004-f696333e3/selected891/`.
- BTF stubs cover 221/222 admitted signatures. `slab_alloc_node` has no BTF
  FUNC. Real-argument route objects increased **143 → 144**.
- `entry.py --lower-wide-arithmetic` applies the existing generic LLVM wide
  multiply comparison/shift passes with `--abi-plugin`. Paired normal-source
  entry compilation: control fails on `__multi3`; retry lowers one compare.
- `vruntime_eligible` now runs its unchanged source body with a typed live
  `cfs_rq *` and u64 argument. Reads are direct in place, without an arena or
  per-call pointer copy. Stock verifier admitted it in four-vCPU KVM.
- The diagnostic tried all 144 available route objects: **26** admitted,
  118 rejected. It exited 1 because some selected objects were rejected.
- Final real four-vCPU, 3-GiB KVM: **26 composed / 23 exercised / 484 compiled
  calls / zero native fallbacks / zero native-import calls**. The new function
  made **24** compiled calls. BusyBox output matched native, tracing lost no
  records, `first_divergence=-1`, guest exit 0. Raw:
  `results/r-wide-arithmetic-route-20261004/`; report and M2 handoff:
  `runtime/composed-wide-arithmetic.md`.
- Reused route image differs from the native census image; SHA-256
  `4deace9532802c24f6fc0db28c1673fee41321db42b2554cbe4e46254d6e2473`.
- This route round: **compiled 891 → 891, admitted 222 → 222,
  composed 25 → 26**. The full census was cited, not rerun.
- The narrow pinned-object audit finds 35 map-only probes, one with no syscall
  entry, and 186 unclassified: `results/r-selected891-probe-audit-20261004/`.
  Probe-only cut admission is not source-body verification; a separate route
  may still verify. The old raw-extraction oracle stopped at three distinct
  blockers; it bypassed normal lowering and gives no route verdict.
- Next: real-argument source proof for the remaining admitted names. Direct
  writes to borrowed kernel pointers still meet stock read-only rejections;
  staged outputs remain transitional. S owns load/attach and direct entries;
  V owns type recovery. Arena isolation is not verification.
