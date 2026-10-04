# Lane R status

- L1 runtime registers handles, admits 1..N-program packages, drains calls,
  migrates opaque state by schema hash, publishes epochs and aborts faults.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- The pinned f696 BusyBox cohort has 1,031 executed functions. U's latest
  selected cut compiled 867 and passed the stock verifier for 167; the
  first cut was 855/140. Round5 retains round4's admitted names. Raw:
  `results/u-closure-20261004/selected-round5/`.
- The route supports 164/167 BTF ABIs and builds 129 provider objects from
  matching linked IR; provider expansion enabled two more functions.
  Diagnostic raw: `results/r-f696-cut-route-20261004/round4-provider-diagnostic129/`.
- Final real four-vCPU, 3-GiB KVM run: **25 composed, 21 exercised,
  710 compiled calls, 19 native fallbacks, 0 native-import calls**, native
  and composed BusyBox output identical, guest exit 0. Raw:
  `results/r-f696-cut-route-20261004/round4-final25/`.
- Route image uses exact pinned source/config and matching linked IR with
  generated stubs, so its SHA differs from the unstubbed census image.
  The stock verifier admitted all 23 final providers on this image.
- Same-cohort composed count moved 23 to 25 (+2). U's cut census moved
  compiled 855 to 867 (+12) and admitted 140 to 167 (+27); the route did
  not change those counts. Arena compatibility is isolation, not verification.
- Next: address route pointer-type and global-data-map load failures
  generically, then rerun all cut-admitted candidates in one guest.
