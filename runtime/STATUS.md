# Lane R status

- C++ LLVM/libbpf production; Python orchestration/reports/tests only.
  No deleted generators, source/IR regex, kernel or verifier changes.
- Completed frozen 6dff pin: 994 roots / 106,494 source trace events;
  LLVM 18.1.3 / C++ cabdff8f / kernel 6dffecb30. Later landings excluded.
- Default typed-export/stock tracing root; full cut, native diagnostics explicit.
- Normal nice -j4 native build; actual image SHA in runtime/NATIVE-COHORT.md.
  Final live-BTF authority matches bootstrap: 27 registered typed imports.
- Built 751; all 751 attempted on stock verifier in real four-vCPU / 3 GiB KVM.
  Exact same objects and image are reloaded for composition.
- Admitted/reloaded/bound 19; exercised 17; clean running 16.
  Compiled calls 3,818; native fallbacks 17, all sigaction_compat_abi.
  kernfs_active and tracefs_d_revalidate uncalled; all three excluded from 16.
- BusyBox stdout identical, divergence -1; both QEMU exits / composed guest
  exit zero. Successful per-binding clear/quiesce/resume before comparison.
  Counters include background/control; native imports/trace share unknown.
  No general correctness or partially-effectful replay proof.
- First stages: load 725, codegen 160, entry 70, running 16, extract 11,
  resolve six, workload three, lower two, link one; total 994.
- Largest first cluster: denied native kfuncs 321. First denied _raw_spin_lock
  28, _raw_spin_lock_irqsave 13, kmem_cache_alloc_noprof 11; need generic
  compilation/effect contracts, never weaker authority/verifier.
  Other/interleaved verifier 180; scalar dereference 83; typed-container 47.
- Prior resolve 67 -> six: 59 old rows now load/reject, five still resolve,
  three absent from new cohort; one new resolve after codegen. No admit gain.
  No extern type-mismatch, missing-fault, open or pending first failures.
- Six orchestration + two log-retention host tests pass. Completed large logs
  use gzip temporary then replace; failed I/O retains original diagnostics.
  Actual 40 logs: 668 MB -> 13 MB, 655 MB reclaimed before stock load.
- Native build pruned to exact unchanged image/BTF/map/config after convergence.
  Shared P cut inputs preserved; large IR/images remain under .build.
- Raw results/r-unified-6dff-20261005.tar.gz: raw/decoded guests, commands,
  hashes, native build, tables/counters, first stages, compressed diagnostics,
  recovery/pruning/compression records and host tests. Deleted paths 0/82.
  Two stock RCU warning groups retained; CRC recovery yields all 751 verdicts.
- Vs c775: built 747 -> 751 (+4), admitted/bound 19 -> 19, exercised 17 -> 17,
  clean running 16 -> 16. Same clean names; different cohort/image/compiler.
- Next: current M2 pin and committed S/I/LK interfaces; full real-entry build,
  all stock loads and all-admitted composition. Target native-import cluster.
