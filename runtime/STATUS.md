# Lane R status

- Production: C++ LLVM/libbpf; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel or verifier modifications.
- Completed current pin: 990 roots / 107,309 source trace events;
  kernel 636e0e8a3, Linux 7.1.8, LLVM 18.1.3, C++ 1b1817c1.
  Native metadata 498d8caf; reused M2's completed normal native image.
- No duplicate Kbuild. Entry/binding/registry and signature headers match;
  read-only snapshot .build/r-636e-route/native-inputs/.
  Image SHA ae10764a05ba4f7217dfed3beefbe6d4ad6782f4418b9cb4aa1a4e36d945638c.
- Unified API exposes --provider-coverage. Provider convenience driver
  delegates to the full pipeline, actual-image refresh and stage report.
  Prior verdicts are name hints; all bodies/types come from current source.
- C++ selected 58 edges / 54 callers / 16 callees. No old ELF/BC copied.
  Each final unit compiled once; all 764 emitted objects stock-loaded.
- Real four-vCPU / 3 GiB KVM: built 764, admitted/reloaded/bound 23/23/23,
  exercised/clean running 21/21, compiled calls 5,242, native fallbacks ZERO.
  BusyBox stdout identical, divergence -1, both QEMU/composed exits zero,
  F_GUEST_END present, recovery lists empty. Zero retries.
- Uncalled: is_mergeable_anon_vma, tracefs_d_revalidate; excluded from 21.
  Counters include background/control. Export/import calls and trace share
  unmeasured. One workload equality result, not general or rollback proof.
- First stages: load 739, codegen 144, entry 69, running 21, extract 11,
  lower two, resolve two, workload two. No open/link/bind failure.
- Largest load class: native kfunc permission 244 (spinlock 25, slab alloc
  11, irqsave eight); typed bounds 119, scalar 71. 118 terminal instruction
  diagnostics remain incompletely classified; raw failures retained.
- Both can_vma_merge callers contain compiled exports: 30/18 calls, zero
  falls. reusable_anon_vma newly admitted: 14 compiled calls.
- Previous R -> current: built 791 -> 764 (-27), admitted 21 -> 23 (+2),
  clean composed 18 -> 21 (+3). Pin/cohort/recipe changed: not paired.
  M2 control stopped before admission; partial build is not a baseline.
- Fourteen host diagnostics pass; 0/82 deleted Python paths restored.
  Logs compressed per worker; units/objects/six cold native snapshots
  archived with payload hashes checked; other lanes' inputs preserved.
- Raw results/r-unified-636e-providers-20261005.tar.gz contains commands,
  guests, counters, failures, frozen recipe, comparisons and storage checks.
- Memory: shared KVM/Kbuild flock locks; guests now 2 GiB. Host lock
  exclusion/exception-release test passes. Frozen 981-root round resumed
  after container interruptions before codegen; no new running count yet.
