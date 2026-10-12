# Live min/max layout migration and rollback

The compiled runtime now changes min/max's owned state from 24 to 32 bytes,
migrates its three live private objects from current state, and publishes both
exports and all fixture callers in one code/type epoch. Four forward and four
reverse publications pass in separate native/eBPF KVM guests. The final test
matches 97 complete storage observations, 291 per-object observations and
112 original Linux calls, with zero differences or assertion failures.
Eight copy failures and eight partial export-publication failures preserve
active objects and old bindings. Four reverse attempts refuse a nonzero added
field without changing active new-layout state.

The successful and partially failing publication paths each execute through
one compiled C migration-driver invocation. The driver reserves mutation,
copies all three objects, advances their cursor and publishes or rolls back.
The C++ controller supplies test requests and observes results; it does not
copy objects, apply inverses, choose a native component fallback or implement
the publication policy. Separate compiled phase entries exercise incomplete
migration and failure after the first object copy.

This is a private component/runtime measurement. It does not establish complete
Linux object/user discovery, reference rebasing, all-context quiescence,
instruction patching, after-handoff loading, or old code/storage reclamation.
Both prepared code graphs and both storage allocations remain resident. Only
one graph is reachable through ordinary entry admission in an epoch; the other
allocation is inactive migration/abort storage. The source's absent TCP/RxRPC
callers are not admitted. Source callback/timer/work/ops ledgers remain open.

Raw outputs, retained compressed and untracked:

- `results/rt-layout-migration-20261012-07/`: final compiler/source snapshots,
  generated migration C, BTF descriptor, objects, native binaries, KVM transport,
  actual admission logs, state, timings and complete scratch in `work.tar.gz`.
- `results/rt-layout-migration-20261012-01/` and `-02/`: host tool-build and
  object-emission failures; neither ran a guest.
- `results/rt-layout-migration-20261012-03/`: passing separate KVM differential
  with the phase-driven publication precursor, before the stale-caller control.
- `results/rt-layout-migration-20261012-04/`: actual stale-caller linker refusal;
  the runner misclassified its message and stopped before running a guest.
- `results/rt-layout-migration-20261012-05/`: passing precursor with that refusal
  and additional source-call multiplicity assertions.
- `results/rt-layout-migration-20261012-06/`: passing compiled driver for the
  successful publication; the final run also drives its partial failure.

[Key data](layout.csv), [per-object state](layout-cases.csv),
[complete normalized storage](layout-storage.csv) and [timings](layout-timings.csv)
are committed extracts, each under 1 MB. Failed scratch is compressed before
removing its expanded copy, after this analysis and extracts are pushed.

Both final guests boot the existing Linux 7.1.8 L1 image in place:
`.build/u-cpu-image-172/fixture-free-image/arch/x86/boot/bzImage`, SHA256
`1d1d9af62b9402bd05f1d4c7090e6010f212f22cb5dc6531be3bd82da1efae08`.
Each uses KVM, the host CPU model, four vCPUs and 1 GB. Native Linux executes
the selected original Linux functions compiled to x86 alongside native C policy
in the private test process. The compiled guest executes the same algorithms
through BPF syscall entries. LLVM is 18.1.3 with WK's retained lowering recipe
and pass binaries, restored only from the focused RT archive. Canonical IR,
BTF and images are read in place, never copied. Kernel version, CPU information,
boot log, compiler recipe and image identity remain in the raw output. Both
boots use HPET reference calibration after PIT calibration fails; no unstable
clock notice appears in the captured final logs.

`append_layout.cpp` is a C++ LLVM/BTF compiler tool. For this supported tail
addition, it checks the original source record's size and member offsets against
old BTF, then requires every retained field to keep its offset, extent and BTF
type. It creates the new complete source type from the new BTF, preserving the
original LLVM memory operations. It refuses by-value signatures, allocated
owned records and embedded allocation/argument users needing relayout. This
pointer-owned source closure has three arguments using the record, exactly the
two Linux exports and their private window helper. These checks are not general
source-user discovery or an arbitrary record-relayout compiler.

The evolved record is named `minmax_v2` so both prepared BTF versions can coexist
in the bootstrap object. It retains `s[3]` at offset zero and adds unsigned
64-bit `reserved` at offset 24, with size/alignment 32/8 instead of 24/4.
This is a changed owned type and changed storage-array stride, not a wrapper
that passes the original 24-byte field as the new interface. Its actual source
functions and callers expose `struct minmax_v2 *` in BTF. The old functions
expose `struct minmax *`. Old and new min/max imports are checked separately by
the standard typed ELF linker, and the old provider contracts still match the
original Linux descriptor. No interface/layout comparison is disabled.

Old layout version:
`4b335286132c2691342b12b58448db87a1a2abe07fc392d608eb06654f5a0a4d`.
New layout version:
`af80d08d3956abb22b208d41c9865feb70b8d20247a6b58c36001b7e45be15cb`.
These are compatibility metadata, not executable authority or a semantic proof.
The generic logical/physical ABI packaging gap described by earlier RT reports
remains open; the known runtime/migration closure is assembled before lowering.

`typed_migration.cpp` reads both real BTF layouts through the existing C++ BTF
model and libbpf C API. It emits C with actual old/new record parameters and
member selectors, plus size/offset assertions. Equal-type retained fields are
copied to their destination members. This pointer-free array field contains
the three eight-byte samples. The added plain unsigned field requires an
explicit default; here the declaration is `reserved=0`. Reverse migration
requires the current added field to equal that default before any target
write. Otherwise it returns `ERANGE`. Source NULL parameters return `EINVAL`.
Unknown fields, changed retained types, pointers and unsupported geometry refuse
generation. The body is compiled by the project's pipeline, not emitted by
Python or installed as native migration policy.

The declared correspondence is `s`→`s`, preserving all six Linux sample values.
The new reserved field is zero and is unused by the unchanged Linux algorithms.
The supported reverse domain is zero; the test-owned new-layout caller also
writes seven to exercise refusal. It clears that field through a subsequent
actual new-layout call before reverse migration can proceed. Both calls update
the samples; the later reverse preserves those current values, rather than
reconstructing an earlier snapshot. BTF names/offsets alone cannot justify this
semantic correspondence, defaults or inverse domain.

`migration.c` is product C. Begin checks closed admission, complete unchanged
zero drain and prepared typed selection under the execution inventory writer.
On success it returns the positive writer token and retains exclusion until
abort/publication. Its owner initializes a private cursor and advances only
after each actual object migration returns. Publication refuses an incomplete
cursor, uses the existing export ledger's ordered apply/rollback, then changes
the graph binding and releases admission. A returning migration error aborts
without restoring source-object bytes. A failed export rebind reverses only
the applied binding writes. Unsupported inverses retain exclusion instead of
authorizing execution of a partially bound graph.

The cursor and export registry form one migration domain with the same lifetime
and mutation exclusion. Its five-argument publication API is ordinary C that
fits BPF's call registers. The generic handover policy types contain no min/max
layout. The prepared migration driver is a typed user of both layouts and
returns from its source accesses before release; phase calls return before a
separate publication request. This covers this prepared two-layout graph,
not arbitrary replacement of the runtime or the driver itself.

The complete private object inventory consists of slots 0, 1 and 2. Old storage
contains three 24-byte records; new storage contains three 32-byte records.
The owner preserves identity by slot. Addresses change; there are no escaped
object/interior pointers, saved source frames after drain, cycles, integer
address encodings, DMA or external address comparisons in this fixture.
Stable control storage contains execution records, cursor, registrations and
test counters, with no by-value min/max member. Migrators use disjoint current
source and inactive destination storage. A broad Linux object census and alias
rebasing are not supplied by these fixed allocations.

Every ordinary source user reserves a version at the existing stable entry,
then calls its version-specific min or max caller. Each caller has two fixed
direct Linux calls using only its layout and storage-array stride. Its executing
record remains live until that caller returns. New entry admission is closed
through every copy, failure, registry reversal and publication. The writer is
reserved only after drain, so it does not block operations needed to finish
old callers. The owner serializes preparation and migration requests. Lost
owners, journal corruption and general drain liveness are not tested.

Each of eight alternating updates:

1. Refuse migration while entry admission is open, then hold actual old min
   and max callers after their first source call. Close admission and refuse
   migration while they remain in flight. Eight late requests stay outside.
2. Release/join the old callers, inspect one→zero blockers and verify both
   calls used the old layout/version. Reserve the writer. Premature publication
   returns `EAGAIN`; a stale completion token refuses. Copy object zero, then
   pass NULL as object one's inactive target. Generated migration refuses,
   compiled abort releases exclusion, and active objects remain unchanged.
3. Reopen the old entry and complete two more source calls on object two,
   retaining all completed work. On reverse updates, write the new reserved
   field to seven, close/drain, copy object zero, and refuse object one's
   unrepresentable inverse. Active new state stays unchanged. Reopen, clear
   the field with another real new-layout call, and drain that current state.
4. Prepare a stale expected second export cell. One compiled driver copies
   all three current objects, changes the first export cell, encounters the
   stale second cell, reverses the first, aborts and keeps the old graph closed.
   Late requests refuse; no source snapshot is restored.
5. Prepare a correct journal. One compiled driver performs all three migrations
   and publishes both exports and the new graph. Before any new ordinary user,
   compare all retained fields between current source and migrated objects.
   Call min/max on all three objects through the new layout, then remove the
   superseded registrations under a fresh closed drain and reopen.

Test delay uses the existing stock callback loop, not a native pause service
or a component registration. Denied requests are diagnostic attempts; this
does not implement a compiled scheduler queue or accepted-input handover.
The source objects and inventory are initialized once. Only delay flags reset
between trials, through compiled fixture code.

Final per guest: eight publications, four in each direction; 97 observations
of all 1,600 bytes of normalized control/old/new storage; 291 per-object rows;
112 Linux calls; eight copy aborts; eight partial publication reversals; four
inverse refusals; 256 denied entries; zero differences and assertion failures.
Program/BTF target identifiers are normalized to the same prepared member
names for comparison. All other storage bytes, source values, progress,
generations, incarnations, counts and errors compare exactly. The extractor
independently checks retained fields, abort prefixes, inverse domain and
whole-call version tags, beyond the controller's final verdict.

The stale-caller negative compiles a real caller with the old record and
24-byte stride but imports `v2_minmax_running_min`. Typed ELF linking refuses
`incompatible prototype or type version: v2_minmax_running_min`. That object
is never loaded/executed. Final complete contexts both admit: worker 5,776
processed instructions, manager 4,873, unchanged 1,000,000 limit. The loaded
worker reports 1,583 BPF instructions, 7,004 JIT bytes and 20 JIT functions.
Work statistics are verifier work, not runtime performance.

Final nanoseconds, minimum / median / maximum:

| Interval | Native | Compiled |
| --- | --- | --- |
| Close invocation | 140 / 195 / 1130 | 840 / 1140 / 1421 |
| Release and join old users | 70672 / 117779 / 321332 | 122223 / 125577.5 / 272036 |
| One driver: three copies and publication | 140 / 160 / 230 | 410 / 415 / 450 |
| Request through tested failures to publication | 425459 / 518699 / 792038 | 353267 / 420524 / 532791 |

Each interval has eight samples. Native invokes C directly; compiled invokes
`BPF_PROG_TEST_RUN`. The request interval includes deliberate holds, denied
requests, inspection, abort/reopen and optional inverse-domain refusal. It is
not a general Linux switch bound or a measurement of loading, text patching,
large object populations or reclamation. No speedup follows from the lower
compiled request median. Ordinary-call timing is not remeasured here; the
version-specific callers retain direct source calls without migration checks.

Attempt 01 encountered LLVM's `-fno-exceptions` tool-build flags and a metadata
tracking API error; explicit host-tool exceptions and `TrackingMDRef::reset`
fixed the build. Attempt 02 emitted the evolved type and migration but BPF
object emission refused the six-pointer publication API's stack argument.
Grouping the cursor and registry into their migration domain fixed the C API
without changing the verifier or rewriting bytecode. Attempt 03 passed both
guests. Attempt 04 correctly refused the stale caller, while the runner looked
for the wrong wording; it ran no guest. Attempt 05 passed the strengthened
type/control and source-count test. Attempt 06 added the compiled successful
driver and passed. Attempt 07 also routes the partial publication failure
through that driver and passes the complete final workload. All attempts,
including earlier positive but narrower evidence, remain separate in the CSV.

The result is a finite live layout transition with a generated, admitted
migration and rollback in a known private domain. It is not a formal migration
compiler proof, arbitrary layout support, full Linux reference/scheduling
integration or general code/type replacement safety.
