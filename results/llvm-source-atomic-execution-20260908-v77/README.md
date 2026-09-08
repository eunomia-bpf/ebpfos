# Source atomic sibling alignment, 2026-09-08

The LLVM lowering infers target alignment from a dominating aligned access to
an exact constant-offset sibling of the same SSA pointer. It rejects dynamic
or negative offsets, insufficient alignment, unrelated roots, overflow and
non-dominating accesses. This establishes alignment only, not identity,
lifetime, allocation size or write authority.

Actual source before/after extracts show alloc_fs_context credential increment
changing from an opaque exact source KOperation to volatile seq_cst atomicrmw.
The source image changes from 34 atomicrmw + 30 cmpxchg to 115 + 31.
The extracts retain debug references from their original complete modules.

13 atomic tests and 46 existing provenance tests pass. The executed KVM fixture
uses a sibling load, not a parameter alignment assertion. Five descriptor-bound
operations lower; upstream verifier processes67 instructions and emits201 JIT
bytes. Actual execution returns correct flags/old values and final words9/7.
Raw output, exact operation bytes, IR, kernel/config identities and QEMU command
are retained here. This diagnostic runs four actual KVM CPUs.

Reproduce fixture:

```sh
python3 tests/atomic-source-lowering/generate.py /tmp/opencode/v77-atomic-execution
BPF_OPERATION=/tmp/opencode/v77-atomic-execution/operation.bin PROBE_SOURCE=/workspaces/repository/tests/atomic-source-lowering/guest.c EXPECTED_MARKER=LLVM_SOURCE_ATOMIC_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/llvm-source-atomic-execution-20260908-v77
python3 tests/atomic-source-lowering/test_atomic_source.py
python3 -m unittest discover -s tests/target-upstream-jit-request -p test_pointer_provenance.py
```

This is not successor BusyBox execution. The current_task loaded-pointer
identity/lifetime/write-authority admission blocker remains open.
