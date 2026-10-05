# Lane R status

- Task: orchestrate C++ compilation of the pinned cohort in its actual entry
  form, then compose all accepted objects through L1 in four-vCPU KVM.
- No deleted generators restored/called, including comparisons. Python only
  launches C++ passes/compilers and records configuration or measured results.
- Native ABI is again the prepared default, per coordinator. Config records
  entry_mode; native objects cannot enter a context guest or start extraction
  for an executable round. The guest receives the matching UNIFIED_BTF path.
- Prepared nine plugins from committed snapshot **8accc2a8**, LLVM 18.1.3.
  Nine host orchestration tests and four scalar-slot tests pass with these
  plugins. Regression covers rejecting a native/context mismatch before run.
- Guest reporting now runs after driver failure/timeout too, preserving the
  original error and both logs. Three host command tests pass; raw
  **results/r-unified-failed-guest-report-20261005/host-tests.log**.
- Entry passes can report their executable binding JSON; successful objects
  retain it for the guest via UNIFIED_ENTRY_REPORTS. Failed rebuilds remove
  stale reports. No Python signature analysis; 16 host tests pass, raw
  **results/r-unified-entry-reports-20261005/**.
- Latest complete native compiler baseline remains **778 built / 209 codegen /
  42 entry / 2 lower / 0 link / 0 entry_abi**, snapshot 20556063, 1,031 units.
  Raw **results/r-unified-preserved-20261005/**. No new cohort build this step.
- Narrow context/u32 diagnostic: 60 built / 938 entry / 32 codegen / 1 lower,
  snapshot 35d8dc9d, **results/r-unified-slot-20261005/**. It is not the new
  baseline; 669 pointer/non-scalar arguments and 224 wide/pointer/aggregate
  results are its main exclusions. No admission gain claimed.
- Committed route_slot still excludes pointer/wide interfaces. S's generalized
  marshaller needs matching I entries, native bindings and fault integration.
  S's in-progress README/kernel changes were left to S.
- Raw preparation/configuration/tests: **results/r-unified-native-handoff-20261005/**.
  Accepted/loaded/running/exercised/calls/fallbacks/output equality unmeasured
  for the unified pipeline. No direct-entry cohort KVM execution this step.
- Last diagnostic KVM: **31 composed / 29 exercised / 792 calls / 0 fallbacks**,
  identical BusyBox output; results/r-native-object-route-20261005.tar.gz,
  member r-native-object-route-20261005/final/console.log.
- Measured change: native baseline **778 -> 778**, unified admissions unknown,
  historical composed **31 -> 31**. Object emission is not stock admission.
- Next: rebuild actual context entries when S/I land the generalized interface,
  then load every emitted object and substitute all accepted ones together.
