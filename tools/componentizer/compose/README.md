# Compiled call linking

Rules and architecture: [AGENTS.md](../../../AGENTS.md),
[design.md](../../../docs/design.md). Build with `sh build.sh /path/to/link`.

```
link --root caller.bc --provider callee.bc --provider helpers.bc \
     --out composed.bc --graph calls.tsv
```

Run this on compatible LLVM IR before BPF code generation.
Providers contain source bodies with their
original symbol names and signatures. The linker follows referenced symbol
declarations, imports their definitions and helper/data closure, and repeats
until no supplied provider satisfies another declaration. Existing definitions
already in the caller's extracted closure remain direct calls. Unresolved
imports retain their declarations and prevent closure-complete admission
until supplied by compiled providers. The graph records each call site, including unresolved/indirect
sites; it is a static inventory, not execution evidence.

Calls to linked definitions become ordinary LLVM calls and then BPF
subprogram calls, with no native redirection on that edge. LLVM/libbpf perform
ordinary relocation; the whole composed root and its subprograms must pass
the stock verifier together. Individual admission of the inputs cannot imply
admission of their composition: stack depth, context and pointer constraints
still apply. There is no separately loaded BPF-program-to-program shortcut.
This does not merge independent state ownership or publication epochs; supply
providers from the same component type version and epoch. Indirect calls
require every possible target to be resolved and compiled before a closure
qualifies; this linker does not establish that target set. No native boundary
or fallback is generated.
