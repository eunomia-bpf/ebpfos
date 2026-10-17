# One release erased another writer's reservation

[Active-access migration](../migration-active-access/README.md) and
[access retries](../migration-access-retry/README.md) measured one accessor.
This next question measures two successful overlapping reservations and the
release boundary between their field updates. The held writer already owns
access and has selected the original field; no reservation retry is involved.

`results/proto-migration-access-count-20261011-01/` is the only execution
attempt. Builds and separate native/JIT KVM guests succeed first time.
[Attempts](attempts.csv) accounts for both executions. The first host extractor
correctly checks all cases, shared states and reports, then fails its map/BTF
row-count assertion: an inherited expectation has 36 rather than the actual
32 fields. `first-extract.py.gz` and `first-extract.log.gz` retain that failure.
Correcting only the expected field count makes extraction pass without rerunning
guests. Final extraction source and output remain as `extract.py.gz` and
`extract.log.gz`. No execution or verifier rejection is omitted.

Compressed raw retains executed sources, build commands, native/BPF/loaded-JIT
disassembly, guest serial and archive, kernel/CPU identities, cases, shared
snapshots, actor reports, map/BTF metadata, complete stock logs and actual
loaded bytes. Primary evidence is retained; only disposable build and guest
work is removed after publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The test image contains project services;
the ordinary TC fixture uses stock map, atomic, loop-helper, verifier and JIT
paths. Clang 18.1.3 compiles the same C bodies natively and for BPF at `-O2`,
with `-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses libbpf's
C API. QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024` on an AMD EPYC 7R12.
The compiled boot marks TSC unstable due to inter-CPU skew; neither guest
records WARNING, BUG or Oops. No timing claim is made. No canonical IR, BTF or image is copied.

Compiled mode uses ARRAY maps: a 40-byte counter/marker/sum/calls/version
record, a 32-byte hold record and two 184-byte actor reports. [Maps](maps.csv)
and all [32 BTF fields](layouts.csv) match every load. Native mode uses local
records in a separate Linux guest. This explicit scalar protocol fixture is
not automatically generated Linux migration or a compiled replacement runtime.
One admitted entry selects fields from the scalar layout version; code bindings
are not replaced. The object remains allocated at the same address.

The low two bits of the version word mean original=0, busy=1 or ready=2.
Each writer reserves access by CAS from the full observed word to word+4.
CPU 2 reserves 0 to 4, selects counter offset 0 and holds before its atomic
increment. CPU 1 then reserves 4 to 8, increments that counter and releases.
Two simultaneous reservations are actually measured, not merely inferred from
source code. The clearing policy uses atomic AND with 3, removing all count
bits but retaining layout bits. The decrement policy subtracts 4, releasing
only the returning writer's reservation.

| Policy | CPU 1 release | Claim while CPU 2 held | Migration order | Result |
|---|---|---|---|---|
| No migration | 8 to 4 | None | None | Original history |
| Clear shared count | 8 to 0 | 0 to busy=1 succeeds | Before held increment | Wrong field |
| Decrement own count | 8 to 4 | Expects 0, observes 4 and fails | Retry after held return | Original history |
| Return before claim | 8 to 0 | None | Claim after held return | Original history |

Migration swaps counter and marker using atomic word loads and stores, then
publishes ready=2. The swap is two stores, not an atomic pair; CPU 2 remains
held throughout both stores in the failing policy. Its saved offset 0 now
names the marker. It increments that marker and clears count bits again,
retaining ready=2. The failure therefore is not caused by resetting the layout
tag during the late release. With own-count decrements, the held writer
instead increments the original counter and releases 4 to 0 before migration
can claim. The return-first control demonstrates the effect of waiting for
both invocations; it does not repair the clearing policy's count information.
Following READ/WRITE/READ run after the held invocation returns and any
migration finishes. The fresh writer always releases by subtracting 4.

Trial 0 starts at counter 100 / marker 1000. CPU 1 writes +1 and returns 101
under every policy. Without migration, the held writer +3 returns 104; read
with bias 14 returns 118; fresh write +5 returns 109; final read returns 123.
Final marker is 1000 and sum 314. Clearing the shared count instead makes the
held write return 1003, the next read 115, fresh write 106 and final read 120.
The final counter is 106, marker 1003 and sum 1210. Both other migration
controls preserve every original observation. All cohorts finish with three
calls; migrated cohorts finish ready=2. Those completion fields cannot detect
the lost reservation. Every field address stays within the live record's bounds.

`extract.py` independently derives every field of [128 cases](cases.csv),
[1,408 shared snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and compares logical values/returns against the
actual unchanged cohort. [Summary](summary.csv) records 16 wrong held-write
returns, following reads, final counters, markers and sums per guest. Both
controls preserve the full history in all 16 trials each. Each guest executes
496 source entries: 192 writes, 128 reads, 64 migration claims, 48 copies and
64 diagnostic releases. All 192 writer access claims succeed and all 192
release; 64 held writers return. Unexpected errors, recursion misses and
hold timeouts are zero. No source EAGAIN=11 or EBUSY=16 path is exercised;
the blocked migration claim returns observed word 4. TC returns and all
test-run syscalls succeed.

The controller initializes state only before entry; compiled code performs
all later shared writes. Native shared words use atomic accesses. CPU 1 and
CPU 2 have separate reports, read after each invocation actually returns;
the held report is read only after join. Shared snapshots occur at stable
controlled boundaries. Actual invocation completion is recorded separately
from the diagnostic hold's done flag.

All [64 admissions](admission.csv) load 247 BPF instructions and 1,306 JIT
bytes in two functions, matching actual queried lengths and saved bytes.
Verification processes 3,347 instructions with 161 total and 216 peak states,
at the unchanged 1,000,000 work limit. Each complete level-two log has
1,624,756 bytes; the inherited 16 MiB diagnostic buffer does not saturate.
Stock `bpf_loop` uses a stack context for a finite hold; this establishes no
production wait bound or source-work truncation.

The count is useful for migration only if each release leaves other admitted
accesses represented. Subtracting one reservation protects the demonstrated
boundary while retaining the same shared record and adds no verifier rule.
Only two writers and one migration are measured. Arbitrary readers/writers,
failed access claims, count overflow, owner death, source locks/RCU, automatic
lowering, relative performance, general access quiescence and code retirement
remain open. The existing migration lesson is extended; no product rule is added.
