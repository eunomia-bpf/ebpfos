# Result and measured scope

The next open question in `migration-key-reuse` concerned the interval
between an identity comparison and its later write. Its checked control
compared and applied undo in one invocation. Here a first invocation returns
after comparing original object A, retaining only a scalar permit in an
array-map continuation. A second invocation looks up the key again after
deletion and reinsertion. No object pointer crosses the return boundary.
This isolates a compiler re-entry obligation, not an in-invocation pointer
lifetime or simultaneous memory-access race.

The state is a one-entry `BPF_MAP_TYPE_HASH`. Its record has counter, marker,
sum, call count and explicit allocation identity. An admitted migration
swaps the first two words and records key 0 / identity A. Insertion at key 1
then fails with `-E2BIG`, before any new code is published. The check step
successfully compares the migrated object A and saves permit 1 in a 32-byte
array-map journal. A separate thread on CPU 1 deletes A and creates B at key
0, then joins. The applying step on CPU 2 obtains B through a fresh lookup.
It either trusts the earlier permit or compares B with the recorded identity.
The delayed-reuse control applies undo to A before constructing B.
Every operation runs as TC `BPF_PROG_TEST_RUN` with repeat 1; actual program
CPU samples match the requested CPU throughout.

| Policy, per guest | Trials | Successful checks | Application's target | Wrong new-record histories |
|---|---:|---:|---|---:|
| No migration | 16 | 0 | No active undo | 0 |
| Saved comparison | 16 | 16 | Swaps B | 16 |
| Re-check on application | 16 | 16 | Skips B | 0 |
| Reuse after application | 16 | 16 | Restores A | 0 |

Trial 0 records checked identity 100 / match 1 / permit 1. After reuse,
the fresh record is identity 101, counter 200 / marker 2000. The applying
step records identity 101. Trusting the permit swaps B's words, then its
counter increment of 3 returns 2003 and its reader returns 2017. The actual
no-migration and both controls return 203 / 217 and retain marker 2000.
The permit remains 1 in the observation even in the re-check control: its
earlier comparison was true; the newly selected target differs. Journal
active becomes zero after applying/skipping, so that retained bit is not
a permission for another invocation in this fixture.

`extract.py` independently derives every field of 128 combined trial rows
and 1,280 phase rows, compares native/JIT records exactly, and compares each
policy with the actual no-migration history. Per guest there are 624 source
entries: 128 counter calls, 48 migrations, 48 successful comparisons, 32
applied inverses, 16 skipped inverses, 128 creations, 128 deletions and 64
expected insertion failures. The compiled map really returns -7 at capacity;
native C++ enforces the fixture's explicit one-record capacity and returns
the same error. This is no native Linux hash-map implementation comparison.
The insertion-failed phase retains the error before the next operation
clears its current-operation error. Unexpected errors are zero.

Clang 18.1.3 builds native C and BPF v3; Clang C++ uses libbpf's C API.
QEMU 8.2.2 uses KVM, host CPU, four vCPUs and 1 GiB. Both boots reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; these ordinary scalar-map
operations use the stock verifier/JIT. Each of 64 admitted copies has 197
BPF instructions / 929 JIT bytes / one function, processed 242 instructions
/ 17 states. All logs retain the unchanged one-million-instruction work
limit. Actual map descriptions show hash state 40 bytes, array journal 32
bytes and array observations 168 bytes; each has one entry and a four-byte
key. BTF offsets, admitted bytecode and loaded JIT are retained.

Compressed raw under `results/proto-undo-check-reentry-20261011-01/` contains
both serial streams and guest archives, executed source and transport
snapshots, compiler output, BTF/IR, native disassembly, all 64 full admission
logs and loaded-code dumps, CPU samples, image configuration/version and
commands. The first build and both boots complete with controller exit 0;
no failed build, timeout or rejected load precedes them. No guest module or
native fallback is used. All compressed primary evidence remains retained.

This is explicit fixture code, not a compiler pass. The native oracle uses
C++ allocation/deallocation and C field-operation bodies, not native kernel
allocations. The compiled path really deletes and inserts hash-map bindings,
but measures neither physical address reuse nor backing-storage reclamation.
Distinct IDs are supplied; generation wrap and general identity generation
remain open. The comparison result is a scalar, not an owned reference or
a stable typed pointer. The controls permit replacement only between
invocations; they establish no general exclusion during comparison/store,
generated migration, type-user discovery or typed-store authority. The
existing wrong-target lesson is extended rather than duplicated.
