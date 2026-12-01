# Retained full-configuration native workload control

The later matched Source-to-KVM A and full-manifest AOT/native B both pass on
Native50/AOT51; see [full-source/analysis.md](full-source/analysis.md). This report
retains the earlier native-only control and its original input scope.

## Question

Does the already captured current full project configuration boot the common BusyBox and virtio workloads and pass the shared BPF functional controls, without another kernel build?

## Setup

This control borrows MEASURE's existing `/workspaces/measure-inputs/staged-rungs/06-full` native Linux 7.1.8 capture. Its native image, object, optimized IR, non-LTO source modules and saved configuration remain in that canonical directory. IMAGE creates no second build or source compilation. The retained source is modified and predates the later dynamic native-callee storage repair; this image is not the newer minimal or isolation source cohort.

The current full project configuration is used unchanged. Its saved settings do not request the network, ext4/overlay or namespace features tested in the intermediate rungs. This control therefore runs the common BusyBox and read-only virtio device workloads plus the already BPF-enabled subsystem's real map/program operations. It does not relabel that saved configuration as a cumulative union or an all-enabled upstream kernel.

The existing guest and workload runner launch separate native boots with the same image. The shared static `native_subsystems.c` controller is the same prepared input used by the BPF rung. It checks map behavior, scalar and map-backed program execution, JIT code information, and unsafe-program rejection by the upstream verifier. The runner labels its second arm `aot`, but the saved `native-reference-control` mode and both image paths explicitly identify both arms as native.

## Results

| Check | Result | Raw output |
| --- | --- | --- |
| Shared controller strict build and syscall-error unit | Pass; reused unchanged from the preceding control | `results/rung5-bpf/focused-unit-preserved.log` |
| BusyBox and virtio native boot | Pass on the saved current full configuration | `results/rung6-full/native-paired-kvm` |
| BPF semantic and rejection checks | Pass through the actual upstream verifier and JIT | `results/rung6-full/native-paired-kvm/*/native-bpf-*.log.gz` |
| Separate native boot output | Workload stdout and stderr agree | `results/rung6-full/native-paired-kvm/comparison.csv` |

## Limits

This is a native workload control, not an AOT rung 6 link or boot. It proves neither execution of every compiled body nor complete BPF API behavior. MEASURE owns complete source compilation and build-time verification; SECTION owns full-configuration section placement. Neither workstream's active pipeline or input files were changed.

The source/image cohort remains the existing full-configuration capture. A future export requiring newer kernel repairs must use matching source/image inputs; a separately rebuilt tool guest can change private symbol identities. Ordered AOT boot comparisons still begin with the complete rung 1 image, which remains pending.

## Conclusion

The canonical full-configuration native image passes the common boot/device workloads and shared BPF controls with matching output streams. No additional kernel build, source compiler pipeline or measurement command was needed. Full AOT execution remains open.
