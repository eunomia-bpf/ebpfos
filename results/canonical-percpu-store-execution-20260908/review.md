# Canonical per-CPU stores: implementation and execution

Replaced 17 authenticated, directly rooted GS-store placeholders in the current BusyBox compiler request with actual BPF STX instructions. Width, source descriptor identity, CPU destination, symbol bounds and argument setup are checked; the stored register value is never substituted or treated as pointer authority. Ambiguous roots, intervening destination observers and alternate control-flow entries retain their unresolved path. No Linux source changes.

Focused suite: 58 tests pass. A fixture through this exact production lowering executed in real four-vCPU KVM using the pinned upstream verifier/JIT: 42 JIT bytes, return 41, only map offset 192 changed to 41. Full map readback checked all other bytes. This is a focused lowering regression, not Linux application continuity. `lowering.json`, emitted bytes, raw UART and identities are retained.

The full v62 request generation passed: 1,465 components and 146,649 instructions. Full compiler run v63 with the matching retained kernel still fails after 472 processed instructions at trace 115199, the actual current-task pointer load followed by offset-1360 dereference. No BusyBox or full admission success. Raw failed run remains at `results/upstream-jit-busybox-compiler-20260908-percpu-writes-v63/`. The preceding v62 attempt used the networking-enabled diagnostic kernel and failed at zero instructions because its changed BTF ID was not a registered KOperation; preserved at the adjacent v62 path. Do not reuse kfunc IDs across kernel configurations.

Command: `python3 tests/percpu-memory-store/generate.py /tmp/opencode/percpu-store-fixture`; `BPF_OPERATION=/tmp/opencode/percpu-store-fixture/operation.bin PROBE_SOURCE=/workspaces/repository/tests/percpu-memory-store/guest.c EXPECTED_MARKER=PERCPU_MEMORY_STORE_EXECUTION_PASS tests/arena-pointer-storage/run.sh .build/kernel-x86_64-arena-storage results/canonical-percpu-store-execution-20260908`.

The generic LLVM stored-pointer identity/lifetime contract remains open. Do not infer it from either successful stores or arena casts. The local GLM read-only source review is independent; it owns no production files.

Parent entry revision: 60a1ff6ada6152a7c031a349c93652443745434d
Kernel revision: b9f21ad136a09594ec22f255f2c35e7c81fd9ba2
