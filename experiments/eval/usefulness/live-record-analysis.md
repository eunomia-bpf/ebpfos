# One record process survives live memory-policy updates

Six KVM guests pass192 fixed jobs,6,979,626 record transactions,714 fork/COW
snapshots and1,659 active/restored entry-byte checks. Each compiled stream spans
all twelve loaded-switch requests,36 across the three compiled guests. All
corresponding data states/checksums match the separate native control.

Ordinary stable-batch medians improve3,040→1,022ns and2,951→1,002ns per
transaction, reductions66.4/66.1%, on the same retained table. Each version
has three batches per guest, with16 fork snapshots each. Original/revised
closed-table arena counts are3/5 including guards; the policy retains two
extra VMAs until an original/native commit merges them or the arena is unmapped.
These batch costs exclude controlled update pauses and allocation/teardown.

Raw: `results/ev-eval-20261016-15/`. One C process retains its PID, address
space, protected record table and expected data throughout this experiment.
It first performs1,048,576 streamed transactions while the controller makes
twelve whole272-entry switches under BusyBox. It then holds six transactions
open between mprotect(RW) and commit/mprotect(R), while the controller changes
between original and revised decisions. Each commit checks fork/COW isolation,
then a stable16,384-transaction batch takes16 more snapshots. A seventh open
transaction crosses native-code restoration, followed by a native batch and
unmap. Each completed process performs1,163,271 transactions and119 snapshots.

[All state events](live-record-events.csv), [batches](live-record-batches.csv),
[within-process benefit](live-record-benefit.csv),
[stream overlap](../switching/live-record-overlap.csv).
The32-word record updates and expected-array checks use ordinary memory
system calls. No extension hook is used. The earlier agent memory policy is
reused; only is_mergeable_anon_vma differs across versions, with271 identical
other objects. Stable batch time includes snapshot/validation work and excludes
controlled publication pauses; it is not full allocation-lifetime cost.
Separate native Linux follows the same command and transaction sequence.

The stream records one transaction sample and one exact maximum per64
transactions. Its elapsed cost includes application timestamps and logging;
source counters appear only in separate counted guests. Controlled transactions
are intentionally paused in userspace between two system calls. Their total
latency includes pipe exchange, admission when attempted, publication, entry
inspection and scheduling. It does not isolate kernel text-patching time or
prove replacement of an active kernel frame. Old verified graphs stay retained.

The last rollback occurs while the middle page is writable. Both native and
compiled controls then have five arena VMAs because permissions differ; code
restoration leaves that state intact. Committing the transaction restores
uniform data-page permissions; native merge decisions leave three VMAs including guards.
This is not a new policy-fragmentation failure or a general inverse for state.
The earlier late-limit fragmentation/ENOMEM counterexample remains valid.

This remains a small synthetic table, not a production database. A native
changed-policy comparison, full modified-Linux translation-unit compilation,
concurrent writers, durable snapshots, full-subsystem execution and general
state recovery remain open. The policy's mm_users snapshot is not an ownership
or lifetime proof. No kernel, authority, verifier, JIT or budget changes are
made; this partial native-Linux image retains the inherited2,048-subprogram
cap versus upstream256 and unchanged million-instruction limit.

The new C client uses GCC13.3.0, static linking andO2; its C++ controller uses
Clang18.1.3. [Compiler extract](live-record-compilers.csv). The execution image
remains Linux7.1.8 build6/Clang18.1.3 with its actual SHA256 in each command;
the host checkout's changing kernel HEAD is not substituted for that identity.
