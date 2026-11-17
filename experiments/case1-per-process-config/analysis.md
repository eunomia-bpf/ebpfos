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

28 boots, seven per arm, one boot per arm per round on the shared host
(kernel 7.1.8, four vCPUs, 4 GiB). `claim.csv` holds one row per boot and
`arms.csv` one row per arm; both are copies of what the run wrote under
`/workspaces/store/trees/edit-loop-native/raw/case1/20261117/`, where the
guests' own output stays (raw data is never deleted). Every arm's workers ran as uid 65534 (the
workload drops `CAP_SYS_RAWIO` itself), so `CAP_SYS_RAWIO` never let a peer
past the check.

| Arm | Machine value the boot reported | Peer `low_ok` (7 boots) | Selected `low_ok` (7 boots) | Peer ns/op median (IQR) | Selected ns/op median |
|---|---|---|---|---|---|
| `machine-off` | 4096 | 0,0,0,0,0,0,0 | 0,0,0,0,0,0,0 | 48.6 (45.0–67.6) | 69.0 |
| `machine-on` | 0 | 1,1,1,1,1,1,1 | 1,1,1,1,1,1,1 | 51.0 (45.4–78.3) | 65.9 |
| `process-on` | 4096 | 0,0,0,0,0,0,0 | **1,1,1,1,1,1,1** | 59.5 (47.0–67.7) | 46.8 |
| `process-on-cgroup` | 4096 | 0,0,0,0,0,0,0 | **1,1,1,1,1,1,1** | 59.9 (49.1–62.8) | 62.0 |

The case's two clauses, read from the table:

- **The selected process gets the bound value.** In `process-on` and
  `process-on-cgroup`, with the machine value at 4096 refusing a low mapping,
  the selected worker obtained page 0 in all seven boots of each arm
  (`low_errno` 0), while its peer in the *same* boot got `EPERM` in all
  seven. Nothing was changed machine-wide to make that happen: the boot's
  `/proc/sys/vm/mmap_min_addr` readback is 4096 in every one of those boots.
- **The machine-wide control behaves as the premise says.** Setting the
  machine value to 0 (`machine-on`) lets every process map low, which is the
  same answer the bound body gives one process. So the table separates "the
  value changed for everyone" from "the value changed for one process".

Throughput: the peer's median ranges 48.6–59.9 ns/op across arms, with
interquartile ranges 45.0–67.6 overlapping every arm's — the peer in the
bound arms is inside the machine arms' spread, which is what the case
promises its peers. The spread is wider than the difference between arms, so
this table supports "no measurable cost to the peer" and does not support any
ordering between arms. The selected worker's own numbers are not compared
across arms for the same reason.

## Publication receipts

In all 14 boots with a rule (`process-on` and `process-on-cgroup`, seven
each), `image-link`'s receipt records one entry, `cap_mmap_addr`, loaded at
tier `verified` (`loaded_programs {"verified": 1, "trusted": 0}`) through the
upstream verifier, with `load_error` 0 and `target_binding.error` 0, and
`publication {mechanism: kernel_rule, published: true, restored: true}`. The
rule was retired at the end of each boot (`restored_entries` 1), so no boot
left a bound body behind for the next.

## Limits

- The configuration promise is externally maintained: a process that changes
  the setting mid-window is outside the case.
- A worker outside the rule's tree is the peer; descendants are inside it.
- KVM on a shared host, so host exposure stays visible.
- `init_on_free` is a separate knob and does not change here.

## Status

The configuration claim is measured for both binding forms (process tree and
cgroup), 7 boots per arm over four arms, and the receipts are in the table
above. Still open, and stated as open rather than claimed: the `lockdep`
debug arm and the ROS 2 application integration, both specified in
[plan.md](plan.md).