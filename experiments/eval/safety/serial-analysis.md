# Bounded serial behavior and code restoration

All eight guests complete with zero controller errors: 320 fixed jobs and
32 selected-target/native-prefix checks pass. The serial program validates
9,728 packets/1,323,008 bytes across fixed windows, concurrent
transfers and recovery. Every host byte received is echoed, and host byte
counts exactly match the guest's checked fixed/concurrent/recovery transfers.
[Guest outcomes](serial-completions.csv), [checks](serial-checks.csv),
[peer totals](serial-peer.csv). All four unchanged driver bodies are admitted
in both copies in every compiled guest; the inactive flush entry remains
explicit. [Admissions](serial-admissions.csv).

Each compiled guest refuses an invalid binding before activation, rejects the
constant scalar-address BPF probe with EACCES and refuses a stale update with
ESTALE while preserving version 2. That scalar probe is not faulty driver C.
A deliberately signaled sleeping workload triggers native restoration; all
four original entry prefixes match. BusyBox then succeeds, followed by a
fresh serial session: 512 packets/69,632 bytes total after rollback.
[Recovery I/O](serial-recovery-io.csv). This tests recovery after workload
failure; it does not inject a fault into an executing driver replacement.
The [prior actual faulty-memory-body refusals and continued library work](sodium-analysis.md)
remain separate evidence for that stronger admission question.

The byte oracle is bounded external behavior, not a proof of all UART register
values, interrupts, termios semantics or complete driver-state equivalence.
A restored implementation does not undo sent bytes or arbitrary state effects.
The inherited cap and unchanged verifier/authority constraints remain explicit;
no semantic, budget or JIT relaxation was made. No new agent policy or benefit
is claimed here. The existing [ordinary-memory usefulness result](../usefulness/sodium-analysis.md)
remains conditional on explicit unlock; its default locked-allocation negative
control and the older ENOMEM-after-code-rollback counterexample stay visible.
No scheduler policy is used.

Raw: `results/ev-eval-20261016-24/`, eight real KVM guests.
[Image, tools and limits](../overhead/serial-analysis.md).
