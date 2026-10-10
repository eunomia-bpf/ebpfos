# A later MOV32 masked a register-fact control

A control for native 32-bit integer definitions initially executed its producer before the C branch. LLVM emitted a later MOV32 into EAX at each assembly call. The old and new compiler therefore both lifted the leaves: that comparison did not isolate the new definition rule.

Moving the producer into the source call branches removed the later EAX definition. The old compiler then leaves both leaves unavailable with unbound RAX; the new compiler lifts both. All 1,024 separately executed native/BPF KVM pairs match, and stock admits the program with 49 processed instructions. Original-kernel admissions remain zero.

[Analysis and CSV](../../experiments/p-asm-files/BATCH.md) cite `results/p-native32-20261010.tar.gz`: `family-baseline.json`, `family-isolated-baseline.json`, `native-complete-instructions.json`, `native-isolated-instructions.json` and final `differential-isolated/` logs. The C++ MC inspection records actual opcodes and definitions. The fixture is `experiments/p-inline-asm/caller_register_driver.c`; the compiler fact rule is `tools/componentizer/plan/asm_caller_registers.h`. AGENTS.md owns honest execution claims; this is an experiment correction, not a runtime check.
