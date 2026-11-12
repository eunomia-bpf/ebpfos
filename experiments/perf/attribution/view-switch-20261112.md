# View-switch cost, and why it does not appear in a steady workload

Two measurements, on two different configurations, that together answer what a
view switch costs and what it costs per syscall once switched.

## What one switch costs

Rung 1's view experiment measured the same loop three ways
(`experiments/perf/2026-11-02-rung1/view-summary.csv`, 10,000 iterations each,
TSC-validated, `native` as the base):

| configuration | native | same view | view switch | switch / same |
|---|---:|---:|---:|---:|
| PTI on | 6.08 ns | 10.65 ns | **768.24 ns** | 72x |
| PTI off | 6.17 ns | 11.94 ns | **1,736.17 ns** | 145x |

So binding a view costs **0.77–1.74 µs**, and merely entering the same view
costs 4–6 ns over the native floor. A switch is two orders of magnitude more
expensive than a same-view entry, which is what makes per-task binding the
right design: the switch is paid once and the per-entry cost stays in
nanoseconds.

## What it costs per syscall once switched: nothing measurable

`task_rule_resolve` (`kernel/kernel/ebpfos/rule_tasks.c`) binds the task's
table and installs it in `current->ebpfos_task_rule`; every later entry reads
that pointer. Measured on the **isolation configuration** with the vCPU
sampler, the pread workload, 3,000 samples:

| | busy samples | ratio |
|---|---:|---:|
| Native | 487 | 167.0 µs per 64 KiB pread |
| compiled | 552 | 186.9 µs (1.119x) |

**`task_rule_resolve` does not appear in the compiled histogram at all** — not
one sample in 552 — because a 300-iteration single-process run binds once and
never re-binds. The fork sample earlier put it at 1.97 %, and that run forks:
each child is a new task, so each pays a bind. That is the correct reading of
both numbers rather than a contradiction.

The attribution of this pair: 21.0 % of compiled busy samples are in symbols
Native lacks (the `.__bpf_native_*` bodies), 8.86 % of Native's are in bodies
the image replaced.

## Limit

The switch figures are rung 1's, not re-run on the isolation image; they
measure the same kernel mechanism (`ebpfos_rule_bind_view`) and are reported
as that. Re-running them on 04-isolation is one job and is not done here. The
per-syscall statement is limited to what the sampler resolves: with 552 busy
samples a symbol below about 0.5 % is not separable, so "no measurable
per-syscall cost" means below that, not zero.
