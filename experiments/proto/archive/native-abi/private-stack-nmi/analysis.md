# Stock BPF private stacks at NMI entry

Question: does the stock entry guard permit NMI work when a task invocation
already owns the same compiled program's private stack? What changes with
a separately loaded instance?

Setup: separate native and compiled Linux KVM guests have four vCPUs; the
carrier runs on CPU 0 with task IRQs disabled, preemption disabled and RCU
protection. A small module supplies task/NMI raw tracepoints and a non-sleeping,
argument-free test kfunc. The outer function initializes sixteen volatile
64-bit stack words, calls that kfunc to send a CPU-addressed APIC NMI to
itself, then checks the words. The real NMI handler attempts the inner entry
with another seed, checks context preservation and acknowledges completion.
The kfunc waits with a finite spin limit, so delivery occurs with the outer
words live. Inner calls do not request another NMI. Each case makes 256
outer calls. No entry guard is bypassed and no product code changes.

Result: final run `results/px3-private-stack-nmi-20261010-03/` delivers
**768 NMIs**. All native NMI handlers run in NMI context with IRQs disabled;
all task and NMI boundaries preserve measured IRQ/preemption/RCU state.

| Entry case | Task calls | Delivered NMIs | Compiled/native NMI body calls | Recursion misses | Value errors |
|---|---:|---:|---:|---:|---:|
| Native call-local storage | 256 | 256 | 256 | 0 | 0 |
| Same compiled program at both entries | 256 | 256 | 0 | 256 | 0 |
| Separate compiled instances | 256 | 256 | 256 | 0 | 0 |

Both compiled instances admit at **215 BPF instructions / 1,093 JIT bytes**;
each stock verifier processes 531 instructions with the unchanged 1,000,000
limit. Compiler spills expand the 128-byte source array to a **344-byte BPF
frame**. The module observes private-stack allocation for both programs;
exact JIT disassembly shows the per-program frame base plus the GS per-CPU
offset in `r9`. Every final request is acknowledged without timeout or missing
registers; every delivered NMI overlaps the outer function's live-word scope.

What it teaches: the guard protects live private storage by skipping the
already-active program. It does not lose the hardware NMI or its native
handler, but all required compiled work at that entry is suppressed in the
shared-instance case. Separate instances execute this bounded task/NMI
nesting with additional code and per-program storage. See the
[lesson](../../../../../archive/lessons/private-stack-nmi-work-suppression.md).

Earlier runs remain part of this analysis. `results/px3-private-stack-nmi-20261010-01/`
runs only the native control: x2APIC `send_IPI_self(NMI_VECTOR)` produces zero
observed NMIs, 256 timeouts, guest failures=2 and exit=1. Its selected driver
writes SELF_IPI; no BPF execution is claimed. The supplied `nmi_watchdog=0`
option is unrecognized and removed on retry; this image has no hard-lockup
detector. `results/px3-private-stack-nmi-20261010-02/` fails module modpost
before any guest because the CPU-addressed static-call wrapper's two symbols
are not exported. The final fixture uses the exported APIC driver interface.
See the [APIC setup lesson](../../../../../archive/lessons/x2apic-self-ipi-nmi-request.md).

Scope: actual verifier/JIT execution uses the existing test image in place,
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42, build #63,
2026-10-03 23:25:12 UTC. Clang 18.1.3 builds BPF with `-O2 -mcpu=v3` and
the static controller; GCC 13.3.0 builds the module; QEMU is 8.2.2 with KVM.
NMI arrives while a native kfunc is running with BPF private words live,
rather than at an arbitrary JIT instruction. NMI-to-NMI nesting, nested BPF
subprogram storage, cross-CPU overlap and a complete OS entry solution remain
open. Stage durations are diagnostics, not isolated NMI or instruction costs.
No custom verifier/JIT, canonical IR/BTF/image copy or whole-image batch.

Raw: all three paths retain compressed build/serial logs; applicable paths
also retain probe ELF/module, component IR/object, controller, exact JIT
bytes/disassembly, verifier/kernel archives, commands and summary. This
README analyzes every run; neighboring [measurements.csv](measurements.csv)
commits **18 records / 2,194 bytes**, including the failed verdict and missing
symbols, all final program sizes, case counts, verifier counts and exits.
Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/private-stack-nmi/run.py --out results/<new-run>`.
