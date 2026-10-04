# Lane R status

- L1 runtime registers handles, admits 1..N-program packages, drains calls,
  migrates opaque state by schema hash, publishes epochs and aborts faults.
- `make kvm-test` last passed 10/10 in real four-vCPU KVM:
  `results/kvm-test-20261003T232442Z/`.
- The pinned f696 BusyBox cohort has 1,031 executed functions. The latest
  combined U+V per-root selection compiled **868** and passed the stock
  verifier for **196** on that image; 192 signatures fit the route's BTF
  ABI. This is selection of previously verified variants, not one guest run.
  Raw: `results/v-cut-denied-fallback-20261004/combined-u-v/`.
- The route built 141 objects from matching linked IR. Unused generated
  kfunc pruning cut 217 registrations to 209 without changing provider BPF.
  In the 141-provider four-vCPU diagnostic only eight loaded: typed accessors
  were denied, consistent with the stock 256-entry per-hook registration
  limit. Guest exit 1; do not count this as a composed success. Raw:
  `results/r-uv-composed-20261004/diagnostic141/`.
- Final complete real four-vCPU, 3-GiB KVM run: **25 composed, 21 exercised,
  800 compiled calls, 19 native fallbacks, 0 native-import calls**, native
  and composed BusyBox output identical, guest exit 0. Raw:
  `results/r-uv-composed-20261004/final25-llvm/`.
- Route image uses exact pinned source/config and matching linked IR with
  generated stubs, so its SHA differs from the unstubbed census image.
  The stock verifier admitted all 25 final providers on this image.
- This round: compiled 868 (+0 lane), admitted 196 (+0 lane), composed
  25 (+0). The combined census is +1 compiled/+29 admitted vs U round5.
  Arena compatibility is isolation, not verification.
- Current oracle blockers: two GCC-built images panicked on NX execution;
  Clang corrected that. Twelve new built variants failed load/admission;
  then the 141-object image exceeded available stock kfunc registration
  capacity. Stop this oracle sequence; next step is an ABI route that uses
  fewer typed accessors, followed by a fresh complete guest run.
