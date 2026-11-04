# CTest knew test names before their executables existed

CTest registration can describe tests that were never built or were invoked from the wrong build directory. Missing-executable or not-run output is a workflow failure, not an executed semantic verdict.

## What happened

The July 1 [official workload extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-official-workload-reproduction-extension.md) records the first DeltaFS CTest attempt before test binaries existed and from the wrong directory, producing `Not Run`. Building `pdl-build-tests` and running from the correct libdeltafs subdirectory produced ten passing tests. Raw: `results/reproduction/2026-07-01-official-workloads/deltafs-ctest-libdeltafs.log` and `deltafs-ctest-libdeltafs-after-build.log`. Distributed generators and server/shell failures remained separately unclosed.

## Root cause

Test registration, executable build and invocation directory were separate steps. The report directly records their mismatch.

## Options and trade-offs

Building the required target and invoking its actual test directory costs routine host effort and supplies real bounded coverage. Treating registered names or a generic runner status as executed tests loses evidence. Broad rediscovery can reduce manual omissions but still requires available binaries and correct environment. None supplies Linux-equivalence proof, stock admission or KVM execution by itself.

## Decision and rule location

The historical rerun repaired setup and retained the original not-run log. [AGENTS.md Execution evidence](../../AGENTS.md) owns actual executed claims; [design Measurement](../../docs/design.md) separates host diagnostics from KVM evidence.

## Notice it early

Read the count of tests executed and inspect `Not Run` or missing-executable entries. Confirm the test target was built and the runner uses the intended build directory before interpreting pass/fail.
