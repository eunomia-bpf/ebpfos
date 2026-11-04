# Additional syscall entry timings

**The completed two-order comparison adds four functions: common body prices
now cover 191/266, with two additional suspended-only wall comparisons.** Eight
KVM boots pass 120 workload windows, activate all four prepared versions and
restore the task view. They retain 6,144 call samples with zero observer recursion
losses. Actual compiled entries cover every eligible request and warmup.
[Functions](scale-functions.csv), [each repeat](scale-function-repeats.csv),
[actual fixture body joins](scale-syscall-fixture-body.csv).

The client issues 1,075,200 timed requests across 35 fixtures. Of those,
122,880 target the four eligible functions, including 61,440 under compiled
selection; the other fixtures are native functional controls. Exact first-five
syscall words match in six unsuspended classes per function. The native/compiled
body class medians are 30/30 ns in both repeats. Ordinary 256-request windows
add 0.314–0.604 ns per call across the four fixtures and two repeats; these
include entry/exit, dispatch, loop and result recording. Equal rounded body
medians do not prove zero ordinary overhead, and the different brackets cannot
be subtracted into a binding-only price.
[Request windows and costs](scale-syscall-costs.csv).

Actual roots for ioperm/iopl grow 4→9 instructions/17→29 bytes, with no guards,
helper calls or loop state. Both configured implementations return ENOSYS;
this is not an I/O-permission implementation benchmark. The priority-query
roots grow 16→37 instructions/53→124 bytes, with one NULL guard, no native
boundary and no loop state. Only the FIFO-policy path is priced, not every
case in the static root. [Code counts](scale-code-counts.csv).

Ordinary whole-job compiled/native ratios are BusyBox 1.020–1.292, files
1.040–1.705, pipes 1.052–1.059, process creation 0.995–1.186 and the full syscall
mixture 0.712–1.298. Large shared-host variation remains visible; no favorable
copy is selected as a throughput result. [Windows](scale-workloads.csv),
[ratios](scale-workload-ratios.csv). The four-function selection is separate
from all earlier replacement sets. The main comparison/diagnostic total is
68 boots/1,116 checked windows, excluding pilots and source-admission guests.
The union is 207 active, 196 sampled and 191 with common non-suspended classes.

Report CSVs and actual root counts replay exactly; both code runs produce no
call-edge table because these roots have no direct call/jump edges to record.
The explicit root counts report zero native boundaries.
[Readback](readback.csv). Fourteen earlier report controls pass.

The five identity/personality bodies also admit on their original WK image
when the correct retained inline definitions are supplied. Using the frozen
and freshly built already-landed type pass gives five identical object/field
pairs: [comparison](type-pass-pairs.csv). This is an input repair, not a new
compiler rule. Only personality prepares. The four identity-query ELF symbols
have **no native BTF FUNC record on either image**, so the entry compiler
refuses them: [BTF lookup](native-entry-candidates.csv). Personality's retained
native entry remains unobserved in prior runs and earns no new price here.
Configured-source intake against the task image still stops on storage layouts.
All seven focused retry recipes remain [explicit](additional-attempts.csv).

Initial setup attempts mixed a newer native-set schema with the frozen parser,
selected an inline module without get_current's definition, and flattened a
frontend plugin without its required source-declarations sibling. Those are
shared recipe failures, not five independent source failures each. The supported
catalog/matching inline module and coherent frontend siblings repair the recipes;
real layout/native-entry refusals stay intact. An optional old/new pointer-frame
control has an inapplicable baseline: that frozen pass already defers the frame.
Its failed assertion is retained and receives no product-regression claim.
`additional-inputs.zip` retains selected units, admitted objects/fields, coherent
frontend binaries, entry lookup source/binary and the actual attempt commands;
`types-source.tar.gz` retains the new plugin's dependency closure. Both derived
archives pass full CRC checks. Source annotations remain zero.

Four original syscall wrappers pass a real task-context pilot: ioperm, iopl,
sched_get_priority_max and sched_get_priority_min. Four separate native/compiled
KVM boots pass all 20 workload windows, retain 1,024 call samples, report zero
observer recursion losses and restore the task view. All four have common
sampled syscall argument words. Actual compiled entry counts cover the requests
and warmups; native fallback earns no compiled price.
[Pilot counts](pilot-summary.csv), [functions](pilot-functions.csv),
[request costs](pilot-syscall-costs.csv), [workloads](pilot-workloads.csv).
This pilot has one window per job and no reversed run order. The pilot
prices and counts remain separate from the completed comparison above.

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
