# Native copy recovery can finish a retained source prefix after a retry

The previous whole-source-unmap experiment left native short copies with
an alignment-dependent remainder and, in some underscored copies, stores
past reported progress. Removing only the faulting page separates loss of
that page from loss of earlier bytes and surviving file owners.

The [surviving-prefix prototype](../../experiments/proto/mapping-copy-surviving-prefix/README.md)
ran 64 real KVM cases: whole/middle unmap, eight destination offsets, two
prefix lengths and both copy_from_user and __copy_from_user. The page-one
fault pinned its original file, dropped mmap's read lock and slept; main
unmapped the selected range and recorded the destination before release.
Every copy was short, and every fixture case passed.

With destination offset d modulo eight, whole removal returned 64+d
uncopied bytes. Keeping the earlier page mapped returned 64 in all cases.
The blocked 32-byte prefix contained 32−d original bytes; after partial
removal and wake it contained all 32, with d additional original bytes.
Ordinary padding zeroed only the following 64 bytes; the underscored API
left them sentinel. In 8-byte-prefix cases all eight bytes already existed
before wake, so identical final bytes do not establish their store history.

The existing non-ERMS/non-FSRM x86 helper's word-copy exception path falls
back to a byte tail that may start before the source page boundary. Retaining
that source page allows it to finish those bytes before the hole. This
explanation is supported by the feature observations, source and retained
host disassembly; no guest instruction/register trace was collected.

Partial removal also creates two surviving VMAs. The timer and resumed
callback observed three file references: two VMAs and the explicit pin.
Putting the pin left one reader endpoint with two VMAs. Its final release
occurred only after both edge mappings were removed. All objects, pages,
pins and 128 VMA opens/closes balanced. Ending the sleeping callback is
therefore separate from ending original mapping ownership.

For component restart or rollback, preserve actual bytes, returned progress,
padding policy and remaining mapping owners as separate observations. A
missing faulting page does not mean native recovery has stopped reading the
earlier prefix. This is bounded native behavior with immutable pages, not
a component replacement, code-reclamation proof or product fix.

[Analysis and adjacent 64-row CSV](../../experiments/proto/mapping-copy-surviving-prefix/analysis.md)
cite `results/px1-mapping-copy-surviving-prefix-20261010a/`; its compressed raw
remains untracked and retained. LS maintains the lesson index.
