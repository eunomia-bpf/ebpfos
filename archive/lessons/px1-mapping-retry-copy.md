# Native user copy can mix mapping objects and overwrite an earlier prefix

Keeping a file alive for a sleeping fault does not keep one immutable input
mapping for an entire user copy. A successful native copy can combine
original and replacement bytes and even overwrite destination bytes stored
before the wait. Restart and migration work must preserve that observable
source behavior rather than assume a single snapshot or untouched prefix.

## What happened

On 2026-10-10, [12a66eef](https://github.com/eunomia-bpf/ebpfos/commit/12a66eef)
published the following native control.
Learned in PX1's [mapping-retry-copy prototype](../../experiments/proto/archive/process-versions/mapping-retry-copy/README.md).
Its [analysis](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md) cites
both KVM raw paths and accompanies a 32-row byte/count/timing CSV and a
one-row failed-attempt CSV. This is native Linux behavior, not a product fix.

A successful copy_from_user is not an atomic snapshot of the file currently
mapped at its source address. In all 32 measured cases, a native bulk copy
across a page boundary stopped in an original file's page-one callback.
That callback pinned its file, dropped mmap's read lock and slept. Another
thread unmapped it, installed a replacement object at the same address and
closed the replacement reader descriptor. After the old callback returned
VM_FAULT_RETRY, the copy finished with zero uncopied bytes while combining
original and replacement data.

With an 8-byte original-page prefix, the blocked destination already held
eight original bytes. Its final result held four original bytes followed
by 68 replacement bytes: resumption overwrote the last four previously
stored prefix bytes. With a 32-byte prefix, it initially held 28 original
bytes and untouched sentinels; its final result kept those 28 followed by
68 replacement bytes. Both original layouts, same/opposite replacement
layout and cold/prefaulted replacements behaved alike. All 64 objects,
192 pages and 32 explicit file pins were released.

The separate [last-fault observation lesson](last-fault-field-is-not-first-retry.md)
records the initial fixture assertion and corrected attempt. No flags or
cleanup state absent from the failed attempt are inferred.

Native Linux #63, GCC 13.3.0/ld 2.42 and QEMU 8.2.2 ran with four vCPUs.
Attempt b preserves all 96 destination bytes at both observations; bytes
after the request retain the sentinel and all 32 copies return zero uncopied
bytes. Module totals appear on every CSV row and must not be summed.
The long 106.614360-ms UNMAP ioctl includes waiting for callback entry;
its actual unmap body is 4.73–41.84 microseconds. Intentional 10/40-ms holds,
instrumentation and scheduling make these observations unsuitable as copy
costs or migration-pause bounds. [Identities, timings and scope](../../experiments/proto/archive/process-versions/mapping-retry-copy/analysis.md).

## Root cause

The observed boundary fits the native x86 word-copy fallback's overlapping
initial store and source-page-straddling word accesses. The actual selected
CPU alternative and faulting registers were not recorded, so the explanation
is an inference and the four-byte boundary is not universal. The next small
question is the effect of destination alignment.

For components and switching, track file/object lifetime, VMA lookup and
input consistency as separate properties. A file pin keeps an entered
callback's endpoint available; current-address lookup can select a new file,
and resumed native copy need not preserve every earlier destination byte.
Code references were independently retained in this prototype. It proves
neither code retirement nor a safe restart/migration scheme. Replaying an
operation from its entry must account for bytes already copied and possible
re-reading of changed addresses when matching native Linux behavior.

## Options and trade-offs

Preserving the entered fault and native continuation keeps the measured file
pin, address relookup and byte history, but requires compiler/runtime work
for the real wait and its live state. Restarting the entire copy is simpler
to express and can reread changed bytes; equivalence is unproved here.
Staging a private snapshot would require copy/storage effort and change the
observed mixed input, besides conflicting with the design's in-place objects.
Treating the written prefix as immutable after a wait also fails the eight-byte
control. Faithful compiled operation and bounded steps must preserve source
effects under [Design P4/Safety/Execution](../../docs/design.md) and stock checking;
no BPF variant or comparative performance was tested in this publication.

## Decision and rule location

The result is native behavior evidence, not a restart or migration rule.
[Design Safety and Memory](../../docs/design.md) owns preserved state and source
effects; [AGENTS.md Execution evidence](../../AGENTS.md) owns the two raw
attempts and extracts. Code/module owners were independently retained and
all live storage was released only after callbacks finished. No code
retirement, eBPF admission or product change was demonstrated.

## Notice it early

Inspect destination bytes while the wait is blocked and after resumption,
not only the copy's final return code. Use distinct old/new patterns, page
boundaries, same/different layouts and cold/prefaulted replacement mappings.
Retain actual selected instruction/register evidence before generalizing a
four-byte boundary; the source-based fallback explanation remains inferred.

## Related lessons

- [Last fault versus first retry](last-fault-field-is-not-first-retry.md).
- [Retry file pin and mapping lookup](px1-mapping-retry-rebind.md).
- [Saved byte address versus field migration](retry-byte-address-versus-field-migration.md).
- [Store events versus final values](store-event-versus-final-value.md).
- [Sleeping fault lifetime](px1-mapping-sleeping-fault.md).
