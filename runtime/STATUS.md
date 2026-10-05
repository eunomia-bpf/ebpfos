# Lane R status

- C++ LLVM/libbpf production; Python orchestration/reports/tests only.
  No removed generators, source/IR regex, kernel or verifier changes.
- Completed c775 pin: 1,009 roots / 109,951 source trace events;
  LLVM 18.1.3 / C++ e89cec60 / kernel c775e673d. Later landings excluded.
- Reused exact U native image read-only; no duplicate kernel build.
  Actual image SHA / producer commands in runtime/NATIVE-COHORT.md and raw.
- --keep-native-cut preserves all available units for stock admission.
  C++ conservative authority still emits 27 typed imports; native include
  matches the executed image's producer. No grants to unavailable imports.
- Available cut units 998; built 747; all 747 stock-load attempted in real
  four-vCPU / 3 GiB KVM. Exact same objects/image used for composition.
- Admitted/reloaded/bound 19; exercised 17; clean running 16.
  Compiled calls 3,881; native fallbacks 17, all sigaction_compat_abi.
  kernfs_active and tracefs_d_revalidate uncalled; all three excluded from 16.
- BusyBox stdout identical, first divergence -1; both QEMU exits and composed
  guest exit zero. Successful per-binding clear/quiesce/resume before comparison.
  Counters include background/control; native imports/trace share unknown.
  No general correctness or arbitrary partially-effectful replay proof.
- First stages: load 660, codegen 178, entry 71, resolve 67, running 16,
  extract 11, workload three, lower two, link one; total 1,009.
- Largest first-failure cluster: denied native kfuncs 322. First denied
  _raw_spin_lock 31, _raw_spin_lock_irqsave 14, _raw_spin_lock_irq four.
  Need generic compilation/effect contracts, never weaker authority/verifier.
  Other/interleaved verifier 182; typed-container offsets 49; variable BTF 38;
  extern BTF mismatch 29. No pending verdicts or ELF-open failure.
- Six host orchestration regressions pass. Interrupted extraction restarted
  from frozen recipe/image; partial logs retained without execution claim.
  Two stock-console RCU warnings retained; CRC recovery yields all 747 verdicts.
- Raw results/r-unified-c775-20261005.tar.gz: commands/hashes, producer,
  compiler logs, raw/decoded guests, build/stock/end-to-end tables, counters,
  first stages, console recovery and tests. 0/82 deleted generators present.
- Vs R 260: built 143 -> 747 (+604), admitted/bound 22 -> 19 (-3),
  exercised 19 -> 17 (-2), clean running 18 -> 16 (-2). Different cohort,
  image, compiler and cut policy; not a paired gain. Fallbacks remain 17.
- Cold own outputs/results compressed; large IR/images stay under .build.
- Next: latest M2 pin / S-I interfaces; build full cut, load every emitted
  object and compose all admissions. Target native-import permission cluster.
