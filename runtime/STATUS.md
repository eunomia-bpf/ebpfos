# Lane R status

- C++ code production only; no removed Python generators or verifier changes.
- Frozen c3cbc63f/de109b8a1 cohort: 1,015 functions, 106,990 trace events;
  cohort snapshot equals the committed published table byte for byte.
- LLVM 18.1.3 / C++ 2461a94b: 779 built, 195 codegen, 39 entry,
  two lowering failures. All 779 loaded in real four-vCPU / 3 GiB KVM.
- Stock admissions: seven. First failures: 350 resolve (322 missing variable
  BTF, 17 missing function BTF, 11 type mismatch), 421 verifier, one call-link.
  Largest verifier groups: 219 denied native kfuncs, 64 container offsets.
- Admitted: __accumulate_pelt_segments, arch_cpu_idle_exit,
  fault_in_kernel_space, irq_fpu_usable, rcu_is_cpu_rrupt_from_idle,
  special_mapping_close, vruntime_eligible.
- Raw: results/r-unified-de109-20261005/guest.log, stock-loads.tsv,
  admission-clusters.json, load-summary.json. Equal native controls;
  admission run installs zero bindings and measures zero compiled calls.
- Generic C++ native binding registry + C test owner implemented; preserves
  weak linkage, typed arguments/results, stable slots and root drain.
  Native image builds/links; host record/weak override/64-bit-pointer check
  and six orchestration/pin tests pass. No native execution claim.
- Native oracle stopped after three distinct blockers:
  1. Missing generated headers in owner compilation; normal Kbuild prepare
     fixes it. Raw .../native-before-prepare/.
  2. Duplicate weak/strong binding symbols; preserve weak linkage and merge
     identical registry metadata. Raw .../native-before-weak-linkage/.
  3. Linked four-vCPU guest exits QEMU zero before /init/F_GUEST_BEGIN.
     Resume diagnostic: SSE in generated pointer checks; native target
     attributes were lost. Raw results/r-native-boot-20261005/guest-wire.log.
- Resume: native binding pass now preserves source target CPU/features and
  no-red-zone/no-implicit-float. Six host binding tests pass, including
  four-pointer machine code without SIMD. Native rebuild pending.
- Details/API: runtime/NATIVE-COHORT.md. Exact objects archived under
  .build/r-de109-route/unified/objects.tar.gz; shared units/ELFs retained for
  P/M2. Finished large logs compressed; redundant native source removed.
- Movement: old 784/1,031 -> 779/1,015 compiled, six -> seven admitted;
  changed cohort/image/compiler, not an isolated gain. Unified composed 0.
- Failed composition has unmeasured exercised/call/fallback/output verdicts.
- M2 published newer pins during this round. Next: diagnose generic native
  bridge transparency before init, then rebuild on the newest frozen pin.
