# A read/write counter omitted native seek, sync and release entries

Zero entries in a selected-method counter cannot establish absence of native implementation calls across the complete object protocol. An unconditional uncounted release remains native even if read and write are replaced.

## What happened

On 2026-10-01, f85cc0c8 found that the generated file route counted only native read/write and always called the original release. The tmpfs record required llseek/fsync/release routes and entry observations before a D_L=0 claim. Its Linux-mode control at `results/tmpfs-clean-kvm-20261001T092049Z/` measured two native iterations, not zero native dependence. Separately, 70074400 recorded sensitivity controls for native pipe, shmem and tty entry kprobes at `results/e3-dl-20261001T091539Z/`: pipe and tmpfs read/write each 1/1, tty write one, plus releases. Those controls did not execute a post-cutover zero-entry window. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Root cause

The operation set represented by the route counter was smaller than the dependency set in the claimed closure. This gap was explicitly diagnosed in the report; no actual zero-entry replacement result was published. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Options and trade-offs

Counting only hot read/write methods is inexpensive and useful for local engagement but cannot close the object lifetime. Extending probes to the actual method and teardown set improves historical diagnostic coverage with probe overhead and maintenance; it still misses arbitrary uninstrumented callees. Today’s full compiled dependency accounting is harder but matches P1/P9 and includes indirect targets and teardown. No count alone proves performance or verifier admission, and native D_L accounting is retired. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Decision and rule location

The report retained the counter gap and made no D_L=0 claim. [Design Measurement and Not part of the design](../../docs/design.md) uses own-body/closure-complete admission and excludes native-entry counters as the product metric. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).

## Notice it early

Compare the instrumented methods with every reachable operation, including close and deferred cleanup. Provoke each named probe once, then distinguish probe sensitivity, a measured zero and an unmeasured window. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [E3 probe sensitivity](https://github.com/eunomia-bpf/ebpfos/blob/70074400/experiments/e3-replace/STATUS.md).


## Whole installed set still needs explicit phase denominators,October17

The [342-link/339-evaluated WK readback](../history/wk-runs/wk-runtime-progress-20261015/linked342-readback.md) checks the exact retained manifest and borrowed actual image before joining EV observations. Fixed workload windows record147 entries/115 canonical BusyBox members;all phases record153/121. The three later RT arrivals have no observation credit. A host-reader assertion initially guessed the all-phase BusyBox count from the fixed-window count;another expected a compiled E9 even for restored native version0 bytes. Both stopped before publication and were corrected using the real phase/version fields,with failed readers retained. Version0 restoration matches original bytes;only compiled version1/2 records require a transfer to the dumped export. Removable observer losses total213 and make recorded call multiplicities lower bounds,not evidence of skipped source work. Keep installed names,evaluated subset,phase window and positive observations distinct even when image and all retained artifact records match.
