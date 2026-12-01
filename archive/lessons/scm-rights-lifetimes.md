# Scm rights lifetimes

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="px1-scm-rights-cycle-collection"></a>
<a id="px1-scm-rights-cycle-collection--losing-the-last-external-descriptor-need-not-schedule-cycle-collection"></a>
# Losing the last external descriptor need not schedule cycle collection

Removing the last external descriptor does not necessarily schedule collection
of socket files retained by their own queued ownership cycle. A retirement
protocol that waits for reference counts alone can keep unreachable effects
alive; declaring them released at last close can retire code too early.
[Native collection analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

<a id="px1-scm-rights-cycle-collection--what-happened"></a>
## What happened

On 2026-10-10 [d5b5908c](https://github.com/eunomia-bpf/ebpfos/commit/d5b5908c4ac0d95d4b61ed3ddfb29468f91f25e2)
published the [cycle-collection prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and one reader file. A native return probe observed the collector.

Collection with one external receiver descriptor retained both readers.
After that descriptor closed, all 16 quiet controls kept both readers for
30.012–30.576 ms, with no collector return during the interval. Creating and
closing an unrelated empty Unix socket pair then requested collection. All
32 cases observed both reader releases within 1.282–5.034 ms of request start;
all 64 objects were freed with clean release snapshots.

The actual native image is four-vCPU/512-MiB #63 Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC/G++ 13.3.0, QEMU 8.2.2 KVM.
Sixty-nine collector calls enter/return with no missed probe instances;
one collection interval includes two returns, so last-body duration differs
from the body sum. Instrumented elapsed time includes preemption/scheduling,
and request-to-release observation includes the trigger and polling. Raw
`results/px1-scm-rights-cycle-collection-20261010b/` retains compressed bytes.
The preceding run a is only a failed host build (`-Werror=unused-function`),
with its own [diagnostic CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/build-diagnostic.csv).
No execution is attributed to that attempt. [Full analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

<a id="px1-scm-rights-cycle-collection--root-cause"></a>
## Root cause

The trap is assuming the last descriptor close promptly destroys a cycle's
queued effects. Socket files still held by queued messages do not reach final
socket release at that close. `unix_release_sock` requests collection on
actual release; `unix_schedule_gc` also has graph-state and preparation
threshold conditions. The ledger must account for scheduling collection of
unreachable cyclic owners, not only tracking their reference counts.

Breaking the cycle and completing final file releases are also distinct.
Linux `fput` may defer final release to task or delayed work. Retirement needs
the actual release completion. This experiment measured collector body time
separately from the larger request-to-release observation interval; it did
not instrument the delayed-release worker or assign each timing gap a cause.

This instrumented native diagnostic executes no eBPF or replacement. Writers
and control also retain native code. The quiet observation establishes a
bounded delay, not a permanent leak or an uninstrumented timing guarantee.
[Analysis, failed-build diagnostic and retained raw paths](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

Inference: external reachability, collector scheduling, cycle breaking and
final file release were collapsed into one retirement event. The source
paths and measured quiet controls distinguish them; the experiment does not
identify every scheduling trigger or attribute individual delays to deferred
`fput`. Reader presence observes endpoint release while companion writers
still retain the allocation. [Source/measurement boundaries](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

<a id="px1-scm-rights-cycle-collection--options-and-trade-offs"></a>
## Options and trade-offs

Reference counting is cheap and preserves ordinary Linux ownership, but it
does not reclaim these cycles by itself. Forcing release at last external close
changes reachable-object semantics and can break callback lifetime. Compiling
Linux's existing reachability collector and its scheduling/release paths costs
more closure and context work, preserves Linux semantics, and fits [Design
P2–P5](../design.md). A new eager collector would need its own equivalence,
concurrency and stock-verifier argument; this bounded control does not justify
it. Waiting forever avoids early retirement but leaks retained code/state.
The native probe adds timing cost and is diagnostic instrumentation, not a
runtime native dependency. No stock admission, ledger overhead or general
collection latency was measured. [Native scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md).

<a id="px1-scm-rights-cycle-collection--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns effect reversal and retirement after actual
completion; [the effect-ledger catalog](../history/idioms/effect-ledger-catalog.md) and
[reference-count idiom](../history/idioms/reference-counts.md) keep ownership/lifetime
obligations. This prototype adds a scheduling witness, not a new collector
policy or admission rule. A collector return counter alone is not proof that
all native frames have left; unload tears down the probe instances separately.
[Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

<a id="px1-scm-rights-cycle-collection--notice-it-early"></a>
## Notice it early

Construct a rooted socket cycle, collect while one external root survives,
then distinguish quiet last-close observation from an explicit ordinary
collection trigger. Observe reader release separately from collector returns
and body timing. Keep bounded holds, instrumentation and omitted operations
explicit. [Thirty-two observed cases](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/measurements.csv).

<a id="px1-scm-rights-cycle-collection--related-lessons"></a>
## Related lessons

[Nested receiver ownership](scm-rights-lifetimes.md#px1-scm-rights-nested-receiver),
[queued-file ownership](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[reader exit and final release](px1-pipe-reader-exit.md),
[finite switching models](switching-proof-scope.md).


<a id="px1-scm-rights-cycle-inherited-mapping"></a>
<a id="px1-scm-rights-cycle-inherited-mapping--parent-prefault-and-unmap-do-not-retire-an-inherited-mappings-methods"></a>
# Parent prefault and unmap do not retire an inherited mapping's methods

Fork can inherit a VMA's file ownership and operations without copying its page translation. Unmapping the parent or prefaulting its page therefore does not remove the child's future original fault/close callbacks. A retirement argument confined to the creating task misses that retained user. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

<a id="px1-scm-rights-cycle-inherited-mapping--what-happened"></a>
## What happened

On 2026-10-10 [b2d1d534](https://github.com/eunomia-bpf/ebpfos/commit/b2d1d5346418e9a6b5c935663c634eded462fd0d), the [prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/README.md) forked after closing every source reader and Unix socket descriptor. Its child closed inherited control/writer descriptors, retaining the reader only through the inherited mapping. Collection released the unmapped peer. Parent unmap removed one of two VMA holders, leaving the reader present and the child able to invoke original fault/close methods. All 32 cases passed; child unmap allowed final reader release with zero mapping holders, and all 64 allocations were freed. [32-row CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/measurements.csv).

Four-vCPU/512-MiB KVM ran dirty Linux `7.1.8-00269-gb809cfaaf37b` #63, native C module/static C++17 client, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. There was no kernel source change, BPF load or replacement. Thirty-two parent mappings and thirty-two inherited mappings gave 64 open/close callbacks; 16 parent prefaults plus 32 child faults gave 48 faults. Every child's first access invoked its original fault method, including all 16 prefaulted-parent cases. [Analysis and actual identity](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

Parent unmap took 11.230–20.780 µs; the untouched child retained its reader for another 30.137–33.982 ms before access. First fault/layout validation took 9.410–17.700 µs. After an ordered shared-page update all 1,024 payload bytes and both layout fields matched. Child unmap took 26.690–141.360 µs. These are instrumented observations, not guaranteed bounds or isolated method costs. Raw `results/px1-scm-rights-cycle-inherited-mapping-20261010a/` remains compressed and retained; the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md) records outliers and intact rows without parsing repair.

<a id="px1-scm-rights-cycle-inherited-mapping--root-cause"></a>
## Root cause

[dup_mmap](../../kernel/mm/mmap.c) duplicates VMA operations and a file reference. [vma_needs_copy](../../kernel/mm/memory.c) can skip page-table copies for this shared read-only file mapping, which has neither an `anon_vma` nor `VM_COPY_ON_FORK`. The child therefore inherits mapping ownership while a later fault reconstructs its translation. [remove_vma](../../kernel/mm/vma.c) closes each VMA before putting its file; parent unmap removes only one owner. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

Inference: treating prefault or creator unmap as retirement confuses translation state with retained operations and file ownership. Control/writer descriptors in the parent independently pin native code; callback counters decrement before C return and prove no general frame quiescence. Pipe-ordered updates are not concurrent snapshots or migration. This tests neither arbitrary fork mapping behavior, exec, VMA splitting, writable/private mappings nor actual compiled-code retirement. [Limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

<a id="px1-scm-rights-cycle-inherited-mapping--options-and-trade-offs"></a>
## Options and trade-offs

Tracking only the creating task is simple but misses transferred ownership and future calls. Following file/VMA inheritance costs source ownership/effect analysis and preserves the original method, layout and shared page. Prefaulting saves a parent's later fault here but does not remove a child's callback obligation; eagerly copying translations would change the source policy and still not retire close hooks. Migrating live mappings requires compatible layouts, synchronized page/fault state and all surviving users in the epoch. Those costs and verifier obligations remain unmeasured. The compiled-runtime design must preserve Linux inheritance and enforce function/type safety without charging ordinary calls a diagnostic counter. [Design Safety and per-process kernels](../../docs/design.md), [bounded control](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md).

<a id="px1-scm-rights-cycle-inherited-mapping--decision-and-rule-location"></a>
## Decision and rule location

Follow inherited mappings, files and future entries beyond the creating task. [Design Safety, type versions and object-bound views](../../docs/design.md) owns the obligation; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns the native-versus-compiled evidence boundary. Parent unmap and queue collection do not rebind child operations. Full compiled ownership/migration remains open; the fixture adds no native coexistence route.

<a id="px1-scm-rights-cycle-inherited-mapping--notice-it-early"></a>
## Notice it early

Fork after closing source descriptors, make the child close unrelated inherited pins, and delay its first access until after parent unmap. Include a prefaulted parent and inspect VMA holders, actual fault-view identity and final release together. Keep page-translation state, object presence and departed frames distinct, as the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-inherited-mapping/analysis.md) does.

<a id="px1-scm-rights-cycle-inherited-mapping--related-lessons"></a>
## Related lessons

[Mapped reader](scm-rights-lifetimes.md#px1-scm-rights-cycle-mapped-reader), [retained reader](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader), [pipe owner across exec](px1-pipe-reader-exec.md), [read-only aliases remain mutable](read-only-alias-not-immutable.md), [switching proof scope](switching-proof-scope.md).


<a id="px1-scm-rights-cycle-mapped-reader"></a>
<a id="px1-scm-rights-cycle-mapped-reader--a-mapping-retains-future-methods-after-file-descriptors-disappear"></a>
# A mapping retains future methods after file descriptors disappear

A retained mapping owns a file and its future fault/close methods even when no descriptor or ordinary read remains. Looking only for entered calls or queued owners can miss code that will run later. Untouched pages expose that dependency; keeping a prefaulted page readable alone would not. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

<a id="px1-scm-rights-cycle-mapped-reader--what-happened"></a>
## What happened

On 2026-10-10 [e05343a4](https://github.com/eunomia-bpf/ebpfos/commit/e05343a422deaa4947dc4372287d2c44c5be039a) published the [prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/README.md) and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/measurements.csv). One native reader had a shared, read-only mapping before all reader descriptors and external socket roots closed. Four-vCPU/512-MiB KVM ran dirty Linux `7.1.8-00269-gb809cfaaf37b` #63, native C module/static C++17 client, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. There was no kernel source change, BPF load or replacement. [Complete analysis and identity](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

Collection released the unmapped peer within 1.409–12.734 ms of request start while the mapped reader remained present. All 16 untouched mappings invoked original ring/linear fault methods afterwards under the opposite task creation selector; the 16 prefaulted controls needed no second fault. All 1,024 updated payload bytes, original magic and view fields matched. A 30.095–34.480 ms hold preserved them. Unmap took 29.200–133.700 µs, closing the VMA before clean final reader release; all 64 objects were freed. These instrumented times include scheduling and syscalls, rather than guaranteed bounds or isolated method costs. Raw: `results/px1-scm-rights-cycle-mapped-reader-20261010a/`, compressed and retained. The [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md) records all outliers, a pre-module watchdog diagnostic and intact rows without parsing repair.

<a id="px1-scm-rights-cycle-mapped-reader--root-cause"></a>
## Root cause

The VMA owns a referenced file and retains its operations; descriptor and queue removal do not remove it. The source attaches the file at mapping creation, invokes the retained fault method at first access, and closes the VMA before putting the file on removal. The collector traces socket edges; the non-socket mapping does not root that socket cycle. These are separate ownership graphs, not a collector failure. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md), [mm/vma.c](../../kernel/mm/vma.c), [mm/memory.c](../../kernel/mm/memory.c), [net/unix/garbage.c](../../kernel/net/unix/garbage.c).

The application mapping is read-only but observes kernel-writer updates; permission does not imply immutable bytes. No concurrent snapshot, migration or replacement is tested. Native controls/writers independently pin module code; VMA counters decrement before callback return and establish no general frame quiescence. [Analysis and limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

<a id="px1-scm-rights-cycle-mapped-reader--options-and-trade-offs"></a>
## Options and trade-offs

Waiting only for descriptors and read-body quiescence is cheap but misses future VMA callbacks. Following source mapping/file ownership costs type and effect analysis and preserves original methods and layout until their final use. Prefaulting is a diagnostic contrast, not a lifetime proof. Rebasing an existing VMA to replacement methods would require compatible live layout, page ownership and synchronized fault/close behavior; this test proves none of those. The design's ordinary calls pay no counter for switching, while retirement needs full ownership and grace-period reasoning. This native fixture supplies no verifier result or measured cost for a compiled runtime. [Design Safety and per-process objects](../../docs/design.md), [control limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md).

<a id="px1-scm-rights-cycle-mapped-reader--decision-and-rule-location"></a>
## Decision and rule location

Effect ownership must include retained mapping hooks and their data. Removing queued references neither removes the VMA nor rebinds its methods. [Design Safety, type versions and per-process objects](../../docs/design.md) owns that obligation; [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps native diagnostic results separate from compiled execution. This identifies a passive owner with no ordinary read-body entry, not a new native takeover route. Compiling and safely replacing the complete source closure remains open.

<a id="px1-scm-rights-cycle-mapped-reader--notice-it-early"></a>
## Notice it early

Audit VMA operations and their file references beside descriptors and entered calls. Pair untouched and prefaulted pages, remove queued/external owners, then require a later access to identify the original method before final unmap. Keep fault callbacks separate from ordinary reads and callback counters separate from frame quiescence, as the [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapped-reader/analysis.md) does.

<a id="px1-scm-rights-cycle-mapped-reader--related-lessons"></a>
## Related lessons

[Retained reader](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader), [several entered readers](scm-rights-lifetimes.md#px1-scm-rights-cycle-two-readers), [inherited mapping](scm-rights-lifetimes.md#px1-scm-rights-cycle-inherited-mapping), [read-only aliases remain mutable](read-only-alias-not-immutable.md), [switching proof scope](switching-proof-scope.md).


<a id="px1-scm-rights-cycle-mapping-exec"></a>
<a id="px1-scm-rights-cycle-mapping-exec--early-exec-errors-retain-an-inherited-mappings-future-methods"></a>
# Early exec errors retain an inherited mapping's future methods

An attempted exec is not evidence that old mapping effects disappeared. Successful address-space replacement and returned early errors have different ownership outcomes, even after reader descriptors and socket queues are gone. Retiring the old methods on the attempt would invalidate a surviving VMA's later fault or close. [Source and measured outcome matrix](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

<a id="px1-scm-rights-cycle-mapping-exec--what-happened"></a>
## What happened

On 2026-10-10 [7f4ad513](https://github.com/eunomia-bpf/ebpfos/commit/7f4ad51398bdc51e913287c9e557b130684fbaba) published 48 cases on native Linux `7.1.8-00269-gb809cfaaf37b-dirty #63`, four-vCPU/512-MiB KVM, QEMU 8.2.2, GCC/G++ 13.3.0 and GNU ld 2.42. A C module and static C++17 client instrument file/VMA ownership; this is no eBPF execution or replacement. [Identities and setup](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

The [native KVM prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/README.md)
removes all reader descriptors and queued owners, unmaps in the parent and
keeps a reader only through its child's inherited mapping. All 16 successful
exec cases release that last mapping and reader before the new program reports,
while the child stays alive. All 32 missing-path and invalid-format attempts
return ENOENT or ENOEXEC and retain one reader and VMA through a further
30.107–35.845 ms hold. Untouched failure cases invoke original fault methods
afterwards; prefaulted controls keep their translations without another fault.
All 1,024 updated payload bytes and both layout fields match.

<a id="px1-scm-rights-cycle-mapping-exec--root-cause"></a>
## Root cause

The trap is treating any exec attempt as removal of old mapping effects.
Successful exec replaces the address space independently of descriptor flags.
These early failures preserve mapping ownership and future callbacks even
when there is no reader descriptor. Existing file and mapping operations must
remain callable until their actual last owner disappears. An effect ledger
cannot infer that disappearance from an attempted exec or a changed task view.

[`exec_mmap` in `kernel/fs/exec.c`](../../kernel/fs/exec.c) puts the old address
space; [`mmput` in `kernel/kernel/fork.c`](../../kernel/kernel/fork.c) and
[`exit_mmap` in `kernel/mm/mmap.c`](../../kernel/mm/mmap.c) remove its VMAs.
[`remove_vma` in `kernel/mm/vma.c`](../../kernel/mm/vma.c) calls the retained
close hook before putting the file. The tested returned errors happen before
address-space replacement. Errors past `begin_new_exec`'s point of no return
are fatal and are outside this control; retention is not asserted for them.

<a id="px1-scm-rights-cycle-mapping-exec--options-and-trade-offs"></a>
## Options and trade-offs

Treating exec entry or a task-view change as retirement is cheap and loses Linux's retained-file semantics on returned errors. Waiting for actual removal of each VMA preserves original layout and callbacks, at the effort of following the source ownership graph; it adds no ordinary-call counter or native coexistence route. Globally draining every process would simplify lifetime reasoning but obstruct unrelated tasks and still needs callback/frame quiescence. Migrating a retained mapping could support replacement, but requires compatible page contents, fault/close operations and all live users in the type epoch; this control demonstrates none of those migration conditions. The measured syscall/IPC intervals price no replacement algorithm. [Design Safety and object-bound views](../../docs/design.md), [bounded source control](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md).

<a id="px1-scm-rights-cycle-mapping-exec--decision-and-rule-location"></a>
## Decision and rule location

Retain a mapping's original operations until its actual ownership ends; distinguish successful exec, returned early errors and fatal later errors. [Design Safety and per-process kernels](../../docs/design.md) owns effect removal, type epochs and object-selected methods; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful compilation and execution claims. This lesson records an obligation, not an implemented compiled effect ledger.

<a id="px1-scm-rights-cycle-mapping-exec--notice-it-early"></a>
## Notice it early

After closing descriptors and removing queued owners, inspect both the object and inherited VMAs before and after each exec outcome. Test untouched and prefaulted pages separately: zero new faults in a warm control does not mean methods can retire. The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md) retain these distinctions, original-view payload checks and unreached-step zero markers.

The [analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/analysis.md)
and [48-row CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-mapping-exec/measurements.csv)
cite compressed raw under `results/px1-scm-rights-cycle-mapping-exec-20261010a/`.
Successful cleanup is observed by the received new-image report,
0.687–9.643 ms after the parent trigger; this includes IPC and startup rather
than measuring isolated cleanup cost. Explicit failure-case unmap takes
15.310–111.670 µs. All 96 objects are freed. Parent control and writers
independently pin native module code. There is no eBPF replacement or frame
quiescence proof, and no guaranteed timing bound.

<a id="px1-scm-rights-cycle-mapping-exec--related-lessons"></a>
## Related lessons

[Inherited mapping ownership](scm-rights-lifetimes.md#px1-scm-rights-cycle-inherited-mapping), [mapped readers after collection](scm-rights-lifetimes.md#px1-scm-rights-cycle-mapped-reader), [mapping splits](px1-mapping-split-owners.md), [retained reader files](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader), [performance attribution](performance-attribution.md).


<a id="px1-scm-rights-cycle-retained-reader"></a>
<a id="px1-scm-rights-cycle-retained-reader--a-retained-non-socket-file-does-not-root-its-owning-socket-cycle"></a>
# A retained non-socket file does not root its owning socket cycle

A retained non-socket file protects itself without making the socket cycle
that holds it reachable. Treating ownership as a bidirectional relation
would either keep an unreachable cycle forever or release the independently
owned file too early. [Source and control](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

<a id="px1-scm-rights-cycle-retained-reader--what-happened"></a>
## What happened

On 2026-10-10 [600db9df](https://github.com/eunomia-bpf/ebpfos/commit/600db9df664e54b7466ebda156a657767c084cdd)
published the [retained-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and a native reader file. A duplicate of one reader remained open
after all external receiver descriptors closed.

Collection released the unretained reader within 1.214–2.328 ms of request
start, while the retained reader kept its original methods and returned all
1,024 checked bytes under the opposite task creation selector. A further
30.114–30.256 ms hold left that reader present. Its own final close released
it cleanly; all 64 objects were freed.

The four-vCPU/512-MiB guest is native #63 Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU
8.2.2 KVM. Raw `results/px1-scm-rights-cycle-retained-reader-20261010a/`
retains compressed output and 67 instrumented collector returns, with no
missed instances. Request-to-release includes trigger, scheduling and polling;
body elapsed time includes preemption. Repeated module totals are not summed.
[Complete analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

<a id="px1-scm-rights-cycle-retained-reader--root-cause"></a>
## Root cause

The trap is treating a retained leaf file as a root for every object that
holds it. The Unix collector's graph represents passed socket files and
tests their external references. A retained non-socket reader does not root
that graph. Discarding messages removes their references to the reader,
while its separately duplicated reference keeps the original reader and
methods alive. The effect ledger needs to account for both kinds of owners.

Every case also read a collector return counter before a subsequent
inspection still found the unretained reader present. Linux final file
release can be deferred separately from dropping queued references. An
observed collector return counter is therefore insufficient evidence that
all file-release callbacks have completed. The counter itself also does not
prove the entire native frame has departed. No delayed-release worker was
instrumented and individual timing gaps are not assigned a cause.

This instrumented native diagnostic executes no eBPF or component replacement.
Control and writers also pin native module code. The results are bounded
observations, not a general graph proof or uninstrumented timing guarantee.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

Inference: a leaf's independent reference was confused with an external root
for its owners. `unix_add_edges` skips non-socket files, while the duplicated
descriptor independently retains its original file. Reader presence reports
final endpoint release, not a reference count; socket allocations are not
counted here. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

<a id="px1-scm-rights-cycle-retained-reader--options-and-trade-offs"></a>
## Options and trade-offs

Keeping every owner alive for any retained leaf avoids early release but
adds leaks beyond Linux's graph semantics. Retiring the leaf with the cycle
changes its still-valid descriptor and original methods. Following the actual
directed ownership edges and independent file references adds compiler/runtime
analysis effort and preserves Linux behavior. The compiled collector and
release paths still need stock pointer/context proofs; this native witness
supplies none. [Design P3–P5 and object-bound views](../../docs/design.md) require
preserving the original object until its own users finish, without native
takeover. Instrumented syscall/hold times are neither replacement cost nor a
general release bound. [Measured limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/README.md).

<a id="px1-scm-rights-cycle-retained-reader--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety and per-process objects](../../docs/design.md) own reachability, original
methods and retirement; [the effect-ledger catalog](../history/idioms/effect-ledger-catalog.md)
owns recorded effects. The control selects no new collector policy or product
accounting scheme. Probe teardown at unload is separate from observing its
return counter. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

<a id="px1-scm-rights-cycle-retained-reader--notice-it-early"></a>
## Notice it early

Retain one leaf independently, remove socket roots, and inspect the peer and
retained file separately. Check original methods under another creation
selector, then actual final release at the retained descriptor's close.
Compare collector counter visibility with later release snapshots; they are
different completion observations. [32 cases](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/measurements.csv).

<a id="px1-scm-rights-cycle-retained-reader--related-lessons"></a>
## Related lessons

[Cycle collection](scm-rights-lifetimes.md#px1-scm-rights-cycle-collection),
[nested ownership](scm-rights-lifetimes.md#px1-scm-rights-nested-receiver),
[sleeping call owner](scm-rights-lifetimes.md#px1-scm-rights-cycle-sleeping-reader),
[socket aliases](scm-rights-lifetimes.md#px1-scm-rights-socket-alias).


<a id="px1-scm-rights-cycle-sleeping-reader"></a>
<a id="px1-scm-rights-cycle-sleeping-reader--collecting-queued-owners-leaves-an-entered-sleeping-call-alive"></a>
# Collecting queued owners leaves an entered sleeping call alive

Collecting queued owners does not cancel or join a sleeping call that already
holds the same file. Retirement based on queue destruction or descriptor
absence would miss that call's original method, data and registered wait.
[Native lifetime analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

<a id="px1-scm-rights-cycle-sleeping-reader--what-happened"></a>
## What happened

On 2026-10-10 [30ba676b](https://github.com/eunomia-bpf/ebpfos/commit/30ba676bec1fb3a92a3877cd5ffdc634e2572ab2)
published the [sleeping-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers queued each other and
two native readers. One thread entered a read before all reader descriptors
and external socket roots closed.

Collection released the inactive peer reader within 1.443–3.431 ms of request
start. The entered reader still had one active body and registered wait for
another 30.116–30.221 ms, despite no reader descriptor remaining. Sixteen
data wakes returned all 512 checked bytes using the original methods under
the opposite creation selector. Sixteen non-restarting signals returned
`EINTR`; each attempt entered only once. Both paths removed their waits and
released their reader files cleanly. All 64 objects were freed.

Native #63 Linux `7.1.8-00269-gb809cfaaf37b-dirty` uses four vCPUs/512 MiB,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 KVM. Raw
`results/px1-scm-rights-cycle-sleeping-reader-20261010a/` retains compressed
logs and 74 instrumented collector returns. One exact watchdog message is
removed only from a parsing view to rejoin a split row. Request/hold/wakeup
intervals include scheduling and inspection, not isolated release or switch
cost. [Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

<a id="px1-scm-rights-cycle-sleeping-reader--root-cause"></a>
## Root cause

The trap is using collection of a component's queued owners as evidence that
every call using its objects has ended. A read in a shared descriptor table
takes a file reference for its entered attempt. The socket collector drops
queued references but does not revoke that attempt, move its wait or restart
it. The effect ledger must distinguish queued ownership from entered calls
and their live waits before methods or layouts can retire.

This extends [the descriptor replacement result](px1-pipe-inflight-fd-rebind.md)
and [the retained-reader collection result](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader):
the separate owner here is a sleeping call with no installed reader alias.
A collector return counter also preceded peer final release in every case;
it remains insufficient evidence of completed file cleanup or native frame
quiescence. Final release can be deferred separately, and its worker was not
instrumented.

This native diagnostic executes no eBPF or component replacement. Control
and writers also pin native code; active counters decrement before C return.
The measured holds and clean releases are bounded observations, not proof
of arbitrary call completion or an uninstrumented timing guarantee.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md)
record the single exact console-row repair and all timing outliers.

Inference: removing queued references was confused with completing every
entered use. `ksys_read` selects the file for an attempt and `__fget_light`
retains a reference for this shared descriptor table; the collector's socket
graph does not revoke it. Its wait persists until data or a non-restarting
signal completes that attempt. [Source/observations](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

<a id="px1-scm-rights-cycle-sleeping-reader--options-and-trade-offs"></a>
## Options and trade-offs

Waiting for natural call completion preserves this Linux attempt but may pin
old code through a long wait. Cancelling or replaying at collection is simpler
and changes measured wait, signal and byte effects. The design's explicit
restart points require preserving source-visible progress and errors, with
more continuation/context work; this prototype tests no migration or restart.
Quiescent-state retirement must cover entered users separately from effect
reversal, without prescribing diagnostic per-call counters on the product
path. [Design P4/P5/P7 and Performance](../../docs/design.md) require that property.
Stock admission of the compiled wait/collector closure remains open; timings
establish neither fairness nor switching overhead. [Scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/README.md).

<a id="px1-scm-rights-cycle-sleeping-reader--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety](../../docs/design.md) owns whole-call versions, defined wait restart
points and retirement after quiescence; [wait handover](../history/idioms/wait-handover.md)
records the continuation obligations. The native witness adds no product
cancel/restart mechanism or verifier exception. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

<a id="px1-scm-rights-cycle-sleeping-reader--notice-it-early"></a>
## Notice it early

Observe method entry, a registered wait and sleeping task before closing all
descriptors. After collecting queued owners, inspect that entered call and
inactive peer separately. Finish with data and non-restarting signal, record
entry multiplicity and cleanup, and distinguish user return/thread join from
a counter decremented before C return. [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/measurements.csv).

<a id="px1-scm-rights-cycle-sleeping-reader--related-lessons"></a>
## Related lessons

[Retained leaf ownership](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader),
[two entered reads](scm-rights-lifetimes.md#px1-scm-rights-cycle-two-readers),
[descriptor replacement during a call](px1-pipe-inflight-fd-rebind.md),
[bounded switching models](switching-proof-scope.md).


<a id="px1-scm-rights-cycle-two-readers"></a>
<a id="px1-scm-rights-cycle-two-readers--one-reader-file-can-retain-several-entered-calls-after-collection"></a>
# One reader file can retain several entered calls after collection

One open file description can retain several entered calls and their separate
waits. Finishing one call after collecting queued owners does not join its
sibling; object presence or a nonempty queue alone cannot count these users.
[Native multiplicity analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

<a id="px1-scm-rights-cycle-two-readers--what-happened"></a>
## What happened

On 2026-10-10 [78267a92](https://github.com/eunomia-bpf/ebpfos/commit/78267a92c0d5c796bb0c8605c9e3b45b4ed121d1)
published the [two-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/measurements.csv)
ran in real KVM Linux. Two threads entered reads through the same reader
file before every reader descriptor and external socket root closed.

Collection released the inactive peer reader within 1.420–7.075 ms of request
start, leaving both entered reads alive. One payload completed only one
read; a targeted non-restarting signal likewise interrupted only its chosen
attempt. After the first worker returned and was joined, the shared reader
still had one active body and waiter for 30.114–30.325 ms. The second payload
then completed its sibling and allowed final reader-file release. All 48
payload reads matched 1,536 bytes and all 64 objects were freed.

The 32 cases contain 64 entered reads, 48 successful payload reads and sixteen
non-restarting EINTR attempts, with exactly two entries per selected object.
Data-first workers win eight cases each; this establishes no fairness or entry
order. Native #63 Linux `7.1.8-00269-gb809cfaaf37b-dirty`, four vCPUs/512 MiB,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 KVM are recorded. Raw
`results/px1-scm-rights-cycle-two-readers-20261010a/` retains all outliers,
79 instrumented collector returns and intact console rows. [Analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

<a id="px1-scm-rights-cycle-two-readers--root-cause"></a>
## Root cause

The trap is treating one object, open file description or queued registration
as one invocation. Reader presence stayed 1 with two active calls, and stayed
1 after the first completion. Each attempt retained a file reference and
its own wait. Collection removes queued references, and joining one caller
joins that caller; neither action establishes that the remaining user has
released the original methods and data.

This extends [the single sleeping-reader result](scm-rights-lifetimes.md#px1-scm-rights-cycle-sleeping-reader)
with two overlapping users of the same file, and parallels
[periodic callback multiplicity](px1-periodic-callback-multiplicity.md).
The lifetime obligation covers every entered user. These diagnostic counters
do not prescribe per-call product accounting: the design's quiescence
protocol must establish the same property.

This native diagnostic executes no eBPF or component replacement. Control
and writers also pin native module code. Active counters decrement before
C return and do not prove frame quiescence; registered-queue presence is
Boolean rather than a queue-entry count. Measured holds are bounded
observations, not a fairness, completion or timing guarantee.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md)
record all timing outliers; no console repair was needed.

Inference: file identity or registered queue presence was used as a proxy
for invocation multiplicity. In this shared descriptor table, each
`__fget_light` attempt owns its own reference; the collector drops only queued
references. The queue's `registered` field is Boolean, and reader presence
stays one for either one or two entered users. [Source/observations](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

<a id="px1-scm-rights-cycle-two-readers--options-and-trade-offs"></a>
## Options and trade-offs

Joining one worker is cheap and proves only that worker's completion.
Treating one object as one user can retire the sibling's methods and data too
early. Diagnostic per-call counters expose multiplicity but impose overhead
and decrement before actual C return; they are not the product protocol.
Quiescent-state detection covering every CPU/task preserves whole-call
versions without per-call accounting, at greater runtime/context design effort.
Explicit wait restart/migration needs a source-effect argument and is untested
here. [Design P4–P7 and Safety](../../docs/design.md) require these properties; compiled
reference/wait operations still need stock verification. Measured holds and
wakeup intervals include scheduling and establish no switching cost or
eventual-completion guarantee. [Scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/README.md).

<a id="px1-scm-rights-cycle-two-readers--decision-and-rule-location"></a>
## Decision and rule location

[Design Safety/Performance](../../docs/design.md) owns whole-call retirement and no
ordinary per-call switch cost; [wait handover](../history/idioms/wait-handover.md) and
[effect ledger](../history/idioms/effect-ledger-catalog.md) own continuation/effect
obligations. This native pipe-like fixture ignores file position and is not
the full Linux pipe closure or an eBPF replacement implementation.
[Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

<a id="px1-scm-rights-cycle-two-readers--notice-it-early"></a>
## Notice it early

Enter two reads through the same file, observe two sleeping tasks, then close
descriptors and collect queued owners. Complete one with one payload or a
targeted signal, join it, and inspect the remaining call/wait before the second
completion. Distinguish the queue's Boolean presence from entry count, and
worker join from a pre-return counter. [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/measurements.csv).

<a id="px1-scm-rights-cycle-two-readers--related-lessons"></a>
## Related lessons

[Single sleeping owner](scm-rights-lifetimes.md#px1-scm-rights-cycle-sleeping-reader),
[retained leaf](scm-rights-lifetimes.md#px1-scm-rights-cycle-retained-reader),
[periodic callback multiplicity](px1-periodic-callback-multiplicity.md),
[entered descriptor binding](px1-pipe-inflight-fd-rebind.md).


<a id="px1-scm-rights-nested-receiver"></a>
<a id="px1-scm-rights-nested-receiver--a-queued-socket-can-retain-files-inside-its-own-receive-queue"></a>
# A queued socket can retain files inside its own receive queue

A file can remain reachable through a queued socket's own receive queue after
all direct descriptors close. Counting descriptors or inspecting only one
queue would miss the intermediate owner and allow premature retirement of
the file's original operations. [Native ownership analysis](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

<a id="px1-scm-rights-nested-receiver--what-happened"></a>
## What happened

On 2026-10-10 [dcfeec00](https://github.com/eunomia-bpf/ebpfos/commit/dcfeec0017698269545dbc735485b01e2ec31a31)
published the [nested-receiver prototype](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/measurements.csv)
ran in real KVM Linux. Two readers were queued on an inner Unix datagram
receiver; that receiver socket was queued in an outer message. All source
reader and inner receiver descriptors, and both senders, closed.

Both reader files remained present through a 30 ms hold. Recovering the
socket and its inner message preserved both original object layouts and
checked payloads. Discarding the outer message, closing the outer receiver,
or closing the recovered inner socket instead released both readers. All
64 objects were freed with clean release snapshots.

The four actions recover/consume both messages, discard the outer message,
close its receiver, or recover then close the inner socket, eight cases each.
The recovering action compares 512 bytes through sixteen original reads and
writes; no read sleeps. Native Linux #63 `7.1.8-00269-gb809cfaaf37b-dirty`
uses four vCPUs/512 MiB, GCC/G++ 13.3.0 and QEMU 8.2.2 KVM. Raw
`results/px1-scm-rights-nested-receiver-20261010a/` retains compressed output.
One exact watchdog message splitting row 28 is removed only from the parsing
view; its recorded fragments are rejoined without invented fields. Omitted
receives remain omitted, and repeated module totals are not summed.
[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

<a id="px1-scm-rights-nested-receiver--root-cause"></a>
## Root cause

The trap is checking only direct descriptors or a single receive queue when
retiring a component. `scm_fp_copy` can retain a socket file just as it retains
a reader file; that socket retains its own queued files. The ownership path
can continue through intermediate kernel objects even when none has a live
descriptor. The ledger needs those edges until final release drops the chain.

This native diagnostic executes no eBPF or replacement. Writers and control
also retain native code. All releases were visible at the first inspection;
the observation-loop timing is not release latency. The setup is acyclic
and does not establish garbage-collector behavior for ownership cycles.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

Inference: descriptor lifetime was an inadequate proxy for object reachability
and its original method lifetime. The observed chain is outer message → inner
socket → inner message → readers; actual release follows destruction or
transfer of those owners. The presence field records final reader release,
not a numeric reference count. [Source and observations](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

<a id="px1-scm-rights-nested-receiver--options-and-trade-offs"></a>
## Options and trade-offs

Retiring on last direct close is cheap and changes Linux's retained-file
behavior. Tracking only passed reader files misses socket owners; traversing
all ownership edges adds analysis/runtime design effort and preserves their
original methods and layouts. Holding every old version forever avoids early
release but accumulates code/state. Copying or rebinding the queued object to
the receiving task's view would need a migration/equivalence argument and
violates the existing object's view in these controls. [Design object binding
and effect ledger](../design.md) instead require the compiled runtime to
retain reachable owners until final release. The native module is a semantic
oracle, not a product compatibility route; stock verification must still prove
the compiled ownership operations. Syscall/hold intervals measure no ledger
overhead, switching cost or general release latency. [Measured scope](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

<a id="px1-scm-rights-nested-receiver--decision-and-rule-location"></a>
## Decision and rule location

[Design per-process objects and Safety](../../docs/design.md) own object-bound methods,
effect reversal and retirement. [The effect-ledger catalog](../history/idioms/effect-ledger-catalog.md)
records ownership obligations; no new native takeover or per-call staging is
introduced. The prototype supplies the indirect ownership witness and leaves
compiled switching/closure admission open. [README](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/README.md).

<a id="px1-scm-rights-nested-receiver--notice-it-early"></a>
## Notice it early

Follow files passed inside socket messages through each intermediate socket's
receive queue, including after every source descriptor and sender closes.
Compare recovery, discarded ancillary data and receiver release. Observe the
actual release callback separately from the object's writer-held allocation;
do not interpret a first inspection's clock interval as release latency.
[32-case control](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/measurements.csv).

<a id="px1-scm-rights-nested-receiver--related-lessons"></a>
## Related lessons

[Queued-file ownership](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[socket aliases](scm-rights-lifetimes.md#px1-scm-rights-socket-alias),
[cycle collection](scm-rights-lifetimes.md#px1-scm-rights-cycle-collection),
[finite switching models](switching-proof-scope.md).


<a id="px1-scm-rights-partial-install"></a>
<a id="px1-scm-rights-partial-install--scm_rights-descriptor-exhaustion-retains-the-installed-prefix"></a>
# SCM_RIGHTS descriptor exhaustion retains the installed prefix

Linux can publish file descriptors before an ancillary receive runs out of
slots. Treating truncation as an all-or-nothing failure would discard owners
that still reach the original file's methods and layout.

<a id="px1-scm-rights-partial-install--what-happened"></a>
## What happened

On 2026-10-10 [fafa83e9](https://github.com/eunomia-bpf/ebpfos/commit/fafa83e9),
The [partial-install prototype](../../experiments/proto/archive/process-versions/scm-rights-partial-install/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-partial-install/measurements.csv)
ran in real KVM Linux. Two separate reader files were queued, their source
descriptors and sender closed, and the receiver given zero, one or two free
descriptor slots with enough ancillary space for both files.

All twelve one-slot cases returned the data byte and `MSG_CTRUNC`, retained
the first installed reader and released the second reader when the message
was consumed. The first descriptor kept its original object's methods,
passed a payload check and survived the imposed 30 ms hold. All 72 objects
across 36 cases were eventually freed; no reader released with active calls
or registered waits.

Raw is `results/px1-scm-rights-partial-install-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md)
records four-vCPU/512-MiB KVM, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. Thirty-six installed readers
each returned their object's checked 32-byte payload (1,152 compared bytes).
A following nonblocking receive returned EAGAIN in every case, showing
message consumption even with truncation. Reader presence observes final
file release, not a numeric reference count; repeated module totals are not
summed across CSV rows.

<a id="px1-scm-rights-partial-install--root-cause"></a>
## Root cause

`scm_detach_fds` in `kernel/net/core/scm.c` publishes a prefix, stops on error,
reports truncation and destroys the temporary file list. `receive_fd` in
`kernel/fs/file.c` has already acquired a separate reference for each
published descriptor. Inference: interpreting receive status as rollback
confuses temporary message ownership with independently published descriptor
ownership. [Source and measured close order](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

<a id="px1-scm-rights-partial-install--options-and-trade-offs"></a>
## Options and trade-offs

An all-or-nothing transfer model is simpler but changes Linux's visible
prefix and file lifetime. Preserving each installation and its separate
release requires finer compiler/runtime effect accounting and keeps the
original methods reachable. Keeping old code indefinitely is conservative
but prevents reclamation; reclaiming at message consumption alone is too
early. Stock memory admission does not establish these ownership/drain facts.
[Design component ownership and switching](../../docs/design.md) needs actual owners,
typed exports and the real release boundary. Receive/close intervals include
syscall and coordination work, with no eBPF or replacement cost; they cannot
select a retirement policy. [Timing scope and outlier](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

<a id="px1-scm-rights-partial-install--decision-and-rule-location"></a>
## Decision and rule location

Record each installed file owner in the component's
effect ledger, even when the enclosing receive reports incomplete ancillary
delivery. Releasing the queued references cannot retire code still reachable
through that prefix. This is an obligation under [design Components, data
and versions](../design.md), not a newly implemented runtime ledger. The
prototype preserves native Linux as the oracle under [CONTRIBUTING.md](../../CONTRIBUTING.md).

<a id="px1-scm-rights-partial-install--notice-it-early"></a>
## Notice it early

Vary descriptor capacity independently of ancillary capacity. Test zero,
one and two free slots with both send orders, inspect each installed file's
payload/method, consume the queue and close owners separately. Keep absent
calls separate from zero-time calls and retain unexplained timing outliers.
[Case matrix](../../experiments/proto/archive/process-versions/scm-rights-partial-install/measurements.csv).

This native diagnostic tests ownership and original-layout dispatch. It
executes no eBPF or replacement and does not establish behavior for every
receive failure. Companion writers and control also retain native module
code. [Analysis and raw path](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

<a id="px1-scm-rights-partial-install--related-lessons"></a>
## Related lessons

[Queued file owners](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[peek-created owners](scm-rights-lifetimes.md#px1-scm-rights-peek-owners),
[file versus active call](px1-pipe-inflight-fd-rebind.md).


<a id="px1-scm-rights-partial-peek"></a>
<a id="px1-scm-rights-partial-peek--a-truncated-msg_peek-does-not-discard-the-queued-file-suffix"></a>
# A truncated MSG_PEEK does not discard the queued file suffix

Partial descriptor installation during a peek affects a temporary file list,
not the message's original owners. Applying consuming-receive cleanup to
that list would prematurely retire files still available in the queue.

<a id="px1-scm-rights-partial-peek--what-happened"></a>
## What happened

On 2026-10-10 [7426aaa6](https://github.com/eunomia-bpf/ebpfos/commit/7426aaa6),
the [partial-peek prototype](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/README.md)
and its [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/measurements.csv)
ran in real KVM Linux. Two distinct reader files were queued in a Unix
datagram, with their source descriptors and sender closed. Peeks had ancillary
space for both files but only zero, one or two free descriptor slots.

Each peek installed exactly the available prefix and reported `MSG_CTRUNC`
when fewer than two slots were free. Both queued readers remained present
even after all peek-installed copies closed and a 30 ms hold. Every later
consuming receive installed both original files and passed both payload
checks. All 72 objects were eventually freed with clean reader releases.

Raw is `results/px1-scm-rights-partial-peek-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md) records
four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Peeks install 36 descriptors;
later consuming receives install 72 and compare 2,304 payload bytes through
the original methods. Descriptor numbers can be reused; their equality does
not establish file identity. Reader presence records final release, not
numeric references, and repeated run totals are not summed.

<a id="px1-scm-rights-partial-peek--root-cause"></a>
## Root cause

`unix_peek_fds` in
`kernel/net/unix/af_unix.c` uses `scm_fp_dup` to duplicate the entire queued
list. Partial installation and destruction in `scm_detach_fds` affect this
temporary copy. They leave the message's original list intact. Removing a
peek's installed descriptors cannot retire code still reachable through the
queued owners, including the suffix that the peek failed to install.
Inference: collapsing queued, temporary and installed references into one
transfer loses the Linux duplication effect. [Source and close observations](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

<a id="px1-scm-rights-partial-peek--options-and-trade-offs"></a>
## Options and trade-offs

Reusing consuming-receive cleanup is cheap but destroys owners Linux retains.
Keeping all three reference classes and their real release paths costs
compiler/runtime effect analysis and preserves later delivery and original
methods. Retaining old code indefinitely is conservative but blocks
reclamation; closing the peek copies alone cannot justify reclamation.
Stock memory safety does not establish these ownership/drain facts. This
fits [design component ownership and switching](../../docs/design.md), with additional
compiler/runtime effort. The imposed hold and elapsed syscalls, including
large retained outliers, are not reference-count or switching costs.
[Timing limits](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

<a id="px1-scm-rights-partial-peek--decision-and-rule-location"></a>
## Decision and rule location

Keep those owner lifetimes distinct in the component effect ledger. This
native diagnostic executes no eBPF or replacement; writers and control also
retain native module code. It is a bounded observation rather than a proof
for every receive error. [Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).
The obligation lives in [design Components, data and versions](../../docs/design.md);
no eBPF ledger is implemented here. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns faithful
execution scope and forbids promoting this native control to a safety proof.

<a id="px1-scm-rights-partial-peek--notice-it-early"></a>
## Notice it early

Vary descriptor capacity separately from ancillary space; test zero, one
and two slots in both send orders. Close every peek copy before checking
queued owners and later full delivery. Preserve the source identity/method
check alongside numeric descriptors. One exact module-summary interleaving
is removed only from the parsing view; complete console fragments supply
the measured row, with no expected values filled. [Case/extraction evidence](../../experiments/proto/archive/process-versions/scm-rights-partial-peek/analysis.md).

<a id="px1-scm-rights-partial-peek--related-lessons"></a>
## Related lessons

[Consuming partial installation](scm-rights-lifetimes.md#px1-scm-rights-partial-install),
[repeated peek owners](scm-rights-lifetimes.md#px1-scm-rights-peek-owners),
[socket aliases](scm-rights-lifetimes.md#px1-scm-rights-socket-alias).


<a id="px1-scm-rights-peek-owners"></a>
<a id="px1-scm-rights-peek-owners--peeking-at-a-queued-file-can-create-owners-without-consuming-the-message"></a>
# Peeking at a queued file can create owners without consuming the message

Not consuming a socket message does not make a receive free of ownership
effects. A peek can install new descriptors; later queue removal leaves
those independently published references alive.

<a id="px1-scm-rights-peek-owners--what-happened"></a>
## What happened

On 2026-10-10 [46f54cfc](https://github.com/eunomia-bpf/ebpfos/commit/46f54cfc),
The [repeated-peek prototype](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/README.md)
ran 36 native KVM cases with ring/linear objects. Every `MSG_PEEK` left the
tagged datagram readable. Full peeks installed two distinct reader descriptors
per case in 24 cases. Both retained the original layout/method and read
successive checked payloads from the same object. After queue removal and
first-descriptor close, the second descriptor still owned the file; it remained
alive during a 30 ms hold and released on final close.

Raw `results/px1-scm-rights-peek-owners-20261010a/` and the
[36-row extract](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/measurements.csv)
retain close order. Forty-eight installed descriptors in 24 full-peek cases
are references to the case objects, not 48 independent allocations; those
cases compare 1,536 payload bytes. The [analysis](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md)
identifies four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. All 36 allocations are freed.

<a id="px1-scm-rights-peek-owners--root-cause"></a>
## Root cause

Message consumption and descriptor installation are separate effects. Removing
the queued owner cannot undo references already installed by peeks. Twelve
controls peeked without ancillary space: each returned `MSG_CTRUNC` and installed
no fd, while leaving the original queued owner alive. A consuming no-space
receive, by contrast, removed the queued owner while retaining any descriptors
installed by earlier peeks.

In [Unix datagram receive](../../kernel/net/unix/af_unix.c), the non-peek path
detaches the queued file list; the peek path calls `unix_peek_fds` to duplicate
it instead. [scm_fp_dup](../../kernel/net/core/scm.c) takes a reference to each
file. [scm_detach_fds](../../kernel/net/core/scm.c) installs those it can return
and destroys the temporary list, while
[receive_fd](../../kernel/fs/file.c) retains the file for its newly installed
descriptor. Preserve these reference effects when compiling socket operations;
neither a peek nor a queue purge is an inverse for every installed reference.
Inference: a model based only on whether the datagram remains queued misses
the owners created at successful descriptor installation. [Source and close
observations](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

<a id="px1-scm-rights-peek-owners--options-and-trade-offs"></a>
## Options and trade-offs

Treating peek as read-only simplifies effect analysis but loses Linux's
descriptor/publication behavior. Tracking the queue and every installed
reference costs compiler/runtime effort and permits retirement only after
their actual releases. Retaining all old methods avoids premature retirement
but can prevent reclamation; queue-only drainage cannot justify reclamation.
Stock verification does not replace these source ownership facts. The
choices fit [design component ownership and switching](../../docs/design.md), with
native Linux as the oracle. Timed intervals include different operation
sequences and a 30 ms hold; they supply no isolated reference cost or
switching/performance choice. [Analysis and timing limits](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

<a id="px1-scm-rights-peek-owners--decision-and-rule-location"></a>
## Decision and rule location

Preserve peek's descriptor installations and queue duplication as separate
effects under [design Components, data and versions](../../docs/design.md). No eBPF
ledger or replacement mechanism is implemented by this control.
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns native differential evidence and prevents
promoting bounded observations to a retirement proof.

<a id="px1-scm-rights-peek-owners--notice-it-early"></a>
## Notice it early

Use repeated peeks, both sufficient and absent ancillary space, and remove
the queue independently from closing installed descriptors. Check the same
open file description's successive payloads, final release and inactive
calls/waits. Retain raw row fragments when console diagnostics interrupt a
record; the analysis's single observed-shape repair adds no expected cells.
[Case and repair evidence](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md).

The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-peek-owners/analysis.md)
document all outcomes, timings, raw output and one repaired console-message
interleaving. Reader presence is a lifetime observation, not a reference count.
The companion writer kept each allocation inspectable and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
native diagnostic executes no eBPF or component replacement and does not prove
global code retirement.

<a id="px1-scm-rights-peek-owners--related-lessons"></a>
## Related lessons

[Queued files](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[partial installation](scm-rights-lifetimes.md#px1-scm-rights-partial-install),
[file and in-flight owners](px1-pipe-inflight-fd-rebind.md).


<a id="px1-scm-rights-queued-file"></a>
<a id="px1-scm-rights-queued-file--a-socket-queue-can-retain-a-file-with-no-installed-descriptor-or-active-call"></a>
# A socket queue can retain a file with no installed descriptor or active call

A descriptor census and an active-call census can both be empty while a file still owns its original operations. A Unix socket message carrying an ancillary file reference is another owner; ignoring it would allow retirement while the file remains reachable.

<a id="px1-scm-rights-queued-file--what-happened"></a>
## What happened

The 2026-10-10 [6ff53604](https://github.com/eunomia-bpf/ebpfos/commit/6ff53604) commit records the queued-file control.

The [queued SCM_RIGHTS prototype](../../experiments/proto/archive/process-versions/scm-rights-queued-file/README.md)
ran 36 native KVM cases with ring/linear objects. After sending a reader,
closing its only installed descriptor, closing the sending socket and holding
the receiver queue for 30 ms, the reader file remained present in every case.
There was no read entry, active read body or registered wait during that hold.

The trap is counting only descriptors and entered calls when deciding whether
a component's operations can retire. A queued ancillary file reference still
owns the original open file description. Closing the sender does not clear
the receiving socket's queue. Twelve full receives installed a descriptor that
retained the original method/layout and read matching bytes; final descriptor
close released the reader. Twelve receives without ancillary space reported
`MSG_CTRUNC` and released it. Twelve receiver closes dropped the queued owner
and released it as well.

The source accounts for those owners. In
[scm_fp_copy](../../kernel/net/core/scm.c), `SCM_RIGHTS` obtains a file reference
with `fget_raw`. [unix_attach_fds and unix_scm_to_skb](../../kernel/net/unix/af_unix.c)
move the file list into a message queued on the receiving socket. Full receive
uses [scm_detach_fds](../../kernel/net/core/scm.c) to install descriptors, while
truncation drops uninstalled files through `__scm_destroy`. Receiver close
purges messages in `unix_release_sock`; the message destructor also destroys
the file list. Preserve those native reference and cleanup paths when compiling
the socket and file components; a descriptor census is not an ownership census.

The [analysis and CSV](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md)
record all outcomes, timings and retained compressed raw. Reader presence is
an endpoint-lifetime observation, not a full reference count. The companion
writer kept each allocation alive for inspection, and native module owners
kept code mapped. All 36 allocations were ultimately freed. This bounded
single-process diagnostic does not exercise eBPF, code replacement, Unix-socket
reference cycles or global code retirement.

The [36-row analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md) cite `results/px1-scm-rights-queued-file-20261010a/`: Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2, four-vCPU/512-MiB KVM. Each action has twelve cases. Full receive installs a close-on-exec reader and transfers 384 matching object bytes across twelve reads; truncated receives and receiver close release the queued reader without a read. All allocations are freed after writer close. Source descriptors return EBADF before and after the hold; every queue remains readable during it. The complete console needs no row repair. Repeated module totals count one run, and discard-case sentinel/zero fields mean operations absent, not failed receive, EOF or zero-time reads.

<a id="px1-scm-rights-queued-file--root-cause"></a>
## Root cause

The [native SCM and Unix-socket paths](../../kernel/net/core/scm.c) transfer a real file reference from ancillary input to queued message storage. Closing the sending socket does not purge the receiving socket's queue. Receiving with space transfers that reference to a descriptor; truncation or message destruction drops it. The observation measures endpoint presence until final release, not the number of file references. Inference for replacement: a retirement analysis limited to descriptors and entered bodies would miss this reachable owner; no actual retirement was attempted.

<a id="px1-scm-rights-queued-file--options-and-trade-offs"></a>
## Options and trade-offs

Counting only installed descriptors or active bodies is cheap but misses all 36 held queued readers. Preserving source reference acquisition, message ownership and destruction matches Linux without a new per-call accounting scheme. Rebinding queued files at view selection would change their retained methods/layout; maintaining each object's own operations fits [Design P4/P5/P10](../../docs/design.md). A complete ownership analysis also needs cycles and garbage collection, which this single-process datagram control does not cover. Native owners pin code during inspection, so file lifetime here is not a compiled replacement or stock admission result. Accounting/analysis effort and retirement latency require separate work; terminal-call times include receive setup and cleanup, not switch costs.

<a id="px1-scm-rights-queued-file--decision-and-rule-location"></a>
## Decision and rule location

[Design objects and Safety](../../docs/design.md) own object-bound operations and safe retirement. The [prototype source/analysis](../../experiments/proto/archive/process-versions/scm-rights-queued-file/README.md) records this additional source owner and cleanup paths. This is a runtime obligation from Linux's ownership semantics, not a product gate or a completed effect-ledger implementation.

<a id="px1-scm-rights-queued-file--notice-it-early"></a>
## Notice it early

Follow references into socket messages and destruction paths, not only task descriptor tables. Close all installed reader aliases, verify EBADF, and inspect the held object before exercising full receive, truncation and queue discard separately. Retain the companion writer/native module pins in the reported scope. Keep all timing extremes: the [analysis](../../experiments/proto/archive/process-versions/scm-rights-queued-file/analysis.md) retains the first send/receive outliers and watchdog diagnostic without claiming a measured cause or callback timestamp.

<a id="px1-scm-rights-queued-file--related-lessons"></a>
## Related lessons

[Exit with retained aliases](px1-pipe-reader-exit.md), [successful exec files](px1-pipe-reader-exec.md), [descriptor restart rebinding](px1-pipe-restart-fd-rebind.md), [queued callback state](px1-queued-callback-state.md), [outcome column meaning](result-outcome-column-selection.md).


<a id="px1-scm-rights-read-shutdown"></a>
<a id="px1-scm-rights-read-shutdown--read-shutdown-does-not-release-queued-file-owners"></a>
# Read shutdown does not release queued file owners

Changing a socket's receive state does not destroy its queued file references.
Retiring an implementation at read shutdown would ignore original files that
remain reachable through the existing receive queue.

<a id="px1-scm-rights-read-shutdown--what-happened"></a>
## What happened

On 2026-10-10 [5047b2a6](https://github.com/eunomia-bpf/ebpfos/commit/5047b2a6),
the [read-shutdown prototype](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/measurements.csv)
ran in real KVM Linux. Two readers were queued on a Unix datagram socket,
with their source descriptors and sender closed. Eighteen cases then called
`shutdown(SHUT_RD)`; eighteen left the socket unchanged.

Both readers stayed present after shutdown and through a 30 ms hold, without
any calls in flight. Receiving with ancillary space still installed both
original files and preserved their layouts and payloads. Receiving without
ancillary space or closing the socket released both queued readers. All 72
objects were eventually freed with clean release snapshots.

Raw is `results/px1-scm-rights-read-shutdown-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md)
records four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Full receives compare 768 payload
bytes through the original methods. Reader presence observes final file
release, not numeric references; repeated module totals are not summed.

<a id="px1-scm-rights-read-shutdown--root-cause"></a>
## Root cause

`unix_shutdown` in `kernel/net/unix/af_unix.c` changes state without purging
the receive queue. `__unix_dgram_recvmsg` can still consume existing messages;
`unix_release_sock` actually discards them. Keep queued file owners in the
component effect ledger until a receive or final socket release drops them.
Inference: treating shutdown state as a queue destructor substitutes one
source effect for a different release path. [Observed source and cleanup](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

The separate [shutdown-readiness lesson](receive-shutdown-readiness-with-empty-queue.md)
records POLLIN with an empty queue/EAGAIN. That observation cannot replace
the file-owner release observations here.

<a id="px1-scm-rights-read-shutdown--options-and-trade-offs"></a>
## Options and trade-offs

Treating shutdown as removal is a simpler ledger but changes Linux's ability
to receive the existing files and their lifetime. Preserving queue owners
until actual message destruction or socket release needs finer source-effect
analysis and runtime drainage. Retaining all old code indefinitely is
conservative but prevents reclamation; shutdown-only reclamation is premature.
Stock memory checking supplies none of these ownership facts. This fits
[design component ownership, switching and waits](../../docs/design.md), with more
compiler/runtime effort. The 30 ms hold and syscall intervals measure native
coordination, not replacement cost or isolated reference operations.
[Measured timing/limits](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

<a id="px1-scm-rights-read-shutdown--decision-and-rule-location"></a>
## Decision and rule location

Keep queued file owners until their actual releases under [design Components,
data and versions](../design.md). The native control implements no eBPF ledger
or replacement protocol. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest execution
scope; complete compiled ownership/drain behavior remains open.

<a id="px1-scm-rights-read-shutdown--notice-it-early"></a>
## Notice it early

Inspect reader presence after shutdown, after a hold and after full receive,
truncated receive or socket close. Verify each returned object's methods and
payload, and separate final file release from allocation freeing. Keep the
exact original console fragments when deriving rows; one observed input-device
message is removed only from a parsing view, with no expected cells supplied.
[Complete cases and extraction](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

This native diagnostic executes no eBPF or replacement. Writers and control
also pin native code, and blocking receive was not measured.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

<a id="px1-scm-rights-read-shutdown--related-lessons"></a>
## Related lessons

[Shutdown readiness](receive-shutdown-readiness-with-empty-queue.md),
[queued files](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[socket aliases](scm-rights-lifetimes.md#px1-scm-rights-socket-alias).


<a id="px1-scm-rights-socket-alias"></a>
<a id="px1-scm-rights-socket-alias--closing-a-socket-descriptor-does-not-destroy-an-aliased-receive-queue"></a>
# Closing a socket descriptor does not destroy an aliased receive queue

A descriptor identifies one owner of a socket file, not the socket's entire
lifetime. Releasing the original descriptor can leave an alias and every
file reachable from the socket's queued messages alive.

<a id="px1-scm-rights-socket-alias--what-happened"></a>
## What happened

On 2026-10-10 [4e9eb239](https://github.com/eunomia-bpf/ebpfos/commit/4e9eb239),
the [socket-alias prototype](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/measurements.csv)
ran in real KVM Linux. Each Unix datagram receiver had two descriptors and
one queued message containing two distinct reader files. Source reader
descriptors and sender closed before either receiver descriptor closed.

Closing either receiver descriptor first left both queued readers present
through a 30 ms hold. The remaining descriptor could recover both original
layouts and checked payloads. Consuming without ancillary space or closing
the last receiver descriptor instead released both. All 72 objects were
eventually freed with clean release snapshots.

Raw is `results/px1-scm-rights-socket-alias-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md) records
four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Twelve full receives install
24 readers and compare 768 payload bytes. EBADF for the closed socket
descriptor is checked before receive could reuse its number. All rows are
intact; no console repair is needed. Reader presence records final release,
not numeric references, and repeated module totals are not summed.

<a id="px1-scm-rights-socket-alias--root-cause"></a>
## Root cause

`f_dupfd` in `kernel/fs/file.c` installs another
reference to the same file. The socket release path in `kernel/net/socket.c`
and queue destruction in `unix_release_sock` run when that socket file's
lifetime ends, not on every descriptor close. Keep the socket's queued file
owners in the component ledger while any socket-file owner survives.
Inference: attaching all queued effects to the descriptor that first reached
the socket would replace file lifetime with one handle's lifetime. [Actual
release paths and close-order matrix](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

<a id="px1-scm-rights-socket-alias--options-and-trade-offs"></a>
## Options and trade-offs

Descriptor-only accounting is simpler but discards Linux's aliased file and
queued owners. Tracking socket-file references and queued ownership edges
requires more compiler/runtime effect analysis and preserves original dispatch
until actual release. Keeping old code forever avoids premature reclamation
but prevents retirement; any-one-close reclamation is too early. Stock
verification does not establish those source lifetime facts. This fits
[design component ownership, views and switching](../../docs/design.md), with no
measured eBPF or replacement performance. The 30 ms hold and native syscall
intervals are diagnostic coordination costs. [Timing/scope](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

<a id="px1-scm-rights-socket-alias--decision-and-rule-location"></a>
## Decision and rule location

Keep the socket file and queued files as distinct owner relationships under
[design Components, data and versions](../../docs/design.md). The native prototype
implements no compiled ledger or replacement protocol. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns source fidelity and actual execution evidence; full compiled drainage
remains open.

<a id="px1-scm-rights-socket-alias--notice-it-early"></a>
## Notice it early

Close original and duplicate in both orders, confirm the disposed descriptor
is invalid before reuse, then test full receive, truncation or final close
through the survivor. Inspect returned methods/payloads and final release
separately from allocation freeing. Mark omitted receive/poll cells as absent
operations rather than observed zero-time or empty-queue results.
[Complete case cells](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/measurements.csv).

This bounded native diagnostic executes no eBPF or replacement; writers and
control also retain native module code. It does not cover concurrent aliases
or socket ownership cycles.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

<a id="px1-scm-rights-socket-alias--related-lessons"></a>
## Related lessons

[Queued file owners](scm-rights-lifetimes.md#px1-scm-rights-queued-file),
[shutdown retains the queue](scm-rights-lifetimes.md#px1-scm-rights-read-shutdown),
[descriptor rebind and in-flight file](px1-pipe-inflight-fd-rebind.md).


<!-- End of merged records. -->
