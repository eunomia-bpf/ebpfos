# A negative source seek result escaped as a successful position

An adapter with separate status and output channels must preserve the source operation's error convention. Putting a negative seek error into the position output while reporting success can make the runtime write an invalid live file position.

## What happened

On 2026-10-02 [d123c7ae](https://github.com/eunomia-bpf/ebpfos/commit/d123c7ae) changed the generated file wrapper: negative `llseek` returns became frame status with no position output, while successful seeks retained an eight-byte position. The [llseek status record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/llseek-status-summary.md) records host ABI controls: result 18 became status 0/eight bytes; `-EINVAL` became status -22/zero bytes. Evidence: `results/m3-llseek-status-20261002/{abi-oracle.c,host-result.txt}`. The fresh unchanged `drivers/char/mem.c` package built thirteen methods and passed its four-vCPU stock-KVM device phases, but its `null_lseek` returned zero. Thus the negative case was a host ABI diagnostic, not executed in that guest; raw guest evidence is `results/m3-llseek-status-20261002/char-kvm/guest.log`.

## Root cause

The wrapper copied a source result into a success-only output without applying the operation's error convention. The L1 route interpreted zero status as permission to update the live file position. This was a value/status translation error, distinct from an unexpected memory fault or an errno-setting library interface.

## Options and trade-offs

Preserving the negative source result as error status prevents a success-path state update, with small ABI-adapter effort. Returning zero or accepting a negative position changes Linux behavior. Treating all negative values of every operation as faults is also incorrect: the source signature and operation contract determine their meaning. A direct compiled call can preserve the original result convention without the retired staging frame; callers must still branch as the source did. The repair added no effects and established no new stock-admission or performance gain. Today's [P4 and compiled-runtime design](../../docs/design.md) requires original error behavior with native Linux used separately as oracle.

## Decision and rule location

The historical file adapter corrected its status/output mapping; native file routes and staging are retired. [Design P4](../../docs/design.md) owns source semantics. **Open:** exercising faithful compiled file-error paths in the all-eBPF kernel; the zero-return guest control did not close that obligation.

## Notice it early

For each source API, compare successful and failing results together with the state they are allowed to update. Include a negative seek and confirm that no live position changes; do not count an unrelated successful device call as coverage of the error path.

## Compiler resume status became a source result

The October 12 [child-status prototype](../../experiments/proto/archive/loops/continuation-child-status/README.md)
measures the opposite translation error in suspended `parse_option_str` calls.
Its generic LLVM loop cut turns ordinary returns into source-result and
completion-phase stores. Applying that translation to a generated child error
return `2` admits under the stock verifier but produces 48 false completions:
status `1`, source result `2`, complete phase `5`. Native Linux returns only
`0` or `1`. These are deliberately retained negative compiler controls, not a
reported product defect or a Linux source fault.

Restoring the generated error return removes both incorrect stores. Correct
one/sixteen-step forms return status `2` through 144 repeated failed resumes,
retain caller phase and result sentinel, and complete all 48 native comparisons
after only the valid child phase is restored. Complete streams preserve 12,640
reads and 136 source-call tuples; all affected child records and both arrays
remain unchanged at failure. All four forms independently verify with unchanged
limits. Raw `results/proto-continuation-child-status-20261012-02/`; the controller
warning-as-error build failure is retained in `-01/`, where no guest ran.

Source value returns and compiler-generated statuses require distinct lowering.
Memory safety does not establish that a return commits the intended source
state. This finite invalid-record test leaves typed string lifetime, actual
source faults and compiled re-entry open; it does not restore the retired file
adapter. The existing design owns source semantics, with no new rule added.

## Migration abort reason, 2026-10-12

RT's [loaded layout comparison/CSVs](../archive/experiments/rt-component-runtime/loaded-layout-analysis.md)
initially retained old state correctly when the generated inverse refused an
unsupported prefix with ERANGE. Run 03's fixture then labelled every explicit
abort EIO, so its journal lost that actual failure reason even though separate
native/eBPF state tables matched. The fixture now passes ERANGE to the existing
runtime abort API and checks the retained error. Run 04 preserves the source
state, descriptor, binding and actual error, alongside eight explicit EIO
cancellations. Equal differential output alone cannot catch a shared controller
translation error; compare the originating error with its journal too. This
changes the authored fixture's caller, with no Linux error convention rewritten.
