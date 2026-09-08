# Launch adapter in the authoritative LLVM pipeline

The source image now links the launch/console adapter with the Linux/provider
IR before pointer lowering and the LLVM provenance pass. It no longer compiles
and merges a separate adapter BPF object after that pass. Explicit imports can
bind private definitions through a generic linkage transformation; function
bodies, initializers and unrelated private definitions remain unchanged.

Validation executed:
- Full source-image regeneration PASS: canonical=417, remaining=0, sections=71,
  symbols=71045, relocations=100780. These counts are source-build diagnostics.
- Portal regeneration PASS: 1125 portals.
- Focused suite PASS: 48 tests, 6.925 seconds, including actual llvm-link,
  opt verification and clang BPF code generation for function/global imports.
- First full build failed the undefined-provider closure check on two private
  imports. The raw failure is retained; the generic import repair resolves both.
- Regenerated request PASS: 1465 components, 146696 instructions, 7334 compiler
  calls. Combined definitions are read once; old separate-object inputs remain
  supported.
- Real four-vCPU KVM remains FAILED: actual pointer-load functions return scalar
  values, followed by an invalid offset-56 read in pcpu_setup_first_chunk, trace
  instruction 142449, after 60 processed instructions. No JIT artifact and no
  BusyBox success. Raw output is under
  results/upstream-jit-busybox-compiler-20260908-linked-launch-root-v57/.

No kernel changes, model-availability gate or new preflight was introduced.
The missing boot-object identity/bounds/authority contract remains real work.
