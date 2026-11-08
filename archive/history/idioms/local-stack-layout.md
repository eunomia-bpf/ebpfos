# Local record selection and BPF spill layout

Large fixed local records can remain on the stack when a pointer PHI selects
between them. The compiler distributes each fixed-size memory access over the
original incoming record addresses and then runs LLVM scalar replacement.
Only static local allocations and constant field displacements qualify. The
complete address-use graph must contain supported loads, stores or constant
memory intrinsics; pointer observations, escaping calls, variable indices and
unproved extents keep the original form. Small frames retain the ordinary
pipeline.

The selector is an integer PHI with one constant for each original incoming
address. Each source memory instruction executes exactly once, at its original
point, through the selected address. Pointer-valued loads/stores keep their
physical type; volatile, atomic, ordering and debug properties are cloned.
Every alternative must contain the entire accessed interval. No access is
speculated into a nonselected object's lifetime. These conditions preserve
all defined source executions; they add no pointer, write, lifetime or caller
contract. LLVM performs the subsequent scalar replacement.

LLVM's BPF register allocator can give four-byte scalar spill slots eight-byte
alignment. The ordinary LLVM emission pipeline now packs eligible narrow slots
consecutively after the existing wide objects, before frame layout. A slot
must be an ordinary four-byte spill aligned to eight bytes; every non-debug
use must be a decoded zero-offset LDW32/STW32 with a physical 32-bit register.
Address-producing uses, memory metadata, special stacks, source allocations,
callee-save and stack-protector slots refuse. All frame-index references are
updated to fresh, disjoint four-byte slots. Opcodes, registers, immediates and
all wide/pointer spills stay unchanged. The pass is idempotent.

This is an LLVM compiler frame-layout transformation, using LLVM's existing
instruction selection, register allocation, frame lowering and object writer.
It is not bytecode postprocessing, a new verifier or a new JIT. LLVM's 512-byte
frame check and the kernel verifier's complete stack/call-chain checks remain.
Successful emission alone establishes no admission, execution or performance.
The [scheduler check](../../archive/experiments/sch-file-link/frame-packing-20261016/analysis.md)
records actual outcomes and the remaining caller/closure obligations.
