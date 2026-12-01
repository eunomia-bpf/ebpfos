# Blocking-point resource states survive source calls

Question: can a source call summary preserve blocking permissions when a
callee drops resources before sleeping or holds resources only temporarily?

The old summary put a may-sleep action before the callee's released-resource
delta. A focused unlock-then-sleep caller certificate therefore rejected.
It also omitted transient callee acquisitions: a caller certificate for a
helper sleeping under its own spin lock incorrectly accepted. The complete
source-admission walk also checks the callee itself, so these are reproduced
caller-summary errors, not evidence of unsafe Linux admission or execution.

Setup: [config.json](config.json) records Clang/LLVM 18, the current shared
source producer and summary tool, Lean 4.19 and the retained Linux KVM image.
Source controls use explicit primitive lock effects as Native trust premises.
They exercise direct, nested, branching and looping callees, mutex acquisition,
caller-held resources, and release/reacquire lifetime loss. Known IRQ-enabled
task variants isolate resource permissions. The existing C checker consumes
the source-produced caller certificates on host and in KVM.

The summary now retains the union of resources held immediately before each
original sleep or blocking-mutex acquisition. A resource absent at every
blocking point can be released before the summary's blocking observation.
A resource held at any point participates in that check, including transient
callee resources. The caller's unchanged resources remain present. Net exit
effects and inherited release/reacquire losses remain recorded. This uses the
same finite CFG analysis for branches and loops, without a loop bound or
callee graph copies. Resource-state transfer is shared by inference,
blocking observations and exported access facts.

| Focused check | Result |
| --- | --- |
| Old release-before-sleep caller certificate | Incorrectly rejected |
| Old caller certificate omitting a transient callee-held spin lock | Incorrectly accepted |
| Release before sleep, through branches, loops and nested calls | Accepted by unchanged C checker |
| Sleep before release or on a branch still holding the lock | Rejected |
| Blocking mutex acquisition before/after dropping an atomic lock | Rejected/accepted respectively |
| Additional caller-held atomic lock | Rejected |
| Locally owned release/sleep/reacquire | Accepted by caller certificate |
| Inherited token released and reacquired | Remains rejected as a lifetime loss |
| Resource-flow and source/context unit controls | Pass |
| Ordinary versus observed executable LLVM graphs | Unchanged |
| Lean blocking-union and unchanged-caller-frame lemmas | Pass |
| Generated caller certificates through actual C checker in KVM | Pass |

[Results](results.csv) links raw evidence under `results/verifier-f8-blocking/`.
The first proof edit used the wrong working directory and checked only the
old file; that result is not credited to the new lemmas. The first new proof
attempt and an initial diagnostic path lookup also failed before correction.
All are retained beside the final checks. Source inputs and static guest
checker remain in `/workspaces/VERIFIER-inputs/build/f8-blocking-inputs`.

Limits: the summary preserves blocking-resource permissions, not an exact
instruction trace. The supported resource-only effects leave context and IRQ
flags unchanged. Physical flag-changing operations, unknown calls, resource
aliases, recursion and complete reference/lifetime behavior still need their
own facts. The Lean lemmas prove that union checks preserve resource
obligations at every catalogued point, including an unchanged caller frame;
they do not prove the C++ producer, source bindings or Native premises. The
existing inherited-token check is unchanged. Some balanced scope replacements
can still fail its continuous-protection contract. KVM runs the C metadata
checker, not source functions or BPF bodies. No kernel/verifier rule, ordinary
call-path instruction or program tier changes. MEASURE owns program-context
parity and coverage; the maintainer owns the hourly full suite. This workstream
ran focused tests only.

Conclusion: call summaries now retain the resource permissions needed at
all supported blocking points and preserve inherited lifetime loss. Focused
unit, Lean and KVM controls cover the corrected caller certificates.
