# Stack barriers and nested entry

Question: can a locked barrier use a call's own BPF stack word, survive stock
admission and hard-interrupt re-entry, and keep its verifier value range?

Setup: ordinary/volatile initialized 64-bit locals with
`__sync_fetch_and_add(&word, 0)`, versus native stack OR and Linux `smp_mb()`.
Separate native/compiled KVM guests have four vCPUs; the task and hard hrtimer
are pinned to CPU 0. Seven alternating rounds time 100,000 short calls each.
A 256-operation function then runs 100,000 times with IRQs enabled while a
100-us hard timer invokes it with different values. Interrupted instruction
pointers witness overlap; a shared-word control exposes overwritten outer
values. The native task carrier provides RCU/preemption protection.

Result, 2026-10-10:

| Function | BPF instructions / JIT bytes | Median ns/call (range) |
|---|---:|---:|
| Ordinary stack local | 6 / 51 | 32.367 (31.619–38.384) |
| Volatile stack local | 6 / 51 | 31.292 (30.748–31.596) |
| Native stack OR | — | 20.853 (20.458–30.363) |
| Native `smp_mb` | — | 20.110 (20.028–20.973) |

Both compiled locals retain atomic OR and eight machine-stack bytes at
`rbp-8`; native `smp_mb` uses `lock addl $0,-4(%rsp)`. Long local/shared
programs admit at 10/14 instructions and 65/78 JIT bytes, processing
1,284/1,286 verifier instructions with unchanged limits.

Native/compiled local stages record 2,217/2,083 timer calls with zero wrong
values or IRQ/RCU/preemption changes. Native loop labels witness 2,209
interruptions with the word live. Compiled offsets `0x2e`/`0x31` witness 2,074,
after the locked operation and before the final read. Shared controls produce
2,169/2,104 wrong outer values. Their seed/read protocol makes aliasing
observable; a dedicated dummy barrier word need not preserve a caller's value.

What it teaches: call-local storage survives this actual nested entry, but
OR-by-zero loses the verifier's stored scalar range. A `len & 7` index into
an eight-byte global admits without the atomic and rejects with it as
`unbounded min value`; the rejected function is never executed. Separate
initialized scratch needs a justified lifetime and preserved ordering.
Lessons: [range loss](../../../../../archive/lessons/stack-atomic-range-loss.md),
[nested entry](../../../../../archive/lessons/stack-barrier-nested-entry.md), and the
[unrelated pointer-OR failure](../../../../../archive/lessons/bpf-stack-index-or-selection.md)
in the first range-control setup.

Scope: bounded x86 results, without an ordering proof, NMI test or adaptive
private-stack test. Timing includes context setup, dispatch, value checks,
hardened returns, native stack protection, IRQs and uncontrolled host vCPU
placement; it is not isolated instruction cost or product performance.

Raw: `results/px3-stack-barrier-20261010-05/`: compressed serial, verifier/kernel
archives, LLVM IR, BPF/native/JIT disassembly, exact JIT bytes, IP counts,
commands and `summary.json`; `-01` through `-04` retain earlier diagnostics.
Clang 18.1.3 uses `-O2 -target bpf -mcpu=v3`. The unchanged image, read in place,
is `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0/GNU ld 2.42, build #63,
2026-10-03 23:25:12 UTC. GCC 13.3.0 builds the native module. No canonical
IR/BTF/image was copied, product code changed, or whole-image batch run.

Reproduce: `python3 experiments/proto/archive/native-abi/stack-barrier-entry/run.py --out results/<new-run>`.
