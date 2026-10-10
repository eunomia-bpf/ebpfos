# A read/write counter omitted native seek, sync and release entries

Zero entries in a selected-method counter cannot establish absence of native implementation calls across the complete object protocol. An unconditional uncounted release remains native even if read and write are replaced.

## What happened

On 2026-10-01, f85cc0c8 found that the generated file route counted only native read/write and always called the original release. The tmpfs record required llseek/fsync/release routes and entry observations before a D_L=0 claim. Its Linux-mode control at `results/tmpfs-clean-kvm-20261001T092049Z/` measured two native iterations, not zero native dependence. Separately, 70074400 recorded sensitivity controls for native pipe, shmem and tty entry kprobes at `results/e3-dl-20261001T091539Z/`: pipe and tmpfs read/write each 1/1, tty write one, plus releases. Those controls did not execute a post-cutover zero-entry window. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Root cause

The operation set represented by the route counter was smaller than the dependency set in the claimed closure. This gap was explicitly diagnosed in the report; no actual zero-entry replacement result was published. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Options and trade-offs

Counting only hot read/write methods is inexpensive and useful for local engagement but cannot close the object lifetime. Extending probes to the actual method and teardown set improves historical diagnostic coverage with probe overhead and maintenance; it still misses arbitrary uninstrumented callees. Today’s full compiled dependency accounting is harder but matches P1/P9 and includes indirect targets and teardown. No count alone proves performance or verifier admission, and native D_L accounting is retired. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Decision and rule location

The report retained the counter gap and made no D_L=0 claim. [Design Measurement and Not part of the design](../design.md) uses own-body/closure-complete admission and excludes native-entry counters as the product metric. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Notice it early

Compare the instrumented methods with every reachable operation, including close and deferred cleanup. Provoke each named probe once, then distinguish probe sensitivity, a measured zero and an unmeasured window. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).
