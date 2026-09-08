# RQ1 rollback continuity model repair

Question: does the existing publication model allow a newly acquired operation
to complete after rollback reopens the source graph? This is a supporting RQ1
protocol obligation; a missing transition invalidates any inference about that
post-rollback behavior. Reusing old witness evidence cannot answer it because
that witness permits completion of an operation acquired before rollback.

The old guard excludes rolled_back. The new history-based witness was first run
with that guard: before.log exhausts 226 distinct states without reaching the
witness. After allowing Acquire in rolled_back, the witness trace has rollback
in state 4, Acquire in state 5, Complete in state 6 and failed-candidate close in
state 7. The call retains source instance 1 and the source epoch.

All 13 configurations were run with the same revised model and official TLC
2.19 (v1.7.4 release). matrix.md links the configuration names to their raw logs.
Positive safety/abstract-trace checks exhaust 853 states, all actions covered;
nine removed-premise controls violate the expected invariants; three witnesses
reach the desired states. Witness exit 12 is expected counterexample search,
not a safety failure. No KVM workload or unbounded theorem is claimed.

Command per configuration, from formal/:
`./run-tlc.sh ../.build/tools/tla2tools.jar -config <name>.cfg ComponentGraphPublish.tla`
Canonical configuration additionally uses `-coverage 1`.

Root disposition: retain the scientific direction and RQs; repair the missing
transition and extend the existing suite. This closes only the model's missing
post-rollback path. General composition, fairness/liveness, compiler and kernel
correspondence and real application continuity remain open. The RQ3 stored-pointer
implementation investigation continues independently with the configured local
OpenCode GLM model; its report is evidence, not acceptance authority.

Independent read-only review confirmed the new instrumentation and raw ordering.
It also found that the legacy witness label claimed completion after abort,
while its actual trace completes before BeginPublication. The runner label and
README were corrected; that old witness is not used for post-rollback progress.
The new witness does not require completion after candidate-ID closure and
establishes reachability only, not eventual progress under every schedule.
