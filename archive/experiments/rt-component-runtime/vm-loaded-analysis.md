# Independently loaded BusyBox mapping accounting

The compiled loading/reference/effect runtime now manages independently loaded
versions of original Linux `vm_stat_account`. Separate native/eBPF KVM matches
nine loads, eight publications and 272 source calls under 128 acknowledged
BusyBox workloads. Actual old calls hold nonzero mapping-accounting state while
the replacement loads; refused publication preserves that entire owned state.
This extends the protocol beyond allocator hints. Live BusyBox-path replacement
remains zero.

## Selection and implementation

WK's current BusyBox line still records 53/1,012 admitted functions. The
existing [mapping-accounting selection](vm-selection.csv) identifies
`vm_stat_account` as compiled, admitted and closure-complete, with 73 historical
BusyBox calls. It writes `mm_struct.total_vm`, `exec_vm`, `stack_vm` and `data_vm`;
exec, mmap, brk and unmap are real Linux callers. Its earlier runtime test kept
both versions resident. Applying actual independent loading and descriptor
retirement to this member is the next admitted-path integration after the
[loaded allocator layout step](loaded-layout-analysis.md).

The original provider artifacts and native bodies are streamed from retained
`rt-busybox-vm-20261012-06`. Version two used ordinary LLVM O3 in that earlier
compilation; no Linux body is rewritten. Each new BPF object contains one entry,
the original source member and a diagnostic wait callback. The existing C++
import/linker checks actual callable types and complete source layouts, then
binds direct BPF subprogram calls. This is cross-object ELF linking, with
independent program loading; cross-program direct-call patching remains open.

[`vm_reference_entry.c`](vm_reference_entry.c) is a compiled C diagnostic entry
using the complete configured Linux declarations. Its actual 1,216-byte
`mm_struct` allocation starts with total/exec/stack/data counters 101/13/17/19.
The entry adds pages through original Linux code, can hold between calls, then
removes the same pages and observes the four counters. Ordinary source calls
read/write that owned map directly. Observation output does not copy state into
the source object. Both compatible versions share the same prepared map. A
separate control map carries the diagnostic release flag, so updating it never
writes back source state. The complete private object has no escaped pointers;
its unused pointer and other fields remain initialized and unchanged.

The existing compiled C manager loads the actual descriptors and retains unique
load handles. It publishes after complete fresh quiescence, applies/reverses the
two runtime export registrations and retires old references. No policy is added
to ordinary source calls. C++ remains bootstrap ELF/BTF/map preparation and
observation through libbpf's C API; Python builds/reports. Shared entry declarations
now live in `reference_call.h`, so a kernel entry need not include the runtime's
userspace BPF header merely to obtain its call shape.

The two registrations describe mapping-add and mapping-remove source call sites.
This Linux function registers no callbacks, timers or work. Complete source
registration/producer discovery, all real process objects and live caller/context
closure remain open. The project adds no KOperation, native-set entry, kernel
change or whole-image batch. The maintainer's native-set stage is unchanged.

## KVM execution

Raw [host attempt 01](../../results/rt-vm-loaded-20261012-01/) stops before any
guest: the generic loader's tools UAPI include path shadows actual kernel
headers while preprocessing `mm_struct`. Errors include `BITS_PER_LONG not
defined` and invalid page-flag definitions. Kernel entry preprocessing now uses
the configured kernel header order; runtime and controller units retain the
project UAPI. The actual preprocessed declarations, compiler recipe, objects,
logs and build work remain compressed.

[Successful run 02](../../results/rt-vm-loaded-20261013-02/) runs native first,
then compiled, in separate four-CPU/1-GB KVM guests. Both read the same existing
fixture-free L1 image in place: Linux 7.1.8 / LLVM 18.1.3, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The complete prior compiler is restored from the retained runtime record. This
is the earlier allocator/accounting image, not the latest native-registration
image. Native uses the same C policies with native syscall adapters and original
x86 Linux bodies; it loads the BPF images for the descriptor baseline without
executing their source entries.

In each trial the old entry claims its bound execution segment and performs its
first accounting call. While that actual syscall remains active, compiled C
loads the candidate. Current release, complete drain and early publication
refuse. The shared accounting bytes remain intact. After releasing/joining the
old call, a selection/reference mismatch refuses, and a damaged second export
predecessor forces partial-publication rollback. Completed old work, exports
and the prepared candidate survive. Fresh preparation/drain publish the candidate.
Old retirement succeeds while a new pending entry remains valid; duplicate old
removal preserves new registrations.

Sixteen BusyBox-generated requests then run in the new version, covering execute,
stack, writable-data and ordinary mapping flag classes. Final damaged-current
removal refuses before changing its reference or closed binding. Repair and a
fresh scan remove all exports and close the final descriptor.

| Successful run 02, each guest | Result |
|---|---:|
| Independent loads / publications | 9 / 8 |
| Linux source calls / completed observations | 272 / 136 |
| Policy / effect / in-flight / complete owned-storage observations | 57 / 42 / 24 / 32 |
| Partial-publication rollbacks / current inverse refusals | 8 / 1 |
| Removed journals / closed descriptors | 9 / 9 |
| Stale releases / actual numeric descriptor reuses | 7 / 7 |
| Current-release and live-publication refusals | 16 |
| Failed BTF loads preserving ownership / failures | 9 / 0 |

[Results](vm-loaded-results.csv), [source values](vm-loaded-cases.csv),
[complete policy](vm-loaded-policy.csv), [complete effect storage](vm-loaded-effects.csv),
[actual in-flight calls](vm-loaded-inflight.csv), [complete owned storage](vm-loaded-storage.csv)
and [program metadata](vm-loaded-programs.csv) retain the small tables. Source,
policy, effects, in-flight and complete owned-state streams match byte for byte
between guests. Numeric descriptor/program identities remain separately observed.
All nine successful closes produce EBADF through `fcntl(F_GETFD)`.

[Held counters](vm-loaded-held.csv) use [field offsets](vm-loaded-layout.csv)
from the actual prepared entry's LLVM debug layout: total 296, data 320, exec 328
and stack 336 bytes. For example, a held execute request has total/exec 102/14;
a held two-page stack request has total/stack 103/19; a held three-page data
request has total/data 104/22. All return to the original 101/13/17/19 counters
after completion. Every in-flight before-load/after-load/after-refusal sample
retains the same four counters and all 1,216 bytes. No pre-switch source snapshot
is restored by rollback.

[Allocator layout regression](../../results/rt-loaded-layout-20261013-05/)
checks the shared entry declarations and runner in their preceding mode.
[Regression CSV](vm-loaded-regression.csv) retains nine loads, eight 32/40-byte
publications, eight cancellations, four reverse refusals, 32 stale/wrong-reference
commands and zero failures; complete source/migration/effect streams still match.

## Admission, costs and remaining work

[Actual verifier data](vm-loaded-verifier.csv): manager 5,675 processed
instructions; each accounting component 98, under the unchanged 1,000,000
limit. Components have three functions, stack depths 24+0+0, 108/110 translated
slots and 553/562 JIT bytes. Manager verbose logging supplies no stack summary;
none is inferred. These counts describe these loaded graphs, not a WK gain.

[Native/compiled median timings](vm-loaded-timings.csv): load 738.406/364.543 µs;
publication 0.260/1.510 µs; retirement 127.708/72.722 µs. The full closed-entry
window is 214.970/221.665 µs, with ranges 142.183–372.495/111.022–501.641 µs.
It includes deliberate refusal/rollback controls, full-state observations,
repeated scans and old-call release/join. Loading precedes closing entry.
Release-to-join medians are 134.949/106.042 µs. These are controlled invocation
measurements, not isolated instruction-patching costs.

[Ordinary entry medians](vm-loaded-ordinary.csv) are 2.331/11.870 µs, including
three manager invocations, two source calls and observation transport. The source
path adds no switching lookup/counter; zero total overhead is not established.
Outliers remain retained, and eight switch samples/shared-host scheduling do not
establish a causal speedup. [Filtered live Linux traces](vm-loaded-trace.csv)
record 9,284/11,868 `vm_stat_account` calls, including 9,238/11,818 BusyBox calls,
without recorded trace loss. Those native kernel calls establish path relevance
and remain distinct from the 272 private source calls.

Two admitted BusyBox members, accounting and allocator hints, now have private
independent-loading execution evidence. This contributes no additional live
replaced function or percentage: real BusyBox-path routing remains zero, and
the 80% target remains open. The next step is their admitted compiled caller and
entry/context closure, followed by binding real kernel entries. Full ELF/BTF
preparation after handoff, independent direct-call patching, object/producer
discovery and physical reclamation remain open. Finite private-domain tests are
not a whole-kernel switching or all-interleavings proof. No canonical IR, BTF or
image is copied; each cited run retains compressed raw output/build work.
