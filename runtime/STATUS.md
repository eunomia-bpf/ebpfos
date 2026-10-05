# Lane R status

- Production: committed C++ LLVM/libbpf; Python orchestration/reports/tests.
  No removed generators, source/IR regex, kernel or verifier changes.
- Completed frozen array pin: 1,062 roots / 119,085 source trace events;
  kernel dd9ff6c42 / Linux 7.1.8 / LLVM 18.1.3 / C++ 49127d63.
- Reused I's normal nice -j4 native image; no duplicate R kernel build.
  Entry/binding/registry sources byte-identical; native metadata 498d8caf.
  Four-file snapshot .build/r-array-route/native-inputs; actual image hash
  90717257cc01231afc0f804d1a68d87e6d615e990d37382ec4b4399e2f226897.
- Actual image has 161 generated typed imports; newer proposal 256 was not
  installed. Unsupported imports remain honest stock-load failures.
- Built once 791; all 791 stock loads in real four-vCPU / 3 GiB KVM.
  Admitted/exact-reloaded/bound together 21; exercised/clean running 18/18.
  Compiled calls 2,739; native fallbacks ZERO; BusyBox stdout identical.
  Divergence -1; both QEMU exits/composed exit zero; F_GUEST_END present.
- Uncalled/excluded: cycles_to_nsec_safe, kernfs_active, tracefs_d_revalidate.
  sigaction_compat_abi now 19 compiled / zero fallback calls.
  Counts include background/control; trace share/import calls unmeasured.
  One workload equality result, not general correctness/rollback proof.
- First stages: load 768, codegen 180, entry 76, running 18, extract 12,
  lower three, resolve two, workload three. No open/link/pending/bind failure.
- Largest load cluster: native kfunc permission 263; first hubs spinlock 25,
  kmem_cache_alloc_noprof ten, irqsave eight. Typed offset 127, scalar 74;
  120 terminal-instruction diagnostics remain incompletely classified.
- Missing VARs: __end_rodata / __per_cpu_start. arch_scale_freq_tick still
  fails R6 invalid mem access mem_or_null; no workaround hides it.
- Per-function completed logs now compressed in workers, including failures;
  exact bytes preserved; retention errors stop with originals intact.
  Twelve host checks pass. 41 logs: 665 MB -> 13 MB; old object archives
  reclaim 572 MB; current units/objects another 1.82 GB, all SHAs verified.
- Raw results/r-unified-array-20261005.tar.gz: both raw/decoded guests,
  counters/tables/diagnostics, recipes, same-image control, storage and tests.
  Zero retries/KVM recoveries; recovery lists []; 0/82 deleted paths restored.
- Same-image I control: built 791 -> 791, admitted 19 -> 21 (+2), clean
  composed 16 -> 18 (+2). New admissions: __x64_sys_rseq and name_to_int.
  Combined recipe observation; one control-exercised root uncalled here.
- Vs prior R: built 761 -> 791 (+30), admitted 18 -> 21 (+3), clean
  composed 16 -> 18 (+2). Cohort/image/recipe changed: not a paired gain.
- Next: current 636e0e8a3 pin (990 roots), full build/load/all-admitted run.
