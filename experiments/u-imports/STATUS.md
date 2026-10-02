# U status (2026-10-02)

- Pipe-write slice (`experiments/m2-busybox-set/slice.md`): generic preemption
  pair lowering uses the stock verifier-tracked kfuncs. Paired four-vCPU KVM
  runs and direct compilation remain 1/16 BPF and 1/16 admitted, delta 0/0.
  The balanced probe admits; an unbalanced probe is rejected. Raw evidence:
  `results/u-busybox-slice-preempt-20261002/`; details in
  `BUSYBOX-PREEMPT-PAIR.md`.
- Latest complete matching-image set: 122/1,021 BPF and 17/1,021 admissions
  (`results/m2-busybox-percpu16-20261002/full-local/coverage.tsv`). No
  composed execution yet. Next: typed per-CPU pointer and remaining machine
  operations on the pipe-write slice, then real composed execution.

- Latest U matching-image BusyBox run: 992 executed functions on a real
  four-vCPU KVM guest. Generic CPU-feature branch lowering moves paired runs
  from 101 to 102 BPF objects and leaves 16 stock-verifier admissions.
- Raw rows and guest logs: `results/u-busybox-branch-20261002/`;
  result and limitation: `BUSYBOX-ALTERNATIVE-BRANCH.md`.
- Earlier 1,021-function per-CPU read run: 104 to 107 BPF objects and 12 to
  13 admissions, no losses. That is a different matching image.
- Raw rows and guest logs: `results/u-busybox-percpu-20261002/{control,full}/`;
  result and remaining blockers: `experiments/u-imports/BUSYBOX-PERCPU.md`.
- Per-CPU imports use stock `bpf_this_cpu_ptr()` and BTF ksyms so field reads
  retain verifier pointer tracking. An unproven entry pointer and an
  unresolved native import still block two newly compiled roots.
- Earlier matching-image TSC/CPU-feature result: 100 to 103 BPF objects and
  14 to 16 admissions on a 998-function image; see `BUSYBOX-MACHINE.md` and
  `results/u-busybox-main-20261002/`.
