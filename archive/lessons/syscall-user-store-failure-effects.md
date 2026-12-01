# EFAULT at syscall entry can leave user bytes written

A stock BPF user-write helper can match native nofault store effects while
still being an unsuitable replacement for a faulting Linux user copy. The
entry type permits a helper call; its error code does not describe completed
memory writes or grant direct BPF store authority.

## What happened

On 2026-10-10 [eecc3cbd](https://github.com/eunomia-bpf/ebpfos/commit/eecc3cbd)'s [PX3 syscall-store prototype](../../experiments/proto/archive/native-abi/syscall-user-stores/analysis.md)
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
[CSV](../../experiments/proto/archive/native-abi/syscall-user-stores/measurements.csv) preserves byte
masks, statuses, admission verdicts and residency observations. Only the native
entry callback sampled IRQ/preemption/RCU/page-fault state; BPF console zeros
for those fields were unset placeholders and are empty in the extract.

The four-vCPU guest is existing Linux `7.1.8-00269-gb809cfaaf37b-dirty`
#63, GCC 13.3.0/GNU ld 2.42, with Clang 18.1.3 O2/BPF v3 and QEMU 8.2.2
KVM. Native/BPF entry observations use actual syscalls; the faulting-copy
comparison uses the native task ioctl instead. These contexts cannot be
silently treated as one interchangeable copy API. [Complete analysis and
identities](../../experiments/proto/archive/native-abi/syscall-user-stores/analysis.md).

## Root cause

An EFAULT status summarizes failure without specifying completed bytes.
Inference: treating it as rollback loses the observed writable prefix;
treating helper admission as full user-copy equivalence loses valid-page
faulting/residency behavior and the source's uncopied-byte return contract.
The actual helper call also accepts scalar destination bits without granting
direct store authority to those bits. [Byte masks, statuses and residency](../../experiments/proto/archive/native-abi/syscall-user-stores/measurements.csv).

## Options and trade-offs

Using the compact helper is faithful only where its nofault effects and
return contract match the source operation. Treating EFAULT as rollback would
change these observed writes; replacing a faulting copy changes valid-page
behavior and loses byte counts. Compiling the actual Linux copy and exception
continuation needs more compiler/entry work and remains open. No performance
or general failure atomicity result follows from these snapshots.

Preserving the source's partial writes and return convention requires
tracking status and completed bytes separately. Compiling the faulting path
and exception continuation costs more entry/compiler work but preserves
Linux's valid nonresident-page behavior. A runtime guess from EFAULT cannot
recover the byte count; adding a direct scalar store would fail unchanged
stock checking. The small helper's 30 instructions/160 JIT bytes do not price
the faithful alternative, whose performance was not measured.
[Design P3/P4/P7](../../docs/design.md), [user-copy contract](../history/idioms/user-copies.md).

## Decision and rule location

[Design P3/P4/P7](../../docs/design.md) and [user-copy idiom](../history/idioms/user-copies.md)
own authority, faithful effects and context. This is a prototype observation,
not a product helper substitution or new verifier policy. [CONTRIBUTING.md](../../CONTRIBUTING.md)
requires unchanged stock admission and faithful source behavior; the full
compiled copy/entry closure remains open.

## Notice it early

Compare every destination byte before/after failed copies, including each
cross-page prefix, no-progress addresses and valid nonresident memory.
Record the native uncopied count before errno normalization. Separate
context fields actually sampled from unset placeholders, and preserve
direct-store rejection beside helper success. [Observed case matrix](../../experiments/proto/archive/native-abi/syscall-user-stores/measurements.csv).

## Related lessons

[completed bulk writes](nofault-store-prefix-effects.md),
[user read prefix erasure](user-copy-partial-prefix.md),
[residency and sleeping](user-memory-residency-and-sleeping.md), and
[user helper refusing kernel destinations](user-write-helper-kernel-destination.md).
