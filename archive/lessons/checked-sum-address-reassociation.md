# Clang split the checked array index before the memory access

A bound proved for a combined scalar index can stop helping the stock verifier if optimization forms the memory address from its unchecked parts. Equivalent arithmetic does not guarantee the same verifier-visible relation.

## What happened

On 2026-10-01, 3b4468e4 recorded the first clean tmpfs provider load failing a map bound check in `results/tmpfs-clean-kvm-20261001T091627Z/`: Clang split the checked index into two additions. The patch kept `(__u32)position + i` intact using `barrier_var(index)` after the capacity check in both read and write loops. The four-vCPU/1-GiB retry at `...T091727Z/` loaded the provider, imported seven bytes into a frozen 65,552-byte map and retained live file offset three. Its guest was `7.1.8-00118-g7cdde962e973-dirty`, GCC 13.3.0; the BPF object used Clang 18.1.3. This was a hand-written bounded provider load, not unmodified tmpfs compilation or provider execution. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [patch](https://github.com/eunomia-bpf/ebpfos/commit/3b4468e4).

## Checked address differences can be lost too

The [SHA-256 step prototype](../../experiments/proto/archive/loops/sha256-blocks-verified-steps/README.md)
retains a recurrence in `results/proto-sha256-blocks-20261014-01/`.
All 40 original/observed native calls pass, and the step receives independent
success, but its diagnostic schedule-zero helper rejects at
`math between map_value pointer and register with unbounded min value is not allowed`.
The checked `address - base` is bounded in R1; optimization builds the memory
operand using original R6 instead. No BPF entry executes in that attempt.
In `-02/`, a separate ordinary global helper checks the word index against
the actual storage extent and forms the stores from that checked index.
Both source zeroings retain their full 256-byte extent. The complete objects
admit with unchanged stock checks and budgets; 80 BPF comparisons match
all effects, saved-schedule bytes and independently checked SHA-256 digests.
This is private diagnostic storage, not a production memory-operation rule.

## Root cause

The recorded diagnosis is loss of the checked sum during address reassociation. Inference: the memory operand no longer carried the same scalar fact as the comparison. The source patch protects that relationship without changing the branch or array extent. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [patch](https://github.com/eunomia-bpf/ebpfos/commit/3b4468e4).

## Options and trade-offs

Keeping a checked scalar intact is a small compiler-shape change and retains the bounded fixture’s source behavior. Checking unrelated terms separately requires a sound proof of their joint arithmetic, including wraparound. Enlarging the map or imposing a new source cap does not recover the missing relation; changing verifier rules is excluded. A generic C++ repair for actual Linux IR must preserve its full input domain and ordering. Code quality may change when optimization is constrained; no runtime speed result was measured here. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [patch](https://github.com/eunomia-bpf/ebpfos/commit/3b4468e4).

## Decision and rule location

The historical provider used the checked-index barrier and unchanged guest verifier. Manual clean components were deleted by [74388c31](https://github.com/eunomia-bpf/ebpfos/commit/74388c31). Today [design P2–P4](../../docs/design.md) requires generic, source-faithful lowering and stock admission; this fixture supplies no reusable product exception. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [patch](https://github.com/eunomia-bpf/ebpfos/commit/3b4468e4).

## Notice it early

Inspect the emitted memory-address value alongside its dominating bound check. Include read/write paths, near-capacity positions and wrapping arithmetic; retain the rejected object when comparing a repair. [Whole tmpfs record](https://github.com/eunomia-bpf/ebpfos/blob/f85cc0c8/components/clean/tmpfs-file/README.md), [patch](https://github.com/eunomia-bpf/ebpfos/commit/3b4468e4).
