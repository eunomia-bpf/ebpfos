# Lane R status

- L1 runtime registers handles, admits 1..N-program packages, drains calls,
  migrates opaque state by schema hash, publishes epochs and aborts faults.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- BTF-generated function stubs use real 64-bit and typed-pointer arguments,
  two-register aggregates, source-checked outputs and native fallback.
  BTF type tags keep the pointer ABI but expose opaque BPF pointers.
- Canonical cohort: M2 standard closure compiled 265/1,031 and the stock
  verifier admitted 101/1,031. The selector found 97 representable ABIs;
  76 route provider objects compiled and 22 loaded together in KVM.
- Real four-vCPU, 3-GiB KVM BusyBox run: **22 composed, 18 exercised,
  458 compiled calls, 19 fallbacks, identical native output**, guest exit 0.
  Raw: `results/r-f696-composed-20261004/final22/` and diagnostic rejections
  `results/r-f696-composed-20261004/diagnostic76/`.
- The route image uses the exact canonical source/config and matching linked
  IR; generated stubs change its image hash. All 97 target BTF signatures
  match. This is not a byte-identical image rerun of M2's verifier census.
- Same-cohort first composed result is 22; whole-set compiled/verified
  counts remain 265/101 (+0/+0). Prior 25/23 used another 999-function
  cohort and cannot be compared as a gain or regression.
- Next: use M2's per-function cut census when complete. The largest current
  route residue is direct trusted-pointer field writes; derive a generic
  staged effect contract, then rerun the full eligible set in KVM.
