# U status (2026-10-03)

- Latest matching-image BusyBox set: 160/993 BPF compilations and 60/993
  stock-verifier admissions, up from 159/59 with three exact IRQ forms
  allowed past preflight. New admission: `__hrtimer_run_queues`. Raw:
  `results/u-busybox-irqpairs-20261003/full/`; details: `BUSYBOX-IRQ-PAIRS.md`.
- The new admission's object is byte-identical with a no-op IRQ pass using
  the same form table. The generic paired lowering separately passed a real
  four-vCPU guest verifier probe. The pipe-write slice remains 4/16 BPF,
  1/16 admitted; per-CPU slowpath asm and the indirect callback remain.
- Previous U byte compare-exchange result: 159/993 and 59/993, raw
  `results/u-busybox-cmpxchg8-20261003/candidate/`, kernel `a3b0d77f4`.
- Synthetic load admission is not live replacement; arena compat isolation
  is not verifier admission. Next: keep targeting the complete pipe-write
  path with generic typed imports and per-CPU provenance, using the matching
  image and stock verifier.
