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
  matching linked IR. The matching syscall-probe libbpf loader advances
  global-data candidates to stock-verifier checks; 129-object diagnostic
  still enabled 25. Raw:
  `results/r-f696-cut-route-20261004/round5-static-diagnostic129/`.
- Final real four-vCPU, 3-GiB KVM run: **25 composed, 21 exercised,
  778 compiled calls, 19 native fallbacks, 0 native-import calls**, native
  and composed BusyBox output identical, guest exit 0. Raw:
  `results/r-f696-cut-route-20261004/round5-static-final25/`.
- Route image uses exact pinned source/config and matching linked IR with
  generated stubs, so its SHA differs from the unstubbed census image.
  The stock verifier admitted all 25 final providers on this image.
- This round: compiled 867 (+0), admitted 167 (+0), composed 25 (+0).
  Arena compatibility is isolation, not verification.
- Diagnostic blocker sequence: skipped global-data maps; after loader fix,
  stock-verifier pointer or denied-import errors; expanded-provider variants
  then failed route codegen or verification. Stop this oracle sequence here.
