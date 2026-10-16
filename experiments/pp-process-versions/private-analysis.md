# Require private address-space state at process-view entry, 2026-10-16

RT now offers `rt_function_view_enter_private` for components whose state belongs
to one process address space. It selects the view only after stock
`unshare(CLONE_FILES | CLONE_VM)` accepts the caller. Linux checks the thread
group, signal handlers and other processes sharing the mm before copying the
descriptor table. It does not copy a shared mm. The existing FD-only entry
remains appropriate before exec, which installs a new address space.

Separate native/compiled four-vCPU/2GiB KVM guests demonstrate why both entry
forms are needed. Raw: `results/pp-private-20261016-02/`.
[Outcomes](private-data/private-outcomes.csv),
[shared-mm observations](private-data/private-shared-mm.csv).

| Per guest | FD-only entry control | Private-mm entry |
|---|---:|---:|
| Separate-process CLONE_VM cases | 6 | 6 |
| Entry refusals | 0 | 6, EINVAL |
| Parent results differing from its selected policy | 6 | 0 |
| Retained-parent timed calls | 196,608 | 196,608 |

Each case has a child in its own process group, with or without CLONE_FILES.
The child's byte store remains visible even through the parent's private
mapping, proving actual address-space sharing. FD-only entry separates the
selector but a later mm-wide rebind changes the parent's VMA operations too.
That follows shared-object semantics; descriptor isolation alone cannot make
the memory-policy state private. The new entry refuses before selecting or
rebinding. All six parent decisions and alias/COW observations then retain
the original version. Sentinel flags also show that refusal precedes descriptor
table copying. Child callers run as UID/GID1000.

A second control enters from the process leader while a pthread remains alive.
FD-only entry leaves two threads of one process with different selectors.
The private entry refuses and preserves the shared descriptor table. A
leader's PID equalling its TID is therefore insufficient as an entry check.
The observer reads `/proc/thread-self/fdinfo`, since it needs that thread's
descriptor table. [Thread observations](private-data/private-threads.csv).

Two BusyBox groups initially share the controller's mm. Private entry refuses
before exec; FD-only entry prepares each selected descriptor for exec. After
BusyBox execs a fresh image, private entry succeeds for both groups. They then
run allowance and typed VMA-field policies concurrently, passing8 real
mprotect split requests,4 shared-alias checks,4 private-COW checks and262,144
timed calls. The parent keeps denial and its two original bytes;1,024 parent
calls retain denial while both workers are alive. Workers have no capabilities.
[Exec outcomes](private-data/private-exec-outcomes.csv),
[identities](private-data/private-identities.csv),
[decisions](private-data/private-checks.csv).

After-exec callback-plus-loop medians are2.178–3.037ns/call compiled versus
3.037–3.340ns native. Allowance is2.178 versus3.037ns in all four input cells;
field-policy private unaligned/aligned cells are2.734/2.734 versus3.340/3.340,
and shared cells are2.734/3.037 versus3.340/3.340. Each cell has32 windows of
1,024 calls through one loaded copy. Maximum after-exec windows are23.418ns
compiled /25.713ns native per call. These are window averages, not syscall
costs, individual-call tails or causal speedups; the host is shared. Selection,
exec, attachment and locks precede the timer. Shared-mm parent samples retain
their separate input/version cells. [Costs](private-data/private-costs.csv),
[samples](private-data/private-samples.csv).

The three fresh policy graphs verify at6/8/18 processed instructions with two
functions each. [Programs](private-data/private-programs.csv). All272 retained
shared RT bindings, including230 scheduler functions, remain active and restore;
2,062 byte checks pass and33 complete compiled BusyBox blocks match native.
Earlier fork, concurrent-update and all18 FD-launch cases per guest also pass;
the common descriptor-entry code and tagged test worker preserve their results.
[Shared runtime](private-data/shared-runtime.csv),
[launch regression](private-data/launch-outcomes.csv).
Image, all272 objects/bitcode/write tables/native sites and the60-byte ordinary
caller prefix remain identical to the preceding composition run. No added
per-call version-selection instruction, kernel/verifier/JIT/budget change,
Linux-function recompilation or whole-image batch.
[Reuse](private-data/reuse.csv), [caller](private-data/call-path.csv).

The first pair, `results/pp-private-20261016-01/`, also passes. The final fixture
serializes CLONE_VM child launch code until exec installs separate libc/TLS
state and uses credential syscalls directly; policy workers still start their
calls together after exec. [Attempts](private-data/attempts.csv). Both raw runs
retain exact sources, binaries and verifier logs. Tools remain GCC13.3,
Clang/LLVM18.1.3 and retained Linux7.1.8 #6 with inherited2,048-subprogram/
million-instruction limits. `private_report.py` reproduces13 key CSVs.

This is an entry-time ownership check using Linux's existing implementation,
not a continuing ownership proof. Later CLONE_VM sharing is the caller's
responsibility. Existing objects retain their operations until explicitly
updated; the experimental native VMA owner still implements attachment and
rebinding. General task-entry routing, automatic attachment, larger private
components, layout migration and arbitrary-object rollback remain open.

After evidence commit `6ee16d731` was pushed, both owned build trees were
removed with no live process references:583,254,016 allocated regular-file
bytes (556.2MiB). This counts unique file inodes, not net filesystem
reclamation. [Retirement](private-data/build-retirement.csv) records both
paths. Raw and borrowed inputs remain. All13 generated CSVs reproduce
byte-for-byte after deletion; concurrent source edits remain untouched.
