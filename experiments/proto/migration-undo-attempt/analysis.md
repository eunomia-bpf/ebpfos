# A new recovery claim used the old counter

[Journal reuse](../migration-journal-reuse/README.md) measured old cleanup
clearing a later validity flag. Here both completed recoveries finish all
journal writes before reopening. The delayed call instead holds before its
atomic ownership claim, with undo inputs from the first attempt. It asks
whether claiming the current ready phase also associates those inputs with
that attempt. The same object and journal remain allocated throughout.

`results/proto-migration-undo-attempt-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM guests and first independent extraction succeed.
[Attempts](attempts.csv) accounts for both executions. Compressed raw retains
executed sources, command/build logs, native/object/loaded-JIT disassembly,
guest serial and archives, cases, shared snapshots, actor reports, admissions,
loaded bytes, map/BTF records and kernel/CPU identities. No primary execution
evidence is deleted.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Both record image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
The image contains project services; these ordinary TC programs use stock
map, atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiles native
and BPF C at `-O2`; BPF uses `-target bpf -mcpu=v3 -g`. The static C++ controller
uses libbpf's C API. QEMU 8.2.2 uses KVM, `-cpu host -smp 4 -m 1024`.
The compiled guest marks TSC unstable during boot; neither guest records a
WARNING, BUG or Oops. No timing claim is made. No canonical IR, BTF or image
is copied, and no product or kernel code is changed.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 24-byte saved-counter/validity/ownership journal, one 32-byte hold
record and two 224-byte actor reports. Native mode uses local records and the
same C bodies in a separate Linux guest. [Maps](maps.csv) and
[40 BTF fields](layouts.csv) match all 64 loads. The explicit fixture is not
automatically generated Linux migration or an implemented kernel runtime.

The ownership word stores attempt number in the upper bits and phase in its
low four bits. Initial attempt 1 / phase 0 is word 16. CLAIM sets busy=1;
PREFIX reserves phase 2, saves the counter, marks it valid, reserves phase 4,
overwrites the counter with the marker and publishes phase 6 (word 22).
It returns injected source EIO=5. The first ABORT records word 22 and its
valid counter, then holds before compare-and-exchange. The journal remains
unchanged and unreserved during that hold.

A fresh CPU-1 ABORT claims word 22 to word 21 (attempt 1 / aborting=5),
restores the counter, clears validity, advances to attempt 2 / phase 0 (32),
then reopens original=0. A normal write finishes before another PREFIX saves
the updated counter, overwrites it and publishes attempt 2 / phase 6 (38).
Release resumes the delayed first call. The current-phase policy reads 38,
reserves it to 37 and applies its old counter associated with 22. The
saved-attempt policy compares 22 to the actual 38; compare-and-exchange fails,
returns ECANCELED=125 and applies no inverse store or cleanup. A fresh undo
then restores attempt 2. The return-before-reuse control releases and joins
the first undo before the competing recovery, normal access and new migration.

| Policy | Delayed expected word | Actual word at claim | Result |
|---|---|---|---|
| Claim current phase | 38, newly loaded | 38 | Owns attempt 2 but applies attempt 1 data |
| Claim saved attempt | 22, retained with inputs | 38 | Rejects old claim; fresh undo restores attempt 2 |
| Return before reuse | 22 | 22 | Finishes attempt 1 before attempt 2 begins |

Trial 0 starts at counter 100 and marker 1000. Original write +1 returns 101.
The delayed undo saves valid 101 with word 22. Another undo restores 101;
read with bias 14 returns 115 and write +3 returns 104. The new journal saves
104 with word 38. Claiming current word 38 applies the old 101, so final read
returns 115 instead of 118. Claiming saved word 22 fails against 38; the fresh
undo applies 104 and final read returns 118. Both controls match original-access
history. Every migrated case ends at ownership 48, cleared validity, original
tag, sum 205 and calls 2; those fields miss the incorrectly restored counter.

`extract.py` independently derives every field of all 128 cases, 1,536 shared
snapshots and 256 actor reports. Native/JIT compare exactly, and policies
compare with the actual original-access cohort. Per guest, [summary](summary.csv)
records 16 old values applied to the new attempt and 16 stale claims rejected.
Both verdicts report 640 entries: 128 writes, 128 reads, 96 claims, 96 returning
failed prefixes, 144 abort calls and 48 releases. Of the aborts, 96 apply valid
undo, 16 reject with 125 and 32 see original=0 and do nothing. All 48 held
undos finish with zero diagnostic timeouts, unexpected errors or recursion
misses. All 96 prefixes return source EIO=5; TC returns and test-run syscalls
succeed. Actor reports are separate, and the controller reads the held actor
only after its return. Native shared words and snapshots are atomic. The host
initializes state and ownership only before entry; admitted code performs
all later shared stores.

All [64 admissions](admission.csv) report 318 loaded BPF instructions and
1,781 JIT bytes in two functions. Loaded lengths match kernel queries.
Verification processes 1,500 instructions with 99 total and 153 peak states
at the unchanged 1,000,000 work limit. Stock `bpf_loop` uses a stack context
carrying the hold-map pointer and threshold. Its finite diagnostic hold
establishes no production wait or whole-image result.

The attempt number shares the existing eight-byte phase word; the journal
remains 24 bytes. The saved-attempt claim couples the expected attempt and
phase in one atomic operation, unlike a separate cancellation read preceding
a store. This fixes the demonstrated association error. No relative performance,
attempt wrap/reuse, concurrent sampling of journal fields, owner death,
automatic lowering, general code retirement or latency bound is measured.
