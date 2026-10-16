# Packet checks survive selection and restoration controls

All six guests pass 60 fixed jobs and 32 selected-target/native-prefix checks.
Every one of 2,816 packets/382,976 bytes is checked
against the generated payload and order. Host received/echoed totals exactly
match fixed, concurrent and recovery data; no peer error is reported.
[Guest outcomes](packet-completions.csv), [all checks](packet-checks.csv),
[peer totals](packet-peer.csv), [every packet](../switching/packet-events.csv).
All four driver bodies admit in both copies in each compiled guest.
[Raw-verdict extract](packet-admissions.csv). No new per-entry hit count is
claimed without call observers; EV24's three observed functions and one zero
remain separate evidence.

All 48 loaded requests overlap validated delivery intervals. The serial
process keeps its descriptor open across them, with no application retry or
restart. Four native restorations match the original entry prefixes and
then pass BusyBox plus fresh serial sessions: 512 recovery
packets/69,632 bytes. Recovery uses a
new descriptor; this does not establish descriptor lifetime across rollback.
Each compiled guest also refuses the invalid initial binding, returns ESTALE
while preserving version2 for the stale request, and rejects the scalar-address
BPF probe with EACCES. The probe is not faulty driver C; deliberate SIGTERM
of a sleeping workload is not a kernel replacement fault. Prior
[real faulty-memory-body refusals and application continuation](sodium-analysis.md)
remain the stronger separate admission evidence.

Finite byte and entry checks do not prove register/IRQ/state equivalence,
whole-call version consistency or a service-interruption bound. Already sent
bytes are not undone. No functional policy change, general state inverse,
old-frame drain or physical code retirement is introduced. The inherited cap,
unchanged verifier semantics and prior ENOMEM-after-code-rollback example
remain explicit. Earlier memory usefulness stays conditional; no scheduler
policy is changed.

Raw: `results/ev-eval-20261016-25/`, six real KVM guests.
[Image, tools and interval definitions](../switching/packet-analysis.md).
