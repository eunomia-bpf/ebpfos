# Native import C declaration comparison (2026-10-02)

The same in-Kbuild objects used for the four planner targets retain DWARF C
prototypes for native handle imports. Comparing each consumer declaration with
its provider definition yields **9/9 matching consumer/provider pairs** across
the contract's 28 local-plus-combined import occurrences. This includes the
`fs/splice.c` imports in pipe's combined closure. Return types, argument
types, pointer pointee names and qualifiers agree; examples include
`void (bio *)`, `void (net_device *, u64 *, u64 *)`, and
`void (const void *)`. The provider BTF FUNC ABI shapes matched in the prior
audit. Raw per-pair output: `results/p-import-dwarf-20261002/`.

The comparison uses `llvm-dwarfdump` type names from object DWARF. Matching
names are a C declaration check, not recursive layout equivalence, pointer
provenance, ownership or lifetime proof. It does not establish kfunc callable
admission or the runtime semantics of an imported function. This static audit
did not run a guest. The cut, crossings and coverage remain unchanged.
