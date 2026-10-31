# Cumulative cgroup and namespace native inputs

## Question

Does the isolation rung preserve the preceding features and provide working cgroups and namespaces, including IPC namespaces?

## Setup

The earlier supplied isolation image enables several namespace choices, but its saved configuration has neither System V IPC nor POSIX message queues. Kconfig requires an IPC implementation for `IPC_NS`. The actual earlier native KVM workload stops with `namespace unavailable: ipc` after its cgroup membership check. This is a native configuration failure, not a compiler or verifier verdict.

The shared `configs/aot-isolation.config` adds cgroups and mount/UTS/IPC/network/PID/user namespace support after the existing boot, network and filesystem fragments. It explicitly supplies System V IPC for the IPC namespace dependency. The existing real Kconfig test now checks the cumulative variants and retains the requested namespace choices.

The ordinary builder reuses IMAGE's sole KBuild directory and captures Linux 7.1.8 native image, object, optimized IR and non-LTO modules together under `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched`. The retained source includes the previously recorded repairs and published dynamic native-callee storage change; it is not a clean pinned source snapshot.

The existing BusyBox and guest/workload helpers run the inherited checks, then create a cgroup v2 child, move the caller into it and back, and remove it. The namespace workload checks separate mount, UTS, IPC, network, PID and user namespace identities. In the child it checks the mapped root user and initial PID, changes its hostname, brings up a private loopback interface, and mounts private tmpfs. After the child exits, the parent hostname, network interface and mount view remain unchanged. No host namespace or cgroup is changed.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Earlier native isolation workload | Fails because IPC namespace is unavailable | `results/rung4-isolation/before-kvm/00-native/isolation.stderr.gz` |
| Cumulative Kconfig units | Pass, including the IPC implementation dependency and preceding features | `results/rung4-isolation/focused-unit.log` |
| Matching native/source capture | Complete | `results/rung4-isolation/native-capture.log` |
| Fresh native cgroup and namespace checks | Pass; parent state is preserved | `results/rung4-isolation/native-control-kvm` |
| Inherited native BusyBox/virtio/network/filesystem checks | Both output streams match the preceding native reference | `results/rung4-isolation/native-control-kvm/comparison.csv` |

## Limits

This is native input preparation, not AOT rung 4 execution. The namespace checks cover the listed operations, not every namespace API or resource controller. The native reference for inherited workloads comes from the preceding configuration. The eventual AOT comparison must use this new capture's own native image.

MEASURE owns complete source compilation and build-time verification through the supplied recipe. AOT boot comparisons remain ordered from rung 1; its complete compiled source image is still pending. Earlier native snapshots and raw failures remain separate. Saved native/source inputs and the generated SDK survive retirement of superseded working link products.

## Conclusion

The missing IPC dependency prevented the older input from providing the requested namespace. The common isolation fragment fixes the configuration, and the matching native/source capture passes cgroup, namespace and inherited workload controls. It is ready for complete compilation and verification through MEASURE.
