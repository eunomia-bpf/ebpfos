# U status (2026-10-02)

- Latest matching-image BusyBox set: 1,021 executed functions on a real
  four-vCPU KVM guest. Generic per-CPU read lowering moves paired runs from
  104 to 107 BPF objects and 12 to 13 stock-verifier admissions, no losses.
- Raw rows and guest logs: `results/u-busybox-percpu-20261002/{control,full}/`;
  result and remaining blockers: `experiments/u-imports/BUSYBOX-PERCPU.md`.
- Per-CPU imports use stock `bpf_this_cpu_ptr()` and BTF ksyms so field reads
  retain verifier pointer tracking. Writes and unresolved native imports
  still block two of the newly compiled roots.
- Earlier matching-image TSC/CPU-feature result: 100 to 103 BPF objects and
  14 to 16 admissions on a 998-function image; see `BUSYBOX-MACHINE.md` and
  `results/u-busybox-main-20261002/`.
- Next: generic typed accessor for per-CPU field writes, then rerun this
  same executed set. No live takeover or `D_L` reduction; synthetic load
  admission is not execution, and arena compat isolation is not verification.
