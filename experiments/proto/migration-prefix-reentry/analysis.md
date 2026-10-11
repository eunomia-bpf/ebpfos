# Result and measured scope

[Completed-copy replay](../migration-copy-replay/README.md) showed that a
current busy-tag check skips replay after ready is published. It left
progress within a split copy open. Here the same check passes after a
completed prefix, while the migration is still busy and one original field
has already been overwritten. Existing native population rollback measured
partial in-place failure, not restarting this completed prefix.

The original record has counter in word0 and marker in word1, plus sum,
call count and version. CPU 2 writes the counter and atomically claims
original=0 to busy=1; a CPU-1 claim loses. The prefix saves word0 into a
separate journal, assigns word0=word1, sets journal phase 1 and returns.
The only remaining original counter value is now in that journal. A CPU-1
read returns deferred without selecting either field. The next owner entry
either resumes at the suffix, repeats the prefix while checking busy, or
also checks journal phase 0 before repeating. The suffix requires phase 1,
assigns word1=saved counter, records phase 2 and publishes ready=2 through
atomic exchange. A CPU-1 read, CPU-2 counter write and final CPU-1 read
complete the trial. The unchanged baseline performs the same two writes
and three reads without migration.

| Policy, per guest | Trials | Prefixes applied / skipped | Saved counter lost | Wrong final counters |
|---|---:|---:|---:|---:|
| No migration | 16 | 0 / 0 | 0 | 0 |
| Resume suffix | 16 | 16 / 0 | 0 | 0 |
| Restart prefix while busy | 16 | 32 / 0 | 16 | 16 |
| Check prefix phase | 16 | 16 / 16 | 0 | 0 |

Trial 0 starts with counter 100 and marker 1000. The original write of 1
returns 101. The first prefix saves 101 and leaves both record words at
1000, tag busy, journal phase 1. Restarting the prefix saves its current
word0=1000 over the original 101 and returns 1000. Its suffix publishes
counter 1000, so the following read returns 1014 with bias 14 and the write
of 3 returns 1003. Final counter/sum are 1003/1104, with calls 2 and marker
1000. The baseline and both controls read 115, write 104 and end with
counter/sum 104/205. The phase-check control observes busy=1 but skips
phase 1, returning 0 while retaining saved counter 101. All migration
policies defer the earlier busy read once; both successful controls retry
it after ready without changing its requested bias.

`extract.py` independently derives every field of 128 trial rows and 2,816
state rows from inputs and scheduled phases. It compares all native/JIT
rows exactly and later reads, writes and final state with the actual
unchanged history. Raw record words and journal contents are reported
during the partial copy, without pretending that either complete layout
exists then. Per guest there are 544 source entries: 128 writes, 192 reads,
96 claim attempts, 80 prefix calls and 48 suffixes. Claims select 48 winners
and 48 losers; 64 prefixes apply and 16 skip. All 48 migration-time reads
defer. Expected corrupted histories are separate from zero unexpected
execution errors and recursion misses.

Clang 18.1.3 builds native C and BPF v3; C++ uses libbpf's C API. QEMU 8.2.2
uses KVM, host CPU, four vCPUs and 1 GiB. Both successful boots reuse Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, build #63, GCC 13.3.0 / GNU ld 2.42,
image SHA-256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The existing image contains project services; these ordinary scalar-array
operations use the stock verifier/JIT. All 64 admitted copies have 162 BPF
instructions, 820 JIT bytes and one function. Each log processes 200
instructions with 14 states and the unchanged one-million-instruction work
limit. Native and loaded x86 JIT dumps contain actual compare/exchange
and atomic exchange at the version word. Every compiled operation uses TC
BPF_PROG_TEST_RUN with repeat 1; actual CPU samples match the requested CPU.

Actual maps use four-byte keys: state array 40-byte values/one entry,
journal array 16-byte values/one entry, observation array 160-byte values/
two entries. BTF state members occupy offsets 0, 8, 16, 24 and 32. Native
uses fixed C++ stack records with the same C field-operation bodies; this
is not a native kernel allocation or native map implementation comparison.
The BTF wire record remains unchanged; tags, progress and field interpretation
are explicit fixture code rather than product type-version enforcement.

Attempt `results/proto-migration-prefix-reentry-20261011-01/` failed during
the first BPF build: `bpf/bpf_helpers.h` was outside its include path. The
compiler exited 1; no native build, guest or admission ran. Its compressed
source snapshots, build output and traceback remain retained. The fixture
was corrected to use the earlier prototypes' explicit helper declarations.
Attempt `results/proto-migration-prefix-reentry-20261011-02/` builds and
completes both real KVM boots with controller exit 0; no load rejects. Its
compressed evidence includes serial streams, guest archives, executed
sources/transport, compiler output, native disassembly, BTF/IR, all 64 full
verifier logs and loaded-code dumps, map descriptions, journal snapshots,
CPU samples, image configuration/version and commands. Both attempts are
extracted in attempts.csv. No module or native fallback is used. All
compressed primary evidence remains retained.

Every step returns and each visitor thread joins before the next operation;
the prefix records phase 1 before its tested re-entry. There is no fault or
interruption between saving the counter, writing word0 and recording phase.
The controls establish progress handling at completed step boundaries,
not failure recovery within a step, concurrent owner exclusion, memory
ordering, rollback, generation handling or automatic migration. The
continuation-replay lesson is extended for this recurrence: progress must
distinguish completed effects even while the object remains busy.
