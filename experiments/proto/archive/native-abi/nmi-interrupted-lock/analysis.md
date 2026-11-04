# Interrupted ownership in an admitted NMI function

Final raw: `results/proto-nmi-interrupted-lock-20261011-02/`. Two separately
booted four-vCPU KVM guests run native and compiled bodies. Each has twelve
CPU/attempt-budget cases with 64 outer calls and two NMIs per call. Final totals
are 1,536 outer calls and 3,072 NMIs across both guests. Per guest, 768 NMI
entries encounter a held lock and make 18,688 failed acquisition attempts;
the 768 entries after release acquire on their first attempt. The
[case CSV](cases.csv) retains every field for both runs. Native/compiled tables
match after omitting their mode labels; all local, payload, release, delivery,
context and recursion-miss checks are zero. No isolated timing was measured.

The measured code is [body.h](body.h), separately compiled as native code and
C++ BPF. Native acquisition uses Linux's `cmpxchg` macro; BPF acquisition uses
Clang's compare/exchange builtin. The lock is a private scalar word, 0 for free
and 1 for held. It protects a separate payload. Each outer call initializes
sixteen volatile local words, acquires, stores its seed as payload and calls
the test interrupt trigger. The first NMI checks sixteen of its own volatile
words while trying to acquire. Failure leaves the payload untouched. After
return the outer body checks its payload, atomically releases and triggers
another NMI. This second body acquires, checks the seed, changes the payload
and atomically releases. The outer body then checks the changed payload,
free lock and all its local words.

The native module's ioctl holds RCU, disables preemption and masks ordinary
IRQs while making the outer calls. `gate_fire` is a test-only native kfunc that
sends a self-addressed APIC NMI and waits for its completion; it performs none
of the measured acquisition, payload or release work. A timeout fails the case.
The callback confirms NMI context, disabled IRQs, a register frame and a live
outer call. IRQ/preemption state, RCU depth and page-fault-disable count are
unchanged across each measured entry. The caller remains suspended during the
NMI and resumes after its return. Arrival occurs inside this native trigger
with compiled locals live, not at arbitrary JIT instructions.

The compiled object has two entries, `task_entry` and `nmi_entry`, loaded
together and attached to separate raw tracepoints. They share the object's
one writable data map, so they observe the same lock and payload. Each entry
has its own stock program guard and private-frame allocation; this fixture
does not bypass a guard or solve the previously measured same-program NMI
suppression. Userspace resets the ordinary fixture map between cases, with no
active calls. These map accesses do not establish typed write authority for
Linux lock objects, which is a separate compiler obligation.

Both native and exported stock JIT disassembly contain actual locked 64-bit
compare/exchanges. The task body's JIT acquisition/release sites are `0x12f`
and `0x1b3`; the NMI body's are `0x1c0` and `0x232`. Each program has an entry
and one direct subprogram. Their exported lengths are 35/1,263 bytes for task
and 55/1,432 for NMI; total sizes are 1,298 and 1,487. Disassembly is split by
the reported function lengths. The final verifier logs separately record
task 414 processed instructions / 18 total states and NMI 1,545 / 39 states,
with peak states 18/32 and unchanged 1,000,000-instruction limits. Translated
sizes are 268 and 310 instructions. All twelve final CPU/budget cases agree
with native Linux, and both programs have zero recursion misses. Final kernel
logs contain no BUG, WARNING, oops, panic or watchdog failure.

The 1/8/64 budgets belong to the explicitly nonblocking test operation. They
are not a compiler cap on a Linux lock or a raised verifier budget. The final
held-lock failures are expected results, not omitted successful work. The
experiment runs no unbounded busy wait and observes no deadlock. Inference:
an acquisition that waits for this interrupted owner cannot make progress
until the NMI returns. This extends the earlier native
[latch-reader context observation](../latch-tree-nmi-reader/README.md) with
actual shared compare/exchange execution in two stock-admitted programs.
It does not establish a general lock lowering, SMP lock fairness, memory-model
proof, sleeping call, nested NMI, full register preservation or compiled
Linux NMI entry/return.

Run `results/proto-nmi-interrupted-lock-20261011-01/` also has two successful
guests and identical case values. Its first host extraction failed because
the parser expected two verifier summaries in one object-level buffer. The
buffer actually retains only the named `nmi_entry` trace; the earlier task
trace was overwritten during loading. Its task processed/state fields remain
blank in [programs.csv](programs.csv), rather than copied from another run.
The raw directory retains `extract-failed.py.gz` and `extract-failure.log.gz`.
The corrected parser audits the saved execution without re-running it.

The controller now supplies separate program buffers. Run 02 repeats both
guests and collects both traces; the BPF object is byte-identical to run 01.
The [attempt CSV](attempts.csv) distinguishes guest success from the original
parser failure. The [new lesson](../../../../../archive/lessons/shared-object-verifier-buffer.md)
records this reporting trap. No failed guest or rejected program is claimed.

Image: existing Linux 7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC,
built 2026-10-03 23:25:12 UTC with GCC 13.3.0/GNU ld 2.42; module built against
frozen b809cfaaf37b headers and that image's generated headers. Clang 18.1.3
builds BPF v3 C++ and the static libbpf C API controller. QEMU 8.2.2 runs
`-enable-kvm -cpu host -smp 4`, 1 GiB. No canonical image, BTF or linked IR copy,
whole-image batch, product compiler rule or kernel change.

Each raw directory retains compressed source, native build/disassembly,
component IR/object/disassembly, controller, configuration/compiler record,
guest commands and serial/output archives. Guest output includes cases,
verdicts, program sizes, actual admitted bytecode/JIT bytes, function lengths,
recursion misses, CPU data, version and kernel logs. Both raw directories
also retain the corrected extractor and per-function JIT disassembly. The
small artifact archives contain only this prototype's binaries and IR;
build scratch is removed only after this analysis and CSVs are pushed. Primary
compressed evidence remains retained.
