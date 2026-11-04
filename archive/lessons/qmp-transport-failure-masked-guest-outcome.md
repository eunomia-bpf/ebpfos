# A QMP transport exception masked the guest's reported outcome

A host monitor can fail while asking a stopped VM for diagnostics. An uncaught transport exception then obscures the original guest or publication outcome and can look like a defect in the monitor itself. Completed observations, missing diagnostics and emulator failure need separate attribution. [September 23 repair](https://github.com/eunomia-bpf/ebpfos/commit/352e84154a6cbc6b5addafdfe9effca72d77ccf8).

## What happened

On 2026-09-23 [352e8415](https://github.com/eunomia-bpf/ebpfos/commit/352e84154a6cbc6b5addafdfe9effca72d77ccf8) records a QMP socket dying during the successor publication check. Its diagnostic `hmp()` path raised an uncaught `BrokenPipeError`, replacing the intended outcome with a traceback. The patch caught `OSError` on both `readline()` and `write()` and reported the operation as a QMP transport failure. The commit identifies QEMU crash or exit under load as possible circumstances; it does not establish which caused this connection loss, and names no independent passing KVM rerun. This lesson records the reported failure and source repair, not an invented raw path or new execution.

The [September 22 delivery retrospective](https://github.com/eunomia-bpf/ebpfos/blob/167f47dc54109f918c393dc8448589a86f3a4432/analysis/2026-09-22-ebpfos-busybox-delivery-error-retrospective.md) already separated publication/status signals from missing BusyBox output. A repaired diagnostic channel cannot supply that missing workload result.

## Root cause

The monitor handled protocol responses but did not convert the underlying socket's read/write exceptions into its explicit transport-failure path. The source diff establishes that omission; the reason QEMU or its connection disappeared remains historically unresolved. [Patch](https://github.com/eunomia-bpf/ebpfos/commit/352e84154a6cbc6b5addafdfe9effca72d77ccf8).

## Options and trade-offs

Letting the exception escape preserves a traceback but loses the planned failure classification. Catching the actual transport errors and retaining the failed operation adds modest orchestration effort and preserves diagnostic scope. Retrying a diagnostic may be useful if the VM remains available; retrying a dead connection cannot reconstruct missing execution. Calling the guest successful because a monitor stopped, or calling a transport loss a verifier rejection, changes the evidence. These choices leave Linux semantics and stock verification unchanged and demonstrate no performance gain. [AGENTS.md execution evidence](../../AGENTS.md#execution-evidence) and [design measurement](../../docs/design.md#measurement-and-testing) require the actual compiled workload observation.

## Decision and rule location

The historical monitor gained explicit read/write transport failures. Current evidence rules remain in [AGENTS.md](../../AGENTS.md); no QMP availability gate or product admission rule is added. The source handler defect was repaired, while the underlying VM/connection-loss diagnosis remains open historically.

## Notice it early

Keep the first guest/emulator failure when optional diagnostic reads or writes also fail. Distinguish disconnection, malformed protocol, monitor exception and workload result; exercise both socket directions when changing the monitor. These controls follow the [two-sided historical repair](https://github.com/eunomia-bpf/ebpfos/commit/352e84154a6cbc6b5addafdfe9effca72d77ccf8), not a claim that they were run here.
