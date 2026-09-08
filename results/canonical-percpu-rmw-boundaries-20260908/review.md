# Canonical per-CPU increment/decrement delivery

The compiler request now retains 264 plain per-CPU counter effects (237 increments and 27 decrements) using upstream BPF atomic add, instead of time-helper calls. This supplements the retained 195 reads and 17 stores. The implementation accepts only authenticated void 32/64-bit inc/dec descriptors, matching duplicate memory operands, one bounded CPU-specialized source object, natural alignment and an uninterrupted argument setup. Flags-returning, ambiguous, narrow or otherwise unsupported forms keep their existing unresolved path. It never grants authority to a stored pointer.

The production lowering executed in one real four-vCPU KVM guest against the pinned upstream verifier/JIT. Eight cases cover both widths and signs, ordinary values, overflow and underflow. Upstream emitted 378 JIT bytes. Full map readback verified all expected updates, nonzero neighboring words around 32-bit fields, and every untouched byte. The retained first four-case run is a development diagnostic; the full batch is recorded here. These are sequential operation tests, not a concurrent ownership proof, full Linux semantics claim, or BusyBox success.

Full BusyBox request generation passed with 1,465 components / 146,649 instructions. The matching-kernel compiler run v64 still failed after 472 processed instructions at trace 115199: actual current-task load produces a scalar, then offset-1360 dereference is rejected. No JIT workload artifact or BusyBox pass. Raw failure remains in `results/upstream-jit-busybox-compiler-20260908-percpu-rmw-v64/`.

Run commands: `python3 tests/percpu-memory-store/generate.py /tmp/opencode/percpu-rmw-boundary-fixture --atomic`; `BPF_OPERATION=/tmp/opencode/percpu-rmw-boundary-fixture/operation.bin PROBE_SOURCE=/workspaces/repository/tests/percpu-memory-store/guest.c EXPECTED_MARKER=PERCPU_MEMORY_STORE_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/canonical-percpu-rmw-boundaries-20260908`.

No kernel source change, model gate, scheduler or competing writer was introduced. The prior local GLM read-only source review ended without its report; partial source/tool evidence is preserved separately and is not counted as delivery. Direct implementation continued.

Parent entry revision: f46c9103960077759fc1bf4f852d79d066dd74b3
Kernel revision: b9f21ad136a09594ec22f255f2c35e7c81fd9ba2
