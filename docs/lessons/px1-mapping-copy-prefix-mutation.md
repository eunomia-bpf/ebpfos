# Native retry can overwrite earlier stores with changed source-prefix bytes

The [prefix-mutation prototype](../../experiments/proto/mapping-copy-prefix-mutation/README.md)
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

[Analysis and adjacent 64-row CSV](../../experiments/proto/mapping-copy-prefix-mutation/analysis.md)
cite `results/px1-mapping-copy-prefix-mutation-20261010a/`. Compressed raw is
retained, including the two exact serial interruptions repaired only in the
extractor's parsing view. LS maintains the lesson index.
