# U status (2026-10-03)

- Latest matching-image BusyBox result: generic per-CPU byte compare-exchange
  raises the 993-function set from 156 to 159 BPF compilations and from 58
  to 59 stock-verifier admissions. `try_grab_folio` is the new admission.
  Raw: `results/u-busybox-cmpxchg8-20261003/{trace,control,candidate}/`;
  details: `BUSYBOX-CMPXCHG8.md`; kernel effect: `a3b0d77f4`.
- Previous complete matching-image set: 156/990 compiled, 58/990 admitted,
  `results/p-current-20261003/full/`. The new set uses its own matching image
  and paired control, so the measured change above uses the 993-function pair.
- The remaining byte-form compilations fail on synthetic entry-pointer
  accesses; copied function admission does not establish live replacement.
  Arena compat isolation is not verifier admission.
- Next: prioritize the pipe-write path in
  `experiments/m2-busybox-set/slice.md` using a generic compiler rule or
  KOperation. Retain raw KVM evidence and trim temporary build outputs.
