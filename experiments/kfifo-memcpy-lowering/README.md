# Dynamic memcpy lowering feasibility

This experiment uses the unchanged Linux `kernel/lib/kfifo.c` compiled by
Clang Kbuild. The existing source-closure script extracts `__kfifo_in` and
`__kfifo_out` LLVM IR. Both methods have dynamic-length `llvm.memcpy`
intrinsics that LLVM 19's BPF backend rejects.

`expand_memcpy.cpp` is an experiment-only LLVM function pass. It recognizes
dynamic `llvm.memcpy` intrinsics generically, preserves source and
destination address spaces, and replaces each call with a bytewise forward
loop. LLVM `memcpy` already requires nonoverlapping ranges. Constant-length
copies are left to the backend. The pass does not cap the length or rewrite
BPF bytecode.

```sh
sh experiments/kfifo-memcpy-lowering/run.sh .build/m3-nullblk-x86_64 results/kfifo-memcpy-<run>
```

The script records the original backend failure, transformed IR and backend
result for both methods. Code generation alone does not establish verifier
admission: the loop bound, pointer provenance, and source/destination memory
types still need verification in a real KVM load. This is a feasibility
probe, not a production compiler pass.

On 2026-10-01, `results/kfifo-memcpy-20261001/` recorded LLVM 19.1.1
rejecting the original `__kfifo_in` and `__kfifo_out` IR at dynamic
`memcpy`. The same backend emitted BPF objects for both after the generic
pass. The IR and objects retain unrelated Linux export metadata; neither
object is a standalone loadable program, and no verifier result is claimed.
