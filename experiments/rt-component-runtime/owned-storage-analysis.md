# Owned accounting data across complete code removal

The compiled runtime now owns a storage reference independently of component
code. A KVM control without it loses completed `vm_stat_account` updates when
all component and bootstrap descriptors close. With the reference, separate
native/eBPF KVM matches **17 loads, 16 publications and 304 original Linux calls**:
eight complete removals and fresh-code reactivations preserve every owned byte
and the same map identity. The previous accounting mode also passes. Live
BusyBox-path replacement remains zero.

## Observed gap and repair

The [previous loaded accounting step](vm-loaded-analysis.md) shares one private,
full 1,216-byte `mm_struct` between compatible compiled versions. Its original
Linux source closure is admitted in WK and lies on BusyBox mmap/exec/brk/unmap
paths. Earlier tests kept a bootstrap map descriptor or another loaded version
alive throughout replacement. They did not establish data lifetime after all
component code was removed.

[The no-reference control](../../results/rt-storage-unpinned-20261013-02/) closes
the current entry after a real completed accounting update, removes its journal
and program descriptor, and closes every component bootstrap object. The map ID
eventually disappears in both guests. A fresh compiled version creates a new
map with the initial counters 101/19 rather than the completed counters. The
native oracle's original x86 Linux body retains its private source object.

All eight reloaded compiled observations report total/data 101/19. Native total
counters are 102, 104, 107, 111, 116, 122, 129 and 137; native data counters are
20, 22, 25, 29, 34, 40, 47 and 55. Execute/stack counters remain 13/17 in both.
[Counterexample CSV](owned-storage-counterexamples.csv) retains every case.
The compiled controller returns 13 with 158 failed source/storage observations;
these are repeated consequences of lost accounting, not 158 distinct defects.
Its producer is terminated with status 143 by the existing error collection.
Native control/workload return zero. Both guests collect all 304 source calls.
The runner correctly reports the failed compiled controller; the counterexample
is not promoted to a successful differential.

New product C [`storage.c`](../../runtime/link/compiled/storage.c) acquires a live
prepared map through the existing stock `sys_bpf` helper's
`BPF_MAP_GET_FD_BY_ID`, and releases its descriptor through the existing close
primitive. Both helpers were already available on this L1. One serialized data
owner retains the descriptor independently of program and bootstrap lifetimes.
Failed and occupied acquisition preserve the owner/reference. Unique monotone
ownership handles prevent a delayed release from closing a newly acquired
reference after numeric descriptor reuse. Successful close clears the reference;
failed close retains it for retry, although a close failure is not exercised here.

This is a lifetime reference. It grants no typed pointer, field-write authority,
layout compatibility or automatic object discovery. The owner supplies the live
map ID while its producer still holds it, and accounts for all users before
ending the data lifetime. Typed source/import checking and matching layouts
remain separate. Program removal leaves this data reference intact.

The compiled manager now joins that product primitive to the existing absent
domain scan, typed selection and effect publication. C++ prepares ELF/BTF/maps,
invokes and observes; it supplies the retained descriptor to libbpf map reuse,
without restoring an old state snapshot. Loading, storage ownership, quiescence,
registration publication/reversal and descriptor closes execute as compiled C
through the project's pipeline. Python remains orchestration and reports.

The diagnostic C entry has an optional retain flag: its first call performs a
positive original Linux accounting update; its second calls the same original
function with zero pages. The original provider bodies are unchanged. Existing
ordinary/held entry requests still add and subtract their pages. The new flag
changes only the diagnostic entry, not Linux source or verifier semantics.

## Successful lifecycle and KVM evidence

[Successful run 03](../../results/rt-owned-storage-20261013-03/) executes native
then compiled in separate four-CPU/1-GB KVM guests. Both use the existing
fixture-free L1 Linux 7.1.8 / Clang-LLD 18.1.3 image in place, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained runtime compiler stages and original accounting providers are
restored without a canonical IR, BTF or image copy. This is the earlier RT image,
not the latest native-set registration image. [Context](owned-storage-context.csv)
records the actual compiler and image.

The no-reference and repaired runs have byte-identical manager and component
objects. Their lifecycle schedules differ in calling the compiled storage
acquire/release API; no compiler or verifier change accounts for preservation.

The native guest uses the same C policies with native syscall adapters and
original x86 Linux bodies. Its BPF maps/programs are loaded for the descriptor
baseline; source calls execute on the separate native C object. No native
algorithm runs as fallback in the compiled guest.

In each trial an old source syscall remains active during independent new-code
loading and refused publication. It finishes entirely in its original version.
Fresh drain and registration preparation publish the replacement after an
injected partial-publication rollback. The normal old descriptor retires.

The newly published component then commits another completed accounting update.
Closed admission and complete drain remove all its exports and its descriptor;
closing the last bootstrap object leaves no component code or bootstrap map
descriptor. The runtime's independently acquired data descriptor still names
the same object and all 1,216 bytes. A fresh compatible program reuses it.
Absent-domain publication deliberately changes the first export, fails the
second predecessor comparison and reverses the first. The entry stays absent
and closed, and completed data stays intact. Fresh preparation/scan reactivates
the program. A source probe observes the retained counters. Releasing and
reacquiring storage ownership while the new program still holds the map gives
a new handle; the delayed old release refuses despite eight numeric FD reuses.
Sixteen acknowledged BusyBox requests follow, covering all four mapping classes.

After the last trial, damaged-current inverse removal refuses as before.
Repair and fresh drain remove the final code. Data remains accessible through
the runtime reference. Only explicit data-lifetime release closes that last
reference, after which a bounded lookup observes ENOENT. Duplicate release
refuses. This separates code removal from object destruction.

| Successful run 03, each guest | Result |
|---|---:|
| Independent program loads / publications | 17 / 16 |
| Original source calls / completed observations | 304 / 152 |
| Complete removals followed by fresh-code reactivation | 8 |
| Complete storage / policy / effect / held-object observations | 51 / 73 / 66 / 32 |
| Actual in-flight observations | 24 |
| Partial-publication rollbacks (replacement plus absent activation) | 16 |
| Removed journals / closed program descriptors | 17 / 17 |
| Storage acquisitions / releases | 9 / 9 |
| Stale or duplicate storage releases / numeric storage FD reuses | 9 / 8 |
| Stale program releases / failed BTF loads preserving ownership | 15 / 17 |
| Current-release and live-publication refusals / current inverse refusals | 16 / 1 |
| Lost unowned maps / failures | 0 / 0 |

[Results](owned-storage-results.csv), [source counters](owned-storage-cases.csv),
[complete storage](owned-storage-storage.csv), [policy](owned-storage-policy.csv),
[complete effect journals](owned-storage-effects.csv), [held source objects](owned-storage-held-state.csv)
and [in-flight calls](owned-storage-inflight.csv) retain the small data. Complete
streams match byte for byte between the successful guests. The extractor also
compares each post-drain object with every subsequent code-absent, freshly loaded,
rollback, reactivated and stale-release observation in that trial.
[Actual metadata](owned-storage-metadata.csv) records a single unchanged map ID
within each successful guest; IDs/descriptors remain separately observed.

[Host attempt 01](../../results/rt-storage-unpinned-20261013-01/) stops before
any guest because the no-reference controller leaves its acquisition diagnostic
helper unused under `-Werror`. Marking that helper unused in this mode repairs the
build. Product source and runtime checks are unchanged by the correction.
The real no-reference control is run 02, distinct from that host failure.

[Previous accounting regression](../../results/rt-owned-storage-regression-20261013-01/)
rebuilds without storage ownership or retained updates. Nine loads, eight
publications and 272 source calls match between separate guests. Its complete
source, policy, journal, in-flight and owned-memory streams also match the
preceding pushed `rt-vm-loaded-20261013-02` compiled run exactly.

## Admission, measured costs and limits

[Verifier data](owned-storage-verifier.csv): extended manager 5,894 processed
instructions; retained-update entry graphs 115/103. All admit with unchanged
1,000,000 limits. Entries have three functions, stack depths 24+0+0, 111/114
translated slots and 558/569 JIT bytes. The providers remain the original
compiled accounting bodies; the entry's retain flag accounts for its new code.
[Program metadata](owned-storage-programs.csv) preserves every load.

[Native/compiled median costs](owned-storage-measurements.csv): full current-code
removal 2.320/28.350 µs, fresh-program verification/load 528.861/767.805 µs,
repaired absent-entry activation 0.260/24.725 µs, storage release/reacquisition
2.670/30.580 µs. The full code-absent window is 1.461/1.610 ms, including bootstrap
ELF/BTF/control-map preparation, invalid-load and delayed-release controls,
partial-publication rollback, fresh scan and complete observations. This is
not an isolated patching or migration cost. [All timings](owned-storage-timings.csv)
remain, with eight samples per phase and no causal speedup claim.

[Ordinary-entry medians](owned-storage-ordinary.csv) are 2.710/34.480 µs,
including three boundary-manager invocations, two source calls and observation
transport. There is no switching lookup or counter inside the Linux source
bodies, but zero total overhead is not established. The ordinary replacement's
closed-entry median is 199.861/357.780 µs, including the deliberately held old
call, refusals, rollback and release/join. Loading precedes that closure.

[Filtered traces](owned-storage-trace.csv) retain 9,348/11,152 actual native
kernel `vm_stat_account` calls in the two successful guests, with no recorded
trace loss; the `busybox` task contributes 9,278/11,078. These show path relevance
and remain distinct from the 304 private source calls. The acknowledged FIFO
continues across the lifecycle trials; native and compiled successful workloads
both finish with zero status.

One private object has no escaped aliases; unused `mm_struct` fields remain
initialized and unchanged. This establishes no general Linux allocation,
interior-reference or producer discovery, full mm lifetime protocol or live
syscall routing. Map-ID disappearance is a bounded eventual observation after
closing all supplied references, not a physical reclamation latency guarantee.
Remaining independent direct-call patching, compiled ELF/BTF preparation after
handoff, runtime replacement and complete source registration/context closure
stay open. These finite schedules prove no all-interleavings property or live
BusyBox percentage gain. No new KOperation, native-set entry, kernel change,
verifier weakening or whole-image batch. Every cited run retains compressed raw
logs, inputs and build work.
