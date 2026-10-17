# Native copy recovery can finish a retained source prefix after a retry

The previous whole-source-unmap experiment left native short copies with
an alignment-dependent remainder and, in some underscored copies, stores
past reported progress. Removing only the faulting page separates loss of
that page from loss of earlier bytes and surviving file owners: native recovery
can still finish the earlier prefix, and callback return can leave the original
file alive through retained mappings.

## What happened

On 2026-10-10, [fdb39de2](https://github.com/eunomia-bpf/ebpfos/commit/fdb39de2)
published the source, analysis and 64-row extract for this experiment.

The [surviving-prefix prototype](../../experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/README.md)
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

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/analysis.md)
identifies the native guest as Linux 7.1.8 build #63, GCC 13.3.0 and QEMU
8.2.2, with ERMS and FSRM absent. All 64 objects, 192 pages, 128 VMA opens/closes
and 64 explicit pins balanced. Native middle-page unmap bodies took
6.57–27.65 µs, versus 5.40–16.50 µs for whole removal, once per case under shared
host load. These measure different operations, not a speed advantage or a
worst-case bound. No BPF load or whole-image batch ran.

## Root cause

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

[Analysis and adjacent 64-row CSV](../../experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/analysis.md)
cite `results/px1-mapping-copy-surviving-prefix-20261010a/`; its compressed raw
remains untracked and retained. LS maintains the lesson index.

## Options and trade-offs

- Wait only for the sleeping callback. This is simple and may reduce switching
  delay, but retained VMAs still own the original file and subsequent copy
  recovery can read its earlier page. It cannot establish reclamation.
- Keep source pages and original owners valid through the complete operation.
  This preserves the observed Linux recovery and padding behavior; it needs
  lifetime tracking beyond callback return and can delay retirement. Native
  ownership observations do not establish stock BPF acceptance.
- Restart from the reported prefix or roll it back. Counts alone lose actual
  stores and padding history. A faithful protocol needs those effects and
  surviving owners, with more effort and possible extra copying; neither
  protocol was implemented here.
- Retire the file or replace its methods as soon as the faulting page vanishes.
  This discards the observed source lifetime obligations and does not fit
  [P4/P5/P6](../design.md). Component ownership does not erase in-flight effects
  or grant verifier permission to access expired data.

## Decision and rule location

Preserve bytes, returned progress, padding policy and mapping owners as separate
observations. [The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/analysis.md)
owns the bounded native result; [design P4/P5/P6](../design.md) owns lifetime and
replacement requirements. No component switch, code-reclamation proof or
product compiler rule follows from these immutable-page fixtures.

## Notice it early

Keep the original prefix mapped in a fault/retry control and snapshot blocked
and final destinations. Compare whole versus partial removal and both copy
APIs; record every surviving VMA and file pin through final cleanup. A missing
faulting page does not establish the end of earlier-page reads, and identical
bytes do not establish an absence of repeated stores.

## Related lessons

[Short-copy counts and actual stores](px1-mapping-copy-short.md),
[alignment-dependent recovery](px1-mapping-copy-alignment.md),
[mapping splits retain owners](px1-mapping-split-owners.md),
[deferred destruction](deferred-bpf-object-destruction.md).
