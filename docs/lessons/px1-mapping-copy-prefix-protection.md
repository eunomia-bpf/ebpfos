# A resident but unreadable source prefix still owns its original methods

A resident source page can be unreadable while its mapping still retains the
original file and methods. Revoking access changes native copy recovery;
it does not establish that those owners or their code have been retired.

## What happened

On 2026-10-10, [d45e3e26](https://github.com/eunomia-bpf/ebpfos/commit/d45e3e26)
published this native control, complete destinations and ownership extract.

The [prefix-protection prototype](../../experiments/proto/archive/process-versions/mapping-copy-prefix-protection/README.md)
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

## Root cause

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
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-prefix-protection/analysis.md)
cite `results/px1-mapping-copy-prefix-protection-20261010a/`; compressed raw
is retained, including five exact serial insertions repaired only in the
extractor's parsing view. LS maintains the lesson index.

## Options and trade-offs

- Treat residency as read permission. This is cheap to test but contradicted
  by every protected unaligned case: the native byte tail cannot finish its
  earlier prefix. Stock bounds or a live allocation likewise do not establish
  the source access policy.
- Treat PROT_NONE as owner removal. It blocks future reads but leaves both
  VMAs, their methods and original file references live. This cannot authorize
  code reclamation under [P4/P5](../design.md).
- Retain access policy, copy effects and actual owners independently through
  native completion and final unmap. This needs more lifetime bookkeeping and
  can delay replacement, but preserves the observed Linux behavior. A faithful
  compiled continuation still needs stock admission; none was tested here.
- Restore permission and restart the copy. Restoration leaves the already
  completed short-copy return and buffer unchanged. A new operation could
  perform different reads or padding; the experiment supplies no equivalent
  restart protocol or performance comparison.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-protection/analysis.md)
records native Linux #63, GCC 13.3.0 and QEMU 8.2.2 with ERMS/FSRM absent.
PROT_NONE changes access and translations, while the PROT_READ control retains
existing permissions; their instrumented syscall durations measure different
work. Full unmap calls include entry waits, so no replacement latency bound
or general overhead ratio follows.

## Decision and rule location

[The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-protection/analysis.md)
owns the bounded native result; [design P4/P5/P6](../design.md) owns faithful
waits, ownership and switching. Preserve permission, residency, partial-copy
state and file owners separately. No compiler rule, BPF admission, component
replacement or code-retirement proof was added.

## Notice it early

Compare an unreadable resident page with a removed page and record both copy
APIs' complete destinations and remaining counts. Inspect VMA permissions,
residency and every file pin through permission restoration and final cleanup.
Equal short-copy counts can accompany different ownership states; zero future
fault callbacks does not establish that original close methods lost owners.

## Related lessons

[Surviving copy prefix](px1-mapping-copy-surviving-prefix.md),
[short-copy effects](px1-mapping-copy-short.md),
[changed source bytes during retry](px1-mapping-copy-prefix-mutation.md),
[mapping splits retain owners](px1-mapping-split-owners.md).
