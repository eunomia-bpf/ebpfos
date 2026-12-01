# A readable mapped page can still fault on a kernel store

Successful reads, allocation and physical-page identity do not establish that a store through a particular Linux virtual address succeeds. Redirecting a failed source store to another alias would change its error and memory effects; a faithful lowering must retain the address and fault continuation as well as prove its write authority.

## What happened

On 2026-10-10 [6b7692cd](https://github.com/eunomia-bpf/ebpfos/commit/6b7692cd) published the [store-permissions prototype](../experiments/proto/archive/native-abi/nofault-store-permissions/README.md).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC 13.3/GNU ld 2.42 ran in four-vCPU x86 KVM; the BPF v3 reader/controller used Clang 18.1.3 and the libbpf C API. The prototype
used two stock `vmap` mappings of one allocated page in real KVM. Present
4-KiB entries named the same physical page; one allowed writes, the other
did not, and CR0.WP was enabled. It ran 6,144 native stores and 6,144 compiled
eight-byte reads, including 3,072 real hard timer callbacks. Single MOV widths
1/2/4/8 and locally compiled Linux maccess store bodies of 15/24 bytes each
ran at eight alignments in task/hard context and page-fault counts 0/2.

All 3,072 stores through the read-only alias returned EFAULT and left the
entire observed destination unchanged. All 3,072 stores through the writable
alias succeeded, with the expected bytes visible through the read-only alias.
All 6,144 compiled probe reads from that read-only alias succeeded and matched
the native observation. Per-call full-window and context checks passed;
there were no timeouts or recursion misses. The instrumented reader admitted
at 86 BPF instructions / 397 JIT bytes; it did not perform the tested stores.

## Root cause

Hardware translates the virtual address and enforces that mapping's write
permission, even when another mapping permits writes to the same page.
An exception-table store can encounter a permission fault at a present,
readable address. The tested bulk bodies exited on their first store;
this control does not repeat the previous [partial-prefix case](nofault-store-prefix-effects.md).
Concluding that a nofault store cannot fail from successful reads, allocated
storage or physical identity would lose real source error behavior.

A writable alias is useful for fixture initialization and observing shared
storage, but redirecting a source store to it would change a failed operation
into a successful write. Conversely, a read-only mapping restricts that
mapping's writes; it does not establish immutability against other aliases.
Instruction-level lowering must preserve the source address and its fault
continuation while also satisfying stock write-authority rules. This
prototype made no product lowering or verifier change. It does not establish
the behavior of permission changes, TLB races, concurrent writers, NMI,
cross-page accesses, MMIO or other architectures.

## Options and trade-offs

A writable alias initializes and observes the fixture cheaply, but substituting it for a source destination loses the measured failure. Preserving the virtual address and instruction exception continuation retains Linux behavior while still requiring a static field/bounds/write contract accepted by the unchanged stock verifier. A successful probe read is useful as a control, not proof that a store is permitted. Copying into separate staging storage adds effort and traffic and changes source identity/effects. This prototype provides no admitted BPF store implementation, performance measurement or general fault proof. These limits fit [Design P3/P4/P8](../../docs/design.md); runtime success checks cannot replace static admission.

## Decision and rule location

Raw: `results/px3-nofault-store-permissions-20261010-01/`. The prototype README
analyzes this successful run and its neighboring [CSV](../experiments/proto/archive/native-abi/nofault-store-permissions/measurements.csv)
records 768 native/compiled case rows among 784 total records (113,362 bytes), full final destination snapshots, read values,
mapping permissions and verdicts. Per-call counters verify all 16 repetitions
behind each final sample. Compressed logs retain native and admitted compiled
instructions. [Design P4/P8](../../docs/design.md) owns source memory effects and
machine entry; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns evidence scope. The fixture
uses existing `vmap` and exception-table APIs without modifying the kernel.

## Notice it early

Notice it early by pairing a read-only alias with a writable one of the same
physical page. Check presence and permission bits, then compare both store
statuses, full destination bytes and subsequent reads. This distinguishes
permission failure from missing memory without guessing from pointer values.

## Related lessons

[Read-only aliases are not immutable storage](read-only-alias-not-immutable.md), [completed store prefixes](nofault-store-prefix-effects.md), [user helpers and kernel destinations](user-write-helper-kernel-destination.md), [page-fault-disable inheritance](pagefault-disable-inheritance.md), [private module-call thunk](private-kernel-call-module-thunk.md).
