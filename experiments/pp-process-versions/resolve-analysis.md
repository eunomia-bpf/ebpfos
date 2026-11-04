# Resolve private policy versions on request, 2026-10-16

RT's new C resolver client sends the current immutable view to a privileged
resolver while holding the process update owner. The resolver loads and verifies
the requested policy, publishes its checked export and composes a replacement
from that base. A short-lived courier supplies the returned file capability
through stock `pidfd_getfd`. The process selects and applies it with the
existing all-or-old update protocol. Ordinary calls never enter this transport.

Separate four-vCPU/2 GiB native and compiled KVM guests pass in
`results/pp-resolve-20261016-02/`. Two UID/GID-1000 BusyBox groups with no
capabilities request policies independently. The compiled resolver initially loads only
denial and the unchanged scheduler export; each candidate load follows its
request. Every accepted compiled request loads a fresh copy, without a private
code cache. The native oracle composes native views, except for the deliberate
invalid input which both verifiers refuse. [Requests](../../archive/experiments/pp-process-versions/resolve-data/resolve-requests.csv),
[programs](../../archive/experiments/pp-process-versions/resolve-data/resolve-programs.csv).

| Phase, per guest | Selected versions | Committed updates | Refusals |
|---|---|---:|---|
| First requests | 1 / 2 | 2 | 0 |
| Inadmissible source | 1 / 2 retained | 0 | 2 verifier |
| Replacement requests | 2 / 1 | 2 | 0 |
| Prepared views, object callback refuses | 2 / 1 retained | 0 | 2 callback |

Both groups rendezvous with different versions after every phase. All 32 real
split requests,16 shared-alias and 16 private-COW checks pass, with 1,048,576
timed calls per guest. Generation, close-on-exec flags and apply-call counts
match each outcome. [Outcomes](../../archive/experiments/pp-process-versions/resolve-data/resolve-outcomes.csv),
[decisions](../../archive/experiments/pp-process-versions/resolve-data/resolve-checks.csv).

The deliberately invalid source is rejected with EACCES after two processed
instructions: a scalar is used as a memory address. Both raw verifier logs
remain; neither failed request reaches publication or object apply. A later
no-change callback refusal restores the old selector and bindings even though
its candidate verified successfully. Source and courier handles close after
transfer. The initial denial graph retires after the first pair, the first
candidate graphs after replacement, and both unused callback-refused graphs
immediately. All eight compiled policy/shared graph IDs are absent after
workers exit. The unchanged `to_ratio` program ID stays shared throughout;
that private export is retained rather than invoked.
[Refusals](../../archive/experiments/pp-process-versions/resolve-data/resolve-refusals.csv),
[lifetimes](../../archive/experiments/pp-process-versions/resolve-data/resolve-lifetimes.csv).

Pipes carry requests and offers; process descriptors copy file references
under Linux's normal ptrace permissions. Each courier execs before dropping
credentials, discarding the privileged parent's address space, and retains
only the view and two coordination pipes. All six couriers per guest exit
after acknowledgement. Workers cannot copy the privileged supervisor's
descriptors; invalid source descriptors and short pipe messages also fail
without leaking local descriptors. [Couriers](../../archive/experiments/pp-process-versions/resolve-data/resolve-couriers.csv),
[permission/transport controls](../../archive/experiments/pp-process-versions/resolve-data/resolve-protocol.csv),
[worker identities](../../archive/experiments/pp-process-versions/resolve-data/resolve-identities.csv).

Callback-plus-loop medians span 2.178–4.053 ns/call compiled versus
3.037–4.199 ns native. Allowance cells span 2.178–3.164 versus 3.037–3.057;
field-policy cells 2.461–4.053 versus 3.340–4.199. Six of 32 corresponding
compiled cell medians exceed native, so these results establish no general
speedup. Each cell has 32 windows of 1,024 calls; program IDs separate the two
executed loaded copies of each variant and retained-version phases. Maximum
windows are 63.009 ns compiled /48.898 ns native per call. These are descriptive
window averages on a shared host, not individual-call tails or syscall costs.
Resolution, courier work, selection and rebinding precede the timer. The
timed input has the same shared flag and 64 KiB address residue as the fresh
split request; later requests use new boundaries.
[Costs](../../archive/experiments/pp-process-versions/resolve-data/resolve-costs.csv), [samples](../../archive/experiments/pp-process-versions/resolve-data/resolve-samples.csv).

Successful policy graphs verify at 6/8/18 instructions, the unchanged scheduler
graph at 14, all with two functions; the composition manager at 21/one function.
The image and all 272 shared objects, bitcode, field tables and native sites
remain identical to the retained composition run. All 272 bindings, including
230 scheduler functions, restore;2,062 byte checks pass and 35 complete
compiled BusyBox blocks match native. The 60-byte ordinary `__split_vma`
caller prefix remains unchanged: zero additional per-call selection
instructions. No kernel, verifier, JIT, budget, Linux recompilation or
whole-image batch. RT's later 281-function cold-selection run is separate.
[Shared runtime](../../archive/experiments/pp-process-versions/resolve-data/shared-runtime.csv), [reuse](../../archive/experiments/pp-process-versions/resolve-data/reuse.csv),
[caller](../../archive/experiments/pp-process-versions/resolve-data/call-path.csv).

The initial native run, `results/pp-resolve-20261016-01/`, stops at socketpair:
ENOSYS on the retained CONFIG_NET=n image, before resolver requests or worker launch. Its
compiled arm is unexecuted. The corrected transport uses existing pidfd and
pipe support on the same image, with no configuration change.
[Attempts](../../archive/experiments/pp-process-versions/resolve-data/attempts.csv). Both raw runs retain sources, commands,
binaries and failures. Tools remain GCC 13.3, Clang/LLVM 18.1.3 and Linux 7.1.8 #6
with inherited verifier limits. `resolve_report.py` reproduces 14 tables.

The connected pipes have one outstanding request under one owner, with normal
pipe SIGPIPE semantics. Couriers require ordinary inspection permission;
their code is a fixture for this delegated-capability protocol. The native
VMA owner still attaches operations and updates the mm. General task-entry
routing, automatic attachment, larger private components, layout migration,
arbitrary-object rollback and recovery of a failed resolver remain open.

After evidence commit `89c822eb8` was pushed, both owned build trees were
removed with no live process references: 478,580,736 allocated regular-file
bytes (456.4 MiB), counted by unique inode rather than net filesystem
reclamation. [Build retirement](../../archive/experiments/pp-process-versions/resolve-data/build-retirement.csv) records
both paths. All 14 generated tables reproduce byte-for-byte after deletion;
raw results, borrowed inputs and foreign changes remain.
