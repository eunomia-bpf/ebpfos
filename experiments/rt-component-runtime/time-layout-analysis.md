# Generated time-record migration and rollback

The compiled runtime now switches the selected Linux time component between
16-byte and 24-byte owned records using BTF-generated copies. Separate
native/eBPF KVM runs match **160 original Linux calls, eight cancellations after
copying, eight partial publication rollbacks and four refused reverse copies**
per layout guest. Both entry registrations publish in one epoch. Eight passing
guests and 56 comparisons retain the preceding effect-ledger behavior.
Full Linux caller/object closure and live BusyBox replacement remain open.

## Source, layouts and preserved meaning

The [selected component](time-component-analysis.md) is the admitted BusyBox-path
export `set_normalized_timespec64`, WK function 6180. Its original Linux body
writes `timespec64.tv_sec` and `tv_nsec`, with no ordinary callees or source
registrations. The same retained WK unit is used here. Its native oracle remains
the exact original single function selected from canonical native IR in place.
No Linux algorithm is written by hand.

[time_layout_types.h](time_layout_types.h) declares the original 16-byte owned
record and a 24-byte destination with one unsigned 64-bit `reserved` prefix.
Both retained fields keep their Linux `time64_t`/`__s64` and `long` types.
The existing C++ `append_layout.cpp` derives their offsets from both BTF layouts
and changes the original member's two eight-byte stores from **0/8 to 8/16**.
It retains the complete object argument, callable source type and every other
original algorithm instruction. Unknown pointer escapes, embedded/by-value
users and unsupported accesses retain that pass's existing refusals.

The C++ BTF generator `typed_migration.cpp` matches both retained fields and
emits typed C forward/reverse functions with size/offset assertions. Forward
copy initializes all destination bytes and gives `reserved` the explicitly
declared default zero. Reverse requires the current prefix to equal zero;
otherwise it returns `ERANGE` before any destination store. The measured source
version also leaves the prefix unchanged: the transformed original function
still writes only its two original fields.

For this supplied record, the abstract state is its seconds and nanoseconds;
the prefix is reserved at zero. Retaining both values and that declared default
preserves the abstraction. BTF supplies representation and member correspondence,
not that semantic argument. Unsupported new prefix values are refused rather
than discarded. This is a conditional migration of one pointer-free record,
not a theorem covering arbitrary layout changes or Linux object populations.

The layout mode's reply uses a separate `rt_time_result` value type with the
existing 48-byte request ABI. It carries copied values, not a pointer or an
embedded instance of the versioned owned object. The private layout users are
the original member, its version-specific entry and generated migration closure;
all source entry holders drain before copying. Real Linux stack/container users,
external/interior aliases, saved frames and shared `timespec64` populations have
not been enumerated, so this is not a global Linux type change.

## Compiled ownership and actual storage

[entry_set_runtime.c](entry_set_runtime.c) adds optional migration commands
that compose the existing product `program_migration` and `migration` APIs.
The loaded candidate's reference and ledger supply the prepared selection;
one actual owned object is the complete fixture inventory. Begin retains the
closed/drained writer and pins the candidate. Copy checks that the request names
the migrating candidate before claiming its token and object ordinal, calls the
generated typed copy, and finishes ownership after its last store. A wrong
candidate, stale token or wrong ordinal cannot touch source/destination storage.
Incomplete copying cannot publish. Code-only publication bootstraps an absent
binding; replacing this layout requires the migration path.

The migration domain's `exports` are the actual registration registry, with
no second registry copied into or out of the transaction. Publish/abort retain
the actual journal and reference state before releasing the writer. Success
publishes the selected code and both entry registrations in one incarnation;
abort keeps the old graph closed and the candidate prepared. Ordinary original
Linux calls inspect neither migration nor registration metadata.

[time_layout_storage.c](time_layout_storage.c) supplies two disjoint persistent
maps, 16 and 24 bytes, plus the existing shared diagnostic hold map. Each source
version reuses its appropriate actual map. Only one owned layout is reachable
through runnable entries; the other map is inactive copy/abort storage. The
compiled C manager performs all generated object migration. C++ fills inactive
test destinations and observes maps; it supplies no migration or rollback policy.
These allocations remain resident for reverse/cancellation and are not physically
reclaimed. Closing old program descriptors does not prove storage reclamation.

The native guest runs the same runtime C through existing syscall adapters,
prepares the manager ELF only to allocate its matching maps, and executes its
original Linux oracle natively. Its new-layout adapter calls that unchanged
function with an original-layout temporary, then copies retained values to the
native new record. It does not use the transformed source as its own oracle.
The compiled guest runs the admitted runtime, generated copies and both source
layouts in eBPF. There is no native component route in the compiled execution.

## Test schedule and observed recovery

Each of eight alternating replacements follows the preceding
[entry-ledger schedule](time-effects-analysis.md), with these layout operations:

- Sixteen ordinary calls use both entry slots. One actual old entry then holds
  on CPU `trial % 4`; its source writes have completed but its reply/return is
  still in flight. Loading the other version is allowed, while fresh drain,
  migration begin, old retirement and new entry refuse that held layout user.
- After actual return/drain, the existing inverse mismatch preserves both
  registrations, actual old descriptor and full completed state. Restoring only
  that diagnostic word allows old slot-1 reentry, then a fresh close/drain.
- On the four reverse trials, the test injects prefix seven into the current
  new record. Generated reverse refuses before writing the inactive old record.
  Aborting retains both full object byte sequences and the old entry graph.
  Restoring only the injected prefix is test-input restoration, not a general
  semantic repair policy.
- A new transaction refuses premature publication, wrong candidate, stale
  token and wrong object ordinal. Its actual generated copy then completes,
  but cancellation leaves the post-drain old record and registrations intact.
  Duplicate cancellation refuses. The old layout reopens and an actual Linux
  call advances its seconds by one, preserving current nanoseconds.
- A fresh transaction copies that **current updated value**. Its second entry
  registration is made stale after the first applies; compiled rollback
  reverses the first and keeps old state/bindings closed. Fresh typed selection,
  drain and generated copy precede a successful retry. The newly runnable
  layout therefore includes work completed after cancellation, not an earlier
  snapshot. Both registration cells carry the same publication token.
- A new-version source call completes before actual old descriptor close.
  `F_GETFD` observes `EBADF` after close, while new registrations and completed
  values survive. Final inverse refusal/retry clears all entry cells before
  closing the current descriptor.

The final tested destination is filled with `0xa5` in every new-layout byte or
`0x5a` in every old-layout byte before each generated copy. Observations check
complete 16/24-byte records, including the default prefix; failure controls
retain the untouched target. Each layout guest completes **160** original
calls: 128 ordinary, eight held, eight inverse reentries, eight post-cancellation
old updates and eight new updates. Each source version executes 80 calls.
Entry histories retain 72 slot-0 and 88 slot-1 calls with distinct reservations,
whole-call before/after versions and cleared returned slots. There are nine
loads/publications/closes, **126** expected refusals, eight cancellations,
eight partial publication rollbacks, four unsupported reverse values and zero
unexpected failures. Generated copying completes 24 times, with four additional
reverse refusals. Final active old-layout value is seconds **-3**, nanoseconds
**999999999**; inactive new storage retains seconds -4 and the same nanoseconds.

## Raw runs and comparisons

All KVM runs use four vCPUs/1 GiB and the existing Linux 7.1.8 L1 image, SHA256
`533673dfcfd09222788d78df9a89c26be907a3f54cdc4035ebb87675d705c784`.
Clang/LLVM 18.1.3 compiles fresh runtime C through the retained project passes.
Canonical IR, BTF and image are read in place. No new KOperation, native-set
entry, kernel/verifier change or whole-image batch is added.

- [rt-time-layout-20261013-01](../../results/rt-time-layout-20261013-01/)
  stops at host C++ controller compilation on misplaced preprocessor directives.
  No KVM guest runs. Formatting is corrected before the following run. Its
  expanded work archive is byte-verified for **126** files and the duplicate
  is removed only after this analysis/extracts are pushed.
- [rt-time-layout-20261013-02](../../results/rt-time-layout-20261013-02/)
  is the first passing native/eBPF layout pair.
- [rt-time-layout-20261013-03](../../results/rt-time-layout-20261013-03/)
  adds known inactive byte patterns and copy/closed-entry timings. Both guests
  pass. The publication timer also includes one layout timing CSV append; that
  broader interval is retained and explicitly labelled in the context extract.
- [rt-time-layout-20261013-04](../../results/rt-time-layout-20261013-04/)
  captures publication completion before writing its timing row. Both guests
  pass, including the byte-pattern destination controls. All five emitted
  runtime/provider/component executable sections remain unchanged across the
  successful layout runs, as do the complete six non-migration histories.
- [rt-time-layout-effects-regression-20261013-01](../../results/rt-time-layout-effects-regression-20261013-01/)
  reruns the preceding entry-ledger mode. Both guests pass with the same 152
  original calls, all six complete histories and all five executable sections
  unchanged from `rt-time-effects-20261013-03`.

[extract_time_layout.py](extract_time_layout.py) emits fifteen adjacent
`time-layout-*.csv` tables, each below 1 MB, with **56** comparisons: 21 fresh
layout streams, twelve unchanged workflow streams, ten unchanged layout
executables, six fresh/retained effect-regression histories, five unchanged
regression executables, one unchanged original provider, and one unchanged
144-call ordinary/held/inverse-reentry source sequence. It independently checks
normalization arithmetic, every object byte, migration phases, complete-copy
count, rollback/default refusal, current-state preservation, both registry cells
and entry lifetimes. Full control prefixes include migration/journals/registry;
only descriptor numbers are normalized there. Actual descriptors, program IDs
and map IDs remain separate evidence. Compressed raw stays retained.

## Admission and measured costs

The manager including generated migration and rollback takes **6,654** verifier
work against the unchanged **1,000,000** limit. Original/new-layout components
take **1,572/1,573** verifier work. They each contain **141** instruction slots,
with three function records each. Each guest loads nine distinct program IDs;
versions alternate between the two actual owned map IDs. Individual admission
and these finite executions are not a complete composition/concurrency proof.

Final medians over eight replacements:

| Operation | Native oracle | Compiled runtime |
|---|---:|---:|
| Preparation, loading and selection | 57.340 ms | 46.407 ms |
| Successful generated object copy | 23.770 us | 6.609 us |
| Successful layout/entry publication | 23.525 us | 9.020 us |
| Old descriptor retirement | 93.120 us | 85.001 us |
| Closed entry interval, rollback/retry included | 561.615 us | 675.531 us |
| Ordinary source entry, 128 calls | 10.395 us | 1.330 us |

Copy/publication/retirement timings include management/test-run transport.
The closed-entry interval starts after resumed old work, includes the diagnostic
failed publication, retry and observations, and ends at successful publication.
The initial held-call wait and earlier cancellation are outside that interval.
Native ordinary time measures its C wrapper; compiled ordinary time includes
`BPF_PROG_TEST_RUN`. Scheduling and clock cost remain. There is no speed ranking,
isolated instruction-cost claim or latency bound. The existing
[performance lesson](../../archive/lessons/performance-attribution.md) records the
corrected clock boundary. The original provider is executable-identical to the
preceding time component; the new provider only relocates the owned stores.
No original source call adds switching lookup, registration scan or accounting.

Final separate kernel traces observe **3,578/3,825** original export calls in
the native/compiled guests during BusyBox work. Those calls remain native kernel
activity, not replacement routing. This step supplies generated layout switching
for the privately exercised BusyBox-path component; the privately tested original
function count stays three, live BusyBox replacement stays zero and WK admission
counts are unchanged. Real caller/type-user/object/alias and producer discovery,
source registration idiom ledgers, live Linux entry publication, replacing the
fixed bootstrap owner and physical code/storage reclamation remain open.
