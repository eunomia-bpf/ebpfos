# Migration retains its own publication journal

The compiled runtime now retains the selected code/type graph, object count and
prepared export journal in the migration domain. Cancellation and publication
consume that journal without accepting another journal or selection. This fixes
an observed cancellation that released the writer while an export still named
the candidate version.

## Counterexample

`results/rt-owned-journal-20261012-03/` runs the previous product API in separate
native and eBPF KVM guests. Two held callers run the original Linux min/max
functions and finish after admission closes. Three current objects are copied
into inactive storage. Applying the candidate journal changes the min export;
the deliberately stale saved value for the max export makes the second update
return ESTALE. This is an actual partial registration write, not a fabricated
registry snapshot.

The owner then prepares a different, complete journal with no applied writes
and passes it to cancellation. The previous API reverses nothing, marks the
migration aborted and releases the writer. Reopening succeeds with the old code
binding and a candidate min export. Min refuses with ESTALE while max executes
two original Linux calls. Both guests match six complete storage observations
and six source calls, with one expected unsafe reopening. This is the retained
counterexample, not a successful switch.

## Product change

`runtime/link/compiled/migration.c` takes an immutable preparation containing the
completed typed selection, prepared journal and object count. Begin claims the
same writer used by entry admission and registration publication, verifies the
fresh closed drain, and copies that preparation into its own domain. It also
initializes the cursor; the owner no longer initializes a journal association
outside the runtime. No pointer to an external journal is stored.

The domain retains its own scalar selected version and journal through copying,
publication and rollback. Abort reverses that exact journal before releasing
the writer. An unavailable inverse still leaves the writer reserved and
admission closed for repair/retry. Publication uses the retained selection and
journal, commits registrations and opens the complete prepared graph in one
epoch. Every API has at most five BPF arguments. The registration owner archives
the finished journal with its version before starting another migration.

The compiled test driver copies finished journals into its per-version records
for later registration removal. It validates commands naming a publication
candidate and cancels a predecessor command after completed copies. It never
restores active objects or inventory from an earlier snapshot. The new test
prepares an unrelated journal and replaces the external preparation with it;
this cannot replace the domain's retained journal. Test-only interruption and
inverse damage remain confined to the fixture, outside the product runtime.

## Execution

`results/rt-owned-journal-20261012-04/` uses the reordered-sample layout: each
sample swaps timestamp/value and the parent gains an eight-byte prefix. BTF
compilation retains all 51 original memory widths; 29 packed words convert in
registers. Typed migration transfers six retained leaves. Native Linux runs
separately, using the original selected record and algorithm through the
native-only member adapter. The eBPF entry executes its admitted source graph
and compiled runtime; there is no native fallback.

Eight trials alternate forward and reverse migration. Each drains two held
callers, applies the first export and refuses the second, prepares another
journal, then cancels the actual transaction. Both exports return to the old
graph. A fresh attempt damages the inverse, verifies cancellation/publication/
reopening refusal, repairs only the injected word, and cancels successfully.
A delayed predecessor publication command aborts after all copies. A later
attempt publishes the current objects, both exports and selected graph.

Per guest:

| Measurement | Count |
| --- | ---: |
| Complete storage observations / per-object rows | 97 / 291 |
| Original Linux source calls | 112 |
| Cancellations, including unrelated preparations | 16 |
| Unavailable-inverse refusals | 8 |
| Publication-command aborts after all copies | 8 |
| Successful later publications | 8 |
| Denied entries | 256 |
| Unsafe reopenings / unexpected failures | 0 / 0 |

Native and eBPF match every normalized control, preparation, retained journal,
registration and source-storage byte. Only loaded program/export identifiers
are normalized. The extractor also checks active post-drain values across both
cancellations, reservation during failed reversal, actual journal counts/states,
all retained fields before new calls, and whole-version source-call tags.

`results/rt-owned-journal-20261012-05/` repeats the existing full layout
differential with the new API: eight publications, 97 complete observations,
112 source calls, 16 copy/publication aborts and four inverse refusals match.
This includes incomplete migration, NULL-target copy failure, a non-default
added field refusing reverse migration, partial publication rollback and
superseded registration removal. No whole-image batch was run.

## Admission and timing

Both actual syscall roots admit on the existing L1 Linux 7.1.8 image, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`, using
LLVM 18.1.3 and the retained 23 project passes. Four-vCPU KVM uses the same image
for native and eBPF, in separate guests. The manager processes 7,880 instructions
and the worker 5,766, at the unchanged 1,000,000 limit. The worker remains
1,573 BPF instructions and 6,954 JIT bytes, with 20 functions. The change adds
management storage/copying; it adds no operation inside an ordinary Linux
min/max call. Ordinary-call timing was not remeasured.

Eight external timing samples, in nanoseconds:

| Operation | Native min / median / max | eBPF min / median / max |
| --- | ---: | ---: |
| Cancellation after repairing the inverse | 150 / 160 / 200 | 390 / 390 / 480 |
| Three-object migration and publication | 220 / 220 / 260 | 610 / 655 / 700 |

These are fixture timings, not bounds. The native control calls C directly;
the eBPF control uses a syscall. Publication includes three generated copies
and journal archiving. These numbers do not isolate instruction publication,
prove drain liveness, or measure a native TCP/kernel service.

## Attempts and limits

Run 01 stopped before compilation because the earlier boundary compiler
folder had been archived. The runner now defaults to the same compiler and
small selected IR retained by the preceding packed-layout run. Run 02 reproduced
the unsafe reopening in native KVM, but its eBPF manager rejected an unchecked
slot in the new test command (`R1 unbounded memory access`, 2,520 processed
instructions). The fixture bounds check is corrected in run 03; no verifier or
budget changed. Run 03 retains both admitted counterexample guests; run 04 is
the repaired differential and run 05 the layout regression. Raw outputs and
work archives remain compressed under those paths.

Min/max has no source callbacks, timers, work items, allocation or pointer
topology. The ledger covers its runtime-owned export registrations. The
known three-object/task-entry domain does not establish general object/reference
discovery, source registration idiom coverage, saved IRQ/NMI/device frames,
owner-death recovery, independent runtime replacement or code/storage retirement.
Both layouts and code graphs remain resident. Migration semantics still rely
on the declared member correspondence/default and inverse domain; BTF supplies
layout facts, not semantic identity. Per-process kernels remain deferred.

[Key CSV](owned-journal.csv), [object observations](owned-journal-cases.csv),
[complete storage](owned-journal-storage.csv), [journal observations](owned-journal-transactions.csv)
and [timings](owned-journal-timings.csv) are extracted by
[the differential test](extract_owned_journal.py). Each CSV is below 1 MB.
