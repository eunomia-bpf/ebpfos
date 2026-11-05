# E1: matched stock versus support-native control

Question from docs/paper/experiments.md: what does our support code cost against stock Linux? This is the stock-to-native component of E1, while the same-input frame exports continue. The AOT-to-native component remains pending and will not be inferred from this control.

Role: supporting measurement for the required stock baseline. Existing frame-native controls use Os/GUESS, so cannot attribute support cost against O2 stock. E4 now supplies matched ordinary O2/full-LTO kernels with the same minimal configuration and storage support. Reuse those images without another build. Stock v7.1.8 is unmodified; support is the normally built EBPFOS/PTVIEW kernel. The complete ordinary configuration difference is already recorded in ../../e4-policy/kernel-config.diff. Source/build versions and image identities remain in E4 raw build records and each guest command receipt.

Run five alternating stock/support boot pairs, rotating workload order, on one shared host. The existing image_workloads module names the stock arm native and the support arm support-native; neither executes an AOT image. Identical files, four vCPUs, two GiB guest RAM, host CPU, pti=off, TSC before/after, console and immutable virtio block input are used. No policy is attached. Null-call proxy is raw getpid, not a zero-work syscall. The frozen low-level-e1 executable already implements one-million-call getpid, 1024 raw forks measured from the parent's pre-fork timestamp to the child's post-first-getpid timestamp, and one-million hot descriptor reads/writes and pathname newfstatat operations. The getpid probe uses its existing single-vCPU affinity selection; fork includes scheduling and clock reads. Read/write are 64-byte operations on a shmem temporary file and retain the probe's existing checks inside the measured window. Functional output columns are compared independently of elapsed time. No new check is added to any compiler, verifier or runtime path.

The existing BusyBox process pipeline, virtio workflow and lmbench fork/exec controls are included unchanged. Their BusyBox time outputs and lmbench results retain their own definitions; they are not reduced to one weighted score. No tracing is used during timing.

Primary comparison: per-cycle support/stock elapsed ratios, with medians and min/max across five boots; retain individual rows, paired reversals and workload or device-output failures. For raw syscall/file probes report ns/op. For application controls report whole-job wall/system time and lmbench latency separately. Stock wins or a null result bounds the support overhead; support wins on this noisy host is an observation, not an AOT or specialization gain. This control cannot rank the support subsystems' individual costs or establish final quiet-host magnitudes.

Preflight: run the same configuration once with cycles=1 through the existing runner, then execute all five pairs. A failed setup is retained and repaired in this same module; affected comparisons restart. The existing probe and output oracle are unchanged.

Commands, after committing code/config:

    python3 -m tools.eval.whole_image.image_workloads --config experiments/usecases/uc1-specialized/codegen/e1-support/preflight.json --out results/uc1-specialized/codegen/e1-support/preflight
    python3 -m tools.eval.whole_image.image_workloads --config experiments/usecases/uc1-specialized/codegen/e1-support/config.json --out results/uc1-specialized/codegen/e1-support/main

The analysis, compact CSV and independent result review must explicitly leave the complete three-kernel E1 and five frame boot pairs unfinished until their actual AOT images run. The frame export's previous batch timeout is not a product timing result and does not change these workload definitions.
