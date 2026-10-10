# A readable mapped page can still fault on a kernel store

On 2026-10-10 the [store-permissions prototype](../../experiments/proto/nofault-store-permissions/README.md)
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

## Cause and trade-offs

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

## Evidence and current rule location

Raw: `results/px3-nofault-store-permissions-20261010-01/`. The prototype README
analyzes this successful run and its neighboring [CSV](../../experiments/proto/nofault-store-permissions/measurements.csv)
records all 768 case rows, full final destination snapshots, read values,
mapping permissions and verdicts. Per-call counters verify all 16 repetitions
behind each final sample. Compressed logs retain native and admitted compiled
instructions. [Design P4/P8](../design.md) owns source memory effects and
machine entry; [AGENTS.md](../../AGENTS.md) owns evidence scope. The fixture
uses existing `vmap` and exception-table APIs without modifying the kernel.

Notice it early by pairing a read-only alias with a writable one of the same
physical page. Check presence and permission bits, then compare both store
statuses, full destination bytes and subsequent reads. This distinguishes
permission failure from missing memory without guessing from pointer values.
