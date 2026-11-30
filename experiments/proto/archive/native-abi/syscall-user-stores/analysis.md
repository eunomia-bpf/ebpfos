# User stores from actual syscall entry

Question: does the stock BPF user-write helper preserve Linux's partial-store
and page-fault behavior when called from a system-call entry tracepoint?

Setup: separate native and compiled Linux KVM guests have four vCPUs; the
controller pins itself to CPU 0. Each nofault case arms one write for its task
identity and executes the real x86-64 `gettid` syscall. The native module's
`sys_enter` callback calls `copy_to_user_nofault`; the compiled raw tracepoint
component calls `bpf_probe_write_user` with sixteen initialized stack bytes.
A second native comparison calls faulting `copy_to_user` from an ordinary
ioctl task context, where it may resolve a page fault. There is no synthetic
BPF test-run context or direct invocation of JIT text.

Destinations cover resident RW memory, NULL, read-only memory, PROT_NONE,
unmapped memory, every 1–15-byte writable prefix before a read-only page,
and a writable anonymous page reset with MADV_DONTNEED. The controller inspects
sixteen readable bytes at each crossing, including the read-only suffix, and
records byte masks. It checks mincore before/after the untouched-page write,
before reading that page itself.

Result: `results/px3-syscall-user-stores-20261010-01/` completes **63 cases**
with zero unexpected failures: 21 native nofault entry writes, 21 compiled
entry writes and 21 native faulting task copies. Native nofault and BPF agree
on every status, changed byte and residency observation.

| Destination | Native nofault / BPF helper | Native faulting copy |
|---|---|---|
| Resident RW | Success; all 16 bytes written | Same |
| NULL / RO / PROT_NONE / unmapped | EFAULT; zero observed changed bytes | Same; 16 bytes uncopied |
| p writable bytes then RO, p=1…15 | EFAULT; exactly p bytes remain written | Same bytes; 16−p uncopied |
| Untouched valid RW page | EFAULT; zero written; stays nonresident | Success; 16 written; becomes resident |

Thus each nofault implementation returns the same EFAULT for zero progress
and fifteen different nonzero prefixes; its 15 crossing failures retain
**120 written bytes** in total. The helper and native nofault API expose an
errno rather than the faulting API's uncopied-byte count. The CSV value
`4294967295` marks an unset count, not a returned count.

The compiled component admits as **RAW_TRACEPOINT (17), 30 BPF instructions /
160 JIT bytes**, with 31 processed instructions and the unchanged 1,000,000
limit. Its destination remains a scalar; the helper accepts that argument,
checks the initialized sixteen-byte source and returns an integer. A direct
store through the same scalar destination rejects with **EACCES / -13**,
`R3 invalid mem access 'scalar'`, after 14 processed instructions. That negative
program is never attached or executed.

What it teaches: successful admission does not make a user address directly
writable by BPF instructions, nor does failed helper status imply unchanged
memory. The measured helper preserves these native nofault byte effects but
cannot generally replace Linux's faulting user copy: residency and byte-count
results differ. [Lesson](../../../../../archive/lessons/syscall-user-store-failure-effects.md).

Scope: native entry callbacks measure IRQs enabled, no interrupt context and
unchanged IRQ/preemption/RCU/page-fault state at all 21 boundaries. BPF and
faulting-copy console context fields are initialized placeholders, not
measurements; the CSV explicitly marks `context_measured=0` and leaves those
fields empty. Only untouched-page rows measure residency; other rows use
placeholder ones. Task identity and exactly one consumed entry are checked in
both entry implementations. No task-register pointer typing, isolated latency,
compiled Linux copy closure, general failure atomicity or whole-kernel claim.

Image read in place: `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, GCC 13.3.0 / GNU ld 2.42,
build #63, 2026-10-03 23:25:12 UTC. Clang 18.1.3 builds BPF with
`-O2 -mcpu=v3` and the static C++ controller; GCC 13.3.0 builds the module;
QEMU 8.2.2 uses KVM. This is the repository test image with stock checks and
limits, rather than pristine upstream. No kernel/product edits, custom
verifier/JIT, canonical IR/BTF/image copies or whole-image batch.

Raw: the named run retains compressed build/console/kernel/verifier logs,
module, controller, BPF objects/IR/disassembly, native disassembly and commands.
This README analyzes the sole created run. Neighboring
[measurements.csv](measurements.csv) commits **72 records / 7,582 bytes** of
case counts, byte masks,
verdicts, sizes, verifier work and measured context/residency observations.
Raw remains retained. Reproduce:
`python3 experiments/proto/archive/native-abi/syscall-user-stores/run.py --out results/<new-run>`.
