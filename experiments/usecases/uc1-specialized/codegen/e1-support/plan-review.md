# Independent plan review

Fresh read-only reviewer e1_support_review admits this as the runnable, fairly paired stock-to-support-native component of E1. AOT and frame conclusions remain pending. The reviewer found one factual label defect: file-stat invokes pathname newfstatat(AT_FDCWD), not descriptor fstat. The existing frozen executable disassembly also shows syscall number262. Corrected prose/config labels; no workload or oracle change.

Retain shared-host spread and describe each gap as combined support-build overhead, without attributing it to individual subsystems. No new check is needed. The final setup explicitly mounts tmpfs on /tmp before creating workload files, since block-input staging otherwise uses a ramfs root.

Preflight1 setup failure: the retained virtio-console workflow fails its first existing hvc0 presence assertion because these matched minimal E1/E4 kernels do not configure VIRTIO_CONSOLE. All eight CPU/process/file controls returned0 on stock. Do not relax that assertion or modify the kernels to make this unrelated driver control pass. Exclude the unavailable virtio workflow and its unused fixture from both arms; retain the unchanged process/file probes and BusyBox/lmbench applications. The failed prefix is not timing evidence. Repeat the complete two-arm preflight at preflight-02. The frame experiment keeps its own unchanged virtio control.
