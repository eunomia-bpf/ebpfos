# Per-CPU private frames permit simultaneous live call trees

The separate native and compiled KVM guests in
`results/proto-cross-cpu-nmi-frames-20261011-01/` produce byte-identical
[case tables](cases.csv): 256 task and 768 NMI invocations each, zero measured
errors. The compiled guest loads exactly one program and attaches it to the
task and NMI tracepoints. Its stock guard reports zero recursion misses.
This closes the cross-CPU question explicitly left open by the
[earlier caller/callee NMI prototype](../private-stack-subprogram-nmi/analysis.md).

Each of four CPUs takes the task role for 64 groups. The carrier holds task
IRQs and preemption disabled under RCU protection. A caller and callee each
initialize sixteen volatile 64-bit words; the callee also receives a pointer
to the caller's array. Each CPU uses a different seed. The task-side callee
requests CPU-addressed APIC NMIs on the other three CPUs through a test-only
non-sleeping kernel function. Each NMI enters the same program, initializes
both arrays and waits inside that function with both frames live. All three
arrival acknowledgments precede task release. Every CPU records 64 observed
four-CPU overlap points for each task-role case.

The task callee checks its own words and the caller's words before releasing
the remote handlers. Remote callees check both arrays after release, while
the task's call tree remains live waiting for their completion. Each caller
rechecks its own words before returning. Carrier acknowledgments use release/
acquire ordering and finite waits; a timeout fails the run. Count cells belong
to individual CPUs, so simultaneous invocations do not increment a shared
cell. The BPF counter array is diagnostic map storage, not a representation
of a Linux per-CPU object. The native and BPF compilers consume the same
`body.h` expressions; the native body is never called as the BPF implementation.

| Per guest | Task | Remote NMI | Observed errors |
| --- | ---: | ---: | ---: |
| Native caller/callee calls | 256 | 768 | 0 |
| Compiled caller/callee calls | 256 | 768 | 0 |
| Actual hardware NMI delivery | — | 768 | 0 |
| Compiled recursion misses | 0 | 0 | 0 |

The observer holds a reference to the loaded program and reads only the
needed allocation fields, using offsets from the boot image's existing debug
types. This retains the previously measured
[observer-layout repair](../../../../../archive/lessons/probe-module-image-member-offsets.md):
`bpf_prog.aux` 80; auxiliary stack depth 28, function count 36, private stack
pointer 88, function array 296. No image or BTF is copied. The two array-bearing
functions use private allocations; their bases differ from each other, and
each allocation's four selected CPU bases differ. Every task-role case reports
328-byte caller and 488-byte callee frames. Their sum is 816 bytes, admitted
under the stock private-frame rules; this does not relax either frame's limit.
The entry has no source array. [Frame observations](frames.csv) and retained
image type listings supply the actual metadata rather than source-size guesses.

The stock verifier accepts 633 loaded instructions, processing 978 with
44 total/peak states and its unchanged 1,000,000 limit. The three exported
[JIT bodies](functions.csv) are entry 47, caller 1,064 and callee 2,190 bytes,
total 3,301. Exact loaded instructions, JIT bytes and separate body disassembly
are retained compressed. The caller-pointer access remains a direct stack
access. Each array-bearing prologue selects its private `r9` base using GS;
the caller saves/restores that base across its direct callee call.
Exported function bytes omit allocation gaps: displayed relative call
targets are not original live addresses. There is no project bytecode executor,
JIT or guard bypass. No timing result is claimed.

All remote handlers report actual NMI context, disabled IRQs and saved
registers. All task/NMI boundaries preserve measured IRQ, preemption and RCU
nesting state. No wait times out. Kernel logs retain no BUG, WARNING or clock
watchdog notice. The one created attempt builds and completes both guests;
there are no failed runs hidden by this result.

Both guests read `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage` in place:
Linux `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`, built
2026-10-03 23:25:12 UTC, GCC 13.3.0/GNU ld 2.42. Clang 18.1.3 compiles BPF
with `-O2 -mcpu=v3` and the static C++ controller. GCC 13.3.0 compiles the
native module with frozen revision `b809cfaaf37b` headers from the named
existing compressed archive. QEMU 8.2.2 uses real KVM, four vCPUs and 1 GiB.
[Guest identities](guests.csv), commands, config, source snapshots, native/BPF
objects and disassembly, verifier/kernel logs, serial archives and the small
artifact archive remain compressed raw evidence. No canonical IR, BTF or image
is copied, and no kernel or product path changes.

Inference: the same loaded call tree can use its separate per-CPU frames for
this synchronized overlap without extra loaded code instances. Same-CPU entry
recursion is a different condition: its previously observed suppression is
unchanged. This is not an arbitrary JIT-instruction interruption, NMI-to-NMI
nesting, recursive call, suspended-task handover or live replacement test.
The native delivery/wait code is only a diagnostic carrier; it neither
implements compiled OS entry nor defines a policy-bearing KOperation. The
remaining stack-transfer and typed per-CPU producer contracts stay open.
