# Lane R status

- Main task: one pinned-cohort cut/real-entry/C++ compiler pipeline; compose
  every accepted object through the direct L1 entry in one four-vCPU KVM run.
- C++ native BTF declarations + native Clang ABI dictionary now run before
  entries; whole-LTO callback inventory runs before the per-function cut.
  All 1,031 cohort units extracted; 991 whole-source ABI-compatible entries.
- Baseline: **1 built / 524 link / 464 codegen / 42 entry failures**.
  Raw `results/r-unified-native-abi-20261005/`; LLVM 18.1.3.
- Restored early exception sections -> machine imports -> full sections ->
  MC instruction/KOperation lifting; loads matching-image KOperation IDs.
- `MCInst 26` is LLVM FENTRY_CALL: C++ retargeting now removes the native
  fentry-call attribute. Real rw_verify_area emits an object after the fix.
- Six host tests pass, including actual fentry failure and corrected codegen.
  Raw `results/r-unified-fentry-20261005/orchestration-tests.log`.
- Full rerun: **369 built / 523 link / 95 codegen / 42 entry / 2 lower**.
  **+368 objects; MCInst 26: 386 -> 0**, with no baseline object lost.
  Raw `results/r-unified-fentry-20261005/`; work reused at
  `.build/r-f696-route/unified/`. No assembly/ELF rewriting or probe retry.
- 20 x86 constraint failures remain; machine imports produce invalid PHIs
  in fpu_clone/fpu_flush_thread. I 516db4ad is excluded from this paired
  comparison (old plugin); the 523 link failures precede its typed-fault fix.
- No direct-entry cohort KVM round yet: accepted/loaded/running/calls/
  fallbacks remain unmeasured; compiler object emission is not admission.
- Last diagnostic redirection KVM: **31 composed / 29 exercised / 792 calls /
  0 fallbacks**, BusyBox output equal; no new execution claim, **31 -> 31**.
  Raw `results/r-native-object-route-20261005/final/console.log`.
- Removed about 295 MiB of obsolete R compilation outputs; IR/images stay
  under .build. Interrupted order-only diagnostic is marked incomplete.
- Next: integrate I's typed fault channel into the next full round; consume
  S's direct guest runner to measure admission and composed execution.
