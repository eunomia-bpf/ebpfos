# Placed JIT code that actually runs

The frozen-artifact work could place upstream JIT output and say whether it was
enterable. This runs it. The kernel copies a live, verified, JITed program's
image to a second address, rebinds the displacements the move changes, rebuilds
its fault fixups there, runs it from the copy, and puts it back
(`EBPFOS_IOC_JIT_PLACE`, `kernel/ebpfos/jit_place.c`).

```sh
tests/jit-placement-execution/run-kvm.sh <kernel-out> <new-result-dir>
```

The kernel needs `CONFIG_EBPFOS_JIT_PLACE` (and so `CONFIG_EBPFOS`) plus
`CONFIG_NET` for the baseline `BPF_PROG_TEST_RUN`. No native bytes are supplied
from userspace: the source is a program the kernel itself verified and JITed.

## What the probe asks

The worker program reads a word out of a `BPF_MAP_TYPE_ARENA`, calls
`bpf_ktime_get_ns`, writes a witness back into the arena, and returns a value
derived from what it read. That exercises every operand class the move has to
handle at once: the arena base in the prologue, the map immediate, the helper
displacement, the epilogue's return thunk, and the fault fixup for the load.

Then the same program is run from a second address, and a second program does
the same thing through an arena offset that is inside the 4 GiB window but was
never mapped.

## Measured

`results/jit-placement-execution-kvm-20260919`, real four-vCPU KVM:

```
baseline retval=16385 witness=4001
placed   source=ffffffffc01fb024 placed=ffffffffc01fb0d8 bytes=100
         relocations=4 exentries=2 retval=16385 witness=4001
wild     placed=ffffffffc01fb1a4 retval=1 witness=1 exentries=2
JIT_PLACE_PROBE_PASS
```

The placed run returns what the original returned and leaves the same effect in
the arena. The wild run faults at the placed address and lands in the **rebuilt**
fixup: the load yields 0, so the program returns 1 and writes 1, instead of
taking the machine down. That is the guarded-arena behaviour the successor needs,
demonstrated on the placed code rather than on the original.

## What it cost to get here

Running it found an omission no amount of table-reading had: with
`CONFIG_MITIGATION_RETHUNK` the epilogue returns through a jump to kernel text,
and moving that without rebinding lands in the middle of
`call_depth_return_thunk` — an `int3`, with the program's return value already
correct in RAX. The displacement is now recorded like any call's.

## For the full request

The relocation application, the fixup rebuild and the entry/return path are the
same ones a frozen artifact needs; what this ioctl still assumes is that the
source program is live in *this* kernel, so absolute operands need no rebinding
and the symbols are already resolved. Feeding it from a frozen artifact instead
means resolving each recorded symbol by name in the placing kernel and binding
the arena from the placing arena, which is exactly what
`tools/component-gen/upstream_jit_segment.py` already computes.
