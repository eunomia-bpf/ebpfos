# Lane R status

- Task: one pinned-cohort cut/real-entry/C++ compiler pipeline; compose every
  accepted object through the direct L1 entry in one four-vCPU KVM run.
- Product orchestration calls C++ passes and native compilers only. New
  prepare_unified.py builds whole committed C++ sources and writes JSON;
  no source/IR/ELF interpretation, removed generators or bytecode repair.
- Entry uses C++ BTF declarations + native Clang ABI dictionary. Whole-LTO
  callback inventory precedes the cut; final export ABI is checked before llc.
- Combined compiler snapshot 20556063; LLVM 18.1.3, four workers, same 1,031
  pinned cut units and one reused .build/r-f696-route/unified/ work directory.
- Full result: **778 built / 209 codegen / 42 entry / 2 lower / 0 link**.
  Final entry_abi failures: zero. **369 -> 778 objects (+409)** versus previous
  R round; combined I dispatch/ABI + R fentry + committed MC changes.
- 523 old link failures -> 416 built + 107 codegen. Seven old objects now fail
  correctly with preserved native ABI: six stack arguments, one aggregate
  result. MCInst 26 remains zero; no isolated single-rule gain is claimed.
- First codegen classes: 79 asm/constraints, 32 builtins, 29 native import
  argument counts, 23 native entry stack args, 17 stack size, 12 opcode,
  11 result ABI, four branch range, two other. PHI failures remain in two fpu
  functions. Eight host tests pass, including the old-packer ABI regression.
- Raw **results/r-unified-preserved-20261005/**: summary/build/outcomes,
  comparison, compiler config/revision and tests. Large logs compressed;
  51 MiB, no IR/images. Removed obsolete R kernel source/build trees.
- No direct-entry cohort guest: accepted/loaded/running/calls/fallbacks are
  unmeasured. S's current API accepts context + u32 result, not the native
  signatures; L1 component_fault kfunc also remains absent. No cast-based bind.
- Last diagnostic redirection KVM: **31 composed / 29 exercised / 792 calls /
  0 fallbacks**, BusyBox output equal, **31 -> 31**; no new execution claim.
  Raw results/r-native-object-route-20261005.tar.gz (final/console.log).
- Next: integrate typed L1 entry/fault path, configure S's guest runner for
  these exact objects, then report admission and composed execution together.
