# A late migration store after successful undo

[Undo validity](../migration-undo-validity/README.md) established that recovery
cannot use an unwritten saved value; it waited for every failed prefix to
return. Here the saved value is valid, but the prefix is still active when
undo reopens access. The prior [native work cancellation](../work-prefix-cancel/README.md)
measured pipe effects through real workqueue drains, rather than reopening an
old layout through compiled per-object undo before its migrator returns.

`results/proto-migration-abort-active-owner-20261011-01/` is the sole attempt.
Builds and both KVM guests completed. Raw `native/` and `compiled/` retain
cases, shared snapshots, final actor reports, verdicts, actual admission,
loaded/JIT bytes, maps, BTF fields, kernel logs and CPU identities. Compressed
serial logs, guest archives, executed sources, build commands and disassembly
remain alongside them. [Attempts](attempts.csv) records both guests and the
host extraction correction. The initial extractor incorrectly expected
caller_done=0 even before the owner started. Its source and reproduced failure
are retained as `extraction-initial.py.gz` and `extraction-initial.log.gz`.
The corrected expectation distinguishes not-yet-started, active and returned
calls. No guest, source body or execution result was changed or rerun.

Both launches reuse `.build/kvm-test-kernel-x86_64/arch/x86/boot/bzImage`:
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 SMP PREEMPT_DYNAMIC, built October 3
with GCC 13.3.0 and GNU ld 2.42. Image SHA256 is
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`.
This image includes project services; these ordinary TC programs use stock
map, atomic, loop-helper, verifier and JIT paths. Clang 18.1.3 compiled the C
fixture natively and as BPF at `-O2`; BPF used `-target bpf -mcpu=v3 -g`.
The controller is static C++ using libbpf's C API. QEMU 8.2.2 ran actual KVM
with `-cpu host -smp 4 -m 1024`. No canonical IR, BTF or image was copied.
The compiled guest logged a clocksource-watchdog TSC instability notice;
there were no observed WARNING, BUG or Oops records and no timing claim.

The original layout's counter and marker are word0 and word1. Its 40-byte
record also holds sum, call count and version. A 24-byte journal contains
saved counter, saved-valid flag and progress phase. A 32-byte hold record
contains reached/release/done/timeouts. Two 208-byte actor reports keep
operation counts and returns. These are ordinary ARRAY maps in compiled mode
and local records in native mode. [Map metadata](maps.csv) and the
[38 BTF fields](layouts.csv) match all 48 actual loads.

An original CPU-2 write completes first. CLAIM atomically changes version
original=0 to busy=1. PREFIX reserves phase copying=3, saves counter word0,
sets saved-valid=1 and holds before the first layout store. ABORT restores
that valid saved counter, clears validity/phase and atomically restores the
original tag. Its return is the prior busy tag, 1. In the early policy, a
CPU-1 read and write complete before RELEASE resumes the still-active prefix.
That prefix then stores the marker into word0 and returns error number 5.
It records the current tag and phase immediately before its layout store:
both are already zero after early abort. The code has not been stopped.

The return-first control releases the held prefix while still busy, joins
its actual native invocation or test-run syscall return, then runs ABORT,
read and write. Its store sees busy=1 and copying=3; undo follows that store.
All release, undo, read and write field effects execute in the admitted BPF
body in compiled mode. The host only initializes the state map before entry;
it does not write back a live map record to perform recovery.

All shared native fields and hold controls use atomic accesses. Reports are
separate for the two actors; the controller never reads the native owner's
report while that owner is active. Live snapshots read shared fields
atomically, or copy the compiled maps during the stable held intervals.
Once the owner starts, caller_done remains zero through the early abort and
normal write, and becomes one after return. The hold's done flag is not used as an
invocation-return substitute. There is no uncontrolled competing writer.

Trial 0 starts at counter 100 and marker 1000. Original write +1 returns
101. The held journal contains valid 101, copying=3 and caller_done=0.
Early ABORT restores 101 and clears the tag/phase. Read with bias 14 returns
115; write +3 returns 104. RELEASE then lets the old prefix store 1000.
The final read returns 1014, with counter=1000, marker=1000, sum=205 and
calls=2. The return-first control and actual unchanged history also return
115 and 104 but finish at counter=104 and final read=118. Sum and call count
are correct under every policy despite the early policy's wrong counter.

`extract.py` independently derives every field of 96 cases, 960 shared
snapshots and 192 final actor reports. Native and JIT compare exactly;
the actual unchanged cohort supplies the reference history. Per guest,
[summary](summary.csv) counts 16 late stores after early undo, 16 wrong final
reads, 16 correct return-first controls, 32 held prefixes and zero timeouts.
Both verdicts report 320 entries, 96 writes, 96 reads, 32 claims, 32 prefixes
returning error, 32 valid undos and 32 releases, with zero unexpected errors
and recursion misses. All [48 loads](admission.csv) admitted: 252 loaded BPF
instructions, 1,485 JIT bytes in two functions, 1,593 processed verifier
instructions, 84 total and 148 peak states, unchanged 1,000,000 work limit.
Loaded byte counts and JIT function lengths agree with the kernel queries.

The measured control requires the owner to return before undo and excludes
old-layout callers until recovery finishes. It costs waiting for that actual
invocation, not another verifier rule. Owner death, a stuck invocation,
independent concurrent aborts, repeated recovery, cancellation generation
checks, multiple objects, automatic Linux migration and code retirement
remain open. The explicit diagnostic hold and fixture error establish no
general recovery proof or production latency bound.
