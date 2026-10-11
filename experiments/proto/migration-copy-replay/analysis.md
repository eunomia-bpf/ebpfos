# Result and measured scope

[Migration claim/readiness](../migration-claim-ready/README.md) copied once
and explicitly left repeated application open. Existing native migration
rollback measured failure partway through a population; undo re-entry
measured whether a log still selected the intended object. Neither tested
re-entering a successful copy on the same, already migrated object.

This prototype retains the winning compare/exchange result in an array-map
observation, then invokes the copy again after a completed new-layout write.
No object pointer crosses the return boundary. Each invocation obtains the
same fixed array-map record by a fresh lookup. Its five 64-bit words are
word0, word1, sum, calls and version; word0 originally contains the counter,
word1 the marker. Copy swaps the first two words and publishes ready=2 with
atomic exchange. The initial claim changes original=0 to busy=1. The saved
claim-won flag remains 1 throughout; it is an observation of the successful
claim, not a newly acquired permission.

The owner executes on CPU 2. A separate CPU-1 thread attempts a claim and
loses, then joins; later CPU-1 invocations read before and after replay.
All operations are ordered by return and thread join. Each compiled step
uses TC BPF_PROG_TEST_RUN with repeat 1, and actual program CPU samples
match the requested CPU. The no-migration baseline performs the same three
counter writes and two reads without claiming or copying. The one-copy
control migrates once and omits replay. The two replay policies differ
only in whether the copy requires the current tag to be busy.

| Policy, per guest | Trials | Copies applied | Replay skipped | Wrong final states |
|---|---:|---:|---:|---:|
| No migration | 16 | 0 | 0 | 0 |
| Copy once | 16 | 16 | 0 | 0 |
| Saved claim replay | 16 | 32 | 0 | 16 |
| Busy check replay | 16 | 16 | 16 | 0 |

Trial 0 begins with counter 100 and marker 1000. The original write of 1
returns 101. The owner claim returns 0 and wins; the visitor returns 1 and
loses. The first copy returns previous tag 1 and publishes 2. A following
write of 3 returns 104; all before-replay reads return 118 with bias 14.
The saved-claim replay exchanges the fields again, returning previous tag
2. The tag still promises the new layout, but its counter field now contains
marker 1000. The following read returns 1014, and the final write of 7
returns 1007. The actual counter remains 104, marker becomes 1007, sum is
1212 and calls 3. The baseline and both controls return 118 for that read
and 111 for that write, ending with counter 111, marker 1000, sum 316 and
calls 3. The current-tag replay observes ready=2, increments skipped once,
returns 0 and changes no state.

`extract.py` independently derives all fields of 128 combined trial rows
and 2,560 state rows from their inputs and scheduled phases. It compares
native/JIT rows exactly and every policy against the actual no-migration
return and state history. Logical counter/marker observations follow the
parity of actual copy counts, rather than assuming that a ready tag proves
the layout. Raw word0/word1 and every operation's returned value are also
retained. Per guest there are 496 source entries: 192 writes, 128 reads,
96 claims, 64 applied copies and 16 skipped copies. Claims select 48 winners
and 48 losers. All 16 saved-claim replays cause both a wrong read and a wrong
write. These expected incorrect protocol outcomes are separate from the
controller's zero unexpected errors.

Clang 18.1.3 builds native C and BPF v3; C++ uses libbpf's C API. QEMU 8.2.2
uses KVM, host CPU, four vCPUs and 1 GiB. Both boots reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; these ordinary scalar-array
operations use the stock verifier/JIT. All 64 admitted copies have 126 BPF
instructions, 610 JIT bytes and one function. Each log processes 157
instructions with 10 states and the unchanged one-million-instruction work
limit. Loaded x86 JIT and native disassembly contain the actual locked
compare/exchange and atomic exchange at the version word. Controller exits
and recursion misses are zero.

Actual map descriptions report array state with four-byte keys, 40-byte
values and one entry, and array observations with four-byte keys, 136-byte
values and two entries. BTF state members occupy offsets 0, 8, 16, 24 and
32. Native uses a fixed C++ stack record and the same C field-operation
bodies; this is not a native kernel allocation or native map comparison.
The fixture's wire type remains unchanged in BTF. Tags, the field swap and
the replay check are explicit input code, not product type-version checking.

Compressed raw under `results/proto-migration-copy-replay-20261011-01/`
contains both serial streams and guest archives, executed source/transport
snapshots, compiler output, native disassembly, BTF/IR, all 64 full verifier
logs and loaded-code dumps, map descriptions, CPU samples, image
configuration/version and commands. The first build and both boots succeed;
no failed attempt or rejected load precedes them. No guest module or native
fallback is used. All compressed primary evidence remains retained;
disposable build files can be removed after publication.

The current-tag control establishes skipping a completed copy for this
ordered re-entry. It does not lock the record or prove that two simultaneous
invocations cannot both observe busy and copy. A new migration generation,
progress within a split copy, failure recovery, cancellation, arbitrary
object ownership and generated migration remain unmeasured. The distinct
lesson is that one elected owner and a retained claim do not ensure one
application of a continuation's field updates.
