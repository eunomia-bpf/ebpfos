# Stack handover needs a suspended-frame contract

Compiled C++ preparation followed by the visible stack/register instructions
preserved the bounded two-task handover. That native result does not establish
its stock eBPF representation: frame reassignment and scalar saved-stack
access were rejected. The [adjacent CSV](measurements.csv) retains 34 rows /
4,226 bytes, including the failed host attempt and every timing/verifier result.

## Evidence and identities

`results/px3-task-switch-handover-20261010-01/` retains three gzip files /
9,774 bytes: source archive, commands and build diagnostics. Native linking
completed, but the IR-only Clang command passed the linker option `-no-pie`;
`-Werror,-Wunused-command-line-argument` rejected it. No KVM execution followed.
CSV retains its error row. Attempt 02 removes link-only flags from that IR
command; guest source/instruction sequences do not change.

`results/px3-task-switch-handover-20261010-02/` retains sixteen gzip files /
2,205,157 bytes: executed sources, commands, build/disassembly, native ELF/bin/IR,
KVM host binary, instruction log, typing binary, image compiler, QEMU command,
Linux console/summary, guest-log archive and independent audit. One native
ring-0 KVM guest completes 2,048 checked plus 880,000 timed handovers. A
separate Linux KVM guest completes four stock loads and exits 0. No raw was
deleted, and no canonical IR, BTF or image was copied.

Native guest/host and typing harness: Clang 18.1.3, native `-O2`. Native KVM
API 12, one vCPU, 2 MiB identity-mapped memory, CPL0, IF=0, no IDT/interrupt
controller setup; RSP initially `0x1efff8`. QEMU 8.2.2 Linux guest:
`-enable-kvm -cpu host -smp 4 -m 512`, existing image
`.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` read in place. Guest Linux
`7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC` (2026-10-03),
GCC 13.3.0 / GNU ld 2.42; host Linux `6.8.0-124-generic`. The Linux image's
stock verifier/JIT is unchanged; the landed typed-store image is not used for
these frame/scalar controls. Both native link attempts retain an RWX load-
segment linker warning; this tiny ring-0 guest establishes no W^X property.

## What actually switches

Linux [inactive_task_frame](../../../../../kernel/arch/x86/include/asm/switch_to.h)
and [__switch_to_asm](../../../../../kernel/arch/x86/entry/entry_64.S) define a
56-byte frame: R15/R14/R13/R12/RBX/RBP and a return address. The prototype
uses that layout, with a task structure containing `Frame *sp`, task ID and
observation counters. Driver stack is within `0x1e0000..0x1f0000`; worker
stack is `0x180000..0x188000`. A fresh worker frame resumes the compiled C++
worker. Each later handover resumes a suspended call on the other stack.

The direct baseline pushes six registers, stores RSP in the outgoing task,
returns its task pointer in RAX, loads incoming RSP, pops six registers and
RET resumes the incoming continuation. The split pushes the same six
registers, passes the live frame to compiled `prepare_transfer`, aligns for
that ordinary native C++ call, and receives `{next->sp,prev}` in RAX/RDX. It
sets RSP to the returned frame and RAX to the outgoing task, restores the six
registers and RET resumes the incoming continuation. The temporary alignment
slot and helper return frame are not part of the saved inactive frame.

The compiled function's IR is a typed pointer store and load; actual native
instructions and IR are retained. Machine-stack mutation is explicit assembly,
not compilation to eBPF or JIT emission. Each machine instruction would need
its own source-preserving representation; an entire switch is not one
single-instruction KOperation. Current product support is not asserted.

Each mode runs 512 checked round trips (1,024 handovers). A wrapper installs
six distinct task-specific callee-saved patterns, switches, then checks all
six and that the returned previous-task pointer is the task that resumed it.
Both compiled task bodies keep eight volatile local words and a volatile
pointer into the fourth word live across calls. Repeated before/after checks
verify contents, pointer identity, current stack bounds and IF=0; final saved
frames are in their task's stack and the worker's first eight boundary words
retain canary. Driver resumes 512 times and worker 511: its final outgoing
call remains suspended. Worker reaches the handover 512 times. Both modes
report zero register, return-task, local, pointer or stack errors; final saved
SPs are driver 2031256, worker 1605384 in both modes.

No CR3, GS, FS, FPU, TSS, task-current slot, stack-canary or RSB transition is
performed. Linux `__switch_to` and the scheduler are omitted. The native
control therefore measures this isolated handover, not a Linux task-switch
latency or end-to-end compiled scheduler. There are no interrupts, NMIs,
remote CPUs or retired continuations in the native fixture.

## Measured cost

Eleven rounds alternate order between the two modes. Each mode starts a
fresh worker frame and warms 2,000 round trips; warmups total 88,000 handovers
and are excluded. Timed batches contain 20,000 round trips / 40,000 handovers,
measured by LFENCE/RDTSC/LFENCE around the entire loop. No port output occurs
inside the timed loop. Check wrappers are excluded; the compiled worker's
mode branch and both tasks' calls remain in both paths.

| Path | Minimum | Median | Maximum virtual TSC ticks per handover |
|---|---:|---:|---:|
| Direct assembly field accesses | 27.335 | 28.361 | 31.859 |
| Compiled typed preparation | 27.668 | 28.490 | 29.959 |

Paired split-minus-direct: median 0.052, minimum -1.901, maximum 1.818 ticks.
This spread does not resolve an added cost. There is one native KVM guest;
no universal equality, isolated instruction price, hardware core-cycle count
or native/eBPF comparison follows. Resuming an existing stack changes return
history, and this fixture includes neither Linux hardening nor scheduler work.

## Stock verifier controls and required knowledge

The four RAW_TRACEPOINT diagnostic programs are loaded, not attached or
executed. The two admitted programs also reach the existing stock JIT.

| Program | Verdict | BPF instructions | JIT bytes / rejection |
|---|---|---:|---|
| Local frame store/load via R6=R10-8 | Admit | 6 | 56 bytes |
| R1=R10; R10=R1 | Reject, EACCES | 4 | `frame pointer is read only` |
| Current-task BTF pointer → thread.sp | Admit | 4 | 55 bytes; R0 becomes scalar |
| Same saved SP, then dereference | Reject, EACCES | 5 | `R0 invalid mem access 'scalar'` |

Runtime vmlinux BTF supplies `task_struct.thread` offset 3080 plus
`thread_struct.sp` offset 24, total 3104. The pointer-producing current-task
helper is trusted, but the integer saved-SP field supplies no pointer
provenance. Copying a valid BPF frame pointer does not permit assigning R10.
The first rejection processes two instructions, the scalar rejection three;
verifier budget remains 1,000,000. No verifier or bytecode modification is used.

Inference: a safe compiled handover needs more than a frame-pointee type.
It must retain the stack allocation's lifetime while suspended, the frame's
initialized bytes, saved register values/types, a verified resumable return
point, and exclusive ownership of the incoming task frame. Outstanding locals,
pointers and component code cannot retire while those continuations still
reference them. Entry IRQ/preemption ownership and the incoming task's
machine state must agree with its resumed code. The approved typed-store rule
checks memory stores; it does not authorize a new resume edge or BPF frame.
These are missing representation/proof obligations, not a request for a
second verifier extension or a native runtime escape.

Audit verifies matrix coverage, check counters, stack ranges, all timing
rows, verdicts and exact rejection text, source archive equality, IR store,
gzip integrity and Linux exit. Guest logs contain no BUG, WARNING or watchdog.
An [existing design](../../../../../docs/design.md) obligation is made concrete in
the [suspended-frame lesson](../../../../../archive/lessons/task-switch-suspended-frame-proof.md).
No full task switch, stock handover admission or whole-image run is claimed.
