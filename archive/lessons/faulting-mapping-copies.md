# Faulting mapping copies

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-mapping-copy-alignment"></a>
<a id="px1-mapping-copy-alignment--destination-alignment-changes-bytes-retained-after-native-copy-retry"></a>
# Destination alignment changes bytes retained after native copy retry

Bytes already visible in a stopped native copy are not necessarily a prefix that continuation will retain. Destination alignment changed both the original bytes overwritten on retry and which replacement source pages faulted, so a fixed page-boundary model would misdescribe Linux. The [alignment control](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) establishes this finite case without claiming compiler equivalence.

<a id="px1-mapping-copy-alignment--what-happened"></a>
## What happened

On 2026-10-10, [2f9f057d](https://github.com/eunomia-bpf/ebpfos/commit/2f9f057d3694123c8cbdc809c11ec27cfcee1cf6) published the following native KVM control.

Learned in PX1's [mapping-copy-alignment prototype](../../experiments/proto/archive/process-versions/mapping-copy-alignment/README.md).
The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md)
cites `results/px1-mapping-copy-alignment-20261010a/` and its adjacent
32-row, 38,555-byte CSV, including every blocked/final destination byte.
This is native Linux behavior, not a compiler fix or BPF admission result.

The preceding retry-copy control observed a four-byte transition before
the faulting page boundary. Varying the actual kernel destination address
modulo eight from zero to seven showed that boundary depended on alignment.
Across 32 KVM cases, a source prefix of p=8 or 32 bytes and destination
offset d yielded p−d retained original bytes, then 64+d replacement bytes.
Every copy reported zero uncopied bytes, and cold/prefaulted replacement
pages gave the same byte pattern.

For p=8, the blocked destination already held all eight original bytes.
Resumption overwrote its last d bytes. For p=32, the blocked destination
held 32−d original bytes followed by sentinels; resumption retained that
prefix and filled the remainder from the replacement. Aligned cold cases
needed only a replacement page-one callback; unaligned cold cases also
faulted on replacement page zero. Thus destination alignment affected both
retained data and later source-page accesses. The 103-byte allocation's
outside-range sentinels stayed intact, and all 64 objects, 192 pages and
32 explicit file pins were released.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) identifies native Linux 7.1.8 #63, GCC/g++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2, four requested vCPUs and 512 MiB. It retains three exact serial-notice repairs in the parsing view and unchanged compressed raw. Its longest full UNMAP ioctl, 105.130730 ms, includes entry waiting; the separately measured native unmap body spans 6.11–50.85 µs. Repeated module-total columns are one run summary, not quantities to sum across 32 rows. These observations do not measure replacement or compiler cost.

<a id="px1-mapping-copy-alignment--root-cause"></a>
## Root cause

The guest reports ERMS=0 and FSRM=0 in its boot feature bitmap. The native
x86 helper's corresponding word-copy path stores an initial word and then
aligns the destination before more word copies. Overlap and source-page-
straddling accesses explain the measured pattern. The actual instruction
registers were not traced, and this bounded relation is not a rule for all
CPUs, lengths or copy implementations.

<a id="px1-mapping-copy-alignment--options-and-trade-offs"></a>
## Options and trade-offs

- **Treat the blocked bytes as an immutable original prefix:** simple restart bookkeeping, but contradicts the measured overwritten tail for unaligned eight-byte prefixes. It fails Linux fidelity in this control; [full byte observations](../../experiments/proto/archive/process-versions/mapping-copy-alignment/measurements.csv) are the evidence.
- **Align the destination or stage the whole copy privately:** can change the observed pattern and adds effort/copy cost. Neither is an established faithful lowering of an unchanged concurrent Linux operation; [design.md](../../docs/design.md#not-part-of-the-design) excludes per-call staged writeback as a coexistence route.
- **Preserve the actual copy and its retry state:** respects the source's address lookup and visible stores, but requires a semantics argument for any compiler transformation and separate lifetime handling. Stock admission was not tested; no representation or runtime performance winner follows from this native experiment. This fits [design P4 and safe switching](../../docs/design.md#safety).

<a id="px1-mapping-copy-alignment--decision-and-rule-location"></a>
## Decision and rule location

For switching and restart, distinguish stores already visible in a stopped
copy buffer from stores that native continuation will retain. File/object
lifetime protects the entered callback; it does not freeze source-address
meaning or destination history. A blanket whole-prefix preservation model
misses these observed native outcomes. Changed alignment alone need not be
a compiler bug: preserving Linux's allowed concurrent behavior requires a
separate semantics argument, not a universal byte-boundary assumption.
Native writers independently retained code/data here; code retirement and
entry-level replay were not tested.

[Design.md](../../docs/design.md#what-is-proven-and-how) owns faithful lowering and the distinction between preserved Linux lifetime discipline and proven memory properties. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution-evidence scope. The [prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md) is the observation record; no product compiler rule changed.

<a id="px1-mapping-copy-alignment--notice-it-early"></a>
## Notice it early

Record the measured destination alignment, complete buffer before and after retry, original/replacement page callbacks and returned count independently. Vary alignment before treating one prior byte boundary as universal, and separate native-body timestamps from calls that wait for entry. This proposed review method follows the [32-case evidence](../../experiments/proto/archive/process-versions/mapping-copy-alignment/analysis.md).

<a id="px1-mapping-copy-alignment--related-lessons"></a>
## Related lessons

[Mapping retry copies](px1-mapping-retry-copy.md), [short-copy progress and padding](faulting-mapping-copies.md#px1-mapping-copy-short), [saved byte addresses](retry-byte-address-versus-field-migration.md), [last fault records](last-fault-field-is-not-first-retry.md), and [per-call staging](copy-in-staging.md).


<a id="px1-mapping-copy-double-fault"></a>
<a id="px1-mapping-copy-double-fault--one-copy-can-enter-two-separately-sleeping-callbacks"></a>
# One copy can enter two separately sleeping callbacks

An outstanding copy can enter a second sleeping fault after its first
callback returns. Each entered callback needs its own source-defined owner
reference; keeping that owner alive neither restores the removed virtual
mapping nor erases destination stores already made by the copy.

<a id="px1-mapping-copy-double-fault--what-happened"></a>
## What happened

On 2026-10-10, [commit `5ea07b22`](https://github.com/eunomia-bpf/ebpfos/commit/5ea07b229527656cd429c3a9b19430a0f4ab06a8)
published the following later-fault control and retained its execution data.
The [double-fault prototype](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/README.md)
ran 56 real KVM cases. Page one's fault pinned the original file, dropped
mmap's read lock and slept. Main removed that page and discarded page zero's
translation. After the first callback returned VM_FAULT_RETRY, native copy
recovery entered a new page-zero callback. That callback took its own file
pin, unlocked and slept. Main removed page zero alone or both remaining
mappings before its wake. Both callbacks resumed against the original reader
and page magic in every case.

When both remaining mappings were removed, the second pin was the reader
file's sole reference. There were no VMAs, yet the original endpoint remained
valid until that pin was put. With page two retained, its VMA supplied a
second file reference and the endpoint remained alive until final cleanup.
One completed callback does not end the containing copy or prevent later
original callback entries. Every separately entered wait needs the lifetime
reference its own source contract requires; an earlier callback's pin cannot
stand in for it.

<a id="px1-mapping-copy-double-fault--root-cause"></a>
## Root cause

The file pin protects the entered callback's owner, not the source virtual
address. Removing page zero during its sleep made recovery fail there too:
every copy returned `64 + destination offset` uncopied bytes, reporting
`prefix - offset` copied. First- and second-sleep destination snapshots were
identical. Ordinary 8-byte-prefix copies erased 56 already stored bytes with
zero padding; underscored copies retained 56 already stored bytes beyond
reported progress. Other guards were intact. An entry-level restart of this
copy must account for prior destination stores and reported progress, rather
than assume that a sleeping recovery callback has made no visible changes.
This is an obligation exposed by native behavior, not a tested restart design.

Both native callback entries had flags 2580, without USER or TRIED; initial
user prefaults had flags 2644. The new fault entry came from byte recovery
after the original word-copy fault. ERMS/FSRM were absent. No signals or
other copy paths were tested. Second-unmap bodies took 4.65–27.37 µs;
20.369390–21.126330-ms copy ioctls include two deliberate 10-ms waits.
All 56 objects, 168 pages, 168 VMA opens/closes and 112 explicit pins balanced.

The byte-recovery account is inferred from the recorded flags, counts and
bytes together with local source and host disassembly, without a guest
instruction/register trace. Both sleeping entries independently took and
released a pin; a completed-counter update precedes actual fput and return.

<a id="px1-mapping-copy-double-fault--options-and-trade-offs"></a>
## Options and trade-offs

Preserving both entered pins follows Linux's lifetime protocol and retains
the measured callbacks despite mapping removal; it costs the outstanding
references and waits. Using only the earlier pin would not cover the later
entry, and keeping a file alive does not make its former user address
readable. Preventing or rebinding future entries before retirement needs
the actual mapping, fault and exclusion protocol and additional runtime
effort; it was not implemented here. Restarting the copy must account for
prior stores and zero padding, rather than treat every sleeping callback as
an untouched entry. Stock bounds and reference checks establish their own
modeled facts, not a whole-operation drain or general code-lifetime proof.
These alternatives fit [design P4/P5/Safety](../../docs/design.md); the two deliberate
waits do not measure compiled switching overhead.

<a id="px1-mapping-copy-double-fault--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and object operations](../../docs/design.md) own continuing methods,
restart obligations and old-version retirement. Preserve each source wait's
owner protocol and distinguish reported copy progress from observed writes.
No compiler, runtime, verifier or retirement mechanism was added here.

Native writer/module owners kept code and allocation resident. Recorded
callback completion precedes fput/return and is not proof of machine-code
quiescence. No component switch or retirement was performed. The
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-double-fault/analysis.md)
cite `results/px1-mapping-copy-double-fault-20261010a/`; compressed raw is
retained, including both exact serial insertions joined only in the
extractor's parsing view. LS maintains the lesson index.

The native setup is Linux #63, GCC 13.3.0 and QEMU 8.2.2 in four-vCPU KVM.
The CSV has 56 rows, 298 columns and 90,300 bytes. Its source explanation,
retained serial recovery and native outcomes establish no compiled BPF result.

<a id="px1-mapping-copy-double-fault--notice-it-early"></a>
## Notice it early

Observe every separately entered callback, its own pin and remaining VMA
references across both sleeps. Capture blocked and completed destinations
before cleanup. Keep callback end counters separate from machine-code
quiescence, and mapping removal separate from owner release.

<a id="px1-mapping-copy-double-fault--related-lessons"></a>
## Related lessons

- [Recovery enters the original fault method again](faulting-mapping-copies.md#px1-mapping-copy-prefix-refault).
- [Retry can overwrite changed prefix bytes](faulting-mapping-copies.md#px1-mapping-copy-prefix-mutation).
- [Resident but unreadable mappings](faulting-mapping-copies.md#px1-mapping-copy-prefix-protection).
- [Native retry versus entry restart](px1-mapping-retry-copy.md).


<a id="px1-mapping-copy-prefix-mutation"></a>
<a id="px1-mapping-copy-prefix-mutation--native-retry-can-overwrite-earlier-stores-with-changed-source-prefix-bytes"></a>
# Native retry can overwrite earlier stores with changed source-prefix bytes

Bytes stored before a sleeping user-copy fault can be overwritten when native
recovery rereads a changed source prefix. Reported progress alone cannot
describe the continuation's mixture of earlier stores and later observations.

<a id="px1-mapping-copy-prefix-mutation--what-happened"></a>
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

<a id="px1-mapping-copy-prefix-mutation--root-cause"></a>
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

<a id="px1-mapping-copy-prefix-mutation--options-and-trade-offs"></a>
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
  behavior. It fits [P4/P5/P6](../../docs/design.md) only where Linux's source contract
  already permits that observation, not as a generic fault workaround.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/analysis.md)
records native Linux #63, GCC 13.3.0 and QEMU 8.2.2 with ERMS/FSRM absent.
Its 80–300 ns source-update intervals include instrumentation; full unmap and
copy calls include waits. They establish no performance advantage for a
restart design or latency bound. The exception-path explanation is supported
by source and host disassembly, without a guest instruction trace.

<a id="px1-mapping-copy-prefix-mutation--decision-and-rule-location"></a>
## Decision and rule location

Preserve earlier stores, later reads, copy padding and actual owners separately.
[The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-mutation/analysis.md)
owns this bounded native result; [design P4/P5/P6](../../docs/design.md) owns faithful
effects and switching. No component replacement, compiler lowering or stock
admission was implemented by this experiment.

<a id="px1-mapping-copy-prefix-mutation--notice-it-early"></a>
## Notice it early

Change the retained prefix while the copy sleeps, verify the completed source
change and snapshot the destination before wake and after recovery. Include
aligned and unaligned controls and both padding APIs. Identical progress
counts cannot establish identical byte histories or interchangeable restart
points.

<a id="px1-mapping-copy-prefix-mutation--related-lessons"></a>
## Related lessons

[Surviving prefix and mapping owners](faulting-mapping-copies.md#px1-mapping-copy-surviving-prefix),
[short-copy counts and actual stores](faulting-mapping-copies.md#px1-mapping-copy-short),
[store events versus final values](store-event-versus-final-value.md),
[retry byte addresses versus migration](retry-byte-address-versus-field-migration.md).


<a id="px1-mapping-copy-prefix-protection"></a>
<a id="px1-mapping-copy-prefix-protection--a-resident-but-unreadable-source-prefix-still-owns-its-original-methods"></a>
# A resident but unreadable source prefix still owns its original methods

A resident source page can be unreadable while its mapping still retains the
original file and methods. Revoking access changes native copy recovery;
it does not establish that those owners or their code have been retired.

<a id="px1-mapping-copy-prefix-protection--what-happened"></a>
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

<a id="px1-mapping-copy-prefix-protection--root-cause"></a>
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

<a id="px1-mapping-copy-prefix-protection--options-and-trade-offs"></a>
## Options and trade-offs

- Treat residency as read permission. This is cheap to test but contradicted
  by every protected unaligned case: the native byte tail cannot finish its
  earlier prefix. Stock bounds or a live allocation likewise do not establish
  the source access policy.
- Treat PROT_NONE as owner removal. It blocks future reads but leaves both
  VMAs, their methods and original file references live. This cannot authorize
  code reclamation under [P4/P5](../../docs/design.md).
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

<a id="px1-mapping-copy-prefix-protection--decision-and-rule-location"></a>
## Decision and rule location

[The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-prefix-protection/analysis.md)
owns the bounded native result; [design P4/P5/P6](../../docs/design.md) owns faithful
waits, ownership and switching. Preserve permission, residency, partial-copy
state and file owners separately. No compiler rule, BPF admission, component
replacement or code-retirement proof was added.

<a id="px1-mapping-copy-prefix-protection--notice-it-early"></a>
## Notice it early

Compare an unreadable resident page with a removed page and record both copy
APIs' complete destinations and remaining counts. Inspect VMA permissions,
residency and every file pin through permission restoration and final cleanup.
Equal short-copy counts can accompany different ownership states; zero future
fault callbacks does not establish that original close methods lost owners.

<a id="px1-mapping-copy-prefix-protection--related-lessons"></a>
## Related lessons

[Surviving copy prefix](faulting-mapping-copies.md#px1-mapping-copy-surviving-prefix),
[short-copy effects](faulting-mapping-copies.md#px1-mapping-copy-short),
[changed source bytes during retry](faulting-mapping-copies.md#px1-mapping-copy-prefix-mutation),
[mapping splits retain owners](px1-mapping-split-owners.md).


<a id="px1-mapping-copy-prefix-refault"></a>
<a id="px1-mapping-copy-prefix-refault--copy-recovery-can-enter-the-original-fault-method-after-its-sleeping-callback-ends"></a>
# Copy recovery can enter the original fault method after its sleeping callback ends

Finishing one fault callback does not prevent another entry through a
surviving mapping. Equal final copy bytes and remaining counts concealed
that distinction; residency and callback observations had to be captured
before verification reads added their own faults.

<a id="px1-mapping-copy-prefix-refault--what-happened"></a>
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

<a id="px1-mapping-copy-prefix-refault--root-cause"></a>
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

<a id="px1-mapping-copy-prefix-refault--options-and-trade-offs"></a>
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
[design P4/P5 and Safety](../../docs/design.md); the native wait/advice timings
measure no compiled switching performance.

<a id="px1-mapping-copy-prefix-refault--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and object-bound views](../../docs/design.md) own continued method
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
view; this workstream ran no guest or instruction-level experiment.

<a id="px1-mapping-copy-prefix-refault--notice-it-early"></a>
## Notice it early

Record residency and per-page callback counts after operation completion
but before checking source bytes. Distinguish faults caused by the original
recovery from faults introduced by the observer, and track surviving VMA,
file and explicit-pin owners separately from callback-return events.

<a id="px1-mapping-copy-prefix-refault--related-lessons"></a>
## Related lessons

- [Surviving prefixes and original methods](faulting-mapping-copies.md#px1-mapping-copy-surviving-prefix).
- [Resident but unreadable prefixes](faulting-mapping-copies.md#px1-mapping-copy-prefix-protection).
- [Retry can reread changed prefix bytes](faulting-mapping-copies.md#px1-mapping-copy-prefix-mutation).
- [Mapping retry and the original callback](px1-mapping-retry-fault.md).


<a id="px1-mapping-copy-second-rebind"></a>
<a id="px1-mapping-copy-second-rebind--a-second-fault-retry-can-use-a-new-mapping-while-its-callback-keeps-the-old-owner"></a>
# A second fault retry can use a new mapping while its callback keeps the old owner

A sleeping fault callback's file pin can preserve its original owner while
later address retry reads bytes from a replacement mapping. Treating either
the pin or returned copy progress as a snapshot of one owner loses Linux's
observable stores and lookup behavior. [Native control](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md).

<a id="px1-mapping-copy-second-rebind--what-happened"></a>
## What happened

On 2026-10-10, [485fe36f](https://github.com/eunomia-bpf/ebpfos/commit/485fe36febac1e156be4ca267d5efc29ac9bb7f7)
published the two-sleep rebinding control below.

The [second-rebind prototype](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md)
ran 56 real KVM cases. Original page-one and later page-zero recovery
callbacks each pinned their file, dropped mmap's read lock and slept. During
the second sleep the client removed both remaining original mappings and
replaced just page zero with a new file and different layout. Page one
remained a hole. The second callback's original pin was its reader file's
sole reference. Both entered callbacks nevertheless resumed against their
original reader and page magic in every case.

Later address retry used the replacement. Every final prefix contained
`prefix - destination offset` original bytes followed by `offset` replacement
bytes; the native copy returned 64 uncopied bytes. Of 224 prefix bytes read
from replacements, 112 overwrote original bytes already stored before the
sleeps and 112 filled previously untouched sentinels. All blocked snapshots
were identical until the second release. Ordinary copies padded 64 zeroes;
underscored copies retained 64 sentinels. Outside-range guards were intact.

Nonresident replacements caused 28 new-layout native fault entries with
flags 2612, including TRIED. Original sleeping entries had flags 2580 without
TRIED. Prefaulted replacements instead had 28 earlier user faults with flags
2644, and no later native callback; both modes produced identical copy bytes.
Fault flags describe the current fault context, not the owner or component
version. A normal replacement fault method must handle the valid retry
context; the fixture's sleeping-only preconditions do not apply to it.
Verification reads added no faults.

All 112 objects, 336 pages, 224 VMA opens/closes and 112 explicit pins
balanced. Replacement mmap syscalls took 2.94–93.12 µs. Bulk-copy ioctls
took 20.334040–23.071410 ms, including two deliberate 10-ms waits. Timing
outliers and clocksource/TSC notices remain in the evidence. ERMS/FSRM were
absent; other CPU copy paths and signals were untested.

Native writers and module references retained code/data. The callback end
markers precede fput/return and are not code-quiescence proofs. No component
switch, per-process kernel or BTF migration ran. The
[analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md)
cite `results/px1-mapping-copy-second-rebind-20261010a/`; compressed raw is
retained, including six exact serial insertions joined only in the extractor's
parsing view. LS maintains the lesson index.

<a id="px1-mapping-copy-second-rebind--root-cause"></a>
## Root cause

A file pin keeps an entered callback's owner valid; it does not freeze the
user buffer's virtual address binding. The new mapping neither retained nor
migrated the old owner. The measured owners, flags and complete buffers
establish the mixed prefix; attributing the byte-tail path to particular
instructions is inferred from Linux source and host disassembly, without
a guest instruction trace. [Source explanation and limits](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

<a id="px1-mapping-copy-second-rebind--options-and-trade-offs"></a>
## Options and trade-offs

Preserving the original pin keeps the entered method safe and permits Linux's
current-address retry, at retained-owner and continuation-state cost. It
does not determine subsequent bytes. Pinning or copying the entire user
buffer would simplify one-owner reasoning but change this observed unstable
buffer behavior and add work. Selecting methods from a task view after the
wait would also lose the entered file's actual owner. Replaying the whole
copy from the start could repeat already visible stores. [Measured snapshots](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md),
[design P4/P5/P7](../../docs/design.md).

An entry-level compiled restart must preserve prior stores, partial progress,
the entered owner and legal current-address lookup across both waits. That
requires compiler/runtime analysis and may retain old resources, while
source effects and context rules still need static admission. It remains
an obligation: native module references kept code resident here, no BPF
was loaded, and the two intentional 10-ms waits are not switching overhead.
Cold/prefaulted replacement paths show why equal output bytes do not imply
equal callback histories. [Analysis and 56-row CSV](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

<a id="px1-mapping-copy-second-rebind--decision-and-rule-location"></a>
## Decision and rule location

No compiled switching rule was implemented. [Design Safety and per-process
object operations](../design.md) owns original-call epochs, waits and owner
binding; [user-copy idiom](../history/idioms/user-copies.md) owns source progress and
stores. The [prototype](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/README.md)
retains the measured native obligation without claiming migration, retirement
or stock admission. [Implementation order](../../docs/implementation.md) keeps
switching work deferred behind the core.

<a id="px1-mapping-copy-second-rebind--notice-it-early"></a>
## Notice it early

Track each entered owner/pin and each later address lookup independently.
Capture destination snapshots before both releases and after rebinding,
not only final counts. Compare cold and prefaulted replacements, pin balance,
TRIED/USER context and actual callback-return boundaries. Preserve exact
serial repairs in a parsing view beside original raw and retain timing
outliers; neither end counters nor elapsed sleep prove code quiescence.
[Observed extraction and checks](../../experiments/proto/archive/process-versions/mapping-copy-second-rebind/analysis.md).

<a id="px1-mapping-copy-second-rebind--related-lessons"></a>
## Related lessons

[Two independent fault pins](faulting-mapping-copies.md#px1-mapping-copy-double-fault), [prefix refault](faulting-mapping-copies.md#px1-mapping-copy-prefix-refault),
[address retry versus migration](retry-byte-address-versus-field-migration.md), [stored events versus final values](store-event-versus-final-value.md).


<a id="px1-mapping-copy-short"></a>
<a id="px1-mapping-copy-short--short-copy-progress-can-differ-from-bytes-already-stored"></a>
# Short-copy progress can differ from bytes already stored

A native short-copy count does not fully describe destination history under concurrent unmap and retry. Earlier stores can survive beyond the reported progress, or the ordinary copy API can erase them through zero padding. The [short-copy analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) requires actual bytes, returned progress and padding policy to remain separate when reasoning about restart or rollback.

<a id="px1-mapping-copy-short--what-happened"></a>
## What happened

On 2026-10-10, [6c133619](https://github.com/eunomia-bpf/ebpfos/commit/6c133619ed4c3cb4eedd7ef5390084a587cdf3c7) published the following native KVM control.

Learned in PX1's [mapping-copy-short prototype](../../experiments/proto/archive/process-versions/mapping-copy-short/README.md).
The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) cites
`results/px1-mapping-copy-short-20261010a/` and an adjacent 32-row,
31,574-byte CSV with complete blocked/final destination bytes. This is native
Linux behavior, not a compiler fix or BPF admission result.

In 32 KVM cases an original page-one fault pinned its file, dropped mmap's
read lock and slept. Main removed the whole source mapping, recorded the
blocked destination and installed no replacement. After the callback returned
VM_FAULT_RETRY, both copy_from_user and __copy_from_user returned short counts.
For destination offset d modulo eight and original prefix p=8 or 32, both
reported 64+d uncopied bytes and p−d bytes of progress.

All p=8 blocked buffers already held eight original bytes. copy_from_user
retained p−d and zeroed the rest, overwriting d earlier original stores in
unaligned cases. __copy_from_user left the buffer unchanged, retaining all
eight original bytes even when its reported progress was only one through
seven. Seven cases retained 28 total bytes beyond reported progress. With
p=32, the blocked buffer held 32−d original bytes; ordinary copies zeroed the
untouched remainder and underscored copies left it sentinel. All outside-
range guards stayed intact, and 32 objects, 96 pages and 32 pins were released.

The generic raw-copy header comment describes an unmodified tail after its
returned prefix. This whole-source-unmap race on the existing native image
records earlier original writes surviving in that region for underscored
copies; preserve the measured discrepancy rather than filling expected
bytes from the comment. These are bounded observations, not a universal
API guarantee or a diagnosis that every kernel needs a change.

The [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md) identifies native Linux 7.1.8 #63, GCC/g++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2, four requested vCPUs and 512 MiB. Three exact serial interruptions are repaired only in a parsing view, with raw preserved. The longest full UNMAP ioctl, 84.008710 ms, includes callback-entry waiting; the actual native unmap body spans 6.46–345.88 µs. Repeated `run_*` columns describe one unload summary. These are instrumented native observations, not API cost comparisons or compiler execution.

<a id="px1-mapping-copy-short--root-cause"></a>
## Root cause

Guest ERMS/FSRM features were absent. The native word-copy path's initial
store and destination realignment can overlap earlier stores; a later fault
can report a remaining count that includes already touched destination bytes.
Ordinary copy padding uses that count and can erase them. This explanation
is supported by source/disassembly and byte observations, not a trace of
faulting registers or a rule for other CPUs and lengths.

<a id="px1-mapping-copy-short--options-and-trade-offs"></a>
## Options and trade-offs

- **Infer destination bytes from the returned prefix count:** cheap, but misses the 28 bytes retained beyond reported progress across seven underscored-copy cases. The [CSV](../../experiments/proto/archive/process-versions/mapping-copy-short/measurements.csv) rejects that oracle for this race.
- **Normalize both APIs to one error and buffer policy:** simpler interface, but discards uncopied-byte counts and the observable zero-padding difference. It changes the Linux operation; stock acceptance or a matching ioctl return cannot justify it under [design P4](../../docs/design.md#required-properties).
- **Retain source API, returned count and complete destination state:** preserves the measured behavior and gives restart/rollback analysis the necessary observations. It costs detailed evidence and compiler/state reasoning; the prototype establishes neither generic admission nor execution speed. Whole-copy replay or rollback still needs its own semantics argument, as [design safety](../../docs/design.md#safety) requires.

<a id="px1-mapping-copy-short--decision-and-rule-location"></a>
## Decision and rule location

For component waits, restart and rollback, preserve bytes, returned progress
and zero-padding policy as separate state. Neither an EFAULT conversion nor
an assumed immutable stored prefix captures these outcomes. A fixture ioctl
returning zero only confirms collection here; every studied native copy was
short. File pins kept the entered callback available but did not preserve
its mapping. Native writers independently retained code/data; actual code
retirement and entry-level replay were not tested.

The source padding policies remain in Linux's uaccess implementation, inspected by the [analysis](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md); [design.md](../../docs/design.md#what-is-proven-and-how) owns faithful lowering, and [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution evidence. No product rewrite or universal API correction follows from this bounded discrepancy.

<a id="px1-mapping-copy-short--notice-it-early"></a>
## Notice it early

Keep a pre-call sentinel, a blocked snapshot and a final full buffer alongside the native returned count. Distinguish the fixture ioctl's collection success from the studied copy result, and test both padding policies under the same unmap protocol. These proposed checks follow the [actual matrix](../../experiments/proto/archive/process-versions/mapping-copy-short/analysis.md), not a promise about arbitrary concurrent copies.

<a id="px1-mapping-copy-short--related-lessons"></a>
## Related lessons

[Destination alignment](faulting-mapping-copies.md#px1-mapping-copy-alignment), [retry copies](px1-mapping-retry-copy.md), [user-copy partial prefixes](user-copy-partial-prefix.md), [nofault prefix erasure](kernel-nofault-copy-prefix.md), and [whole-entry replay](px1-entry-restart-partial-effects.md).


<a id="px1-mapping-copy-surviving-prefix"></a>
<a id="px1-mapping-copy-surviving-prefix--native-copy-recovery-can-finish-a-retained-source-prefix-after-a-retry"></a>
# Native copy recovery can finish a retained source prefix after a retry

The previous whole-source-unmap experiment left native short copies with
an alignment-dependent remainder and, in some underscored copies, stores
past reported progress. Removing only the faulting page separates loss of
that page from loss of earlier bytes and surviving file owners: native recovery
can still finish the earlier prefix, and callback return can leave the original
file alive through retained mappings.

<a id="px1-mapping-copy-surviving-prefix--what-happened"></a>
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

<a id="px1-mapping-copy-surviving-prefix--root-cause"></a>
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

<a id="px1-mapping-copy-surviving-prefix--options-and-trade-offs"></a>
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
  [P4/P5/P6](../../docs/design.md). Component ownership does not erase in-flight effects
  or grant verifier permission to access expired data.

<a id="px1-mapping-copy-surviving-prefix--decision-and-rule-location"></a>
## Decision and rule location

Preserve bytes, returned progress, padding policy and mapping owners as separate
observations. [The prototype analysis](../../experiments/proto/archive/process-versions/mapping-copy-surviving-prefix/analysis.md)
owns the bounded native result; [design P4/P5/P6](../../docs/design.md) owns lifetime and
replacement requirements. No component switch, code-reclamation proof or
product compiler rule follows from these immutable-page fixtures.

<a id="px1-mapping-copy-surviving-prefix--notice-it-early"></a>
## Notice it early

Keep the original prefix mapped in a fault/retry control and snapshot blocked
and final destinations. Compare whole versus partial removal and both copy
APIs; record every surviving VMA and file pin through final cleanup. A missing
faulting page does not establish the end of earlier-page reads, and identical
bytes do not establish an absence of repeated stores.

<a id="px1-mapping-copy-surviving-prefix--related-lessons"></a>
## Related lessons

[Short-copy counts and actual stores](faulting-mapping-copies.md#px1-mapping-copy-short),
[alignment-dependent recovery](faulting-mapping-copies.md#px1-mapping-copy-alignment),
[mapping splits retain owners](px1-mapping-split-owners.md),
[deferred destruction](deferred-bpf-object-destruction.md).


<a id="px1-mapping-copy-third-fault"></a>
<a id="px1-mapping-copy-third-fault--tried-permits-another-wait-and-another-mapping-owner"></a>
# TRIED permits another wait and another mapping owner

An entered fault retains its file owner while a retry looks up the address
again. With ALLOW_RETRY still set, TRIED does not forbid another legal wait
or force the next lookup to use the same mapping.

<a id="px1-mapping-copy-third-fault--what-happened"></a>
## What happened

On 2026-10-10, [9d942b06](https://github.com/eunomia-bpf/ebpfos/commit/9d942b06df8a223461e0ae63165de6c8d7c44bed)
published the bounded native control and its adjacent CSV.

The [third-fault prototype](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/README.md)
ran 56 real KVM cases. After original page-one and page-zero callbacks slept
and returned RETRY, the replacement page-zero fault entered with TRIED set.
It took its own file pin, dropped mmap's read lock and slept too. Main removed
that mapping and either left a hole or bound a third owner. All third
callbacks resumed against their original replacement file and layout with
zero VMAs and their pin as the sole file reference.

<a id="px1-mapping-copy-third-fault--root-cause"></a>
## Root cause

TRIED was set in both the third sleeping entry and final owner's ordinary
entry. It is a legal repeated-retry context when ALLOW_RETRY remains set,
as Linux's own flag contract states. It does not mean another owner cannot
be entered, or that a further finite wait is forbidden. The native fixture
retains the mmap lock preconditions; signals and arbitrary retry chains were
not tested. No kernel or verifier rule changed.

The entered owner and current address mapping are separate. Keeping the
former alive does not freeze the latter or the user buffer. The source
lookup/flag explanation matches the observed owner and destination snapshots;
there was no guest instruction trace. [Analysis](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md).

Hole copies returned `64 + offset` uncopied bytes. Rebound copies returned
64 and finished the prefix with 112 bytes from the third owner: 56 overwrote
stored first-owner bytes and 56 filled sentinels. The middle owner contributed
none. All four blocked snapshots matched. Ordinary hole cases erased 28
stored bytes; underscored hole cases retained 28 beyond reported progress.
All 140 objects, 420 pages, 252 VMA opens/closes and 168 explicit pins balanced.
Third-unmap bodies took 4.55–26.44 µs; three deliberate 10-ms timers account
for most of the copy time of 30.443760–32.302810 ms. ERMS/FSRM were absent.

<a id="px1-mapping-copy-third-fault--options-and-trade-offs"></a>
## Options and trade-offs

Refusing every TRIED callback is a simple shortcut but loses this legal Linux
continuation. Treating all retries as the original owner avoids lookup work
but can use stale mapping/layout facts. Pinning the entered file and performing
normal address lookup preserves the measured behavior, with lifetime tracking
and potentially repeated waits. The compiled runtime must retain the source
retry/lock contract under [design Components](../../docs/design.md); these bounded
native waits establish neither stock admission nor eBPF runtime performance.

<a id="px1-mapping-copy-third-fault--decision-and-rule-location"></a>
## Decision and rule location

The Linux flag/lookup rules remain in native source. The runtime's ownership
and quiescence obligations live in [design Components](../../docs/design.md), tracked
by [implementation.md](../../docs/implementation.md). The
[native fixture](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/probe.c)
is diagnostic, not product dispatch.

The [analysis and adjacent CSV](../../experiments/proto/archive/process-versions/mapping-copy-third-fault/analysis.md)
cite `results/px1-mapping-copy-third-fault-20261010a/`. Compressed raw is
retained. No BPF admission, layout migration or per-process kernel was tested.
LS maintains the lesson index.

<a id="px1-mapping-copy-third-fault--notice-it-early"></a>
## Notice it early

Observe entered file identity, VMA edges, pins and the next address lookup
independently. Read the flag contract before classifying a retry as illegal.
Retain full destination buffers and returned copy counts; progress and effects
are different facts on this path. Endpoint markers are not code quiescence.

<a id="px1-mapping-copy-third-fault--related-lessons"></a>
## Related lessons

[Final fput can leave release pending](final-fput-release-pending.md),
[release-created work](px1-deferred-release-work.md),
[duplicate output labels](case-input-snapshot-name-collision.md#duplicate-case-output-label),
[copy prefix effects](kernel-nofault-copy-prefix.md).


<!-- End of merged records. -->
