# Task handover: native stack transfer and stock load limits

Raw: `results/px3-task-switch-handover-20261010-02/`.

The [producer analysis](../../../experiments/proto/archive/native-abi/task-switch-handover/analysis.md) describes two real KVM controls. Clang 18.1.3 compiled a minimal native ring-0 guest using two private stacks and Linux's six-register inactive-frame layout. A one-vCPU KVM API 12 runner executes it with interrupts disabled. A separate four-vCPU, 512 MiB QEMU 8.2.2 Linux guest uses the existing GCC 13.3/ld 2.42 Linux #63 image, built October 3, for stock BPF load controls. The typed-store candidate image is not this verifier control's image. [Commands](px3-task-switch-handover-20261010-02.commands.csv) retain the actual invocations.

The [measurements](px3-task-switch-handover-20261010-02.measurements.csv), checked against the native instruction log, show both direct assembly preparation and compiled C++ pointer preparation preserving callee-saved registers, task return values, live local words and pointers, and bounded stack addresses. The driver resumes while the worker's final outgoing call stays suspended. The native sequence explicitly changes the machine stack; it is not eBPF execution or a compiled Linux scheduler. CR3, GS/FS, FPU, TSS, scheduler state, interrupts, remote CPUs and retirement are outside the fixture. The RWX load-segment warning establishes no W^X property.

Timing samples alternate order and measure entire loops in virtual TSC ticks. Their paired spread does not resolve an added preparation cost. They do not measure an isolated instruction or Linux task-switch latency.

The [stock-load extract](px3-task-switch-handover-20261010-02.stock-loads.csv), checked against the guest verifier logs, separates admission from execution. Local BPF frame access admits; assigning R10 rejects as read-only. Reading the BTF-backed current task's integer saved-SP field admits as a scalar, and dereferencing it rejects as scalar memory access. Admitted controls reach the stock JIT; none is attached or executed. The Linux guest exits successfully without widening verifier budgets.

These bounded conclusions still hold: typed pointer preparation can preserve this native handover, while ordinary frame/pointer typing does not establish a verified resumable continuation. The [existing lesson](../../lessons/task-switch-suspended-frame-proof.md) records suspended-stack lifetime, initialized frame, saved register types, return-point and exclusive ownership obligations. No stock eBPF handover admission, runtime replacement or whole-kernel boot follows.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
