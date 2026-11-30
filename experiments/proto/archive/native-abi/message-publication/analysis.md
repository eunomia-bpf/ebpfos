# Acquire/release message publication

**Prototype; zero image-function admission credit.** Separate native/compiled
four-vCPU KVM guests; Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63,
2026-10-03, GCC 13.3/GNU ld 2.42; image read at
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`. Module uses existing
configuration/current headers. Clang 18.1.3, BPF `-mcpu=v3`, existing libbpf.

Two pinned workers publish `data=1; ready=1` and read ready before data;
two add atomic traffic. Native coordinator resets/starts workers, with
synchronization outside message operations. Data/ready/barrier scratch use
separate 64-byte regions. Each variant runs 10,000 trials: not-ready,
published, or stale (ready 1/data 0). Native uses `smp_store_release`/
`smp_load_acquire`; direct Clang BPF acquire/release fails selection, so
executed ordered BPF uses stronger locked atomics. Compiler-order-only and
reversed publisher are controls; reversed sets ready, waits 10 µs in native
carrier, then sets data. Only message operations are compiled.

Independent acquire-load/release-store controls both fail `AtomicLoad`/
`AtomicStore` selection, rc 1; LLVM IR retains acquire/release. Supported
component: 58 BPF instructions/299 JIT bytes; two add-zero operations emit locked OR-zero.

| Implementation / variant | Not ready | Published | Stale |
|---|---:|---:|---:|
| Native / compiler order only | 1,215 | 8,785 | 0 |
| Native / acquire-release | 361 | 9,639 | 0 |
| Native / reversed | 2,833 | 3 | 7,164 |
| BPF / compiler order only | 8,657 | 1,343 | 0 |
| BPF / locked ordering | 1,361 | 8,639 | 0 |
| BPF / reversed | 9,145 | 48 | 807 |

All 60,000 trials meet stated contracts; background counts 320,000 per variant.
Ordered batches: native 595.349 ms, compiled 576.997 ms, including coordination/
wakeups/VM scheduling; these isolate neither barrier cost nor product speed.

Native disassembly merges compiler-order/acquire-release into identical x86
loads/stores: zero stale reads do not demonstrate added compiled barriers.
Reversed publication exposes protocol error even with stronger reader ordering.
**Open:** source acquire/release lowering, memory-model proof and other
architectures. Scheduling/synchronization remain native prototype code.

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Publication/ordering compiler control | 0 image functions | Separate native/BPF 60,000 trials; reversed negatives observe stale data |

[Passing separate guest consoles, verifier/kernel archives, compiler/IR/disassembly and summary](../../../../../results/px3-message-publication-20261010-03);
[preliminary compiler control](../../../../../results/px3-message-publication-20261010-01);
[passed native trials with shutdown-printk archive corruption](../../../../../results/px3-message-publication-20261010-02).
Final runner saves kernel logs/silences printk after measurements before export.
Raw compressed; no canonical IR/BTF/image copies.
[Full record and kernel options](../../../../../archive/history/2026-10-10-proto-message-publication-rounds.md).
[Compiler-selection lesson](../../../../../archive/lessons/llvm18-acquire-release-selection.md);
[x86-control lesson](../../../../../archive/lessons/x86-message-publication-controls.md).
[Preservation audit](../../../../../results/docs-cleanup-message-publication-20261010.tar.gz).
