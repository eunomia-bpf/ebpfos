# Replace the runtime while retaining CPU-local allocator state

The compiled allocator manager can now be replaced while two old source calls
retain CPU-local pointers, and after a saved manager continuation completes a
successful layout publication. Separate native/eBPF KVM runs match **nine actual
manager loads and closes, eight manager replacements, 160 completed source
entries and 320 original Linux calls**. All four CPU records, the migration
journal and conserved inputs survive. Live BusyBox entry binding remains open.

## What this extends

The chosen source component remains admitted `pcpu_block_update`, with two
entries per object and the previously compiled 32/40-byte layouts. The
[concurrent step](entry-set-concurrent-analysis.md) retained two source pointers
but kept one manager loaded. The [earlier runtime step](entry-set-runtime-analysis.md)
replaced the loaded manager over one record; its saved continuation finished a
copied cancellation. This step combines actual manager replacement with four
CPU-local objects and makes the saved continuation finish a successful commit.

WK's completed BusyBox line still reports 55/1,012 admitted with closure; its
next admission run is pending. This test uses the existing admitted helper and
runtime independently of the remaining original allocator caller/context work.
No whole-image batch, new native-set entry or KOperation is added.

The independent compiled handover still owns the actual manager descriptors,
execution records, typed selection, publication and retirement. Each replacement
manager is separately prepared and loaded by compiled C, not by a native
dispatcher. The changing manager contains the complete entry-set, migration,
arrival and journal code. Original source calls stay direct subprogram calls.
Both source component objects are byte-identical to the preceding concurrent
run, including their diagnostic entry wrappers; the original provider pair is
also unchanged.

Manager and handover storage layouts are fixed for this replacement. Both
manager variants bind the same real BTF prototype and explicitly supplied owned
storage type versions. The contract bytes match; this does not establish
compatibility for a future runtime layout change. The independent handover's
code, storage and low-level loading dependencies remain outside the replaced
graph.

## Held calls, successful continuations and data lifetime

Eight trials alternate the manager and allocator variants:

1. Accept two operations for different CPUs, run both actual old source entries
   through their first original calls and hold their actual pointers. A third
   accepted operation waits. Prepare the new manager without changing either
   source binding or its CPU records.
2. On four even trials, start a real old manager syscall and hold it too. Two
   source actors, the manager actor and the controlling actor use distinct CPUs.
   Closing manager admission refuses drain, publication, retirement and new
   entry. Finish that manager call, inspect again, publish the new manager and
   close the actual old descriptor. Both source pointers and their original
   graph remain retained throughout this manager replacement.
3. Close source admission and release source calls individually. Finishing only
   the first still refuses source migration, publication and retirement. Finish
   both, complete their inputs once and inspect the complete supplied inventory.
4. Exercise the existing copy cancellation, checked inverse refusal and partial
   registration-publication rollback. These use actual post-drain state and
   leave active data and waiting input intact.
5. On four odd trials, begin the final migration, copy CPU zero, and retain the
   actual manager continuation with one of four objects complete. Close manager
   admission. That saved continuation refuses manager replacement and retirement.
   Resume the same old manager for the remaining copies. Even with all four
   copies complete, its saved continuation still refuses manager publication.
6. Through the old manager, publish both allocator entries, the actual journal
   and one live layout in one epoch. The terminal command releases the manager
   continuation. Inspect the independent manager inventory, publish its prepared
   replacement and close the old descriptor. Full transaction, CPU matrices and
   waiting inputs remain byte-identical across this manager handover.
7. The new manager finishes old-source retirement and executes both queued inputs
   and 16 BusyBox scalar requests through the selected allocator graph.

A saved manager continuation here is a durable transaction cursor plus an
execution reservation between admitted command entries, at explicit source
restart points. It is not arbitrary suspended Linux stack/register transfer.
The held manager and source cases execute actual syscalls; diagnostic holds are
finite and expiry fails the test. Typed map pointers remain live until their
source syscalls return. Source and manager publication are separate epochs with
separate inventories: replacing the unchanged manager layout does not change
the still-running source layout.

The new manager reuses the actual control, old/new CPU storage and hold map
objects. Compiled map IDs **6 and 7** remain unchanged in all 24 joint observations,
across all eight replacements. Old manager descriptors and bootstrap objects
close while the replacement's references retain those same data objects. This
demonstrates preservation across code removal, not a general alias enumeration
or final data-destruction proof. No active source record is copied per call or
restored from a pre-drain snapshot.

## Preparation counterexample and repair

`results/rt-percpu-runtime-20261013-01/` completes the first native manager
replacement and 20 source entries, then exits 20 during preparation of the next
manager. The generic control exit captures no failed API name. Workload cleanup
exits 143; no compiled guest runs. The following attempt adds preparation
diagnostics and records the same partial progress:

`results/rt-percpu-runtime-20261013-02/` reports
`runtime reuse missing map rt_pcpu_old candidate=1 current=0`.
The fresh candidate map exists, but the current object's original-name lookup
no longer finds its reused map. The retained linked libbpf implementation
replaces `map->name` from kernel map information during `bpf_map__reuse_fd`.
Exact old/new display names were not captured; truncation is not claimed.

The corrected boundary retains every actual map object found before reuse,
uses those objects for subsequent duplication and rebinding, and clears the
retained pointers when their containing object closes. This covers internal
global maps and the explicit per-CPU maps. It changes bootstrap reference
handling, not the compiled runtime's policy, Linux bodies or verifier rules.
The existing map-lookup lesson records this recurrence. The final pair and both
regressions exercise repeated real preparation and descriptor closure.

## Execution and admission

Successful raw pair: `results/rt-percpu-runtime-20261013-03/`. Both controllers
and BusyBox producers exit zero; all 18 complete differential streams match.

| Observation per guest | Count |
|---|---:|
| Manager loads / closes / publications | 9 / 9 / 9 |
| Held manager calls / successful saved continuations | 4 / 4 |
| Manager refusal controls | 68 |
| Source loads / closes / rejected second loads | 26 / 26 / 8 |
| Accepted / completed source entries / original calls | 160 / 160 / 320 |
| Two-source drains / remaining-source refusals | 8 / 24 |
| Joint manager/data / complete manager observations | 24 / 34 |
| Complete source holder / arrival / object observations | 32 / 728 / 58 |
| Copy cancellations / inverse refusals / partial journal reversals | 8 / 4 / 8 |
| Incomplete-copy publication / repeated-copy refusals | 56 / 8 |
| Residual targets / unexpected failures | 0 / 0 |

The 24 joint observations contain both entire 128/160-byte CPU matrices, the
actual migration structure and every conserved input record. Odd-trial records
show a saved manager with one and then four objects copied, the committed source
layout with the old manager quiescent, and the new manager retaining the exact
committed state. Even trials show both source holders and the same binding
before and after actual manager replacement. Full manager records normalize
only numerical descriptors for native/eBPF comparison; real descriptors, program
IDs and admission logs remain in the raw and program CSV.

Manager variants process **11,448/11,449 instructions**, with 5,245/5,246 final
kernel slots, 37 functions and 29,175/29,183 JIT bytes. The unchanged independent
handover processes **1,391 instructions**. Every load uses the existing
1,000,000 verifier work limit. Original source roots retain the preceding
525/526 submitted instructions, 545/546 final slots and six functions. Actual
named source-global checks remain in their logs; failed second-entry loads retain
the earlier function-table/subprogram mismatch before opcode decoding.

Both guests use four CPUs and 1 GiB on the existing L1 Linux 7.1.8 SMP PREEMPT
image built with Clang/LLD 18.1.3. Image SHA256:
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
The retained project LLVM pipeline compiles runtime C and original source;
libbpf's C API supplies bootstrap ELF/BTF preparation and test transport.
Canonical IR, BTF, headers and image are read in place. Source snapshots,
generated migration, contracts, commands, objects, verifier and guest logs stay
compressed. No kernel, compiler pass or verifier change lands.

Native/compiled Linux traces record 14,082/15,634 allocator calls, including
7,983/9,116 BusyBox calls, without a recorded `LOST`. These native kernel workload
calls are separate from the 320 private component calls. The original algorithm
runs as native code in a separate guest; the compiled component uses no native
fallback. Original caller closure, live syscall/operations binding, cross-loaded
direct-call patching, general task/IRQ/device/alias/effect discovery, runtime
layout changes and physical final reclamation remain open. Live replacement of
BusyBox-path functions remains zero; this is finite component/runtime evidence.

## Timing

These are separately booted guest observations on a shared host. All samples
are retained; cross-run differences are not attributed to an optimization.

| Phase | Native median | Compiled median | Samples |
|---|---:|---:|---:|
| Complete manager preparation | 185.695805 ms | 176.737785 ms | 8 |
| Manager publication | 22.810 us | 7.555 us | 8 |
| Old manager retirement | 108.160 us | 73.101 us | 8 |
| Source layout publication | 26.190 us | 27.661 us | 8 |
| Source closed interval through layout publication | 1.607550 ms | 3.018839 ms | 8 |
| Final four-record copy interval | 159.030 us | 305.825 us | 8 |
| Accepted ordinary source entry | 287.555 us | 704.4025 us | 128 |

The source closed interval includes held-source completion, cancellations,
inverse/publication refusal controls and observations. The copy interval pools
even trials' copying with odd trials' copying plus manager admission closure,
continuation refusals and joint observations; per-trial data retains that
distinction. Source management commands include independent manager entry and
return transport. Ordinary entry timing includes those boundaries, CPU pinning,
map reads, replay/target checks and CSV writes; compiled maximum is 2.508744 ms.
These are not bare Linux-call timings or a zero-overhead result. Original direct
subprogram bodies and source entry objects contain no new switching work.

## Regression and extracts

`results/rt-percpu-runtime-concurrent-regression-20261013-01/` passes separate
native/eBPF KVM with 160 entries/320 calls. All 15 complete streams match pushed
`results/rt-entry-set-concurrent-20261013-04/`.

`results/rt-percpu-runtime-global-regression-20261013-01/` passes the earlier
global-storage manager replacement with 152 entries/304 calls, nine manager
loads/closes, four held calls and four cancelled continuations. All 13 complete
streams match pushed `results/rt-entry-set-runtime-20261013-03/`.

Run 03's `report-diagnostic.log.gz` retains an extraction error: binary contract
bytes were sent through a text-decoding helper. The report now compares
decompressed bytes; actual contracts and execution are unchanged. No guest
rerun follows from this report correction.

The README provides build/run/extraction commands. `percpu-runtime-*.csv`
contains actual results, joint and independent manager state, complete inputs,
CPU matrices, journals, migrations, map IDs, BTF contracts, admission records,
timings, failures and exact regression comparisons. Every extract is below
1 MB. Expanded failed build work is compressed after this analysis and extracts
are pushed; raw logs remain retained.
