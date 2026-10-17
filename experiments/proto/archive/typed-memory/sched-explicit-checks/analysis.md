# Scheduler explicit-check census

The paired result is **215/827 named bodies admitted with checks,118/827 without
inserted NULL/backedge checks:97 gains,0 losses**. Both compile562; the265
compiler stops are234 missing native-frame inputs,24 unavailable real-global
bindings, five outside-module calls and two unsupported pointer exchanges.
Checked:184 independently rejected,163 not reached before a dependency/load
failure. [Every original](functions.csv), [counts](counts.csv), [classes](failure-classes.csv).
Do not promote the163 unexamined bodies to either success or rejection.

There are562 fresh loader attempts per form in18 real four-CPU/4-GiB KVM groups;
415 per form have retained instruction-check statistics. Complete loads are
113/203. Independent named checks, including earlier successful globals in a
later-failed load, give118/215 own-body admissions. All source bodies and real
callees remain; no placeholder, inside native fallback or unverified callee
produces admission credit. The five source-cut refusals are excluded from own
admission even if their names occur in a linked diagnostic. Five dependent
callers retain their actual pre-verifier open failures.

Scheduler logic/initialization contributes57 gains; tracing forwarders39 and
init wrappers1. First proof-arm failures among the97 gains are89 NULL, seven
loop and one variable array offset; these are first stops, not independent
causal prices. Some functions need more than one check. WK's same-checkpoint
209 already uses NULL/loop guards: all209 survive and six additional load-average
bodies admit after the array rule. A fresh six-body original checked control
is retained under `array-control/`: all six reject their original variable
offsets and all six transformed bodies admit. [Paired source controls](array-controls.csv).
The first control preparation omitted real callees and five loads stopped at
open; the corrected control links their actual compiled providers before loading.
Those initial unexamined bodies receive no rejection/admission credit.

The source/compiler checkpoint is WK032528Z/1b25d387c, LLVM18.1.3/BPFv4,
image4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a.
Both forms use identical native-marked source units, checked native definitions,
frozen compiler tools, typed Linux globals and source write authority. Only the
inserted-check passes differ. No image/verifier/JIT/budget changes. The image's
historical subprogram cap is2,048 rather than upstream256; every prepared object
has at most48 defined functions. None needs the extra cap. This is the retained
L1 checker, not a pristine-upstream whole-kernel result.

The first replay incorrectly used the1,384-entry global-preparation boundary
instead of the7,019-entry per-function boundary. Its701 emitted units are
excluded, with no scheduler KVM loads issued from that attempt. Restoring the
exact boundary recovers567 emitted units; the ordinary module-cut audit rejects
five, matching WK's562. The excluded attempt and its checked compressed archive
remain under `attempts/preparation-boundary-mismatch*`. This is no compiler gain.

The current cost fixture completes3150 windows/403200 calls across three loaded
copies and21 successful two-function program loads. All15 separate value/error
controls match; nine take added error exits. Three NULL-interface negatives
refuse. Loaded NULL workers have2→4 BPF slots and26→38 JIT bytes: one retained
conditional, paired median+0.3125ns/call. Valid array cases add0.625–0.859ns
(four elements) or0.625–1.875ns(32). Per-copy medians span0–0.938/0.625–2.188ns;
[cost-summary.csv](cost-summary.csv) retains medians, empirical p95 and negative
early-error contrasts. These are128-call batch durations divided by128, not
individual-call tail distributions or native scheduler body measurements.

The array worker grows57→115/972 JIT bytes. It pays for constant address
selection in addition to a bound; [loaded code](cost-code.csv) confirms the
extra branches. The separate NULL fixture compares a checked stock nonnull
caller precondition against a nullable interface with a branch. Its source C
fixture emits the parameter tag; the same Clang18 C++ spelling warned that the
tag was ignored and the load correctly refused. Earlier optional-BTF and
full-log fixtures are retained/excluded. The first pushed array-only timing
set remains in `attempts/cost-first-pushed-1206d1b00`; the later resident set is
reported here with its actual copy spread, not combined into one price.

Raw `results/proto-sched-explicit-checks-20261016-01/` retains all source-stage
commands, source-cut audits,18 KVM census groups, cost commands/output, actual
clock readbacks and exclusions. Canonical IR/BTF/images are read in place.
No original scheduler execution, replacement, workload non-exhaustion, source
error propagation or general Linux equivalence is established. In particular,
an integer result need not reserve -ERANGE, and timeout failure is terminal on
this image. These are admission alternatives, not a production error policy.

Raw retirement (October16): this completed run's raw tree has been removed
after its analysis and CSV were pushed. Source and extracts remain; see the
[retirement record](../sched-percpu-operand-checks/retirement.md). Earlier raw-retention statements describe
the state at result publication. Rerunning the incremental commands requires
regenerating their earlier-run inputs first.
