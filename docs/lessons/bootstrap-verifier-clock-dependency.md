# Verifier timing creates an early-bootstrap clock dependency

A helper-free program can avoid BTF, call registration and file descriptors,
yet the existing verifier entry still needs initialized timekeeping before it
can inspect that program.

On 2026-10-10 PX3 ran four separate four-vCPU KVM boots with a native carrier
immediately after memory initialization, text-patching setup, scheduler setup
and RCU initialization. Each allocated the two-instruction constant program,
then faulted at `ktime_get+0x88/0xd0`, address zero, through
`bpf_check+0x3a/0x1690`. PID 0 panicked; no verifier-work or component-return
record appeared, and the invalid-pointer control was never reached. All four
entries had one online CPU, IRQs disabled, slab available and preemption count
one. Raw: `results/px3-bootstrap-before-scheduler-20261010-04/`, stage
subdirectories. [Analysis and identities](../../experiments/proto/bootstrap-before-scheduler/README.md),
[small key data](../../experiments/proto/bootstrap-before-scheduler/key-data.csv).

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

Waiting until timekeeping initialization preserves the existing verifier and
adds native boot prerequisites. Moving timekeeping earlier or changing how
loader timing is collected requires separate work; neither is a verifier
rejection fix or permission to weaken analysis. A working helper-free load
also says nothing about helper registration, descriptor publication or
synchronous teardown. The prototype holds references until a late initcall
because dropping one with IRQs disabled queues work; its put count does not
measure reclamation completion.

[Design Bootstrap/P1/P8](../design.md) owns the eventual compiled loader and
single handoff. [AGENTS.md](../../AGENTS.md) owns execution evidence and
unchanged verifier semantics. Follow the loader's first operations, including
diagnostic reads, before attributing an early crash to the program or JIT.
Keep pre-timekeeping faults separate from the later
[zero-resolution timing observation](early-boot-timing-resolution.md) and from
[file-descriptor publication dependencies](bootstrap-file-descriptor-publication.md).
