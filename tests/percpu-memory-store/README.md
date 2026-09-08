# Per-CPU store execution regression

This regression feeds a source-bound GS-store fixture through the production `percpu_read_lowering.lower_stores` function and executes its emitted BPF with the pinned upstream verifier/JIT in real four-vCPU KVM. It checks the return value and every byte in the map: only offset 192 changes to 41. This is a focused lowering test, not BusyBox or application continuity.

```sh
python3 tests/percpu-memory-store/generate.py /tmp/percpu-store-fixture
BPF_OPERATION=/tmp/percpu-store-fixture/operation.bin PROBE_SOURCE="$PWD/tests/percpu-memory-store/guest.c" EXPECTED_MARKER=PERCPU_MEMORY_STORE_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/<new-run>
```

The existing diagnostic runner accepts an alternate guest test source and expected marker; no second VM runner is installed. The kernel needs upstream `CONFIG_NET=y` for syscall test-run, as documented in the arena test. This fixture has no kfunc relocations. Full compiler requests must use the kernel BTF identity against which their LLVM sidecar was generated; enabling networking changes those IDs and requires regeneration.

For the atomic counter batch, append `--atomic` to the generator command and use a new output/result directory. The same guest verifies eight cases: increment and decrement at both 32 and 64 bits, ordinary values, overflow and underflow. The 32-bit cases must preserve a nonzero adjacent word; full-map readback checks all eight extents and untouched bytes. The generator invokes the production increment/decrement lowering, including its duplicate-memory-operand identity check. It does not synthesize a replacement implementation of the operation.
