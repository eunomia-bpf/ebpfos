# Protected records, snapshots and the full allocation lifetime

Six four-vCPU/2GiB KVM guests pass240 fixed jobs,288 record cases,2,304
fork/COW snapshots and4,718,592 transactions. All1,632 active/restored entry
snapshots match. Ordinary allocation-lifetime cost falls52.9–68.1% in the
first pair and54.6–72.0% in the second against unchanged compiled decisions.
For256 updated words with fork snapshots, medians are2,624→1,236ns and
2,698→1,225ns per transaction. The complete six-case process costs0.438/0.436x
native; unchanged compiled costs1.110/1.290x native. Whole-process cost also
includes startup and CSV output. The gain avoids downstream merge work;
it is not a faster predicate or a compiler speedup.

This extends the agent's existing ordinary is_mergeable_anon_vma policy
beyond the earlier repeated-protection loop. A C workload creates a protected
record table, updates1/32/256 words per transaction, and optionally forks a
snapshot child every1,024 transactions. Each case performs16,384 transactions;
parent-loop mprotect_calls is32,768, excluding the child's additional calls.
The table lives inside three populated pages between two guard pages. It
becomes read-only between transactions. A separate expected array is updated
and validated as part of the measured work; these costs are not subtracted.
The child checks the entire table, makes a private writable copy and mutates
it; the parent checks that its data are unchanged. This is a small synthetic
in-memory table workload, not a production database or durable checkpoint.

Raw: `results/ev-eval-20261016-14/`. [All cases](records-samples.csv),
[per-case costs](records-benefit.csv), [ordinary C workload](protected_records.c).
Each case reports setup, update/snapshot work, snapshot subtotal, teardown,
and total allocation-lifetime time. Total also includes mapping enumeration
and final data validation; snapshot time is included in work and not added
again. The allocation is unmapped and the whole arena has zero remaining
VMAs. Parent and child checks plus checksums must agree across separate
native Linux, original compiled and revised-policy runs.

Two ordinary guest pairs reverse guest order on the second repetition. All
272 entries use the same retained objects/image as EV13; only the memory
predicate differs across versions. Native has eight samples per case and each
compiled version four per pair. Separate counted guests expose source calls
around protected-record jobs, outside ordinary timing. No new policy or
compiler optimization is proposed here. The C condition was previously compiled
and linked into retained original output; full modified-Linux translation-unit
compilation and a native changed-policy kernel comparison remain open.

Arena counts include the two guard regions: original3→3 and revised3→5.
Thus the observed speed benefit retains two extra VMAs until teardown. The
first postprocessing reader incorrectly imposed the earlier benchmark's
1→1/3 range and stopped on valid guest data. The corrected reader preserves the
actual counts; original reader/stop receipt remain in raw. No guest or input
is changed for that correction. The1,024-transaction host run is diagnostic
only and supplies no kernel-execution or performance credit.

The policy still reads mm_users as a conservative snapshot, not an ownership
or lifetime proof. Existing late-limit fragmentation/ENOMEM after code rollback
remains a counterexample to general state recovery. Record processes are
started under an already selected version; this run does not keep the same
table across mid-transaction publication. Broader applications, concurrent
writers, durable snapshots and whole-subsystem execution remain open. No
kernel, verifier, authority, budget or JIT change is made; the image retains
its inherited2,048-subprogram cap versus upstream256 and unchanged million-
instruction limit.

The new C benchmark uses GCC13.3.0 with static linking andO2; the C++
evaluation controller uses Clang18.1.3. [Compiler extract](records-compilers.csv).
Build argv and the GCC version output remain in raw. The guest banner reports
Linux7.1.8 build6/Clang18.1.3; the execution-image SHA256 is retained with every
guest command, distinct from the concurrently changing source checkout.
