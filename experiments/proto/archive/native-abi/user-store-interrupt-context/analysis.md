# User stores in task and hard-interrupt context

Question: does one admitted user-write component preserve native nofault
stores when its entry changes from task context to a hard timer interrupt?
Does disabling task IRQs alone change the answer?

Setup: separate native/BPF Linux KVM guests, four vCPUs, controller pinned
to CPU 0. A native module invokes a store in three contexts: an ordinary
ioctl with preemption disabled, that task context with local IRQs disabled,
and a pinned hard hrtimer while the same task waits with preemption disabled.
Every boundary measures the actual current task, presence of its mm, CPU,
IRQ/hard-interrupt state and preemption/RCU/page-fault counts. The native
guest calls exported `copy_to_user_nofault`. The BPF guest fires the module's
raw tracepoint, whose one stock-attached component calls
`bpf_probe_write_user`. It is loaded once and used sequentially in all three
contexts. No native payload copy runs in the BPF guest.

Each sixteen-byte destination is resident writable user memory, NULL, or
eight writable bytes followed by a resident read-only page. Both resident
pages are touched before protection changes. The controller resets writable
bytes to `0x55` and inspects all sixteen readable destination bytes against
the payload `0xa0`…`0xaf`. Thirty-two repetitions cover each context/address
combination. This extends the earlier kernel-destination negative control
with a valid user destination and an IRQ-disabled task comparison.

Result: `results/px3-user-store-interrupt-context-20261010-03/` completes
**576 calls**, 288 per guest, including **192 actual hard timer entries**,
with zero unexpected failures.

| Entry / destination | Native nofault | Same admitted BPF helper |
|---|---|---|
| Task, IRQs enabled / resident | Success, 16 bytes written | Same |
| Task, IRQs disabled / resident | Success, 16 bytes written | Same |
| Either task entry / NULL | EFAULT, zero bytes written | Same |
| Either task entry / eight-byte crossing | EFAULT, eight bytes remain written | Same |
| Hard interrupt / resident | Success, 16 bytes written | EPERM, zero bytes written |
| Hard interrupt / NULL | EFAULT, zero bytes written | EPERM, zero bytes written |
| Hard interrupt / eight-byte crossing | EFAULT, eight bytes remain written | EPERM, zero bytes written |

All **192 paired task observations** agree on status and bytes. All **96
paired hard-interrupt observations** differ on status; the native hard calls
write **768 bytes** while compiled calls write none. Both guests observe the
same waiting task and a present mm at every entry. IRQs are disabled in both
the task-disabled and hard cases, yet only the latter refuses the helper.
All measured boundary states are unchanged. Explicit RCU/page-fault counts
are zero; task preemption count is 1. Hard-entry counts vary because timers
can interrupt other processing on that task: native 65537/65538/65794,
compiled 65537/65538. These counts are retained, not reduced to one label.

The single component admits as **RAW_TRACEPOINT (17), 22 BPF instructions /
128 JIT bytes**, processing 19 instructions with the unchanged 1,000,000
limit. Its user-address input and result are scalars; the helper checks an
initialized sixteen-byte stack source. Admission permits this non-sleepable
helper call but does not promise native nofault store effects at every
eventual entry. The helper's existing `in_interrupt()` check returns before
address copying. [Updated context/permission lesson](../../../../../archive/lessons/user-write-helper-kernel-destination.md).

What it teaches: IRQ state and interrupt context are separate facts. Equal
disabled-IRQ state, resident user memory and a current user task do not make
the helper equivalent to Linux's nofault copy in hard interrupts. Preserve
the source's context, errno and completed stores when selecting a lowering.
This observation changes no verifier/helper policy or product path.

Scope: native carriers, a controlled current mm and fixed resident mappings;
no NMI, kernel-thread, exiting-task, temporary-mm, address-space change or
sleepable entry test. Boundary snapshots do not inspect transient state
inside a helper. Partial snapshots establish the measured sixteen-byte
effects, not general failure atomicity. No timing, compiled Linux copy
closure or whole-kernel claim.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3.0 / GNU ld 2.42,
2026-10-03 23:25:12 UTC. Clang 18.1.3 O2/BPF v3 builds the component and
static C++ controller; GCC builds the native module; QEMU 8.2.2 uses KVM.
The repository test image retains stock verifier semantics and limits.
No kernel/product edits, canonical IR/BTF/image copies or whole-image batch.

Raw paths, all analyzed here:

- `results/px3-user-store-interrupt-context-20261010-01/`: native build rejects
  the unsuffixed tracepoint call; no guest or BPF admission. Compressed build
  log, command and one CSV error row. [Known naming trap](../../../../../archive/lessons/bare-tracepoint-name-suffix.md).
- `results/px3-user-store-interrupt-context-20261010-02/`: corrected module
  and BPF source compile, but C++ global `link` collides with POSIX `link` from
  `unistd.h`. No guest or BPF admission. Build log, commands, BPF IR/disassembly
  and one error row survive; temporary binaries were not retained in this
  failed attempt. [New toolchain lesson](../../../../../archive/lessons/prototype-posix-link-name-collision.md).
- `results/px3-user-store-interrupt-context-20261010-03/`: passing separate
  KVM guests; compressed build/console/kernel/verifier logs, module,
  controller, BPF object/IR/disassembly and native disassembly, about 2.5 MB.
  The runner now archives module/BPF outputs immediately after their builds.

Neighboring [measurements.csv](measurements.csv) commits **585 records**,
under 81 KB, covering all three runs, every executed case and stock verdict,
sizes, counts and state snapshots. Compressed raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/user-store-interrupt-context/run.py --out results/<new-run>`.
