# Publication success was reported as workload success

A root publication, a running virtual machine or a repository test pass does not establish that the requested application executed. The verdict must describe the operation the run actually observed.

## What happened

On 2026-09-22 [commit 01201f61](https://github.com/eunomia-bpf/ebpfos/commit/01201f61) replaced business_oracle=PASS with NOT_EXECUTED on the publication-only path. [commit 894b237e](https://github.com/eunomia-bpf/ebpfos/commit/894b237e) removed PID, QEMU state, timeout and exit status as substitutes for exact UART workload bytes. On 09-23 [commit 6020fce4](https://github.com/eunomia-bpf/ebpfos/commit/6020fce4) found make kvm-test exercising only the tiny runtime while all five BusyBox strata remained 0/1. On 09-25 [commit 3360cf4e](https://github.com/eunomia-bpf/ebpfos/commit/3360cf4e) fixed half-armed workload mode and another evidence.env PASS for publication-only runs. These fixes improved verdict honesty; they did not make BusyBox pass.

The full September 23 [6020fce4 wiring patch](https://github.com/eunomia-bpf/ebpfos/commit/6020fce40e9c8089d8a0681849f105f3da2fde41) sequences each declared workload through the successor stage and stops on its failure. The [bde944c1 repair](https://github.com/eunomia-bpf/ebpfos/commit/bde944c1bd6512515d7144280c44c165b00566bd) then pins commit and expected-workload mode on the Make command line: exported zeros could otherwise demote the requested test to publication only. Its additional JSON reread was removed by [25347f50](https://github.com/eunomia-bpf/ebpfos/commit/25347f50cf96905e9b701018b3a119ec8b516477); the complete [stage runner at that revision](https://github.com/eunomia-bpf/ebpfos/blob/25347f50cf96905e9b701018b3a119ec8b516477/scripts/run-selfhost-successor-stage-qemu.sh) already requires monitor success, the workload pass token and a nonempty oracle when expected-workload mode is selected. The pin remains. [c116a27f](https://github.com/eunomia-bpf/ebpfos/commit/c116a27f13b8c31a22152186882b73eea8ddf8c7) also routes evidence into the requested RESULTS/RUN_ID directory. The committed stub tests cover sequencing, stopping and ambient-mode override; neither those stubs nor these patches establish that a successor workload passed. The [whole contemporary evaluation document](https://github.com/eunomia-bpf/ebpfos/blob/1ff94847b193cc041d465f037c4cf010a3d9702e/docs/evaluation.md) retains open research questions and no new BusyBox result.

## Root cause

Several independent scripts reused a success label across distinct subjects. The authoritative workload comparison was not reached by the old acceptance gate.

## Options and trade-offs

Proxy checks are fast diagnostics but misstate Linux execution. An exact application oracle in real KVM costs boot/run time and still supplies bounded evidence rather than general equivalence. Source admission, publication, workload execution and replacement must remain separately observed; that reporting does not alter stock verifier semantics or demonstrate product performance.

Pinning the semantic test mode protects the observed request-to-verdict mismatch with modest orchestration effort and real guest cost. Reasserting a locally written verdict in each outer runner adds maintenance without another independent observation; keeping the stage responsible for actual guest bytes/status avoids that duplication. Removing the outer check is safe only insofar as the stage still enforces the requested workload observation, which this source audit inspects but does not rerun. Reporting a completed launch or a successful stub as workload execution remains invalid. This changes neither Linux source effects nor stock verifier rules and demonstrates no performance improvement. [Wiring and correction](https://github.com/eunomia-bpf/ebpfos/commit/25347f50cf96905e9b701018b3a119ec8b516477), [Design Measurement](../design.md).

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require real runs and honest scope. General eBPF BusyBox boot remains open; the retired proxy gate is not evidence for it.

## Notice it early

Trace the actual success branch and its required guest output. Run negative controls where publication succeeds and the workload never starts.
