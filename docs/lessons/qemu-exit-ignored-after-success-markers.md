# Success markers hid a failed QEMU process

A guest can print passing stage markers before the VM process fails. A runner that ignores the nonzero process result once it sees those markers can publish a successful stage from an incomplete or contradictory run.

## What happened

The 2026-09-09 [runner-outcome record](https://github.com/eunomia-bpf/ebpfos/blob/3f8b1030/results/compiler-kvm-outcome-20260909/README.md) states that the production shell ignored nonzero QEMU exit status when CPU/PASS markers existed. The repair rejected nonzero exits and guest FAIL markers and recorded runner and QEMU exits separately. Validation executed the actual shell block on retained v82 serial output and controlled timeout, QEMU error, contradictory guest, missing-CPU and normal-stage inputs. Only the retained-output case came from an earlier real KVM run; the other cases were runner regressions. Raw results/compiler-kvm-outcome-20260909/checks.json. No new BusyBox or formal result followed.

## Root cause

The verdict merged positive stage observations with overall process completion and failed to account for contradictory outcomes. This is the reported runner defect, not a diagnosed QEMU failure cause.

## Options and trade-offs

Accepting markers alone saves recovery effort but discards an observed process failure. Rejecting every incomplete run preserves honest scope but can lose independently completed stage observations; retaining those as partial evidence while reporting the failure is more informative. Exact producer-specific parsing costs modest orchestration work and leaves Linux and stock admission unchanged. Process exit alone also cannot prove the application ran: it must accompany its actual semantic observations. No performance change was measured.

## Decision and rule location

The historical runner was corrected. [AGENTS.md Execution evidence](../../AGENTS.md) and [Design Measurement](../design.md) own real KVM observations and honest stage limits. The reporting defect is repaired; compiled BusyBox execution remains open.

## Notice it early

Use a controlled run that emits PASS and then exits nonzero, and one that emits both PASS and FAIL. Preserve guest, emulator and host-runner outcomes separately; do not promote a stage marker to application completion.
