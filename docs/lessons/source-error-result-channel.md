# A negative source seek result escaped as a successful position

An adapter with separate status and output channels must preserve the source operation's error convention. Putting a negative seek error into the position output while reporting success can make the runtime write an invalid live file position.

## What happened

On 2026-10-02 [d123c7ae](https://github.com/eunomia-bpf/ebpfos/commit/d123c7ae) changed the generated file wrapper: negative `llseek` returns became frame status with no position output, while successful seeks retained an eight-byte position. The [llseek status record](../history/toolchain-before-end-state/retired-takeover/experiments/modules/batch/llseek-status-summary.md) records host ABI controls: result 18 became status 0/eight bytes; `-EINVAL` became status -22/zero bytes. Evidence: `results/m3-llseek-status-20261002/{abi-oracle.c,host-result.txt}`. The fresh unchanged `drivers/char/mem.c` package built thirteen methods and passed its four-vCPU stock-KVM device phases, but its `null_lseek` returned zero. Thus the negative case was a host ABI diagnostic, not executed in that guest; raw guest evidence is `results/m3-llseek-status-20261002/char-kvm/guest.log`.

## Root cause

The wrapper copied a source result into a success-only output without applying the operation's error convention. The L1 route interpreted zero status as permission to update the live file position. This was a value/status translation error, distinct from an unexpected memory fault or an errno-setting library interface.

## Options and trade-offs

Preserving the negative source result as error status prevents a success-path state update, with small ABI-adapter effort. Returning zero or accepting a negative position changes Linux behavior. Treating all negative values of every operation as faults is also incorrect: the source signature and operation contract determine their meaning. A direct compiled call can preserve the original result convention without the retired staging frame; callers must still branch as the source did. The repair added no effects and established no new stock-admission or performance gain. Today's [P4 and compiled-runtime design](../design.md) requires original error behavior with native Linux used separately as oracle.

## Decision and rule location

The historical file adapter corrected its status/output mapping; native file routes and staging are retired. [Design P4](../design.md) owns source semantics. **Open:** exercising faithful compiled file-error paths in the all-eBPF kernel; the zero-return guest control did not close that obligation.

## Notice it early

For each source API, compare successful and failing results together with the state they are allowed to update. Include a negative seek and confirm that no live position changes; do not count an unrelated successful device call as coverage of the error path.
