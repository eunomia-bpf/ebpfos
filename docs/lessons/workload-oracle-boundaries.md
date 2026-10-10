# An adapter or fixture failure was not an application result

A differential runner can fail because of packaging, permissions, parsing or the oracle itself. Agreement of two incomplete or wrong streams is not proof of correct Linux behavior.

## What happened

In the 2026-07-29 log, [233688d1](https://github.com/eunomia-bpf/ebpfos/commit/233688d1) repairs the Spindle workload oracle, [6fae06d0](https://github.com/eunomia-bpf/ebpfos/commit/6fae06d0) repairs the source-task pytest adapter, and [3e4e35ba](https://github.com/eunomia-bpf/ebpfos/commit/3e4e35ba) accounts for readdir buffer retries. [The phase record](../history/2026-06-to-09-phases.md) limits reviewed workflow claims. The later [differential README](../history/toolchain-before-end-state/difftest/README.md) compares complete byte streams; [M2 history](../history/2026-10-10-m2-busybox-set-rounds.md) records controls rejecting identical but incorrect states and a BusyBox executable-mode loss before source execution.

The native-route era supplies specific negative controls: [78f18d0b](https://github.com/eunomia-bpf/ebpfos/commit/78f18d0b), 2026-10-02, caught a dummy-net adapter losing the `set_mac` commit; [0dd1d230](https://github.com/eunomia-bpf/ebpfos/commit/0dd1d230), 2026-10-04, rejected a truncated expected BusyBox-output prefix in real KVM. The [differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) also says a block test falling back from absent `/dev/ram0` to a plain host file is diagnostic only. Each observation establishes the named control's scope; agreeing partial output or substituting a different device cannot establish the intended full source behavior. These checks catch observed oracle mistakes and add no component admission requirement.

The [2026-07-28 paired-semantics repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-oracle-accounting-repair.md) found related tests that did not prove equivalent operations/outcomes. The repaired runners shared 37 specific semantic contracts, matched O_CREAT|O_EXCL behavior and compared all nineteen lower/visible fields. Direct lower-path checks moved after policy detach so hidden deleted.txt was not mistaken for lower mutation. Development attempts also exposed a bad slurped-jq expression and a duplicated final row; the report’s preflight14 is a scoped modified-kernel observation.

The [June 30 filesystem reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-30-filesystem-workload-reproduction-report.md) already found AgentFS syscall checks failing in both native Linux and `agentfs run`: the same two of 22 permission checks failed, so they could not identify an AgentFS-specific gap. The [July 1 official extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-official-workload-reproduction-extension.md) retained that boundary while distinguishing genuinely executed negative pjdfstest results from setup failures. Raw: `results/reproduction/2026-07-01-official-workloads/agentfs-cli-linux-syscalls.log` and `agentfs-cli-test-run-syscalls.log`. Agreement on a shared failure neither establishes conformance nor isolates the candidate mechanism.

On 2026-10-03 [16cb0a35](https://github.com/eunomia-bpf/ebpfos/commit/16cb0a35) records that the guest console did not identify its adapter, so native-versus-native could satisfy a component claim; persisting the host verdict accompanied regenerated char/dummy/veth KVM comparisons. [d01fe9c9](https://github.com/eunomia-bpf/ebpfos/commit/d01fe9c9) separately caught driver checks proving only that inputs existed and a KVM script was invoked, without establishing the selected adapter or trace kind. [2f8cbf26](https://github.com/eunomia-bpf/ebpfos/commit/2f8cbf26) negative-tested a char provider that loaded but recorded a native fallback, and [c237b3de](https://github.com/eunomia-bpf/ebpfos/commit/c237b3de) stopped a later fallback batch escaping first-match parsing. [The differential STATUS](../history/toolchain-before-end-state/difftest/STATUS.md) retains the bounded three-seed source comparisons, including `results/omp-live-{char,dummy,veth}-20261004/` and their `-s99-`/`-s1234-` siblings; its later removal of per-run provenance bindings is explicit.

These repairs establish what the oracle actually compared and executed. A script-text check is inexpensive but cannot prove the selected compiled body ran; complete runtime observations and an independent native result cost fixture work and are stronger evidence. Today's all-eBPF design uses native Linux separately and does not restore route fallback counters or native stubs. Expected output equality still needs engagement with the actual compiled source and complete ordered effects; none of these controls establishes product speed or general source equivalence.

The earlier [July 27 preflight v1](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-preflight-v1.md) isolates the lower-preservation observation error: the active policy hid every deleted.txt component, so reading base/deleted.txt within its cgroup returned ENOENT even though all timing samples passed. That read tested whether the policy applied to the lower path, not whether the lower object had been modified. Exact-parent scoping and a same-named unscoped control addressed selection scope; moving preservation reads after detach observed the lower objects independently. [Preflight v2](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-agent-workspace-rq2-preflight-v2.md) confirmed those namei checks passed before its separate FUSE callback-count failure. Raw failures remain under `results/experiments/agent-workspace-rq2-preflight/20260727T-agent-workspace-rq2-preflight-v1/` and `...-v2/`.

## Root cause

Inference: setup success, parseable output or mutual equality was sometimes insufficient to establish the intended oracle’s behavior. The cited repairs are distinct failures, not one assumed root cause.

## Options and trade-offs

Comparing returns alone is cheap but misses partial writes and stream loss. Independent expected-state checks and complete ordered output cost fixture effort and catch observed oracle bugs. Native Linux run separately supplies the semantic baseline, while exact input and error scope preserve P4. Tests remain bounded evidence and cannot prove all source paths; timing belongs to a separate measurement.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) require real KVM and a separate native differential oracle.

## Notice it early

Check that each side executed the intended body and all observations are present. Include controls where both streams share the same error.

## Related lessons

[multivariate input sampling](multivariate-input-sampling.md), [guest output attribution](guest-output-attribution.md), [source less admissions](source-less-admissions.md), [performance attribution](performance-attribution.md).
