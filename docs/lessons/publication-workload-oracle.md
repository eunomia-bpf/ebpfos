# Publication success was reported as workload success

A root publication, a running virtual machine or a repository test pass does not establish that the requested application executed. The verdict must describe the operation the run actually observed.

## What happened

On 2026-09-22 [commit 01201f61](https://github.com/eunomia-bpf/ebpfos/commit/01201f61) replaced business_oracle=PASS with NOT_EXECUTED on the publication-only path. [commit 894b237e](https://github.com/eunomia-bpf/ebpfos/commit/894b237e) removed PID, QEMU state, timeout and exit status as substitutes for exact UART workload bytes. On 09-23 [commit 6020fce4](https://github.com/eunomia-bpf/ebpfos/commit/6020fce4) found make kvm-test exercising only the tiny runtime while all five BusyBox strata remained 0/1. On 09-25 [commit 3360cf4e](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e) fixed half-armed workload mode and another evidence.env PASS for publication-only runs. These fixes improved verdict honesty; they did not make BusyBox pass.

## Root cause

Several independent scripts reused a success label across distinct subjects. The authoritative workload comparison was not reached by the old acceptance gate.

## Options and trade-offs

Proxy checks are fast diagnostics but misstate Linux execution. An exact application oracle in real KVM costs boot/run time and still supplies bounded evidence rather than general equivalence. Source admission, publication, workload execution and replacement must remain separately observed; that reporting does not alter stock verifier semantics or demonstrate product performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require real runs and honest scope. General eBPF BusyBox boot remains open; the retired proxy gate is not evidence for it.

## Notice it early

Trace the actual success branch and its required guest output. Run negative controls where publication succeeds and the workload never starts.
