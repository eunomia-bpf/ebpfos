# Additional syscall entry timings

Four original syscall wrappers pass a real task-context pilot: ioperm, iopl,
sched_get_priority_max and sched_get_priority_min. Four separate native/compiled
KVM boots pass all 20 workload windows, retain 1,024 call samples, report zero
observer recursion losses and restore the task view. All four have common
sampled syscall argument words. Actual compiled entry counts cover the requests
and warmups; native fallback earns no compiled price.
[Pilot counts](pilot-summary.csv), [functions](pilot-functions.csv),
[request costs](pilot-syscall-costs.csv), [workloads](pilot-workloads.csv).
This pilot has one window per job and no reversed run order. A longer two-order
comparison is running and is not included in these claims.

The named cut comprises ten still-unpriced syscall wrappers. Original source
units compile against the existing task-context image through the common source
pipeline, using the existing repaired NULL pass and the already-landed b0da5edeb
entry-restoration executable. No compiler product rule is changed here. Four
versions admit and prepare; unshare compiles but its native ksys_unshare helper
is unavailable. Four identity queries and personality stop at real-storage
layout checks: the old source's current-task/task-object representation does not
bind to this image. A separate preparation of their five retained lowered WK
bodies also refuses image or field relocation. These refusals remain visible,
with no timing credit. [All ten outcomes](preparations.csv),
[five lowered-body refusals](lowered-refusals.csv).

The C++ request fixture now includes all ten calls, leaving refused versions as
native functional controls. ioperm/iopl require this configured image's ENOSYS;
the priority queries use SCHED_FIFO and require 99/1. The other controls check
root identity, unchanged personality (including the deliberately disabled ASLR
bit) and zero unshare flags. The client retains its earlier 25 fixtures, fixed
descriptor, exact user-page address/bytes, cleanup checks, 64 warmups and four
64-call/four 256-call windows per fixture. CLOCK_MONOTONIC brackets each request
window, including syscall entry/exit and user loop/result recording. The probes
read actual first-five words from BTF-resolved pt_regs before their body timer.
Scalar input classes, source body spans and ordinary whole-request costs remain
separate. Mutable kernel state and ordinary task-dispatch cost are unisolated.

Raw evidence is `results/u-overhead-syscall-more-20261019/`: `source/` contains
compilation, admission and preparation diagnostics; `lowered-entry/` retains the
five relocation refusals; `pilot/` contains frozen inputs/source, actual commands
and compressed KVM serial/output. `derived-inputs.zip` retains the ten selected
original units, five lowered units and their field tables, four prepared
objects/IR/tables, manifests, all compile outcomes and the actual entry restorer.
Full CRC readback passes. Canonical full IR, BTF and images are referenced in
place. Source annotations added: **0**. Native registrations and verifier rules
and budgets are unchanged. These are partial-kernel measurements; the complete
266-function target remains open.
