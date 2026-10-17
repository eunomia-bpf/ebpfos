# Native retry can overwrite earlier stores with changed source-prefix bytes

Bytes stored before a sleeping user-copy fault can be overwritten when native
recovery rereads a changed source prefix. Reported progress alone cannot
describe the continuation's mixture of earlier stores and later observations.

## What happened

On 2026-10-10, [93e53da8](https://github.com/eunomia-bpf/ebpfos/commit/93e53da8)
published this native experiment and its retained snapshots and CSV.

The [prefix-mutation prototype](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/README.md)
ran 64 real KVM cases after the retained-prefix control. The page-one fault
pinned its original file, dropped mmap's read lock and slept. Main removed
that page, recorded the blocked destination, then changed every earlier
8/32-byte source-prefix byte in half the cases. Source reads confirmed the
completed change; a second destination snapshot remained unchanged before
main armed the wake timer. Every copy was short and every fixture passed.

For prefix p and destination offset d modulo eight, the changed-source
final prefix contained p−d earlier bytes followed by d changed bytes, with
64 uncopied bytes reported by both APIs. All 28 unaligned changed cases mixed
those two source observations. Four aligned cases retained entirely earlier
data despite the completed source change. Ordinary copy_from_user zeroed the
following 64 bytes; __copy_from_user left them sentinel.

With p=8 the blocked destination already held eight earlier bytes. Recovery
replaced its last d with changed data, overwriting 56 earlier stores across
both APIs. With p=32 the blocked prefix held only 32−d earlier bytes; recovery
filled d previously untouched bytes with changed data. Thus bytes stored
before a sleeping fault are not necessarily immutable partial results.

## Root cause

The existing native x86 word-copy exception path falls back to byte copies
that can start d bytes before the source boundary. It can reread those bytes
from the still-resident page without rereading the whole prefix. Guest ERMS
and FSRM were absent. Source, host disassembly and measured bytes support
that explanation; no guest instruction/register trace was collected.

Replaying the whole entry against the completed changed source would read
changed bytes throughout its prefix, which differs from the measured native
resumption. A remaining-byte count alone cannot specify the necessary
restart state. Preserve earlier stores, later source observations and padding
policy when reasoning about faithful Linux waits and rollback. This result
changes neither the product nor its switching contract.

The original reader remained owned by two edge VMAs after callback return;
final cleanup released them. All 64 objects, 192 pages, 192 VMA opens/closes
and 64 explicit pins balanced. Native writers independently kept code/data
available; no component version or code retirement was tested.

[Analysis and adjacent 64-row CSV](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/analysis.md)
cite `results/px1-mapping-copy-prefix-mutation-20261010a/`. Compressed raw is
retained, including the two exact serial interruptions repaired only in the
extractor's parsing view. LS maintains the lesson index.

## Options and trade-offs

- Resume the actual source continuation with original storage and owners live.
  This preserves the measured Linux mixture of reads and stores. A compiled
  equivalent needs the machine recovery state and lifetime facts accepted by
  the stock verifier; the native fixture establishes neither admission nor a
  general compiler rule. Discovery and retained owners can delay retirement.
- Replay the whole entry against the changed source. This is easier to describe
  but reads changed bytes throughout the prefix, unlike all measured changed
  cases. Rolling back to the remaining count also loses overwritten stores.
- Snapshot or stage the entire source before the operation. This needs copying,
  storage and ownership work and would change this source's repeated-read
  behavior. It fits [P4/P5/P6](../design.md) only where Linux's source contract
  already permits that observation, not as a generic fault workaround.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/analysis.md)
records native Linux #63, GCC 13.3.0 and QEMU 8.2.2 with ERMS/FSRM absent.
Its 80–300 ns source-update intervals include instrumentation; full unmap and
copy calls include waits. They establish no performance advantage for a
restart design or latency bound. The exception-path explanation is supported
by source and host disassembly, without a guest instruction trace.

## Decision and rule location

Preserve earlier stores, later reads, copy padding and actual owners separately.
[The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/analysis.md)
owns this bounded native result; [design P4/P5/P6](../design.md) owns faithful
effects and switching. No component replacement, compiler lowering or stock
admission was implemented by this experiment.

## Notice it early

Change the retained prefix while the copy sleeps, verify the completed source
change and snapshot the destination before wake and after recovery. Include
aligned and unaligned controls and both padding APIs. Identical progress
counts cannot establish identical byte histories or interchangeable restart
points.

## Related lessons

[Surviving prefix and mapping owners](px1-mapping-copy-surviving-prefix.md),
[short-copy counts and actual stores](px1-mapping-copy-short.md),
[store events versus final values](store-event-versus-final-value.md),
[retry byte addresses versus migration](retry-byte-address-versus-field-migration.md).
