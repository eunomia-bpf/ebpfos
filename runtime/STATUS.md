# Lane R status

- Task: compile the pinned cohort in its actual entry form, then compose all
  accepted objects through L1 in one four-vCPU KVM run.
- No deleted generators restored/called, even for comparisons. Python launches
  C++ passes and compilers, writes configuration and reports recorded results.
- I 689a3d81 provides scalar native/slot forms for S's context/u32 API. R
  93a0edf2 adds pre-lowering entry_steps and final C++ context ABI validation,
  plus context-boundary recognition in P's resumable loop pass.
- prepare_unified.py now defaults to actual slot form; native mode is diagnostic.
  It builds C++ slot/loop plugins; slot authority uses RAW_TRACEPOINT, not the
  native donor's syscall hook. No object-copy/writeback or pointer fabrication.
- Full snapshot 35d8dc9d, LLVM 18.1.3, same 1,031 pinned units, four workers:
  **60 built / 938 entry / 32 codegen / 1 lower / 0 link / 0 entry_abi**.
- Interface wall: **669 pointer/non-scalar arguments; 224 wide/pointer/aggregate
  results; three other slot shapes**. Original native entry/IR failures: 42.
  93 interfaces supported; 60 objects emitted. Largest exclusion: arguments.
- 32 codegen: 23 asm/constraints, five native import argument counts, one each
  branch range/opcode/stack size/other. fpu_flush_thread retains invalid PHIs.
- **778 native diagnostic objects -> 60 actual slot objects (-718)**: all 60
  were previously emitted; 718 now stop at slot shapes. Formats differ; this
  is not an optimizer regression, admission count or measured execution gain.
- Eight host orchestration tests and four slot tests pass. The prepared plugins
  pass all four slot tests too, including retained resumable services and lost
  export rejection. One cohort root uses the derived-bound iterator.
- Raw **results/r-unified-slot-20261005/**: summary/build/outcomes/comparison,
  compiler config/revision and tests. Logs compressed, 18 MiB, no IR/images.
  Current object directory contains exactly 60; one reused .build work tree.
- Accepted/loaded/running/exercised/calls/fallbacks/output equality unmeasured.
  No direct-entry cohort guest: matching native Kbuild bridges and S's control
  runner remain unintegrated; dispatch faults need L1 component_fault.
- Last diagnostic KVM: **31 composed / 29 exercised / 792 calls / 0 fallbacks**,
  identical BusyBox output, **31 -> 31**. Raw archived at
  results/r-native-object-route-20261005.tar.gz (final/console.log).
- Next: consume the matching native bridge image/control runner for these
  exact objects; extend pointer and return interfaces on the stock proof path.
