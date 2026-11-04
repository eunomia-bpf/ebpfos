# A byte-count route omitted the regular file’s position and append state

A method adapter carrying only byte counts cannot implement regular-file I/O whose behavior also depends on the open-file position, append flag and shared inode size. Matching method names and types does not supply those state relationships.

## What happened

On 2026-10-01, f85cc0c8 documented that E3’s route sent and returned only eight-byte counts, did not update `kiocb->ki_pos`, and handled only read_iter/write_iter. The clean tmpfs provider instead required requested length, position and file flags, returned the new position, and selected append position under the per-handle lock. The route also needed coherent VFS inode size and seek/sync/release coverage. `results/tmpfs-clean-20261001/ebpfos_fops_route_generated.h` confirmed method IDs 1/2, but not the missing context. The later Linux-mode run `results/tmpfs-clean-kvm-20261001T092049Z/` read seven bytes and appended one through native code; component-mode I/O and replacement remained unexecuted. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [ABI/counter report commit](https://github.com/eunomia-bpf/ebpfos/commit/f85cc0c8).

## Root cause

The route reused a pipe-oriented count contract for a stateful regular file. Inference: agreement on the operations table obscured disagreement on the actual per-call state and metadata effects. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [ABI/counter report commit](https://github.com/eunomia-bpf/ebpfos/commit/f85cc0c8).

## Options and trade-offs

Guessing a global position is cheap but changes independent open-file descriptions and append behavior. Carrying actual per-call state and applying returned position/size costs adapter and synchronization work; it can test the old route but still leaves native services and a bounded manual file model. Compiling the real VFS/tmpfs closure costs more and preserves source semantics under today’s in-place typed data design. Stock admission cannot prove that omitted file state is coherent, and no performance result follows from a Linux-mode control. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [ABI/counter report commit](https://github.com/eunomia-bpf/ebpfos/commit/f85cc0c8).

## Decision and rule location

The record specified the missing ABI and claimed no component-mode result. [74388c31](https://github.com/eunomia-bpf/ebpfos/commit/74388c31) removed the manual component; [today’s design](../../docs/design.md) compiles actual Linux operations and keeps source object state in one memory. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [ABI/counter report commit](https://github.com/eunomia-bpf/ebpfos/commit/f85cc0c8).

## Notice it early

Test two independent opens, shared open-file descriptions, seek followed by read, append under concurrency, and stat after writes. Follow every source state read and write across the actual call boundary. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [ABI/counter report commit](https://github.com/eunomia-bpf/ebpfos/commit/f85cc0c8).


## Shared OFD flags during a pending inverse, October18

The [RT file-flag counterexample](../../experiments/rt-live/file-flags-analysis.md)
relaxes the preceding inverse's caller-supplied stable-flags premise: a peer
sets O_APPEND after capture. In actual native KVM the old helper returns0 and
claims16KiB restored,but pwrite appends and grows the file16→32KiB. Three
negative-control checks fail. The generic snapshot inverse now rechecks that
shared OFD flag before each cold restoration attempt; two real peer-induced
refusals preserve a12KiB partial inverse,then clearing the flag allows retry.
Three final native/observed/probe-free KVM boots pass3,944 child+12 supervisor
checks each,with26→16→0 graph retirement. The API contract lives in
[file_snapshot.h](../../experiments/rt-live/file_snapshot.h): callers still
serialize flag writers with an individual restore and preserve its completed
byte prefix. A cold flag check does not make concurrent flag/write races
atomic or prove general shared-state compatibility. Ordinary component-call
objects/image remain unchanged;new latency is unmeasured.
