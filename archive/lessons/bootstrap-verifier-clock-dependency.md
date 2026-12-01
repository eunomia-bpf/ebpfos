# Verifier timing creates an early-bootstrap clock dependency

A helper-free program can avoid BTF, call registration and file descriptors,
yet the existing verifier entry still needs initialized timekeeping before it
can inspect that program.

## What happened

[4f71f2ed](https://github.com/eunomia-bpf/ebpfos/commit/4f71f2edb5da292b4c6b06c95ae9898aca1f86d2) records the seven boots and four failed host preparations described below. The fixture uses Clang/LLD 18.1.3, QEMU 8.2.2, four vCPUs and 512 MiB; native carriers `7.1.8-px3-boot-early #1/#2` come from kernel `286c34d8`. It disables project runtime/KOperation options, LTO and BTF. This is a native-loader control, not a compiled-kernel boot. [Configuration, exact identities and failures](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md).

On 2026-10-10 PX3 ran four separate four-vCPU KVM boots with a native carrier
immediately after memory initialization, text-patching setup, scheduler setup
and RCU initialization. Each allocated the two-instruction constant program,
then faulted at `ktime_get+0x88/0xd0`, address zero, through
`bpf_check+0x3a/0x1690`. PID 0 panicked; no verifier-work or component-return
record appeared, and the invalid-pointer control was never reached. All four
entries had one online CPU, IRQs disabled, slab available and preemption count
one. Raw: `results/px3-bootstrap-before-scheduler-20261010-04/`, stage
subdirectories. [Analysis and identities](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md),
[small key data](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/key-data.csv).

The same-image follow-up is described next; the five faulting boots supply no program-rejection verdict.

In the pinned Linux source, `bpf_check()` starts with
`u64 start_time = ktime_get_ns();`, before allocating verifier state. That
clock read is unconditional. `ktime_get()` reads the timekeeper's clocksource;
`timekeeping_init()` supplies its clock/read state later in `start_kernel()`.
The crash therefore occurred in the native loader dependency, before stock
analysis or JIT text publication. The earlier hypothesis about uninitialized
text-patching state was not reached and supplies no measured result here.

The same-image follow-up brackets `timekeeping_init()` directly: before it,
the fifth actual KVM boot faults identically; immediately after it, before
`time_init()` and with IRQs still disabled, the verifier admits the constant,
the stock JIT emits 27 bytes and execution returns 74565. The scalar-pointer
control returns EACCES with `R1 invalid mem access 'scalar'`. An IRQ-enabled
control also succeeds. Both working entries retain their initial IRQ and
preemption state; both finish native boot and drop their two held references
at the late initcall. Raw:
`results/px3-bootstrap-before-scheduler-20261010-06/`, three stage directories;
the linked analysis and CSV include these controls and all host failures.

## Root cause

The observed fault is before verifier-state allocation, at its unconditional clock read. Bracketing timekeeping on the same image supports timekeeper initialization as this fixture's missing prerequisite; it does not isolate every preceding initialization call or establish an earliest boundary on every configuration. The text-patching hypothesis remained untested. [Source explanation and stage matrix](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md).

## Options and trade-offs

Waiting until timekeeping initialization preserves the existing verifier and
adds native boot prerequisites. Moving timekeeping earlier or changing how
loader timing is collected requires separate work; neither is a verifier
rejection fix or permission to weaken analysis. A working helper-free load
also says nothing about helper registration, descriptor publication or
synchronous teardown. The prototype holds references until a late initcall
because dropping one with IRQs disabled queues work; its put count does not
measure reclamation completion.

Pre-admitting self-contained bootstrap code avoids this particular loader dependency but cannot establish that arbitrary new components can be admitted that early. Moving a minimal clock initialization earlier could reduce the prerequisite closure, at the effort of preserving Linux's clock and boot ordering. Separating timing collection from verifier entry could remove a diagnostic dependency, but needs a separate generic design and measurement; this result authorizes neither a budget change nor omitted safety analysis. No load latency or performance gain was measured. These alternatives must fit the compiled runtime and single bootstrap handoff in [Design Bootstrap](../../docs/design.md).

## Decision and rule location

[Design Bootstrap/P1/P8](../../docs/design.md) owns the eventual compiled loader and
single handoff. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution evidence and
the permitted verifier changes. The fixture waits until the measured working boundary and defers its reference puts; it supplies no new product rule or claim of synchronous reclamation. [Recorded decision](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/analysis.md).

## Notice it early

Follow the loader's first operations, including
diagnostic reads, before attributing an early crash to the program or JIT.
Keep pre-timekeeping faults separate from the later
[zero-resolution timing observation](../../docs/dev/lessons/early-boot-timing-resolution.md) and from
[file-descriptor publication dependencies](bootstrap-file-descriptor-publication.md).

Retain an early console and bracket the suspected prerequisite on the same image. Separate host compilation failures, entry faults, analysis outcomes, JIT publication, execution and reclamation; the [key-data extract](../../experiments/proto/archive/native-abi/bootstrap-before-scheduler/key-data.csv) does so without turning an unreached negative control into a rejection.

## Related lessons

[Already-admitted code versus a loader](bootstrap-code-and-loader-dependencies.md), [BTF and call registration](bootstrap-btf-call-registration.md), [descriptor publication](bootstrap-file-descriptor-publication.md), [early timing resolution](../../docs/dev/lessons/early-boot-timing-resolution.md), [mutable compiler inputs](../../docs/dev/lessons/frozen-compiler-header-layout.md).
