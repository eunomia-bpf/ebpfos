# The first undo still held a usable old value

[Store ownership](../migration-store-ownership/README.md) measured when a
forward migrator had finished its object stores. This prototype asks about
ownership of recovery itself. The forward migrator returns before either
undo starts; the object is never deleted or replaced, and no saved identity
comparison crosses step re-entry. Two actual recovery invocations consume
one journal while the first remains running.

`results/proto-migration-undo-ownership-20261011-01/` is the only attempt.
Builds, separate native/JIT KVM guests and the first independent extraction
succeed. [Attempts](attempts.csv) accounts for both executions. Compressed raw
retains executed sources, command/build logs, native/object/loaded-JIT
disassembly, guest serial and archives, cases, shared snapshots, actor
reports, admissions, loaded bytes, map/BTF records and kernel/CPU identities.
No primary execution evidence is deleted.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Both record image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This test image contains project services; the ordinary TC programs use stock
map, atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiles native
and BPF C at `-O2`; BPF uses `-target bpf -mcpu=v3 -g`. The static C++ controller
uses libbpf's C API. QEMU 8.2.2 uses actual KVM, `-cpu host -smp 4 -m 1024`.
Neither guest records a WARNING, BUG or Oops. No canonical IR, BTF or image
is copied, and no timing claim is made.

Compiled mode uses ARRAY maps: one 40-byte counter/marker/sum/calls/version
record, one 24-byte saved-counter/validity/phase journal, one 32-byte hold
record and two 200-byte actor reports. Native mode uses local records and the
same C field bodies in a separate Linux guest. [Map records](maps.csv) and
[37 BTF fields](layouts.csv) match all 64 loads. The explicit fixture measures
a runtime protocol; it is not automatically generated Linux migration or an
implemented compiled kernel runtime. No product or kernel source changes.

After the original write, CLAIM changes original=0 to busy=1. PREFIX reserves
preparing=2, saves the counter and marks it valid, reserves writing=4, overwrites
the counter with the marker, then publishes stores-done=6 and returns EIO=5.
The first ABORT starts only after that invocation has returned. With shared
undo, it atomically reads phase=6 without changing it. With exclusive undo,
it uses compare-and-exchange from stores-done=6 to aborting=5. Both read the
saved-valid flag and counter into their private actor report, then hold before
the inverse store. The stack callback context and stock `bpf_loop` keep the
same original invocation active throughout the diagnostic hold.

The competing CPU-1 ABORT can observe phase=6 and consume the same valid
counter under shared undo. It restores the counter, clears journal validity
and phase, then reopens original=0. A read and write finish before RELEASE lets
the first undo resume. That first call uses the valid counter it already read;
it restores again despite the now-cleared validity flag. Under exclusive undo,
the competing compare-and-exchange observes aborting=5 and returns EBUSY=16;
READ and WRITE also defer with the diagnostic sentinel zero while still busy.
Release and the first undo's actual return precede subsequent normal access.
The return-first control uses shared undo but releases and joins the first
call before the competing abort, which sees original=0 and has no effect.

| Policy | Competing abort | First undo resumes | Final counter |
|---|---|---|---|
| Shared undo | Restores and reopens access | Restores over a completed write | Missing following update |
| Exclusive undo | Defers on aborting=5 | Restores before normal access | Matches original history |
| First undo returns before competitor | No effect on original=0 | Already returned | Matches original history |

Trial 0 starts with counter 100 and marker 1000. The original write +1 returns
101. Migration saves 101, overwrites the counter with 1000 and returns 5.
In shared undo, the held first call and the second call both read valid 101.
The second undo restores 101 and reopens access; read with bias 14 returns
115 and write +3 returns 104. At this boundary caller_done is zero and the
counter is 104. Release makes the first undo store 101 and return previous
tag 0. The final read returns 115 rather than the original-access result 118.
Sum remains 205 and calls remains 2. Exclusive and return-first controls finish
at counter 104 and read 118, including the same normal write returns and state.

`extract.py` derives every field of all 128 cases, 1,408 shared snapshots and
256 actor reports from the inputs and ordered boundaries. Native/JIT compare
exactly, and all policies compare against the actual original-access cohort.
Per guest, [summary](summary.csv) records 16 duplicate valid undos and lost
updates, 16 deferred competing aborts and 16 later aborts with no effect.
Both verdicts report 528 source entries: 144 WRITE attempts (128 applied,
16 deferred), 144 READ entries (16 deferred), 48 claims, 48 returning failed
prefixes, 96 abort attempts and 48 releases. Of those aborts, 64 apply valid
undo, 16 defer and 16 see the already original tag. All 48 held first undos
finish with zero timeouts, unexpected execution errors or recursion misses.
The controller reads the first actor's report only after joining its return;
native shared words and snapshots are atomic. The host initializes maps only
before entry; admitted code performs all shared recovery and release stores.

All [64 admissions](admission.csv) report 276 loaded BPF instructions and
1,553 JIT bytes in two functions. Loaded byte lengths match kernel queries.
Verification processes 1,368 instructions with 88 total and 148 peak states
at the unchanged 1,000,000 work limit. Admission preserves the deliberately
inadequate shared-undo behavior; memory bounds do not choose an undo owner.

Exclusive recovery uses the existing phase word plus compare-and-exchange;
no extra journal field is needed here. It retains busy until restoration
finishes, at the cost of deferring another recovery call and normal access.
No relative performance, owner-death recovery, phase reuse, repeated migrations,
simultaneous normal writers, automatically inferred boundary, code retirement
or production wait bound is measured. A recovery owner that never returns can
leave this protocol busy. The finding extends the existing undo-validity lesson.
