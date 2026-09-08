# 32-bit source reference atomics, 2026-09-08

Exact descriptor authentication now covers add32, sub32, subzero32 and
addnegative32. LLVM emits volatile seq_cst atomic RMWs. i32 addition/subtraction
wrap without no-wrap flags; the zero flag tests the wrapped result, and the sign
flag tests bit31, independent of signed overflow. Alignment and identical memory
operands remain required; no new pointer or allocation authority is inferred.

14 tests pass, including host execution of boundary values and rejection of an
authenticated-but-different overflow flag descriptor. The real four-vCPU KVM
fixture executes14 source operations and checks zero/sign/overflow/wrapping
behavior, including 0x7fffffff+1. Upstream verifier processed125 instructions,
JIT emitted383 bytes, execution returned1 and final map words were9 and7.

Reproduce with a fresh output directory:

```sh
python3 tests/atomic-source-lowering/generate.py /tmp/opencode/v78b-atomic-execution
BPF_OPERATION=/tmp/opencode/v78b-atomic-execution/operation.bin PROBE_SOURCE=/workspaces/repository/tests/atomic-source-lowering/guest.c EXPECTED_MARKER=LLVM_SOURCE_ATOMIC_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/llvm-source-atomic-execution-20260908-v78
python3 tests/atomic-source-lowering/test_atomic_source.py
```

This is source-operation diagnostic evidence, not BusyBox execution. The
loaded current_task pointer's object authority remains unproved by this change.

Actual source lowering adds41 atomic operations across23 functions.
`actual-source-changes.json` lists exact affected functions;49 of90 new-mode
source calls remain opaque because their alignment is unproved.
