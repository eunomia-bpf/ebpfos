# Retain the old selector when rollback itself fails

RT's generic process-view owner now keeps the old descriptor and refuses new
constructors and updates until selector recovery succeeds. A real syscall
failure reproduced **eight rejected-version captures in each pre-fix guest**;
the fixed separate native/compiled KVM guests each have **zero**, with eight
successful recoveries. Existing files keep working while recovery is pending.

The current source-function headline remains **358 linked together:255 scheduler,
103 other functions;134/1,012 canonical BusyBox members**. This is PP follow-up
on its retained **272-function/230-scheduler** replay, not a new source admission
or a measurement of the latest358 cohort. No new timing study was run.

## Observed failure and repair

An update pins the selected old view, installs a candidate and calls `apply`.
If `apply` refuses, the owner restores the saved view with `dup3`. Previously,
failed restoration still closed the saved descriptor and released the mutex.
The next cooperating constructor could then bind both methods from the rejected
candidate. This is an actual refusal path, not a simulated syscall result.

The fixture's callback lowers the soft `RLIMIT_NOFILE` to the selected slot
number127 and refuses with `ECANCELED` (125). Existing descriptors remain open;
Linux refuses `dup3` to slot127 with `EBADF` (9), because the new descriptor
number is at the limit. The callback neither closes nor replaces an owned slot.
The hard limit stays unchanged so the caller can repair this resource limit.
The pre-fix control uses the exact committed owner header from `9d1c8d189`.
After recording wrong-method execution it performs a separate diagnostic repair;
that repair is not credited as API rollback.

The owner now retains the saved descriptor, original descriptor flags and both
errors. `apply_error` records125 and `restore_error` records9. A constructor or
update taking the same owner returns `EOWNERDEAD` before running its callback.
`rt_function_view_recover` retries only selector restoration under the same
mutex. A failed retry retains the same backup; a successful retry restores the
old view and flags, closes the backup and reopens acquisition. Calling recovery
again is an idempotent no-op. Ordinary bound method calls acquire no new lock,
lookup or version-selection instruction.

## KVM evidence

Raw run: `results/rt-pp-recovery-20261017-01/{before,after}/{native,compiled}/`.
Each pair boots separate native and compiled four-CPU/2GiB guests. The same
BusyBox workload and real split/remap callbacks run in both unprivileged process
groups (UID/GID1000, no capabilities), with both component versions and both
selected descriptor flag values. All eight combinations run in every guest.

| Per guest | Pre-fix native | Pre-fix compiled | Fixed native | Fixed compiled |
|---|---:|---:|---:|---:|
| Restore failures | 8 | 8 | 8 | 8 |
| Constructors capturing the rejected version | 8 | 8 | 0 | 0 |
| Constructors refused before callback | 0 | 0 | 8 | 8 |
| Preparations refused before callback | 0 | 0 | 8 | 8 |
| Failed recovery retaining the backup | 0 | 0 | 8 | 8 |
| Successful API recoveries | 0 | 0 | 8 | 8 |
| Idempotent recovery checks | 0 | 0 | 16 | 16 |
| Total actual split/remap checks | 144/112 | 144/112 | 176/144 | 176/144 |

The retained concurrency regression subset is128 splits/96 remaps and eight
constructors contending with incomplete two-export refusal per guest. The new
fixed cases add16 splits/16 remaps on existing files while recovery is pending,
then32/32 on existing and freshly constructed files after recovery. Before the
fix,16/16 new checks expose the rejected version's actual methods. Every observed
method result, file-data/hole check and descriptor identity/count/flag check
matches its respective native oracle. Recovery preserves one close-on-exec
backup while pending and restores the exact original selector. A repeated
recovery with a fresh file open also checks that a reused fd is not closed.

Both compiled guests admit/link/restore all272 source functions, with2062
entry-byte checks and zero runtime errors each. Complete BusyBox blocks are
native2/compiled36 before and native2/compiled33 after; every complete compiled
body equals its separate native body. Partial blocks receive no credit.
These checks show binding restoration and this workload's behavior; they do not
show an individual execution hit or state differential for every linked source
function. Lifetime regression checks retain program-ID disappearance after the
last child VMA release, without claiming physical JIT memory reclamation.

[Outcomes](../../archive/experiments/pp-process-versions/selector-recovery-data/outcomes.csv),
[failure ledger](../../archive/experiments/pp-process-versions/selector-recovery-data/faults.csv),
[methods](../../archive/experiments/pp-process-versions/selector-recovery-data/methods.csv) and
[objects](../../archive/experiments/pp-process-versions/selector-recovery-data/objects.csv) keep the new cases separate from
[before](../../archive/experiments/pp-process-versions/selector-recovery-data/before-regression/outcomes.csv) and
[after](../../archive/experiments/pp-process-versions/selector-recovery-data/after-regression/outcomes.csv) retained regressions.
The guest asserts `EOWNERDEAD`; the extracted failure rows label that checked
assertion rather than inventing a separately logged numeric errno.

## Code, layout and reproduction limits

The image is Linux7.1.8 build6, LLVM/Clang18.1.3, with the inherited L1/verifier
extensions and2,048-subprogram ceiling (upstream256). The C fixture is built by
Ubuntu GCC13.3.0. All four bzImages have SHA256
`63d2859bebaa14c5c4ecc245afd57348359098d7a7234d57e7c2ff4cd97a0314`.
There is no kernel, verifier, budget, JIT or KOperation change in this step.
The allow/restrict policies each check three functions, including their load
root, at12/32 processed instructions respectively.

Four executable ELF sections are byte-identical before/after: both policies'
`.text` bound methods and `raw_tp/sys_enter` roots. This is an ELF comparison,
not a JIT binary comparison or speedup claim. All five known C/C++ header clients
pass their actual host syntax builds. An initial C diagnostic accidentally used
kernel UAPI include flags and failed on `__user`; it is retained and corrected
by using the C clients' system-header flags, with no source annotation change.
[Policy bytes](../../archive/experiments/pp-process-versions/selector-recovery-data/policy-code.csv),
[compatibility](../../archive/experiments/pp-process-versions/selector-recovery-data/client-compatibility.csv),
[diagnostic](../../archive/experiments/pp-process-versions/selector-recovery-data/diagnostics.csv),
[images](../../archive/experiments/pp-process-versions/selector-recovery-data/images.csv) and
[input hashes](../../archive/experiments/pp-process-versions/selector-recovery-data/inputs.csv).

The x86_64 owner grows48→64 bytes; the selected field stays at offset40.
**Users must rebuild the source owner; migration of an already allocated old
owner was not implemented or tested.** Kernel task/runqueue/VMA and the112-byte
policy layouts stay unchanged. [Measured owner layout](../../archive/experiments/pp-process-versions/selector-recovery-data/owner-layout.csv).
All writers and constructors must use the same owner. Do not manipulate its
selected/backup slots or fork/exec while recovery is pending. Recovery restores
only selector and flags; the caller repairs the resource limit, and external
callback effects or arbitrary object changes are not undone. Native diagnostic
factory/reference helpers and supplied owner/final-reference contracts remain;
this is not a general lifetime, scheduler-stack drain or live-object migration
proof.

Exact frozen before/after source closures, actual runtime binaries, executable
section extracts, invocation scripts and dependency hashes are retained in
`results/rt-pp-recovery-20261017-01/source-inputs.zip`. The shared historical image,
SDK and component artifacts come from the unchanged retained835-member bundle
`results/rt-pp-waiter-20261017-01/replay-inputs.tar.gz` (104,339,938 bytes).
The archive records that dependency instead of duplicating104MB. Frozen userspace
build headers use the current pinned kernel; that header revision is not asserted
to identify the historical image source commit. `selector_recovery_report.py`
extracts new cases and invokes the self-contained waiter report for regressions.
Factory-only functional runs disable both callback timing loops and unrelated
historical suites. New timing samples:zero. Raw guest/build outputs are eligible
for retirement only after this analysis and its small CSVs are pushed; the source
archive and reused replay bundle remain.

After `77e19be58` and its28 CSVs were pushed, RT removed only the owned
pp-recovery scratch leaf and before/after raw guest trees: 3 paths,
8724 regular files, 951357440 unique allocated file bytes.
No live process referenced those paths. The raw citations above now name retired
output; committed extracts retain the observations. All1076 latest358 artifact/image
references, its manifest, the PP replay bundle and source-input archive stayed
hash-identical. The source archive passes CRC and the replay bundle passes gzip
integrity checks; both remain. Two reusable RT build roots remain.
[Removal inventory](../../archive/experiments/pp-process-versions/selector-recovery-data/retirement.csv).
