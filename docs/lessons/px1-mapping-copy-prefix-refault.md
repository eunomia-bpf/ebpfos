# Copy recovery can enter the original fault method after its sleeping callback ends

Finishing one fault callback does not prevent another entry through a
surviving mapping. Equal final copy bytes and remaining counts concealed
that distinction; residency and callback observations had to be captured
before verification reads added their own faults.

## What happened

On 2026-10-10, [commit `b5d95634`](https://github.com/eunomia-bpf/ebpfos/commit/b5d956349c20ab8d36ab34cb256c6118275108dc)
published the following native copy-recovery control and retained its data.
The [prefix-refault prototype](../../experiments/proto/archive/process-versions/mapping-copy-prefix-refault/README.md)
ran 64 real KVM cases comparing MADV_NORMAL with MADV_DONTNEED on the
surviving source prefix. The page-one callback pinned its file, dropped
mmap's read lock and slept. Main removed page one, advised readable page
zero and recorded the blocked copy before release. Every fixture case passed;
every bulk copy returned 64 uncopied bytes.

MADV_DONTNEED made page zero nonresident without removing its VMA or original
file owners. In 28 unaligned discarded cases, native recovery invoked another
original page-zero fault after the page-one callback's recorded end. The
translation became resident again and the entire prefix was retained. Four
aligned discarded copies required no earlier source read and left it
nonresident. Only their later verification reads invoked the extra fault.
Controls invoked no extra fault.

All 64 copies had the same final byte/count formula: the original 8/32-byte
prefix, followed by 64 ordinary zeroes or underscored sentinels. Equal
outputs therefore hid different callback-entry histories. Capturing fault
counts and residency before verification distinguished 28 recovery faults
from four faults introduced by the verification itself.

## Root cause

The new native recovery faults had flags 2580, without FAULT_FLAG_TRIED or
FAULT_FLAG_USER. User prefault/verification entries had flags 2644, adding
USER. The native word-copy exception tail can begin before the page boundary;
with its translation discarded, that earlier byte read enters the retained
original method again. Source, flags, timestamps and callback counts support
this explanation, without a guest instruction/register trace. ERMS/FSRM were
absent; other CPU paths and signal behavior are untested.

The held fixture pages retain their bytes independently of translations.
The source/disassembly explanation of the exception tail is an inference
supported by recorded callback counts, flags and timestamps; no individual
guest instruction was traced. This result does not describe discarded
anonymous private pages or every CPU's copy path.

## Options and trade-offs

For component waits and effect retirement, distinguish the end of an entered
callback from preventing future entries through surviving mappings. Both
edge VMAs kept the original reader available after the explicit sleeping-fault
pin was put. Final unmap released those owners. Discarding their translations
changed residency rather than unregistering methods or freeing this fixture's
independently held physical pages.

Waiting only for the first callback is inexpensive but does not close later
entry routes. Preserving the original VMA/file methods while reachable
retains Linux's recovery behavior and costs the lifetime of those owners.
Withdrawing or rebinding mappings before retirement would require the
source's registration, fault, exclusion and reference protocol, adding
compiler/runtime effort; this control implements neither option. Replaying
the whole copy from the entry could repeat source effects and would need a
separate equivalence argument. Stock bounds on a read do not prove callback
drain or object reclamation. These options follow
[design P4/P5 and Safety](../design.md); the native wait/advice timings
measure no compiled switching performance.

## Decision and rule location

[Design Safety and object-bound views](../design.md) own continued method
reachability, whole-call versions and retirement. The end of one sleeping
call is evidence about that call, not removal of the original mapping's
entry routes. No runtime, compiler or verifier rule was added here.

All 64 objects, 192 pages, 192 VMA opens/closes and 64 explicit pins balanced.
The 160 callbacks comprise 64 prefaults, 64 gated faults, 28 recovery faults
and four verification faults. Native writers independently retained code/data;
no component replacement or code retirement was tested. The
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-prefix-refault/analysis.md)
cite `results/px1-mapping-copy-prefix-refault-20261010a/`; compressed raw is
retained, including the exact row-5 serial split joined only in the extractor's
parsing view. LS maintains the lesson index.

The native setup is Linux #63, GCC 13.3.0 and QEMU 8.2.2 in four-vCPU KVM.
Its adjacent CSV has 64 rows, 314 columns and 101,246 bytes. The report
separates original console evidence, host disassembly and recovered parsing
view; this lane ran no guest or instruction-level experiment.

## Notice it early

Record residency and per-page callback counts after operation completion
but before checking source bytes. Distinguish faults caused by the original
recovery from faults introduced by the observer, and track surviving VMA,
file and explicit-pin owners separately from callback-return events.

## Related lessons

- [Surviving prefixes and original methods](px1-mapping-copy-surviving-prefix.md).
- [Resident but unreadable prefixes](px1-mapping-copy-prefix-protection.md).
- [Retry can reread changed prefix bytes](px1-mapping-copy-prefix-mutation.md).
- [Mapping retry and the original callback](px1-mapping-retry-fault.md).
