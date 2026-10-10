# EFAULT at syscall entry can leave user bytes written

A stock BPF user-write helper can match native nofault store effects while
still being an unsuitable replacement for a faulting Linux user copy. The
entry type permits a helper call; its error code does not describe completed
memory writes or grant direct BPF store authority.

On 2026-10-10 the [PX3 syscall-store prototype](../../experiments/proto/syscall-user-stores/README.md)
ran separate native and BPF KVM guests, with actual `gettid` syscall entries.
`results/px3-syscall-user-stores-20261010-01/` retains 63 completed cases:
21 native `copy_to_user_nofault` entry calls, 21 compiled
`bpf_probe_write_user` entry calls, and 21 faulting `copy_to_user` comparisons
from an ordinary native ioctl task context. There were zero unexpected failures.

At every 1–15-byte writable prefix before a resident read-only page, both
entry implementations returned EFAULT and retained exactly that prefix.
Each retained 120 written bytes across its 15 failures. Their EFAULT also
covered zero-progress destinations, so status alone could not recover the
completed byte count. Native faulting copies retained the same crossing bytes
but returned `16-prefix` uncopied bytes before normalization. On an untouched
valid writable page, the entry implementations failed without making it
resident; the native faulting copy wrote all sixteen bytes and made it resident.

The stock 30-instruction / 160-byte raw tracepoint component passed a scalar
destination to the helper and an initialized sixteen-byte stack source.
Directly storing through that scalar rejected with EACCES after 14 processed
instructions. Stock helper admission, therefore, supplied neither direct
pointer authority nor general copy equivalence. The neighboring
[CSV](../../experiments/proto/syscall-user-stores/measurements.csv) preserves byte
masks, statuses, admission verdicts and residency observations. Only the native
entry callback sampled IRQ/preemption/RCU/page-fault state; BPF console zeros
for those fields were unset placeholders and are empty in the extract.

Using the compact helper is faithful only where its nofault effects and
return contract match the source operation. Treating EFAULT as rollback would
change these observed writes; replacing a faulting copy changes valid-page
behavior and loses byte counts. Compiling the actual Linux copy and exception
continuation needs more compiler/entry work and remains open. No performance
or general failure atomicity result follows from these snapshots.

[Design P3/P4/P7](../design.md) and [user-copy idiom](../idioms/user-copies.md)
own authority, faithful effects and context. This is a prototype observation,
not a product helper substitution or new verifier policy. Related:
[completed bulk writes](nofault-store-prefix-effects.md),
[user read prefix erasure](user-copy-partial-prefix.md),
[residency and sleeping](user-memory-residency-and-sleeping.md), and
[user helper refusing kernel destinations](user-write-helper-kernel-destination.md).
