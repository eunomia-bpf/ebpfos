# Cumulative cgroup and namespace native inputs

## Question

Does the isolation rung preserve the preceding features and provide working cgroups and namespaces, including IPC namespaces?

## Setup

The earlier supplied isolation image enables several namespace choices, but its saved configuration has neither System V IPC nor POSIX message queues. Kconfig requires an IPC implementation for `IPC_NS`. The actual earlier native KVM workload stops with `namespace unavailable: ipc` after its cgroup membership check. This is a native configuration failure, not a compiler or verifier verdict.

The shared `configs/aot-isolation.config` adds cgroups and mount/UTS/IPC/network/PID/user namespace support after the existing boot, network and filesystem fragments. It explicitly supplies System V IPC for the IPC namespace dependency. The existing real Kconfig test now checks the cumulative variants and retains the requested namespace choices.

The ordinary builder reuses IMAGE's sole KBuild directory and captures Linux 7.1.8 native image, object, optimized IR and non-LTO modules together under `/workspaces/IMAGE-inputs/04-isolation-dynamic-matched`. The retained source includes the previously recorded repairs and published dynamic native-callee storage change; it is not a clean pinned source snapshot.

The existing BusyBox and guest/workload helpers run the inherited checks, then create a cgroup v2 child, move the caller into it and back, and remove it. The namespace workload checks separate mount, UTS, IPC, network, PID and user namespace identities. In the child it checks the mapped root user and initial PID, changes its hostname, brings up a private loopback interface, and mounts private tmpfs. After the child exits, the parent hostname, network interface and mount view remain unchanged. No host namespace or cgroup is changed.

On 2026-11-03, the original Native37 image was booted again in KVM with the current rung 4 workload configuration, 2 GiB guest memory and the retained read-only block/filesystem images. The existing workload runner captured the console stream. This diagnostic supplied an empty AOT arm map to run only the native oracle; that use exposes the collector limitation recorded below.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Earlier native isolation workload | Fails because IPC namespace is unavailable | `results/rung4-isolation/before-kvm/00-native/isolation.stderr.gz` |
| Cumulative Kconfig units | Pass, including the IPC implementation dependency and preceding features | `results/rung4-isolation/focused-unit.log` |
| Matching native/source capture | Complete | `results/rung4-isolation/native-capture.log` |
| Fresh native cgroup and namespace checks | Pass; parent state is preserved | `results/rung4-isolation/native-control-kvm` |
| Inherited native BusyBox/virtio/network/filesystem checks | Both output streams match the preceding native reference | `results/rung4-isolation/native-control-kvm/comparison.csv` |
| Current Native37 BusyBox, block, network, filesystem and isolation workloads | Guest launch and every named workload return zero; stderr is empty | `results/rung4-isolation/full-source/native-oracle-kvm/00-native` |
| Current Native37 console stream | Equals `EBPFOS-VIRTIO-CONSOLE` | `results/rung4-isolation/full-source/native-oracle-kvm/00-native-chardev-rungconsole.bytes` |
| Native-only host collection | Fails after guest completion: the comparison CSV writer assumes a comparison arm | `results/rung4-isolation/full-source/native-oracle.log` |

## Limits

This is native input preparation, not AOT rung 4 execution. The namespace checks cover the listed operations, not every namespace API or resource controller. The native reference for inherited workloads comes from the preceding configuration. The eventual AOT comparison must use this new capture's own native image.

IMAGE now owns rung 4 complete source compilation, build-time verification and AOT comparison. The detached journal-keyed Source run is active; A and B remain pending. Earlier native snapshots and raw failures remain separate. Saved native/source inputs and the generated SDK survive retirement of superseded working link products. The latest native guest results do not establish AOT execution or equivalence. The native-only collector returned an error despite successful guest workloads; its raw host error is retained alongside the guest receipts. The normal B comparison will supply both native and AOT arms.

## Conclusion

The missing IPC dependency prevented the older input from providing the requested namespace. The common isolation fragment fixes the configuration, and the matching native/source capture passes cgroup, namespace and inherited workload controls. The current native guest also passes the intended rung 4 workloads and console check. Complete compiled-body loading and AOT/native comparison remain unfinished.
