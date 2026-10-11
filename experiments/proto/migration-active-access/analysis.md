# Busy was claimed while an old-layout writer remained active

[Migration claim/readiness](../migration-claim-ready/README.md) distinguished
selecting a migrator from publishing completed fields, with ordered accessors.
This prototype measures the remaining pre-existing-access boundary. The object
stays allocated at one address, the fields really swap, and a single accessor
invocation remains active across that swap. There is no object-slot replacement,
undo, cached counter store or second allocation.

Two attempts are retained in [attempts.csv](attempts.csv). In
`results/proto-migration-active-access-20261011-01/`, builds and all 64 native
trials complete. The first BPF load returns -28 / ENOSPC; the controller exits
3 before any compiled source entry. Its level-2 rolling log contains exactly
2,097,151 bytes from a 2 MiB buffer, starts mid-trace and ends at 6,305 processed
instructions, limit 1,000,000. It supplies no admission or JIT execution.

Only `control.cpp`'s log array changes, from 2 to 16 MiB. In
`results/proto-migration-active-access-20261011-02/`, both separate native/JIT
guests and the first independent extraction succeed. Both attempts' BPF ELF
objects are byte-identical. Each successful load retains 3,061,254 log bytes
and the same 6,305 processed instructions. The first complete native cases,
shared snapshots and actor reports also match the second native run exactly;
they remain an additional 64 native trials, not part of the final paired count.
No missing failed-load record becomes an admission.

Both attempts retain compressed sources, build commands, native/BPF code,
guest serial/archive, kernel/CPU identities, all executed cases and reports,
map/BTF metadata and actual load logs. The final attempt additionally retains
loaded translated/JIT bytes and function lengths. Primary evidence remains;
only each attempt's disposable build and guest work is removed after publication.

All four boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`,
SHA256 `af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. This test image contains project services;
the TC fixture uses stock map, atomic, loop-helper, verifier and JIT paths.
Clang 18.1.3 compiles the same C bodies natively and for BPF at `-O2`, with
`-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's C
API; QEMU 8.2.2 uses KVM, `-cpu host -smp 4 -m 1024`. Both native boots and
the final compiled boot log a remote clocksource-watchdog read timeout; the
final compiled boot also marks TSC unstable due to inter-CPU skew. None logs
WARNING, BUG or Oops. No timing claim is made.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 32-byte hold record and two 168-byte actor reports. [Maps](maps.csv)
and all [30 BTF fields](layouts.csv) match the 64 final loads. Native mode uses
local records in a separate Linux guest. This is an explicit scalar protocol
fixture, not automatically compiled Linux migration or an implemented runtime.

Version 0 is original, 1 busy, 2 ready; bit 4 reserves an ordinary accessor.
CPU 2 starts a WRITE, observes original=0 and selects counter offset 0.
It holds before fetch/add. In the failing policy CPU 1 changes version 0 to
busy=1, swaps the two words with atomic loads/stores and publishes ready=2. The held
writer resumes with its already selected offset. Fetch/add now increments
the marker, so even its returned old value is wrong. All accesses are within
the allocated record; memory-safe stock admission does not establish the
logical counter history across migration.

The reserved-access control first compares original=0 to original|active=4.
During its hold the migration CAS observes 4 and loses. No copy is invoked
on that failure. After the writer's actual return, retry claims 0 to 1, copies
the completed counter and publishes 2. The return-before-claim control uses
no access reservation and instead joins the writer before attempting migration.
A following READ, WRITE and READ run after every held writer has returned.

| Policy | Version during writer hold | First migration claim | Where the held increment lands |
|---|---|---|---|
| No migration | Original 0 | Not attempted | Original counter |
| Busy without access reservation | Original 0 | Succeeds; copy publishes 2 | Migrated marker |
| Reserved access | Active 4 | Fails; retry succeeds after return | Original counter, then copied |
| Return before claim | Original 0 | Attempted only after return | Original counter, then copied |

Trial 0 starts at counter 100 / marker 1000. The unchanged writer +1 returns
101, following read with bias 14 returns 115, and following write +3 returns
104; final read returns 118 and sum is 205. With early busy/copy, the held
writer +1 returns 1001. Following read returns 114, write +3 returns 103 and
final read returns 117. The final marker is 1001 and sum 1104. Version is
ready=2, calls is 2, and the hold completes; those completion fields alone
miss the wrong field, returned values and abstract state.

`extract.py` independently derives every field of [128 final cases](cases.csv),
[1,280 shared snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and compares the logical observations against the
actual no-migration cohort. [Summary](summary.csv) records 16 wrong held-write
returns, following reads, final counters, markers and sums per final guest.
Both controls preserve all observations. Each final guest executes 432 source
entries: 128 writes, 128 reads, 64 migration claims (16 fail against active=4),
48 copies and 64 releases. All 64 held writers finish with zero timeouts,
unexpected errors or recursion misses. CLAIM returns its previous word, so
active=4 is its failed-claim source result; no EBUSY=16 path is exercised.
TC returns and all test-run syscalls succeed.

The host initializes state only before source entry; compiled code performs
all later shared writes. Native shared words and snapshots use atomic accesses.
The held writer report is read only after join, and CPU 1 uses a separate
report. Shared snapshots occur at stable controlled boundaries; actual caller
completion is recorded independently of the diagnostic hold's done flag.

All [64 final admissions](admission.csv) load 236 BPF instructions and 1,233
JIT bytes in two functions, matching actual queried lengths and saved bytes.
Verification processes 6,305 instructions, with 304 total and 358 peak states,
at the unchanged 1,000,000 work limit. Stock `bpf_loop` uses a stack context
for the finite diagnostic hold; this establishes no production wait bound.

The reservation protects the measured active-writer interval using the existing
version word. It adds an atomic reserve/release to ordinary access and permits
only one accessor here. Multiple readers/writers, acquisition retries across
other versions, source locks/RCU, general type-user quiescence, generated
migration, performance and code retirement remain open. The existing migration
and diagnostic-capacity lessons are extended; no new product rule is added.
