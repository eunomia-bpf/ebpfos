# Lane R status

- L1 runtime admits packages, publishes epochs, drains calls, migrates state,
  and falls back to native on route failure. `make kvm-test` last passed 10/10
  in real four-vCPU KVM: `results/kvm-test-20261003T232442Z/`.
- Pinned f696 cohort: 1,031 BusyBox-executed functions. M2's matching-image
  per-function cut selection compiled 868 and reports 200 stock-verifier
  admissions: `results/m2-uv-wide-guest-reconciled-20261004/`.
- Generated BTF stubs accept 199/200 selected signatures; 143 route objects
  were built. A real four-vCPU, 3-GiB diagnostic loaded 25; the other two
  new wide-ABI routes failed stock verification on a partial pointer spill
  and pointer bitmask. Raw: `results/r-wide2-route-20261004/diagnostic143/`.
- Complete run from M2's published 200-row selection: **25 composed, 22
  exercised, 493 compiled calls, 0 native fallbacks, 0 native-import calls**;
  BusyBox output identical to native, guest exit 0. Raw:
  `results/r-official200-route-20261004/final/`.
- A narrow object audit found **11** selected cut objects whose syscall probe
  only looks up `p_entry_root` and returns -1, and **one** selected object
  without a syscall probe entry. The other 188 are unclassified, not proved
  root-reachable. Raw: `results/r-cut-probe-audit-20261004/probe-audit.tsv`.
- This round: compiled 868 (+0), reported admitted 200 (+0), composed 25
  (+0). The 25 route objects passed the stock verifier on their route image
  and actually executed source bodies. Arena isolation is not verification.
- Next: use V's proven typed pointer access when available; direct pointer
  writes currently meet the stock verifier's read-only rule. S owns load and
  attach failures and direct entry. Keep the probe-only census distinction
  visible when ranking route candidates.
