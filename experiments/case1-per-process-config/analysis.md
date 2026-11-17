# Case study 1: per-process kernel configuration

## Question

Can a configuration Linux holds machine-wide be bound to one process, while
every other process keeps the machine's own value at unchanged throughput and
latency? And in debugging, can only the inspected process pay the check's
cost, with the error caught without a restart?

The plan, arms and preconditions are in [plan.md](plan.md). This file records
what was measured.

## Setup

- Tree `edit-loop-native`, rung 04-isolation, Linux 7.1.8, four guest vCPUs
  and 4 GiB guest memory, KVM on a shared host.
- Knob: `init_on_alloc` (`include/linux/mm.h`, a static key), read on the
  allocation path. The body is `prep_new_page` and the inline chain it
  reaches (`mm/page_alloc.c`), generated from the tree's own
  `inputs/linked-ir.preopt.bc`.
- Bodies: `generic` keeps the image's own value; `specialized` states
  `init_on_alloc`'s value as a constant (`--constant-global`), so the
  configuration is compiled into that one body. Neither body adds a check to
  the call path: the choice is which body the target address holds.
- Binding: `image-link --process-tree <pid>` publishes a kernel rule; the
  kernel evaluates it per call (`kernel/ebpfos/kernel_rule.c`
  `ebpfos_rule_resolve`) and the selected tree's call takes the other body.
- Workload: one static binary, two workers. Each allocates, dirties, frees,
  reallocates, and records whether the allocator handed the page back zeroed.
  The value reported therefore comes from the body the process ran, not from
  the workload.

## Arms

| Arm | Image value | Rule | What it is |
|---|---|---|---|
| `machine-off` | 0 | none | Linux today, the machine value off |
| `machine-on` | 1 | none | Linux today, the machine value on |
| `process-on` | 0 | `--process-tree` | the case: selected process on, peer at the machine value |
| `process-on-cgroup` | 0 | `--cgroup` | the same for a container owner |

## Results

Recorded in [claim.csv](claim.csv) and [arms.csv](arms.csv) when the runs
finish. The reading:

- **selected** must report the bound value's allocation result;
- **peer** must report the machine value's result in the same boot, which is
  the case's "the others keep their own" clause read from one table;
- the peer's ns/op against `machine-off` is the throughput clause, reported
  with its spread over boots, never as a single point.

## Limits

- The configuration promise is externally maintained: a process that changes
  the setting mid-window is outside the case.
- A worker outside the rule's tree is the peer; descendants are inside it.
- KVM on a shared host, so host exposure stays visible.
- `init_on_free` is a separate knob and does not change here.

## Status

Codegen and the first boots are in progress; this section states exactly what
has run.