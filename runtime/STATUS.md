# Lane R status

- Task: C++ compilation of the pinned cohort in its executable entry form,
  then compose all accepted objects through L1 in four-vCPU KVM.
- No deleted generators restored/called, including comparisons. Python only
  launches C++ passes/compilers and records configuration or measured results.
- Native ABI remains the prepared default until generalized entries land;
  native objects cannot start a context guest round. Matching BTF is supplied.
- Entry passes report executable binding JSON; emitted objects retain it for
  UNIFIED_ENTRY_REPORTS. Failed rebuilds remove stale reports.
- Guest reporting runs after driver failure/timeout, retaining its original
  error and both logs. No report promotes missing evidence to execution.
- Build now records the effective compiler recipe and native ABI dictionary
  for native call-site compilation; guest receives UNIFIED_COMPILER_CONFIG.
- Fresh ten-plugin native recipe, committed snapshot **bf682ddf**, LLVM 18.1.3:
  V's C++ BTF recovery runs before entry and before private ABI lowering.
  The cut input remains intact. Two host tests check recovered import BTF in
  the emitted object, unchanged instruction sections and failure cleanup.
- Nine orchestration / four scalar-slot / three guest-command tests also pass.
  Raw **results/r-unified-btf-integration-20261005/**, including prepared
  recipe/revision and logs. No new canonical build or verifier result here.
- Latest complete native baseline: **778 built / 209 codegen / 42 entry /
  2 lower / 0 link / 0 entry_abi**, snapshot 20556063, same 1,031 cut units.
  Raw **results/r-unified-preserved-20261005/**; baseline **778 -> 778**.
- Narrow context/u32 diagnostic remains **60 built / 938 entry / 32 codegen /
  1 lower**, snapshot 35d8dc9d; **results/r-unified-slot-20261005/**.
  Main exclusions: 669 pointer arguments, 224 wide/pointer/aggregate results.
- Generalized S/I entry, native bindings and fault integration not committed;
  in-progress README/kernel/compiler work left to their owners.
- Unified accepted/loaded/running/exercised/calls/fallbacks/output equality
  remain unmeasured; no direct-entry full-cohort KVM execution this round.
- Historical diagnostic KVM: **31 composed / 29 exercised / 792 calls /
  0 fallbacks**, identical BusyBox output, **31 -> 31**. Raw archive
  results/r-native-object-route-20261005.tar.gz, final/console.log member.
- Next: rebuild executable context entries when generalized S/I integration
  lands, then load every emitted object and substitute all accepted ones.
