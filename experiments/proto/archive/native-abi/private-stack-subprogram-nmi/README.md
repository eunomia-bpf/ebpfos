# Private BPF caller and callee stacks during NMI entry

Question: can a stock BPF caller and subprogram keep separate private stack
frames, including a pointer into the caller's locals, while an NMI attempts
another invocation of the component?

Setup: separate native and compiled Linux KVM guests have four vCPUs. A
module invokes a CPU-0 task tracepoint with IRQs and preemption disabled under
RCU protection. Caller and noinline callee each initialize sixteen volatile
64-bit words. The caller passes its array pointer to the callee. The callee
requests a CPU-addressed APIC NMI through a non-sleeping test kfunc while both
arrays are live. The NMI handler invokes the second tracepoint with another
seed; inner callees request no further NMI. Each callee checks its own words
and the caller's words; each caller rechecks its words after return. Each
case makes 256 task calls. The separate native guest runs equivalent C
functions. Entry guards and verifier limits are unchanged.

Result: `results/px3-private-stack-subprogram-nmi-20261010-03/` passes,
delivering **768 actual NMIs** across these cases:

| Case | Task caller/callee calls | NMI caller/callee calls | Recursion misses | Local or caller-pointer errors |
|---|---:|---:|---:|---:|
| Native call-local storage | 256 / 256 | 256 / 256 | 0 | 0 |
| Same compiled instance at both entries | 256 / 256 | 0 / 0 | 256 | 0 |
| Independent compiled instances | 256 / 256 | 256 / 256 | 0 | 0 |

Each compiled instance admits at **591 BPF instructions / 2,986 JIT bytes**.
The stock verifier processes 1,419 instructions with its unchanged 1,000,000
limit and types the callee argument as `fp[0]-128`, a pointer into frame zero.
The boot image's actual subprogram records report **320-byte caller and
448-byte callee frames**, both private, with distinct storage within each
instance and across independent instances. Their total is 768 bytes; stock
adaptive private stacks retain a per-frame limit rather than applying a
combined 512-byte limit to these eligible frames. No tail calls are present.
The exported function lengths are 1,041 and 1,945 bytes. JIT prologues select
different per-CPU `r9` bases; the caller saves/restores `r9` around its direct
call. Exported bytes concatenate function bodies; displayed relative call
targets omit allocation gaps and are not original virtual addresses.

All final task/NMI boundaries preserve measured IRQ/preemption/RCU state;
all NMI handlers see NMI context, IRQs disabled and saved registers. Every
request overlaps live outer words and completes without timeout.

What it teaches: direct subprogram calls can preserve typed caller pointers
and use separate private frames under bounded task-to-NMI overlap. The entry
guard protects the active invocation's entire call tree by suppressing the
second invocation. Independent instances execute the required NMI work with
additional code and storage. [Stack lesson](../../../../../archive/lessons/private-stack-subprogram-nmi.md).

Earlier runs: `results/px3-private-stack-subprogram-nmi-20261010-01/` and
`results/px3-private-stack-subprogram-nmi-20261010-02/` each pass 256 native
NMI calls and admit both compiled instances, but fail the observer ioctl with
EINVAL before compiled entry. Run 02 diagnoses `func_count=2, func_present=0`.
Image debug types place `bpf_prog_aux.func` at byte 296; newly built module
types place it at 312. Other observed member offsets agree. The corrected
observer reads offsets from the existing image's debug types in place; it
changes only prototype observation. [Layout lesson](../../../../../archive/lessons/probe-module-image-member-offsets.md).

Scope: the image is read in place from
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`: Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42, build #63,
2026-10-03 23:25:12 UTC. Clang 18.1.3 builds BPF (`-O2 -mcpu=v3`) and the
static C++ controller; GCC 13.3.0 builds the module; QEMU 8.2.2 uses KVM.
NMI interrupts the native request kfunc while BPF locals are live. This does
not measure arbitrary JIT interruption, NMI-to-NMI nesting, cross-CPU overlap,
recursive subprograms, isolated instruction cost or a complete OS entry path.
No product changes, custom verifier/JIT, canonical artifact copies or full batch.

Raw: all three named paths retain compressed build/serial logs, module,
component object/IR, controller, native/BPF disassembly, guest kernel/verifier
archives and layout observations. Final raw also retains exact JIT bytes,
derived disassembly and summary. This README analyzes every created run;
neighboring [measurements.csv](measurements.csv) commits **64 records / 7,838
bytes**, including failures, counts, sizes, per-frame allocation observations,
verifier totals and image/module offsets. Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/private-stack-subprogram-nmi/run.py --out results/<new-run>`.
