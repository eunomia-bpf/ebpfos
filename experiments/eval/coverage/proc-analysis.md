# Ordinary procfs permission branches

The unchanged, already linked `has_pid_permissions` now runs through procfs's
normal lookup/permission callers with real mounts and credentials. Only this
one entry is selected; other kernel code remains native. The C program keeps
two UID 5000 child tasks alive, one dumpable and one not, while it mounts procfs
with hidepid=0/1/2/4 and gid 4242 and forks readers as owner, another user or root.
No synthetic source calls, injected kernel arguments or scheduler policy are
used. Both compiled copies execute every one of these 16 cases:

| Case | hidepid | Reader | Target dumpable | Group override | Result |
|---|---:|---:|---:|---:|---|
| default-cross | 0 | 5001 | 1 | 0 | allowed |
| access-cross | 1 | 5001 | 1 | 0 | EPERM |
| invisible-cross | 2 | 5001 | 1 | 0 | ENOENT |
| ptrace-cross | 4 | 5001 | 1 | 0 | ENOENT |
| access-owner | 1 | 5000 | 1 | 0 | allowed |
| invisible-owner | 2 | 5000 | 1 | 0 | allowed |
| ptrace-owner | 4 | 5000 | 1 | 0 | allowed |
| access-owner-nondumpable | 1 | 5000 | 0 | 0 | EPERM |
| invisible-owner-nondumpable | 2 | 5000 | 0 | 0 | ENOENT |
| ptrace-owner-nondumpable | 4 | 5000 | 0 | 0 | ENOENT |
| access-group-override | 1 | 5001 | 0 | 1 | allowed |
| invisible-group-override | 2 | 5001 | 0 | 1 | allowed |
| ptrace-ignores-group | 4 | 5001 | 0 | 1 | ENOENT |
| invisible-admin | 2 | 0 | 0 | 0 | allowed |
| ptrace-admin | 4 | 0 | 0 | 0 | allowed |
| default-cross-nondumpable | 0 | 5001 | 0 | 0 | allowed |

The counted fixed windows observe 16,384 native calls per case versus 8,192
per compiled copy, except ptrace-owner/admin allow cases with one additional
lookup call per case execution. Every observed scalar level and Boolean return
matches the case's declared mount/credential/dumpability conditions. These are
743,706 real returns across all counted phases, not just default hidepid=0's
always-allow path. [Policies and call counts](proc-policies.csv),
[every return bucket](proc-decisions.csv), [entry/phase counts](proc-hits.csv).
Three counter attachments (native and two compiled) succeed, using two programs
each; recursion misses are zero. Counters select the named reader tasks and
exclude parent logging, targets and unrelated kernel callers.

The first observer incorrectly compared the complete 64-bit return-register
word with 0/1, although native BTF declares an 8-bit C bool. It recorded only
221,190/393,222 native and 209,250/356,706 compiled returns. The workloads
already passed; this was an observer error, not a compiler or permission
mismatch. Those guests remain under `initial-counter-attempt/`; only
the two counted controls were repeated. The corrected observer reads the declared low
byte and separately records whether upper bits are present. It pairs all
393,222 native and 350,484 compiled entries with returns; 319,488 false returns
have nonzero upper register bits, exactly the class the first observer omitted.
[Both attempts](proc-counter-attempts.csv),
[existing ABI lesson](../../../archive/lessons/boolean-ffi-result-width.md).
No source result, prototype, ABI, verifier check or JIT operation is changed.

The input model is the controlled mount and reader setup plus the actual
scalar permission level; the observer does not read task/proc pointer fields.
It establishes these finite input/result cases and application outcomes, not
all namespaces, LSM configurations, credentials, proc files or complete state.
No whole-procfs coverage percentage or new function admission gain is claimed.

Raw: `results/ev-eval-20261016-26/`. Eight successful real KVM guests: six primary arms and two retained initial counter attempts.
[Safety outcomes](../safety/proc-analysis.md),
[image and method](../overhead/proc-analysis.md).
