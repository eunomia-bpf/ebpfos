# Lane R status

- C++ LLVM/libbpf production; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel or verifier changes.
- Completed frozen dd9ff pin: 1,009 roots / 107,020 source trace events;
  LLVM 18.1.3 / C++ eb543980 / kernel dd9ff6c42; later landings excluded.
- Private native metadata plugin 0cb378f0; actual link scalar_declarations=10.
  Early immutable pin/cohort/BTF inventory snapshot prevents observed repin race.
  Native round uses prepared C++ BTF tool by default; stale CLI override repaired.
- Default typed-export / stock tracing root; full native cut kept.
  Normal nice -j4 build; actual image SHA in runtime/NATIVE-COHORT.md.
  Bootstrap/live-BTF authority matches: 27 typed imports, one native build.
- Built 761; all 761 attempted on stock verifier in four-vCPU / 3 GiB KVM.
  Exact objects/image reload for composition: admitted/loaded/bound 18.
- Exercised 17; clean running 16. Compiled calls 2,099; native fallbacks 17,
  all sigaction_compat_abi (two compiled calls); tracefs_d_revalidate uncalled.
  Both excluded from clean count. kernfs_active now compiled 32 / fallback zero.
- BusyBox stdout identical, divergence -1; both QEMU / composed exits zero.
  Successful per-binding clear/quiesce/resume before comparison.
  Background/control included; native imports and trace share unmeasured.
  No general correctness or partially-effectful replay proof.
- First stages: load 736, codegen 164, entry 70, running 16, extract 11,
  resolve seven, lower three, workload two; total 1,009. No open/link/pending.
- Largest cluster: denied native kfuncs 249. First hubs _raw_spin_lock 24,
  kmem_cache_alloc_noprof ten, irqsave eight; generic contracts/lowering needed.
  Typed-container 124, incomplete terminal diagnostic 116, scalar deref 74.
- arch_scale_freq_tick admission lost: R6 invalid mem access mem_or_null.
  Retained real failure; kernfs_active exercise offsets it in clean count.
- Nine guest/metadata/log-retention host tests plus two pin/path tests pass.
  Forty logs 655 MB -> 13 MB; older R objects 889 MB -> 347 MB, SHA verified.
  Native intermediates pruned to 110 MB; all four runtime files unchanged.
  Shared P inputs preserved; large IR/images remain in .build.
- Raw results/r-unified-dd9ff-20261005.tar.gz: both raw/decoded guests,
  commands/hashes, tables/counters, diagnostics, retries, comparison and tests.
  Two host preparation retries; no KVM failure; recovery empty; 0/82 restored.
- Vs 6dff: built 751 -> 761 (+10), admitted/bound 19 -> 18 (-1), exercised
  17 -> 17, clean composed 16 -> 16 (+0). Different cohort/image/compiler.
  980 common names; two common emission gains / seven losses retained.
- Next: latest committed import/type contracts; repeat complete real-entry
  build, all stock loads and all-admitted composition on the current pin.
