# Keep new objects out of refused process views, 2026-10-16

RT's new C `rt_function_view_create` runs construction and binding under the
same owner lock as view updates and composition. A constructor sees the
completed new selection or the restored old one. Updates and constructors
share cancellation handling and preserve callback errno. Ordinary object
calls keep their bound operations and take no new lock or lookup.

Separate four-vCPU/2 GiB native and compiled KVM guests pass in
`results/pp-creation-20261016-01/`. Two BusyBox groups, UID/GID 1000 with no
capabilities, exercise all six transitions among denial, allowance and the
typed VMA-field policy. An update pauses after selecting its candidate. A
constructor on another CPU confirms the owner is busy. The control completes
construction before the updater continues; the guarded constructor runs after
that owner is released. Each transition has a deliberate no-change refusal
and a successful mm rebind. [Outcomes](../../archive/experiments/pp-process-versions/creation-data/creation-outcomes.csv),
[pending observations](../../archive/experiments/pp-process-versions/creation-data/creation-pending.csv).

| Per guest, refused-update cases | Unlocked construction | RT creation API |
|---|---:|---:|
| Refused updates | 12 | 12 |
| Newly constructed objects | 48 | 48 |
| Objects retaining the rejected view | 48 | 0 |
| Wrong policy results after selector rollback | 32 | 0 |
| Existing/new real split requests | 96 | 96 |

The control retains valid code leases, but rollback is semantically incomplete:
restoring a descriptor cannot change the operations already installed in a
new object. Some versions agree on individual inputs, hence 48 rejected-view
objects produce 32 wrong decisions. Guarded construction binds the final view
on both refusal and success. All existing objects keep the old version after
refusal and change on success. Selector generations and close-on-exec flags
also match the outcome. [Updates](../../archive/experiments/pp-process-versions/creation-data/creation-updates.csv),
[decisions](../../archive/experiments/pp-process-versions/creation-data/creation-policies.csv).

Each mode passes 192 real split requests, 96 shared-alias and 96 private-COW
checks, with 1,572,864 timed calls per guest. Both groups retain different
selected versions at the rendezvous after each refusal/success pair; refusal
snapshots precede that common rendezvous and are labelled separately.
[Process identities](../../archive/experiments/pp-process-versions/creation-data/creation-identities.csv),
[version pairs](../../archive/experiments/pp-process-versions/creation-data/creation-coexistence.csv).
An anonymous-object binding refusal in each worker returns EOPNOTSUPP through
the creation API, cleans its mapping and leaves the selection usable by the
following trials. [Constructor refusals](../../archive/experiments/pp-process-versions/creation-data/creation-refusals.csv).

Guarded-mode callback-plus-loop medians span 2.129–3.047 ns/call compiled
versus 3.037–4.551 ns native. Denial is 2.139 versus 3.037; allowance
2.129–2.139 versus 3.037; field policy 2.734–3.047 versus 3.340–4.551.
Each outcome/object/version/input cell has 32 windows of 1,024 calls across
four trials and one loaded policy copy. Maximum windows are 49.463 ns compiled
and 28.731 ns native per call. Construction, locks, selection and rebinding
precede the timer. These descriptive window averages establish neither
individual-call tails, syscall cost nor a causal speedup on the shared host.
[Costs](../../archive/experiments/pp-process-versions/creation-data/creation-costs.csv), [samples](../../archive/experiments/pp-process-versions/creation-data/creation-samples.csv).

The three fresh graphs verify at 6/8/18 instructions with two functions each.
All three program IDs disappear after workers, views and source handles close,
including the constructor-refusal path. [Programs](../../archive/experiments/pp-process-versions/creation-data/creation-programs.csv),
[code retirement](../../archive/experiments/pp-process-versions/creation-data/creation-retirement.csv).
Earlier concurrent-update, closed-source, rollback and live-composition
regressions pass with the factored lock implementation.
[Update regression](../../archive/experiments/pp-process-versions/creation-data/update-outcomes.csv),
[composition regression](../../archive/experiments/pp-process-versions/creation-data/evolve-outcomes.csv).

The retained composition image and all 272 shared objects, bitcode, field
tables and native sites remain identical. All 272 bindings, including 230
scheduler functions, restore; 2,062 byte checks pass and 38 complete compiled
BusyBox blocks match native. The existing 60-byte `__split_vma` caller prefix
is unchanged: zero additional per-call selection instructions. No kernel,
verifier, JIT, budget, Linux recompilation or whole-image batch. This retains
the older 272-function set; RT's newer 281-function cold-selection work is
separate. [Shared runtime](../../archive/experiments/pp-process-versions/creation-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/creation-data/reuse.csv), [caller](../../archive/experiments/pp-process-versions/creation-data/call-path.csv).

Raw output retains sources, binaries, commands and verifier logs. Tools remain
GCC 13.3, Clang/LLVM 18.1.3 and retained Linux 7.1.8 #6 with its inherited
verifier limits. `creation_report.py` reproduces 16 tables. Creation executes
the new C API; the existing C and C++ update/composition clients exercise its
shared lock implementation.

This is a cooperating constructor API. Constructors own partial-allocation
cleanup and publish objects only after success; updates keep the existing
no-change-on-failure callback contract. The native VMA owner still implements
attachment and mm rebinding. General task-entry routing, automatic attachment,
larger private components, layout migration and arbitrary-object rollback
remain open.

After evidence commit `ce8817826` was pushed, the owned build tree was removed
with no live process references: 309,817,344 allocated regular-file bytes
(295.5 MiB), counted by unique inode rather than net filesystem reclamation.
[Build retirement](../../archive/experiments/pp-process-versions/creation-data/build-retirement.csv) records the path.
All 16 generated tables reproduce byte-for-byte after deletion; raw output,
borrowed inputs and foreign changes remain.
