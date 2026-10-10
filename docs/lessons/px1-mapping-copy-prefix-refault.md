# Copy recovery can enter the original fault method after its sleeping callback ends

The [prefix-refault prototype](../../experiments/proto/mapping-copy-prefix-refault/README.md)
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

The new native recovery faults had flags 2580, without FAULT_FLAG_TRIED or
FAULT_FLAG_USER. User prefault/verification entries had flags 2644, adding
USER. The native word-copy exception tail can begin before the page boundary;
with its translation discarded, that earlier byte read enters the retained
original method again. Source, flags, timestamps and callback counts support
this explanation, without a guest instruction/register trace. ERMS/FSRM were
absent; other CPU paths and signal behavior are untested.

For component waits and effect retirement, distinguish the end of an entered
callback from preventing future entries through surviving mappings. Both
edge VMAs kept the original reader available after the explicit sleeping-fault
pin was put. Final unmap released those owners. Discarding their translations
changed residency rather than unregistering methods or freeing this fixture's
independently held physical pages.

All 64 objects, 192 pages, 192 VMA opens/closes and 64 explicit pins balanced.
The 160 callbacks comprise 64 prefaults, 64 gated faults, 28 recovery faults
and four verification faults. Native writers independently retained code/data;
no component replacement or code retirement was tested. The
[analysis and adjacent CSV](../../experiments/proto/mapping-copy-prefix-refault/analysis.md)
cite `results/px1-mapping-copy-prefix-refault-20261010a/`; compressed raw is
retained, including the exact row-5 serial split joined only in the extractor's
parsing view. LS maintains the lesson index.
