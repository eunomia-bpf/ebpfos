# Shared native BPF controls for the feature rung

## Question

Can the BPF rung reuse the existing functional controller and the preceding matching kernel capture, while retaining real program execution and unsafe-program rejection checks?

## Setup

The boot configuration already enables BPF for the build-time verifier and JIT. The matching cumulative isolation capture at `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched` therefore supplies this workload as well. This adds a functional workload, not a distinct kernel configuration or a second native build. Its Linux 7.1.8 retained source includes the repairs recorded in the preceding rung report; it is not a clean pinned source snapshot.

The existing `runtime/measure/native_subsystems.c` already implements map operations, scalar program loading and execution, JIT information, and program accesses to map values. Its new `bpf` selector runs those existing groups. The default full controller still exercises its other BPF groups. The focused kernel test now builds this same controller instead of carrying another implementation of a scalar BPF program. It preserves the original constant return value and uninitialized input-register rejection, alongside the shared controller's uninitialized return rejection and unsafe map-access checks.

The common userspace controller builds statically with strict warnings and installed public Linux headers. Using the raw kernel UAPI directory failed because the broader controller's futex header also requires kernel compiler headers. The strict build separately exposed an existing signed comparison in the Unix descriptor-transfer workload; the comparison now uses its actual iovec length. The failed compiler diagnostics remain under `results/rung5-bpf/focused-unit-*.log`.

The host unit denies the BPF syscall at a test-only link boundary and checks that the controller preserves the syscall failure. It simulates no verifier and makes no kernel execution claim. The guest test builds the ordinary controller, runs real kernel map/program operations and Unix descriptor transfer, and saves the upstream verifier logs. Repeated separate native KVM boots run the full preceding BusyBox, virtio, network, filesystem and isolation workloads before the BPF workload. Stable workload output and stderr are retained separately from verifier diagnostic logs.

The first full-prefix native comparison exposed nondeterministic BusyBox `Terminated` diagnostics when waiting for deliberately stopped network servers. The older saved reference also contained those diagnostics, so comparing the repaired run against it correctly failed. Those raw attempts remain in `results/rung5-bpf/native-control-kvm` and `native-control-fixed-kvm`. Every network-rung workload now redirects only its expected server-reaping diagnostics at the `wait` command. Actual server and workload stderr remain separate and compared. The corrected workload is rerun on separate native boots instead of normalizing the saved output.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Shared-controller strict build and host syscall-error unit | Pass | `results/rung5-bpf/focused-unit-preserved.log` |
| Focused shared BPF and Unix descriptor KVM test | Pass | `results/rung5-bpf/shared-controls-final-kvm` |
| Real scalar and map-backed program execution | Pass; returned values and map effects checked, JIT code present | `results/rung5-bpf/native-paired-kvm` |
| Unsafe program controls | Upstream verifier rejects uninitialized input/return and unsafe map access | `results/rung5-bpf/native-paired-kvm/*/native-bpf-*.log.gz` |
| Network cleanup on earlier corrected and matching network captures | Both streams agree in native KVM | `results/rung5-bpf/network-cleanup-paired-kvm` |
| Inherited native workloads | Both streams match on separate boots of the preceding matching native image | `results/rung5-bpf/native-paired-kvm/comparison.csv` |

## Limits

This is a native functional input control. It does not establish AOT rung 5 execution or complete BPF API behavior. The BPF-enabled configuration is the preceding isolation configuration, so no distinct configuration result or causal coverage delta is claimed. Additional perf and map-variant groups remain in the existing full controller; they are outside this deterministic boot comparison.

The complete source compilation and build-time verification for the matching capture remain with MEASURE. Its isolation input and resulting bodies can be reused for this identical configuration. Ordered AOT boot comparisons still start with the complete rung 1 image, which remains pending. No measurement command or duplicate compilation pipeline was added.

## Conclusion

The feature workload uses one shared BPF implementation and the already BPF-enabled matching native capture. Real KVM controls preserve program execution, map effects, JIT emission, verifier failures and the preceding native workload behavior. Full AOT boot comparisons remain open.
