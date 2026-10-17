# Message publication — retained report

Commands retain their original repository working-directory context.

## Original README

# Acquire/release message publication

Question: can the selected BPF compiler express acquire/release publication,
and what does a concurrent x86 message-passing test establish?

Setup: separate native and compiled Linux KVM guests, four vCPUs each. Two
pinned workers publish `data=1; ready=1` and read ready before data; two add
atomic traffic. A native coordinator resets state between trials and starts
workers together, with synchronization outside the message operations. Data,
ready and compiled barrier scratch occupy separate 64-byte regions. Each
variant runs 10,000 trials; a reader returns not-ready, published, or stale
(ready is 1 but data is 0). Native uses `smp_store_release`/`smp_load_acquire`.
Clang 18's direct acquire/release version failed compilation, so the executed
BPF ordered version uses stronger locked atomics. A compiler-order-only
variant and a deliberately reversed publisher are controls. The latter
sets ready, waits 10 microseconds in the native carrier, then sets data.
Only message operations are compiled; scheduling and synchronization remain
native prototype code.

Result: independent acquire-load and release-store compiler controls both
failed selection (`AtomicLoad`/`AtomicStore`, return code 1). The input LLVM
IR retains acquire/release. The supported component has 58 BPF instructions
and 299 JIT bytes; its two add-zero operations become locked OR-zero.

| Implementation / variant | Not ready | Published | Stale |
|---|---:|---:|---:|
| Native / compiler order only | 1,215 | 8,785 | 0 |
| Native / acquire-release | 361 | 9,639 | 0 |
| Native / reversed | 2,833 | 3 | 7,164 |
| BPF / compiler order only | 8,657 | 1,343 | 0 |
| BPF / locked ordering | 1,361 | 8,639 | 0 |
| BPF / reversed | 9,145 | 48 | 807 |

All 60,000 trials met their stated contracts; background counts were 320,000
per variant. Ordered batches took 595.349 ms native and 576.997 ms compiled,
including coordination, wakeups and VM scheduling. These times cannot isolate
barrier cost or establish product speed.

What it teaches: this compiler configuration cannot directly emit the
acquire/release operations. The native disassembly merges the compiler-order
and acquire/release cases into the same x86 loads/stores, so zero stale reads
in both is no evidence for the extra compiled barriers. Reversed publication
does expose the protocol error, even when the reader uses stronger ordering.
These are finite x86 observations, not a memory-model proof, a source
acquire/release lowering, or a result for another architecture.

Raw: `results/px3-message-publication-20261010-03/`, including separate guest
consoles, intact verifier/kernel log archives, compiler failures, LLVM IR,
native/BPF disassembly and `summary.json`. Preliminary compiler control is
in `-01/`. Native trials passed in `-02/`, but a shutdown printk corrupted
its log archive; that raw failure remains. The final runner saves kernel logs
and silences console printk after measurements before exporting the archive.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3/GNU ld 2.42, build #63,
2026-10-03. Module uses the existing build configuration and current headers.
Compiler/controller: Clang 18.1.3, BPF target `-mcpu=v3`; existing libbpf
archive. Raw output compressed; no canonical IR, BTF or image copied.

Reproduce: `python3 experiments/proto/archive/native-abi/message-publication/run.py --out
results/px3-message-publication-<unique-run>`; optional `--kernel` requires a
matching module build with BPF/network support and four CPUs.
