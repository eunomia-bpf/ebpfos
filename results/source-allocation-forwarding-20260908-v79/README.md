# Source allocation forwarding, 2026-09-08

The LLVM pass marks call sites of source noalias pointer-return wrappers whose
single block only computes arguments with GEP/nonvolatile non-atomic loads/zext,
performs one direct pointer-return call, and returns exactly that value. The
existing LLVM always-inline pass performs the transformation. Explicit noinline,
mutation, indirect calls, multiple calls and changed returns remain untouched.
No allocation size, lifetime, or writable pointer authority is invented.

Two tests execute LLVM marking/inlining/verification and host allocation with
live cache sizes17 then33, checking that both actual reads reach the allocator.
LLVM transfers the existing noalias return contract to the inner call. The
negative subcases cover missing noalias, noinline at either boundary, volatile
loads, mutation, indirect calls, multiple calls and changed return identity.

```sh
python3 tests/allocator-forwarding/test_forwarding.py
make selfhost-successor-provenance-pass SELFHOST_SUCCESSOR_PROVENANCE_PASS=.build/selfhost-successor-tools/ebpfos-pointer-provenance-v79
```

This is a source/compiler boundary change, not proof of allocation lifetime or
successor BusyBox execution. Original per-CPU live loads remain authoritative.

Actual prepare_creds and alloc_fs_context before/after extracts retain their
original debug references. Both now call slab_alloc_node directly. The full v79
source image compiles;46 existing provenance regressions pass. Neither result
establishes object lifetime or successful BusyBox admission.
