# SIMD register ownership at hard-interrupt entry

Question: may a hard interrupt use SIMD registers when it interrupts kernel
code already using those registers?

Setup: one native module in a four-vCPU, 512 MiB KVM guest. A worker pinned
to CPU 1 starts a 500 µs pinned hard hrtimer and spins until its callback
publishes completion. Sixty-four trials per mode compare an interrupt over
ordinary kernel code, an interrupt over a kernel FPU critical section that
respects `irq_fpu_usable()`, and a deliberately unguarded overwrite of the
latter caller's private XMM0 scratch. All modes disable task preemption;
the latter two additionally call `kernel_fpu_begin()` / `kernel_fpu_end()`.
The callback's ordinary-context control uses that same FPU API pair.

Two 64-bit words provide distinct caller and callback patterns. The only
SIMD instructions are explicit `movdqu` loads/stores of XMM0 under normal
Kbuild flags forbidding compiler-generated SIMD. Disassembly confirms all
six static XMM references belong to those explicit loads/stores. No floating
point arithmetic, NMI, userspace FP-state test or BPF code is involved.
The negative case overwrites only the test worker's live kernel scratch;
it deliberately ignores the observed refusal without calling a nested
FPU begin. Each trial cancels/joins its timer before reusing the storage.
The published carrier keeps the worker alive until init joins it with
`kthread_stop()` before allowing module removal.

Result: final run `-02` passes **192 cases / 192 actual hard interrupts**.

| Mode | Interrupted scope | Callback permission/action | Caller scratch afterward |
|---|---|---|---|
| 0 | Preemption disabled, no FPU scope | Allowed; 64 FPU begin/end pairs produce both callback words | No caller XMM value live |
| 1 | FPU scope with original XMM0 value live | Refused; all 64 skip SIMD | All 128 original words intact |
| 2 | Same FPU scope, deliberate guard bypass | Refused, but all 64 overwrite XMM0 | All 128 words become callback pattern |

Every callback is on CPU 1, hardirq mask 65,536, IRQs disabled. Scope
preemption/softirq counts are 1/0 in mode 0 and 513/512 in modes 1/2.
Callback preemption counts are 65,537 or 65,538 in mode 0 and 66,049 or
66,050 in modes 1/2; the raw distinctions remain in the CSV. Thus the same
hard-interrupt and IRQ-disabled labels coexist with both permission values.
Permission returns to true after each FPU scope. Expected-outcome failures,
context errors and timeouts are zero; guest exit is zero. No compiler
warning, guest BUG/WARNING or clock-watchdog notice was found.

Final submission-to-callback wait medians are 527.180/527.035/527.060 µs
for modes 0/1/2, spanning 522.380–563.930 µs. They include the requested
500 µs timer, delivery, callback work and clocks; no isolated SIMD cost,
compiled entry overhead or physical-interrupt latency follows.

Initial run `-01` also passes 192 cases / 192 hard interrupts with the same
word outcomes and context predicates. Inspection afterward identified that
its worker signaled init completion without an explicit worker join before
module removal. No resulting fault was observed. The corrected carrier
adds the worker's stop wait and init's join; its second KVM run validates
that change. The initial source remains compressed alongside its module.
The combined CSV retains all **384 cases / 384 interrupts**, including
128 permitted calls, 128 guarded skips and 128 deliberate scratch overwrites.

What it teaches: SIMD instructions use shared architectural FPU state even
when moving integer words. An interrupt's permission depends on the
interrupted critical section. The image's x86 implementation refuses use
when kernel FPU ownership is active, and in hardirq when bottom halves are
masked. The tested FPU scope sets both conditions, so this control does not
isolate their individual contribution. [Image-revision x86 implementation](https://github.com/eunomia-bpf/ebpfos-linux/blob/b809cfaaf37b/arch/x86/kernel/fpu/core.c).
Preserve the source's FPU ownership and exclusion protocol when lifting
machine operations; non-sleepable entry and disabled IRQs alone do not
establish permission. [Lesson](../../../../../archive/lessons/hardirq-simd-inherits-fpu-ownership.md).
These are x86 native observations, not a stock BPF context contract or a
general guarantee that the portable FPU API supports interrupt calls.
[Portable API documentation](https://docs.kernel.org/core-api/floating-point.html).

Identity: native Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, built
2026-10-03 23:25:12 UTC, GCC 13.3.0 / GNU ld 2.42; guest `AuthenticAMD`, AMD
EPYC 7R12; QEMU 8.2.2 (Ubuntu package), KVM, host CPU, four vCPUs, x86 FPU
debugging enabled. Module GCC 13.3.0 uses frozen `b809cfaaf37b` headers and
image-generated headers. BusyBox 1.36.1 loads the module. Existing image
and build tools at `.build/kvm-test-kernel-x86_64/` were read in place;
no canonical IR/BTF/image was copied. No BPF compiler/verifier/JIT or
compiled component ran, and no product/kernel path changed.

Raw: `results/px3-interrupt-fpu-ownership-20261010-01/` (12 compressed files)
and `results/px3-interrupt-fpu-ownership-20261010-02/` (11). Both retain
unchanged console, complete kernel/CPU archive, module, disassembly,
headers, build log, config/compiler header, commands and summary; the
first also retains its original source. Both original archives pass full
gzip checksums; neither needed transport recovery. Adjacent
[measurements.csv](measurements.csv) commits **392 rows / 49,920 bytes**:
all cases plus each run's setup/result and CPU/exit. This README analyzes
both runs; all raw remains compressed.

Reproduce: `python3 experiments/proto/archive/native-abi/interrupt-fpu-ownership/run.py --out
results/px3-interrupt-fpu-ownership-<unique-run>`; `--extract-only` analyzes
existing raw without another guest. No whole-image batch ran.
