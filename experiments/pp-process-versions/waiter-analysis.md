# A constructor overlaps an incomplete component update, 2026-10-17

RT takes over PP's handoff and verifies its next pending case. A cooperating
constructor contends on the existing process owner while a two-export update
is incomplete. After the update refuses, the constructor captures both methods
from the restored view. Runtime and compiler semantics are unchanged; this
step adds the concurrency workload and repairs its standalone replay/report.

Separate four-vCPU, 2 GiB native and compiled KVM guests each pass eight
contended-constructor trials: two BusyBox process groups, before and after their
successful version change, with selector descriptor flags zero and close-on-exec.
Both groups run as UID/GID 1000 without capabilities. Each pending candidate
exports split but omits remap. The real native diagnostic owner constructor
resolves split, refuses remap with `ENOENT`, and cleans up its partial reference.
The native oracle's incomplete view uses its existing fixed C callback; it gets
no verified-program credit.

The updater keeps RT's owner mutex locked through that refusal and a thread
rendezvous. The constructor thread observes `EBUSY` from `pthread_mutex_trylock`,
then calls `rt_function_view_create`. Its callback has not entered at the
updater's pre-rollback observation. Inside that callback, complete selector
fdinfo and descriptor flags must equal their pre-update values before it creates
the file. Joining the thread, exercising both methods, and closing the new file
must restore the original descriptor count. This covers a real contended
schedule; it is not an exhaustive concurrency proof or restore-syscall fault
injection. The cooperative API still requires all writers and constructors to
share this owner. It is not automatic syscall interception.
[Waiter observations](../../archive/experiments/pp-process-versions/waiter-data/waiters.csv),
[both captured methods](../../archive/experiments/pp-process-versions/waiter-data/objects.csv).

Existing and waiting-constructor files both retain the old version through real
Linux `mprotect` split and `mremap` paths, using separate complete remap VMAs for
shared and private mappings. Data and old/new mapping holes remain correct.
Including the retained factory workload, each guest passes 128 splits, 96
remaps, 48 shared-alias checks and 48 private-copy checks. All normalized method
results agree between native and compiled. Program IDs 1102/1104 remain present
while child VMAs hold references and disappear after final child release.
Disappearance is not evidence of physical JIT memory reclamation.
[All method results](../../archive/experiments/pp-process-versions/waiter-data/methods.csv), [totals](../../archive/experiments/pp-process-versions/waiter-data/outcomes.csv),
[reference observations](../../archive/experiments/pp-process-versions/waiter-data/lifetime.csv).

The replay deliberately uses PP's retained **272-function cohort, including
230 scheduler functions**, rather than claiming the latest RT cohort. All 272
link together and restore with zero load/cold/runtime errors; 2,062 entry-byte
checks pass. All 39 complete compiled BusyBox blocks match the separate native
guest's complete output. This adds no original Linux function admission or
new in-place function. RT's latest separately verified headline remains
**352 linked together: 249 scheduler and 103 other functions; canonical BusyBox
membership 134/1,012**. Neither number is a per-function execution-hit count.
[Shared runtime](../../archive/experiments/pp-process-versions/waiter-data/shared-runtime.csv).

No timing study runs. `--factory-only --functional-only` skips the unrelated
historical PP suite and removes both split/remap callback timing loops. The
controller also reports zero timing samples. Both method graphs are unchanged
Clang/LLVM 18.1.3 BPF v4 policies, with 12/32 processed instructions and three
functions each (two exports and the loader root). The original kernel image
and ordinary caller blocks are unchanged, so this step adds no version-selection
instruction per call; no latency or speedup is inferred. Median/tail cost cells
remain empty. The historical Linux 7.1.8 build 6 image retains prior L1/verifier
extensions and the inherited 2,048-subprogram ceiling; it is not unmodified
upstream admission. [Programs](../../archive/experiments/pp-process-versions/waiter-data/programs.csv),
[cost scope](../../archive/experiments/pp-process-versions/waiter-data/costs.csv), [images](../../archive/experiments/pp-process-versions/waiter-data/images.csv).

`integrated_run.py --vma-types` now consumes the retained image's header instead
of a deleted historical path. The prepared manifest uses the bundled 272
objects and authority tables without another emission or whole-image batch.
`waiter_report.py` extracts and checks this run alone, including complete
BusyBox equality, method differentials, descriptor checks and zero timers;
it has no dependency on retired PP reports or raw paths. Three host argument
controls preserve required factory/timing/type inputs. No kernel change,
verifier relaxation, new KOperation, JIT or code cache is introduced.

Raw evidence and commands: `results/rt-pp-waiter-20261017-01/{native,compiled}/`
and the adjacent compressed serial/command/output files. `replay-inputs.tar.gz`
retains PP's transferred image, constructor and exact selected inputs;
`source.zip` retains 212 relative-layout source/header/orchestration files.
The three parser guards were checked after the pair; their final CLI-only
scope guard does not change guest code. [Input identities](../../archive/experiments/pp-process-versions/waiter-data/identities.csv).
The nine generated guest tables reproduce from this run without historical raw.

Open: native diagnostic factory/reference helpers and supplied lifetime/owner
contracts, automatic release placement, task-entry routing, full lifetime
proof, old-frame drain/reclamation, effect undo, live-object migration, larger
contextful components and replacement of more original Linux bodies. This
bounded workload does not close those obligations.

After `e63934b06` was pushed, the native/compiled guest raw, serial/output
payloads and both owned/transferred build paths retired. All nine guest tables
reproduced before deletion; the input bundle and source archive remain at the
result root. Deep raw citations above are now historical. See RT's
[retirement analysis and receipt](../rt-live/published-raw-retirement-20261017.md).

The outer historical `factory_run.py` wrapper also accepts and forwards the
explicit VMA header. Its missing-header diagnostic is checked before reading
retired image paths; this is a host argument check, with no new guest or timing
run. [Argument controls](../../archive/experiments/pp-process-versions/waiter-data/replay-controls.csv).
