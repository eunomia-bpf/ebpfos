# Whole-rung runtime inputs and descriptor reservation

## Question

Can the existing runtime transaction consume the configured rung's complete compiled input set, retain its program descriptors on a minimal kernel without sysctl, and preserve the Native workload's devices and outputs?

## Setup

The input is IMAGE's completed configured minimal Source compilation and packaging, using the shared UNITS extraction and content cache. The complete supplied `image.tsv` is passed to the existing `image-link` loader through `tools.eval image-workloads`; no fixture object replaces that plan. The first execution uses its matching retained native kernel. Normal verification runs first and actual rejections remain attached to trusted retries. The existing Native-retention option applies only to an actual missing JIT image.

The refreshed native-only image is Linux 7.1.8+ #7, built with Clang/LLVM/LLD 18.1.3. It enables the existing entry-link interface and reliable ORC stack walking without function tracing or entry padding. It includes the concurrent linker-header draft retained in the raw setup; this workstream does not claim an isolated kernel revision. The actual Native workload compares BusyBox, virtio-console bytes and the original readonly block data against the earlier matching Native arm. A separate resource control includes the shared loader implementation, reads the actual production plan, calls real kernel resource APIs, and opens the plan's descriptor demand. That control does not load BPF programs.

The sole workstream Kbuild directory remains `/workspaces/link-inputs/build`; its scratch backing is on node storage. Matching native artifacts are retained separately. The attempted refreshed Source compilation used `/workspaces/UNITS-inputs/compiler`, the existing shared cache and `build/source-units`. It was interrupted for node memory, with completed unit results preserved; it has no completed compilation manifest. The current shared rung input is the matching Native49 candidate under `/workspaces/VERIFIER-inputs/rung1-current`. Its existing UNITS Source job is reused rather than duplicated.

## Results

| Check | Result |
|---|---|
| Original full initramfs staging | Stopped while buffering the complete uncompressed archive in host memory. No linked guest execution is claimed. |
| Streaming full initramfs | Archive construction completes; QEMU rejects the compressed image at its existing initrd loader size limit. |
| Original block-input transport beside a workload disk | Native checksum fails because QEMU instantiates the explicit input device before the implicit workload drive. |
| Shared block-input ordering repair | Native BusyBox, console and original block checks pass. The complete input archive reaches the guest and actual compiled programs enter normal-verifier/trusted-JIT loading. |
| Complete runtime transaction | Stops with `Too many open files` while duplicating retained program descriptors. Publication and the selected workload do not run; no restoration success is claimed. |
| Focused host controls | Pass. Original drive options and escaped commas are preserved, default transport is unchanged, loading-policy conflicts still reject, and descriptor reservation follows the actual plan when the sysctl file is absent. |
| Refreshed minimal native build | First fails because a task-view record used a tracing-only instruction-size constant. Deriving that width from the existing native encoder fixes the build with tracing disabled. |
| Refreshed Native KVM | Pass. Existing workload outputs match the Native oracle, and the real descriptor-reservation control accommodates the actual production plan. |
| Complete-input retry with the repaired loader | Interrupted to release priority A/B capacity. The controller lost terminal status during the turn interruption; the exit status and admission outcome are unknown. Surviving serial output and launch scripts remain retained. |
| Refreshed Source attempt | Interrupted explicitly for memory. Successful unit-cache results remain, but the incomplete split is not a compiler refusal or a completed rung. |

Raw commands, errors and terminal statuses are linked by `config.json` and `results.csv`. Failed attempts remain retained.

## Changes

The shared guest helper streams cpio into gzip rather than collecting the complete uncompressed archive. The existing workload runner can select its existing block-input transport. That transport now makes all original implicit virtio drives explicit after the original explicit devices, then appends the input disk. This preserves the workload's original drive ordering without a new guest filesystem or device-specific workload rewrite.

The shared runtime loader previously raised its soft file limit to the existing hard limit and optionally read `/proc/sys/fs/nr_open`. The minimal kernel does not expose that sysctl path. It now reserves one retained descriptor per planned entry while retaining the original process headroom for each object's loading. The kernel still decides whether the requested resource limit can be granted; failures are not reclassified as compiler or verifier rejections. The workload child restores its original limits before exec.

The minimal profile explicitly enables the existing entry-link and stack-walk support. Task-view records use the actual native encoder width instead of assuming that a function-tracing macro is available. No NOP reservation, new entry instruction, ordinary call-path check or owner handoff is added.

## Limits

This completes the input-ordering and descriptor-reservation repairs, not priority (A). The completed full runtime attempt stopped before all bodies were retained and before entry replacement. The resource control proves real descriptor allocation for the supplied plan, not BPF admission or execution. The refreshed Source attempt did not complete. A later full retained-input retry also has no terminal verdict and does not establish complete BPF descriptor retention. The active shared Native49 compilation is the next input; its complete runtime load, publication, Native output comparison and every-entry restoration still need to run. Boot-only source lifetimes and actual binding failures must remain visible when that transaction reaches publication. No kernel coverage or performance measurement was run.

An initial Source restart chose Kbuild's `source` symlink as its output path. That run was interrupted, its own generated files were moved out of the kernel checkout, and the producer restarted in `source-units` with the successful shared-cache entries preserved. No interrupted command is recorded as a compilation or native-tier decision.

## Conclusion

The existing runtime path can stage the full supplied input without changing the Native workload's disks. Minimal-kernel descriptor reservation now derives from the transaction and succeeds in a real guest without sysctl. Complete rung runtime replacement remains unfinished. The next transaction will reuse the shared matching Native49 preparation after priority A/B inputs and capacity are available. No additional smoke guest or duplicate Source job is queued. The pending runtime command is retained without an execution claim; its bundle path must name the actual shared preparation directory.
