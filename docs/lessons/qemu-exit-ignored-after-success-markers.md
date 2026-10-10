# QEMU exit status was confused with the guest outcome

A guest can print passing stage markers before the VM process fails, while a successful debug-exit device intentionally makes QEMU return nonzero. Treating every emulator status as the guest outcome can either publish failure as success or reject a completed guest.

## What happened

The 2026-09-09 [runner-outcome record](https://github.com/eunomia-bpf/ebpfos/blob/3f8b1030/results/compiler-kvm-outcome-20260909/README.md) states that the production shell ignored nonzero QEMU exit status when CPU/PASS markers existed. The repair rejected nonzero exits and guest FAIL markers and recorded runner and QEMU exits separately. Validation executed the actual shell block on retained v82 serial output and controlled timeout, QEMU error, contradictory guest, missing-CPU and normal-stage inputs. Only the retained-output case came from an earlier real KVM run; the other cases were runner regressions. Raw results/compiler-kvm-outcome-20260909/checks.json. No new BusyBox or formal result followed.

The opposite mistake appeared on 2026-09-22. [ee2f6662](https://github.com/eunomia-bpf/ebpfos/commit/ee2f6662d5c15a9ea933a369add498ed98796554) replaced reboot-as-completion with the guest debug-exit device: an odd QEMU status encodes `(status - 1) / 2`, so status one represents guest success, alongside the actual guest token. [e39ba9fc](https://github.com/eunomia-bpf/ebpfos/commit/e39ba9fc14) added kernel configuration support. [1d46971e](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05) then found that requiring this odd status also made the non-returning successor path unsatisfiable: the donor never resumed, and the monitor quit QEMU over QMP with status zero. That path instead required the monitor's exact UART workload observation and the successor task's observed exit status. Its commit body reports four-vCPU KVM positives for the returning stage, compiler and default/noop/nontail fixtures, plus exit-fail, absent-channel and incapable-kernel negatives. It names no raw run directory for those controls; this is attribution to the historical report, not a new run or current stock-kernel/compiled-BusyBox result.

## Root cause

The verdict merged positive stage observations with overall process completion and failed to account for contradictory outcomes. This is the reported runner defect, not a diagnosed QEMU failure cause.

## Options and trade-offs

Accepting markers alone saves recovery effort but discards an observed process failure. Rejecting every incomplete run preserves honest scope but can lose independently completed stage observations; retaining those as partial evidence while reporting the failure is more informative. Exact producer-specific parsing costs modest orchestration work and leaves Linux and stock admission unchanged. Process exit alone also cannot prove the application ran: it must accompany its actual semantic observations. No performance change was measured.

The exit channel must be interpreted according to its actual producer. Rejecting every nonzero QEMU status discards debug-exit success; accepting every zero status admits reboot or monitor shutdown without a workload result. Separating guest return, monitor observation and emulator failure adds modest orchestration effort while leaving Linux semantics and the stock verifier unchanged. The [September helper](https://github.com/eunomia-bpf/ebpfos/blob/ee2f6662d5c15a9ea933a369add498ed98796554/tests/component-call-execution/guest-debug-exit.c) uses `ioperm` and `outb` at port `0xf4`; although the historical gates checked both `CONFIG_X86_IOPL_IOPERM` and `CONFIG_DEVPORT`, that helper does not open `/dev/port`. Inference: the patch alone does not establish the latter check as necessary for that helper. Today checks should address the channel actually used and its observed failure, rather than reproduce an unsupported configuration gate. No performance result follows from these outcome repairs.

## Decision and rule location

The historical runner was corrected. [AGENTS.md Execution evidence](../../AGENTS.md) and [Design Measurement](../design.md) own real KVM observations and honest stage limits. The reporting defect is repaired; compiled BusyBox execution remains open.

## Notice it early

Use a controlled run that emits PASS and then exits nonzero, and one that emits both PASS and FAIL. Preserve guest, emulator and host-runner outcomes separately; do not promote a stage marker to application completion. Exercise guest success and failure through the chosen exit channel, a missing channel, and a monitor-driven shutdown; the same numeric QEMU status cannot stand for all three producers. [September 22 controls](https://github.com/eunomia-bpf/ebpfos/commit/1d46971e0a171357e42e63469f710247ad61bd05).
