# Lane R status
- Unified C++ LLVM/libbpf produces code; Python orchestration/reports/tests.
  No deleted generators, source/IR regex, ELF repair or verifier changes.
- Completed fixed-image round:1,006 roots/106,793 events,6531fb1b5,
  stock Linux7.1.8/LLVM18.1.3; frozen C++625204a4/native metadata498d8caf.
- 824 built;all824 freshly stock-loaded;25 admitted/reloaded/published/bound.
  23 exercised/clean running;7,090 compiled root calls;ZERO native fallbacks;
  BusyBox stdout identical,divergence-1. Both locked four-vCPU/2GiB guests
  exit0,F_GUEST_END,recovery[];no accepted reload/bind failure.
- Same-image control792/24/21 ->824/25/23:
  compiled+32/admitted+1/measured composed+2. No admission lost.
  New admission arch_scale_freq_tick executes109 calls,prior mem_or_null.
  kernfs_active now32 calls after zero in control;variation is not pass gain.
  Uncalled:is_mergeable_anon_vma,tracefs_d_revalidate.
- 33 build gains/one loss alloc_pid(invalid_no_cfi_record);none of33 admits.
  Combined landed lowering/provider changes;no isolated pass attribution.
- First stages:load799/codegen103/entry64/extract11/lower4/running23/workload2.
  Leading native permission283/scalar96/store-end92/atomic-end58/container47.
  Endpoint labels are incomplete causes;zero ELF-open/BTF-resolution barriers.
- Executed immutable variant remains
  /workspaces/canonical/20261006-6531fb1b5/unified-db39f5fc/,
  SHA f248441b52a08157a1e35a3b71d771d5e106ed5cc3c0fa2a0db0ed0f7a1277f4.
- 24 admitted-name hints select current-source bodies;all final objects rebuilt
  and reverified. Next warm seed retains25 in previous-stock-loads.tsv.
- Private exports/native imports/workload call share remain unmeasured;
  root counters include background/control. Bounded equality is not a proof
  of general semantic equivalence or rollback. Arena compat isolates only.
- Code:phase timings retain success/failure and shared-lock waiting;
  whole-source ABI/entry inspection now use existing shared build lock.
  Ten host checks pass,including actual flock exclusion/release on failure.
- Raw results/r-landed-6531-20261006.tar.gz;per-root/stage counts in
  NATIVE-COHORT.md. Exact824 ELFs/cut archived/read back outside results;
  obsolete prior cut retired;control ELF retained under provider metadata.
- Compiler SDK .build/r-next-compiler;small completed round metadata
  .build/r-landed-6531-metadata;one reused R build,large IR/images outside raw.
- M2 published NEW1,020/e8e943776 cohort during this started round(2191f557).
  Next:matching new-pin native runtime/full round;do not transfer old ELFs
  to the new image. Largest precise cluster in completed round:permission283.
- End composed count23 on1,006/6531;new1,020-pin composed result pending.
