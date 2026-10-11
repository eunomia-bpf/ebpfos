# An atomic recovery claim accepted a mixed journal read

[Saved-attempt claims](../migration-undo-attempt/README.md) retained the
ownership word and undo data before a hold. This prototype moves the hold
between reading that word and reading validity/counter, and reverses their
order. Both policies use their sampled word for the final atomic claim; neither
substitutes a fresh current word at the claim. The concrete question is whether
that sampled word identifies data read on the other side of journal reuse.

`results/proto-migration-journal-sampling-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM boots and the first independent extraction
succeed. [Attempts](attempts.csv) accounts for both executions. Compressed raw
retains executed sources, builds, object/native/loaded-JIT disassembly, guest
serial and archives, cases, shared snapshots, actor reports, complete stock
logs, loaded bytes, map/BTF records and kernel/CPU identities. Primary execution
evidence is retained; only disposable build and guest work is removed after
publication.

Both boots reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`, SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. The test image contains project services;
these ordinary TC programs use stock map, atomic, loop-helper, verifier and
JIT paths. Clang 18.1.3 compiles the same C bodies natively and for BPF at
`-O2`, with `-target bpf -mcpu=v3 -g` for BPF. The static C++ controller uses
libbpf's C API. QEMU 8.2.2 runs KVM with `-cpu host -smp 4 -m 1024`. Both
kernel logs record a remote clocksource-watchdog read timeout, and the compiled
guest marks TSC unstable due to inter-CPU skew. Neither records WARNING, BUG
or Oops. No timing claim is made. No canonical IR, BTF or image is copied;
no product or kernel code changes.

The fixture uses one 40-byte counter/marker/sum/calls/version record, a
24-byte saved-counter/validity/ownership journal, a 32-byte hold record and
two 224-byte actor reports. Compiled mode uses ARRAY maps; native mode uses
local records in a separate Linux guest. [Maps](maps.csv) and all
[40 BTF fields](layouts.csv) match every load. This explicit protocol fixture
is not automatically generated Linux migration or an implemented runtime.

Ownership packs the attempt number above a four-bit phase. Initial word 16
means attempt 1 / phase 0. CLAIM marks the object busy. PREFIX reserves phase 2,
saves and validates the counter, reserves phase 4, overwrites with the marker
and publishes stores-done=6 (word 22), returning injected source EIO=5.
CPU 2 starts undo, reads one part of the journal and holds. It has claimed
no ownership. CPU 1 claims word 22, restores the counter, clears validity,
advances ownership to 32 and reopens access. Normal read/write completes;
a second PREFIX saves the updated counter and overwrites it again, publishing
attempt 2 / phase 6 (word 38). CPU 2 resumes the remaining read and claims
its sampled word. The return-before-reuse control instead releases and joins
CPU 2 before CPU 1 proceeds.

| Read order | Before hold | After reuse | Atomic claim | Result |
|---|---|---|---|---|
| Data before attempt | First valid counter | Ownership 38 | 38 to 37 succeeds | Restores first counter into second attempt |
| Attempt before data | Ownership 22 | Second valid counter | 22 fails against 38 | Returns 125; fresh recovery restores second counter |
| Return before reuse | First valid counter | Ownership 22 before reuse | 22 to 21 succeeds | First recovery finishes before reuse |

Trial 0 starts at counter 100 / marker 1000. Write +1 returns 101. The first
journal saves 101 at word 22. After recovery, read with bias 14 returns 115
and write +3 returns 104. The second journal saves 104 at word 38. Data-first
undo retains 101, then samples and claims 38, restores 101 and finishes at
word 48 / valid=0 / original tag. Final read returns 115 instead of 118.
Attempt-first undo retains 22, then reads 104; its CAS observes 38 and returns
ECANCELED=125 without inverse or cleanup stores. Fresh undo restores 104 and
final read returns 118. The sum remains 205 and calls 2 under every policy;
those aggregates miss the wrong counter.

`extract.py` independently derives every field of [128 cases](cases.csv),
[1,536 shared snapshots](stages.csv) and [256 actor reports](reports.csv),
compares native/JIT exactly and compares each policy against the actual
original-access cohort. Per guest, [summary](summary.csv) records 16 wrong
final reads for data-first sampling, 16 mixed observations rejected for
attempt-first sampling, and 16 correct return-before-reuse controls. Each
guest executes 640 source entries: 128 writes, 128 reads, 96 claims, 96
prefixes returning EIO=5, 144 aborts and 48 releases. Aborts comprise 96 valid
undos, 16 rejected claims and 32 original-tag no-ops. All 48 held undos finish;
diagnostic timeouts, unexpected errors and recursion misses are zero. TC
returns and test-run syscalls succeed even when source returns 5 or 125.

The controller initializes shared storage only before entry; compiled code
performs all later shared stores. Shared native words use atomic accesses.
CPU 2 and CPU 1 have separate reports, and the held report is read only after
join. Shared snapshots occur at controlled stable boundaries; these snapshots
do not stand in for the mixed reads measured inside undo. Actual invocation
completion is recorded separately from the diagnostic hold's completion flag.

All [64 admissions](admission.csv) load 333 BPF instructions and 1,860 JIT
bytes in two functions; actual loaded bytes and function lengths match kernel
queries. Verification processes 2,749 instructions, with 171 total and 226
peak states at the unchanged 1,000,000 work limit. The diagnostic hold uses
stock `bpf_loop` and a stack context carrying the hold-map pointer and
threshold. Its finite cap establishes no production wait bound.

Retaining a sampled ownership word is insufficient when data predates that
word. Reading ownership first and checking that same full word after the data
reads rejects this demonstrated reuse window, even though those data reads
belong to a later attempt. It requires no extra journal bytes here. This
measures the order of atomic source operations and functional results, not
relative performance or a general snapshot algorithm. Wrap/reuse of attempt
numbers, owner death, arbitrary journal-field interleavings, automatic
lowering and general code retirement remain open. The existing recovery
lesson is extended; no verifier or product rule is added.
