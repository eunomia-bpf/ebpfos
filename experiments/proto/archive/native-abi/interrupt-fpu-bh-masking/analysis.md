# Bottom-half masking and hard-interrupt SIMD permission

Question: does bottom-half masking alone deny SIMD use to a nested hard
interrupt, even when the interrupted task has SIMD permission and owns no
SIMD scratch?

Setup: one native module in a four-vCPU, 512 MiB KVM guest. A worker pinned
to CPU 1 disables preemption and applies zero, one or two nested
`local_bh_disable()` scopes. It runs a 500 µs pinned hard timer at each depth,
then after each corresponding `local_bh_enable()`. Sixty-four trials per
mode produce one, two or three interrupt observations respectively. The
task never enters a kernel FPU critical section and executes no SIMD.
Each callback freshly evaluates `irq_fpu_usable()`. Permitted callbacks use
`kernel_fpu_begin()` / `kernel_fpu_end()` around two explicit `movdqu`
instructions producing two distinct words. Refused callbacks execute no SIMD.

Kbuild disables compiler-generated SIMD; disassembly has only the two
explicit XMM0 references inside the callback. Every timer is canceled/joined
before observation storage or patterns are reused. The worker remains alive
until init joins it before module removal. No permission check is bypassed.
The image is not PREEMPT_RT; its bottom-half masking semantics are part of
this setup. This isolates the masking condition left coupled with active
FPU ownership in the [preceding control](../interrupt-fpu-ownership/analysis.md).

Result: **192 trials / 384 actual hard interrupts**, guest exit zero.

| Mode / phase | Remaining BH scopes | Task permission | Hard-interrupt permission | Callback outcome, 64 observations per row |
|---|---|---|---|---|
| 0 / 0 | 0 | True | True | Both words match |
| 1 / 0 | 1 | True | False | SIMD skipped |
| 1 / 1, after release | 0 | True | True | Both words match |
| 2 / 0 | 2 | True | False | SIMD skipped |
| 2 / 1, after inner release | 1 | True | False | SIMD skipped |
| 2 / 2, after outer release | 0 | True | True | Both words match |

All 192 permitted callbacks enter the FPU scope, where a fresh permission
query is false, then restore their entry state. All 192 refused callbacks
leave their output untouched. The permitted callbacks produce 384 matching
words. Task IRQs stay enabled at every observation; all callbacks are actual
hard interrupts on CPU 1 with IRQs disabled and hardirq mask 65,536.
At depths 0/1/2, task preemption counts are 1/513/1,025 and softirq counts
0/512/1,024. Callback softirq counts match the interrupted task; preemption
counts are 65,537–65,538 / 66,049–66,050 / 66,561–66,562 respectively.
These raw distinctions are retained rather than assuming one exact count.
Expected-outcome failures, context errors and timeouts are zero; no compiler
warning, guest BUG/WARNING or clock-watchdog notice was found.

Submission-to-callback wait medians in table order are
526.785/526.785/526.745/526.815/526.425/526.500 µs, spanning
516.130–588.850 µs. They include the requested 500 µs timer, delivery,
callback work and clocks; they do not isolate masking or SIMD instruction
costs and supply no compiled or physical-interrupt latency.

What it teaches: task-side availability is not transferable permission for
a later interrupt entry. The image's x86 implementation returns true for
a task with available FPU state, but its hardirq path additionally requires
zero `softirq_count()`. Source inspection explains the measured refusal
without an active task FPU scope and its persistence across inner release.
[Image-revision x86 implementation](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/fpu/core.c).
Preserve context predicates and their nesting when compiling machine
operations; a scalar permission observed in one context cannot replace the
source check in another. [Lesson](../../../../../archive/lessons/task-fpu-permission-versus-masked-hardirq.md).
This native x86 control supplies no stock BPF context contract, NMI result,
PREEMPT_RT behavior or portable interrupt-side FPU guarantee; the
[generic API](https://docs.kernel.org/core-api/floating-point.html) guarantees
its critical-section calls only from process context.

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs, x86 FPU
debugging enabled. Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers and
image-generated headers; the carrier uses BusyBox 1.36.1. Existing image
and build tools at `.build/kvm-test-kernel-x86_64/` were read in place.
No canonical IR/BTF/image was copied, no BPF compiler/verifier/JIT or
compiled component ran, and no product/kernel path changed.

Raw: `results/px3-interrupt-fpu-bh-masking-20261010-01/`, retaining 11
compressed files: unchanged console, complete kernel/CPU archive, module,
disassembly, build log, headers, config/compiler header, commands and
summary. The original archive passes its full gzip checksum; no transport
recovery or rerun was needed. Adjacent [measurements.csv](measurements.csv)
commits **388 rows / 49,336 bytes**: all 384 interrupt stages plus
setup/result and CPU/exit. This README is the run's analysis; raw is retained.

Reproduce: `python3 experiments/proto/archive/native-abi/interrupt-fpu-bh-masking/run.py --out
results/px3-interrupt-fpu-bh-masking-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
