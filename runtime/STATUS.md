# Lane R status

- L1 runtime registers handles, admits 1..N-program packages, drains calls,
  migrates opaque state by schema hash, publishes epochs and aborts faults.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- The pinned f696 BusyBox cohort has 1,031 executed functions. U's latest
  per-function cut compiled 855 and passed the stock verifier for 140;
  whole-closure baseline was 265/95. Raw:
  `results/u-closure-20261004/canonical-cut/`.
- The cut route supports 138/140 BTF ABIs and builds 110 provider objects.
  The full diagnostic enabled 23; the other 87 failed guest admission or
  loading. Raw: `results/r-f696-cut-route-20261004/diagnostic110/`.
- Final real four-vCPU, 3-GiB KVM run: **23 composed, 20 exercised,
  369 compiled calls, 19 native fallbacks, 0 native-import calls**, native
  and composed BusyBox output identical, guest exit 0. Raw:
  `results/r-f696-cut-route-20261004/final23/`.
- Route image uses exact pinned source/config and matching linked IR with
  generated stubs, so its SHA differs from the unstubbed census image.
  The stock verifier admitted all 23 final providers on this image.
- Same-cohort composed count moved 22 to 23; route code left U's 855/140
  compile/admission counts unchanged. Arena compatibility is isolation,
  not verification.
- Next: address route pointer-type and global-data-map load failures
  generically, then rerun all cut-admitted candidates in one guest.
