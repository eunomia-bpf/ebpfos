# Rejected replacement followed by real work on the active body

The retained-process test now executes application work after a faulty
replacement is rejected, before any healthy replacement is published. Three
compiled guests test both the original and revised ordinary memory body:
six active admissions fail with EACCES and `invalid mem access 'scalar'`.
Three additional cold refusals remain separate.

After each active refusal, the same record process finishes its open
transaction and performs 16,384 updates plus 16 fork/COW snapshots. Entry bytes
and reported version still match the active body. All 98,310 post-rejection
transactions and 102 snapshots pass before healthy publication.
[Admission and work windows](refusal-survivors.csv), [all refusals](refusal-refusals.csv),
[checks](refusal-checks.csv). The six native control windows execute the same
extra operations without attempting an invalid admission.

The counted compiled guest observes 32,768 calls to the active memory body in
each post-refusal batch, zero to its inactive version, 65,536 active calls in total.
This supplies execution evidence beyond an unchanged entry probe or a passing
output. Counter windows include batch control, validation and background activity; they are not
production per-call timings. [Actual body calls](../coverage/refusal-survivor-calls.csv).
Timestamps place both the transaction and batch after failed admission and
before the next healthy publication, with no intervening switch or rollback.
[Order extract](../switching/refusal-work-order.csv).

All six guests complete 192 fixed jobs, 7,176,246 record transactions,
918 snapshots and 1,665 entry-byte comparisons with matching data/checksums,
one PID and one arena per guest, and zero remaining arena mappings at cleanup.
[Completions](refusal-completions.csv), [admissions](refusal-admissions.csv),
[native code restoration](refusal-recovery.csv).
This is rejection of a particular invalid candidate with continued use of
valid code, not execution of faulty code followed by automatic recovery.
No in-flight old-frame drain or general state inverse is established. The
earlier fragmentation/ENOMEM counterexample after code rollback remains.

The first analysis writer assumes numeric canonical-membership flags and
stops on the actual textual True value. Its source and failure remain in raw.
Reading the recorded boolean fixes analysis only; no guest is rerun.

Raw: `results/ev-eval-20261016-19/`. Six serial KVM guests use the same
retained Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs/2 GiB and actual
TSC readbacks. The controller is rebuilt from frozen EV16 runtime sources,
changing only the evaluation protocol; all 272 compiled bodies, manager,
counters and the C record worker are retained executed inputs. The original
and revised memory bodies are the complete-source EV16 outputs. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No verifier semantics, JIT, budget or authority change. This remains partial
native Linux, not a whole compiled subsystem or eBPF kernel.
