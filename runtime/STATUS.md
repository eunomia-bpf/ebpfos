# Lane R status

- L1 runtime registers handles, admits 1..N-program packages, drains calls,
  migrates opaque state by schema hash, publishes epochs and aborts faults.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- The pinned f696 BusyBox cohort has 1,031 executed functions. U's selected
  per-function cut compiled **867** and passed the stock verifier for **167**.
  Raw: `results/u-closure-20261004/selected-round5/`.
- Shared typed argument kfuncs group exact BTF pointer type and slot while
  retaining L1 route/token checks. For all 129 route objects built from the
  167-admitted set, generated registrations fell **195 to 116**, below the
  unchanged stock 256-entry per-hook limit. All 129 rebuilt; diagnostic
  KVM enabled 25. Raw: `results/r-shared-route-20261004/diagnostic129/`.
- Complete real four-vCPU, 3-GiB KVM run: **25 composed, 22 exercised,
  480 compiled calls, 0 native fallbacks, 0 native-import calls**, native
  and composed BusyBox output identical, guest exit 0. Raw:
  `results/r-shared-route-20261004/final25-selected/`.
- Route image uses exact pinned source/config and matching linked IR with
  generated stubs, so its SHA differs from the unstubbed census image.
  The stock verifier admitted all 25 final providers on this image.
- This round: compiled 867 (+0), admitted 167 (+0), composed 25 (+0).
  Exercised 22 and fallbacks 0 match S's recent null-input route result;
  compiled call totals vary with guest scheduling.
  Arena compatibility is isolation, not verification.
- Remaining 104/129 built candidates failed load or verifier admission in
  the diagnostic; S owns load/attach failures. V's BTF type recovery has not
  landed a new rule for direct pointer outputs. Next route step: apply a
  proven typed write interface, then rerun the complete admitted set.
