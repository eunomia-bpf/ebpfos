# Lane R status

- Task: build the pinned cohort in its real C++ entry form, then load and
  substitute all accepted objects together in four-vCPU KVM.
- No removed generator restored/called. Python only orchestrates/reports/tests.
- Preparation supports explicit `typed-export`: actual native export plus
  stock tracing load root in one object; C++ publishes both names/load data.
  Native ABI remains the default compiler baseline; scalar slot is diagnostic.
- C++ native binding pass is prepared for the matching kernel build. Private
  ABI packing retains typed export, tracing root and license; final ABI is
  checked by C++, followed by one codegen. No ELF/bytecode repair.
- Complete snapshot **f0c2ba5e**, LLVM 18.1.3, same 1,031 pinned cut units:
  **784 built / 205 codegen / 40 entry / 2 lower / 0 link / 0 entry_abi**.
  Native baseline **778 -> 784 (+6)**; six new objects, no losses. Combined
  C++ landings plus load-entry conversion, not an isolated R optimizer change.
- 784 objects and compiler entry reports retained in the reused work directory.
  Largest codegen class: 76 inline assembly/register constraints.
- Host libbpf ELF open: **0/784**; first failures **681** typed exports outside
  `.text`, **68** unknown native-global relocations, **35** missing extern BTF.
  Host open is not verifier load or KVM evidence. I has a C++ section fix pending.
- Raw **results/r-unified-typed-export-20261005/**: complete outcomes, comparison,
  recipe/revision, entry metadata, codegen/open clusters and exact open logs.
  Large completed logs are `.log.gz`; IR/objects stay under `.build`.
- 9 orchestration / 4 scalar-slot / 3 guest-command / 4 host binding-mock /
  1 wide-result emission tests pass. Emission is not loadability or execution.
  The additional wide open control fails -4005; source/log saved in raw results.
- S's native typed lease/export selection/fault path is not committed. The
  native binding requires typed_enter/typed_exit, absent from pinned kernel.
  Tracing native-authority re-cut selector also remains unavailable in U's tool.
- Unified accepted/loaded/running/exercised/calls/fallbacks/output equality
  remain unmeasured; no direct-entry full-cohort guest ran this round.
- Historical diagnostic KVM: **31 composed / 29 exercised / 792 calls /
  0 fallbacks**, identical BusyBox output; **31 -> 31**. Raw archive
  results/r-native-object-route-20261005.tar.gz, final/console.log member.
- Next: prepare landed C++ section fix and S/I typed integration, then rebuild
  on matching BTF and run every emitted object through the composed guest.
- Removed retired R build outputs and compressed finished logs; shared disk
  returned below 80%. Current shared cut inputs/test controls retained.
