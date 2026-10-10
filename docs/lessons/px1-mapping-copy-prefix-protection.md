# A resident but unreadable source prefix still owns its original methods

The [prefix-protection prototype](../../experiments/proto/mapping-copy-prefix-protection/README.md)
ran 64 real KVM cases comparing PROT_READ with PROT_NONE after the faulting
middle source page was removed. The earlier page was prefaulted; its
successor's callback pinned the original file, dropped mmap's read lock and
slept. Main changed prefix permissions and recorded the still-blocked
copy before arming its release timer. Every fixture case passed; every copy
was short.

For destination offset d modulo eight, readable controls returned 64
uncopied bytes. PROT_NONE returned 64+d even though mincore still reported
page zero resident and /proc/self/maps still showed its one-page VMA.
Ordinary copy_from_user zeroed that remainder, erasing d earlier stores
in seven unaligned 8-byte-prefix cases. __copy_from_user retained its blocked
buffer, including d original bytes past reported progress in the corresponding
seven cases. Each observation amounted to 28 bytes across its cases.

The native word-copy exception tail may start before the source boundary.
Residency alone does not permit its read: native fault handling rejects an
inaccessible VMA before invoking its fault method. Guest ERMS/FSRM were
absent; source, host disassembly and measured byte/count results support this
explanation, without a guest instruction/register trace.

Both surviving VMAs kept the original reader alive after callback return.
The timer and resumed callback saw two VMA references plus its explicit
file pin. Protecting and restoring the complete one-page prefix VMA added
no opens or closes. Reader release occurred only after final unmap of both
edges. Restoring read permission verified the unchanged original header and
prefix bytes without changing the completed copy result.

For component switching and effect removal, keep access permission, residency,
copy progress and file ownership separate. Denying future reads does not
remove the mapping's original fault/close methods or release their owners.
The protected copies matched the earlier whole-unmap counts and byte history
while retaining a different ownership state. Neither count nor residency
can establish code-retirement eligibility.

All 64 objects, 192 pages, 192 VMA opens/closes and 64 explicit pins balanced.
Native writers independently retained code/data; no component replacement,
compiler lowering or code retirement was tested. The
[analysis and adjacent CSV](../../experiments/proto/mapping-copy-prefix-protection/analysis.md)
cite `results/px1-mapping-copy-prefix-protection-20261010a/`; compressed raw
is retained, including five exact serial insertions repaired only in the
extractor's parsing view. LS maintains the lesson index.
