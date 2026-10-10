# A separately merged adapter bypassed source analysis

Adding executable glue after the compiler’s source analysis means the admitted image contains code whose pointers and imports were not analyzed with the rest of the source. A successful separate build does not close that missing analysis.

## What happened

The 2026-09-08 [launch-root integration record](https://github.com/eunomia-bpf/ebpfos/blob/84ef1bf0/results/llvm-launch-root-integration-20260908/repair-evidence.md) describes replacing a separate adapter BPF object merged after pointer lowering and the LLVM provenance pass with linking its IR into the Linux/provider module first. The first combined build exposed two imports of private definitions; a generic linkage transformation repaired them while retaining bodies and initializers. Forty-eight focused tests covered llvm-link, opt verification and BPF generation. The real four-vCPU KVM run still failed after 60 processed instructions: pointer-load functions returned scalars before an offset-56 read in pcpu_setup_first_chunk. Raw results/upstream-jit-busybox-compiler-20260908-linked-launch-root-v57/. Build/request success did not establish JIT or BusyBox execution.

## Root cause

The source-to-program pipeline had two different paths, and one introduced executable code after the shared pointer/import analysis. Linking the actual modules earlier exposed the previously hidden closure obligations.

## Options and trade-offs

Separate object assembly reduces linking work but requires a complete analysis contract for every late-added body. Linking before common LLVM passes costs module/linkage work and exposes actual imports to generic analysis. Replacing unresolved imports with dummy values or native effects would change Linux behavior. Stock verification remains required after compiler analysis; fixing the analysis boundary cannot grant pointer authority or lifetime by itself. Today’s runtime and bootstrap are compiled code and therefore belong in their true source closure. No timing benefit was measured.

## Decision and rule location

The historical source pipeline integrated the adapter before analysis and retained the remaining rejection. [Design Compilation, compiled runtime and Bootstrap](../design.md) owns complete compiled source; [AGENTS.md Safety invariant](../../AGENTS.md) owns unchanged stock semantics. Complete bootstrap/root pointer contracts remain open; the retired merged private executor is not a product path.

## Notice it early

Follow every executable body from its source module through the common passes. Inspect late object merges and unresolved/private imports, and keep their first raw failure instead of counting successful packaging as complete analysis.
