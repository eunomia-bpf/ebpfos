# A PTE field type does not establish mapping validity

One private local translation control and seven landed-rule loads answer
different parts of the question. Native typed field stores plus INVLPG select
the new page; landed typed access permits scalar PTE bits without proving the
mapping's frame lifetime or invalidation protocol. The [adjacent CSV](measurements.csv)
retains 1,037 rows / 194,334 bytes, including the failed host attempt.

## Attempts and identities

`results/px3-page-table-typed-update-20261010-01/` retains three gzip files /
9,066 bytes of executed source, commands and failed build. C++ rejected
assignment of a whole `Pte` to a volatile struct because the implicit assignment
operator is not volatile-qualified. No KVM execution followed. The successful
source assigns its volatile 64-bit field, preserving the intended full-width
PTE store. The diagnostic and failed command remain raw and in CSV.

`results/px3-page-table-typed-update-20261010-02/` retains seventeen gzip files /
2,185,672 bytes: sources, commands, native ELF/bin/IR/disassembly/KVM binary,
instruction log, typing harness, build identities, Linux command/console/logs,
summary, audit and the referenced landed image identity. No raw was deleted.
Canonical IR/BTF/images were not copied. Neither product nor kernel changed.

Native compiler and harness: Clang 18.1.3 `-O2`. Native KVM API 12, one vCPU,
2 MiB, four-level identity mapping with 4 KiB leaves, CPL0, IF=0 and no interrupt
controller/IDT setup. Linux load guest: QEMU 8.2.2 KVM, `-cpu host -smp 4
-m 512`; host Linux `6.8.0-124-generic`, AMD EPYC 7R12.

Linux image is U's existing `.build/u-nullable-store-kernel/arch/x86/boot/bzImage`,
read in place. Its SHA256 is
`d7a6013c3bba320f0d666013b8bb17eec5ceb52eae5f763d0213d682761d32a5`, matching
[U's published identity](../../../../u-imports/typed-store-landing-identities-20261010.csv):
landed kernel `094d11884c9d6c038aa5d55c0b821d88e0166aa5` plus the private
[execution fixture](../../../../../tests/typed-pointer-stores/l1-execution-fixture.patch).
Guest reports Linux `7.1.8+ #4 SMP PREEMPT`, built 2026-10-10 19:03:03 UTC,
Clang/LLD 18.1.3. The approved store rule and existing stock analyses run with
unchanged limits; no project verifier/JIT is built. The private fixture is
present but not invoked by these tracing/syscall loads.

## Native mapping sequence

The 8-byte leaf is at 18944 (`0x4a00`); alias is 1310720 (`0x140000`).
Page A is frame 352 (`0x160000`), B frame 368 (`0x170000`), both live throughout.
The initial leaf is `0x160003`; replacement `0x170003` is present/writable.
Direct physical aliases retain distinct A/B patterns and reveal which page the
studied store changes. No page is freed or shared with another processor.

Each trial initializes A/B through direct aliases, installs A and invalidates.
One native function then warms the alias with load and same-value store,
installs B, MFENCEs, optionally INVLPGs, reads and writes through the alias,
MFENCEs, samples the active leaf, restores A, fences and invalidates before
returning. Direct assembly uses an explicit whole block; compiled C++ uses
volatile field/access expressions and separate visible MFENCE/INVLPG assembly.
Native disassembly and IR are retained. Linux's x86-64
[native_set_pte](../../../../../kernel/arch/x86/include/asm/pgtable_64.h) is a full-width
WRITE_ONCE; the prototype studies that field store, not the whole MM caller.
Each instruction is visible, with no project emitter or hidden native update.

There are 256 trials per path/invalidation cell:

| Path | INVLPG | Calls | Old-page reads | Old-page stores | Whole-window median TSC ticks |
|---|---|---:|---:|---:|---:|
| Assembly | No | 256 | 256 | 256 | 572 |
| Assembly | Yes | 256 | 0 | 0 | 902 |
| Compiled field stores | No | 256 | 256 | 256 | 594 |
| Compiled field stores | Yes | 256 | 0 | 0 | 902 |

All warm reads see A, all active leaf frame numbers are B, all restored leaves
are A, and all stores change exactly the classified physical destination.
With INVLPG every access uses B. Unflushed outcomes are observations, not an
asserted universal retention guarantee. There are 1,024 updates and zero
native check failures. Source preservation requires the invalidation in
addition to store ordering; MFENCE alone did not select the new translation.
The prior [immediate-access control](../../../../../archive/experiments/proto/archive/native-abi/tlb-immediate-access/README.md) found
the same distinction in a Linux kernel module.

LFENCE/RDTSC/LFENCE measures both function paths including the warmed access,
PTE change, fences, optional studied invalidation, read/store, PTE sample,
restoration/invalidation and call overhead. Initial reset and direct physical
inspection are outside. Cell min/max are 550/1,320, 858/1,628, 550/19,866,
and 858/2,222 ticks, respectively. The 19,866-tick maximum passes checks;
its cause is unestablished. These are virtual TSC ticks, not core cycles,
forward-only update prices, matched BPF costs or SMP shootdown latency.

## Landed typed-store verdicts

Runtime BTF identifies function `ptep_clear_flush` ID 41249; its argument 2
is a pointer to leaf PTE struct ID 1258, size 8, scalar field at offset 0.
The FENTRY context supplies that pointer directly. Diagnostic field authority
is bound to function index 0, that exact vmlinux type, offset and width.
Program BTF has a separate global entry; none is attached or executed.

| Program | Verdict | BPF slots | Observation |
|---|---|---:|---|
| Preserve current PTE bits | Admit | 6 | Typed 8-byte load/store with authority |
| Clear PTE bits | Admit | 5 | Authorized 8-byte zero store |
| Present/RW/user PFN zero, value 7 | Admit | 5 | No physical-frame proof supplied |
| Preserve without authority | Reject, EACCES | 6 | `field authority missing for func#0` |
| Store past the PTE with matching declared offset | Reject, EACCES | 5 | `access beyond struct (anon) at off 8 size 8` |
| Preserve then INVLPG from fentry | Reject, EACCES | 8 | Kernel function is not allowed in this context |
| Scalar-address INVLPG from syscall | Admit | 4 | Existing scalar proof-service signature |

The last program is sleepable SYSCALL, using existing service
`bpf_ebpfos_x86_invlpg` ID 28135 and scalar address `0x140000`. The fentry
program requests the same service after its accepted store; rejection occurs
at that call. This is load-only context evidence, not a typed invalidation
KOperation or in-place JIT emission. It does not justify widening registrations
or passing an arbitrary address in the end-state scheduler context.

Logs retain `arg#0 reference type('UNKNOWN ') size cannot be determined: -22`
for the void-context BTF diagnostic prototype; this message does not stop the
admitted entries. Decisive negative sites process 4/3/6 instructions for
missing authority/outside/call eligibility. The instruction budget stays
1,000,000. Linux logs have no BUG, WARNING or clock watchdog; successful host
build has no warning. The independent audit checks all 1,024 native rows,
matrix coverage, physical destinations, restored PTE, seven retained verdicts,
source equality, gzip integrity and guest exit. Raw verifier logs supply each
exact cause; full objects/instructions remain compressed.

Inference: bounds and field authority protect the PTE object access, but its
integer bits carry no page-reference or permission proof. The approved typed-
pointer-store rule cannot on its own connect those bits to the allowed live
frame, mapping rights, associated virtual address or completed shootdown.
These remain obligations of the source-derived MM protocol and machine-state
representation; the load-only unproved PFN control must never be executed.
The design's policy-free single-instruction boundary must not absorb that
protocol into a native `set_pte_and_flush` operation. No second verifier
extension, source mask/check insertion or admission workaround is proposed.

[Lesson](../../../../../archive/lessons/page-table-type-does-not-prove-mapping.md).
Only local private remapping was measured: no Linux locking/reclamation,
concurrent updater, user permission transition, remote completion, NMI,
compiled BPF PTE execution or source-complete MM component was tested.
