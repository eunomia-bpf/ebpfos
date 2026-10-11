# Result and measured scope

The design permits migrating an object on first access within an epoch,
using a per-object version tag. Existing prototypes measured publishing
every accessor after migration, covering offline per-CPU objects, and
binding undo to the intended object across re-entry. They did not measure
whether an atomic migration claim could also announce a completed layout.
This prototype isolates that interval without replacing code or generating
a migration.

The record contains five 64-bit words: word0, word1, sum, calls and version.
Originally word0 is the counter and word1 the marker. Migration swaps those
words; new-layout accesses select word1. Tags are original=0, busy=1 and
ready=2. The owner on CPU 2 performs a real compare/exchange from original
to either ready or busy. A separate CPU-1 thread attempts the same claim,
then joins. Another CPU-1 invocation reads before copying. The owner swaps
the fields in one subsequent invocation and publishes ready through atomic
exchange. A following CPU-1 read and CPU-2 counter write complete the trial.
The unchanged baseline performs the same reads and counter writes without
claiming or copying. All TC executions use BPF_PROG_TEST_RUN with repeat 1;
actual CPU samples match the requested CPU throughout.

| Policy, per guest | Trials | Claim winners / losers | Reads before copy | Reads after copy |
|---|---:|---:|---|---|
| No migration | 16 | 0 / 0 | Correct counter | Correct counter |
| Ready at claim | 16 | 16 / 16 | Marker mistaken for counter | Correct counter |
| Busy until copy | 16 | 16 / 16 | Deferred without reading fields | Correct counter |

In trial 0, the initial counter is 100 and marker 1000. The original write
of 1 returns 101, with sum 101 and calls 1. The winning claim returns old
tag 0; the second claim returns 2 or 1 and reports no win. Before copying,
the early-ready reader selects word1=1000 and returns 1014 with bias 14.
The baseline returns 115. The busy reader records deferred=1 and returns
0 without loading either field. After copying, both migration readers
return 115. The following write of 3 returns 104 in all policies; the final
counter is 104, marker 1000, sum 205 and calls 2. Checking only the final
record would miss the earlier incorrect read.

`extract.py` derives each field of all 96 combined trial rows and 1,536
state rows independently from the input values and scheduled phases. It
compares every native/JIT row exactly, and compares later returns and final
records with the actual unchanged baseline. Each guest executes 288 source
entries: 96 writes, 96 reads, 64 claim attempts and 32 copies. The migration
claims have 32 winners and 32 losers. Early-ready produces 16 incorrect
reads; busy produces 16 deferred reads and all 16 retries succeed. These
are expected protocol outcomes, not controller errors.

Clang 18.1.3 builds native C and BPF v3. The C++ controller uses libbpf's C
API. QEMU 8.2.2 uses KVM, host CPU, four vCPUs and 1 GiB. Both boots reuse
Linux `7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; these ordinary scalar-array
operations use the stock verifier and JIT. Each of 48 admitted copies has
119 BPF instructions, 566 JIT bytes and one function. Each log processes
146 instructions with 9 states and the unchanged one-million-instruction
work limit. The loaded x86 JIT contains locked compare/exchange and atomic
exchange at the version word. All controller exits, unexpected errors and
recursion misses are zero.

Actual map descriptions report an array state with four-byte keys, 40-byte
values and one entry, and an array report with four-byte keys, 128-byte
values and two entries. BTF records state members at offsets 0, 8, 16, 24
and 32. Native uses a fixed C++ stack record with the same C atomic and
field-operation bodies; it does not test native kernel allocations or a
native map implementation. Compiler and kernel type descriptions stay at
the fixture's wire record; tags and field interpretation are explicit
fixture code, not product type-version enforcement.

Compressed raw under `results/proto-migration-claim-ready-20261011-01/`
contains both serial streams and guest archives, executed source and
transport snapshots, compiler output, native disassembly, BTF/IR, all 48
full verifier logs and loaded-code dumps, map descriptions, CPU samples,
image configuration/version and commands. The first build and both boots
complete successfully; no rejected load or failed attempt precedes them.
No guest module or native fallback is used. All compressed primary evidence
remains retained; disposable build files can be removed after publication.

Only the first claimant is scheduled to copy, exactly once. Its retained
claim-won observation is not a general permission for replaying the copy.
The controller joins each invocation before the next; no field access runs
simultaneously with the copy. The busy control therefore establishes the
readiness distinction for this ordered schedule, not a proof of concurrent
memory ordering, exclusion, cancellation, recovery after a failed copy,
generation handling, or general migration. Those remain separate compiler
and OS obligations. The new lesson records claim versus completion as a
distinct trap from accessor publication and undo target identity.
