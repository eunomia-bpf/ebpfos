# Atomics and store buffering on four CPUs

Question: do compiled atomic increments and a locked-atomic barrier preserve
the native x86 ordering behavior under concurrent load?

Setup: separate native and BPF Linux KVM guests, each with four vCPUs. Four
pinned kernel threads start together. Each increments shared state 50,000
times. Then two threads run store buffering (`x=1; r0=y` / `y=1; r1=x`) while
two add background atomic traffic. A native coordinator resets state between
trials, publishes a generation, and waits for completion; its synchronization
is outside the store/read pair. Cells occupy separate 64-byte regions.
Native uses `READ_ONCE`/`WRITE_ONCE`, `atomic64_inc` and `smp_mb`. The compiled
Clang 18 component uses volatile accesses, atomic add and atomic add-zero as
a barrier. LLVM converts the latter to atomic OR-zero; the BPF disassembly
retains its locked operation. The test image's Linux verifier admits the
67-instruction component (343 JIT bytes). Only the worker operation is BPF;
the coordinator and entry carrier are native and test-only.

Result (`20261010-02`):

| Test | Native guest | BPF guest |
|---|---:|---:|
| Atomic increments, expected 200,000 | 200,000 | 200,000 |
| Plain increments, same requested count | 200,000 | 132,204 |
| Plain store buffering, both reads zero / 10,000 | 46 | 22 |
| Barrier store buffering, both reads zero / 10,000 | 0 | 0 |
| Atomic increment batch elapsed | 5.809 ms | 7.375 ms |

The batch times include four-thread scheduling, synchronization and entry
costs; they are throughput observations, not isolated atomic latency. Plain
native increments happened to lose no updates; that does not make them
atomic. The weak store-buffering observations establish that the test can
expose relaxed behavior. The first wake-only setup (`-01`) exposed neither
lost updates nor weak outcomes; a common worker start improved overlap.

A separate compiler control using `__atomic_thread_fence(__ATOMIC_SEQ_CST)`
failed in Clang 18's BPF backend (driver return code 1; raw crash/selection
failure retained). The locked-atomic prototype therefore does not demonstrate
successful lowering of the source's plain fence instruction.

What it teaches: stock BPF atomics can preserve these finite x86 outcomes;
plain load/add/store does not provide atomicity. A compiler-only barrier does
not prevent x86 store buffering, while the tested locked operation did.
Add-zero and OR-zero preserve the value but still impose synchronization.
That is a useful prototype, not a proposed universal product fence lowering:
it modifies a separate shared memory location and can add contention.
This is not a memory-model proof, an ARM result, or RCU/locking validation.

Raw: `results/px3-memory-ordering-20261010-02/` (`summary.json`,
`bpf-disassembly.log.gz`, `fence-compiler.log.gz`, `build.log.gz`, separate
`native/` and `bpf/` compressed consoles and full verifier logs).
Original wake-only setup retained in `-01/`. Image read in place:
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3, build #63, 2026-10-03.
No canonical input/image copied and no whole-image batch executed.

Reproduce: `python3 experiments/proto/archive/native-abi/memory-ordering/run.py --out
results/px3-ordering-<unique-run>`; optional `--kernel` requires matching
module headers, BPF/network support and at least four CPUs.
