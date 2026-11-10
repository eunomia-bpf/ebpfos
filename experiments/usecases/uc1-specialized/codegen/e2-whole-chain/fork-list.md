# The fork list checks out, and it is a call list, not an inline chain

After the read chain's membership error (`chain-members.md`), the fork list
was the other hand-written one. It is accurate, and it is a different kind of
list.

## Checked from the machine code

`copy_process` calls 67 sites and 60 distinct functions in Native, 66 and 59 in
the compiled image. All thirteen other names in the fork list are among them,
in both images:

```
dup_task_struct copy_mm copy_files copy_fs copy_sighand copy_namespaces
copy_creds copy_thread sched_fork cgroup_can_fork pidfd_prepare alloc_pid
copy_signal
```

So the list is not a guess. But it is also not an inline chain in the sense the
read chain is: `copy_process` keeps about sixty out-calls, of which these
thirteen are the ones this directory measures. The read chain by contrast is a
198-function inlined set inside one replaced entry.

That difference matters for how the two spill figures should be read. The read
chain's 101 stores are the whole inlined mass. The fork numbers cover
thirteen callees plus `copy_process` itself: a sample of the fork path, not
all of it.

## What follows

- Nothing in the fork attribution changes: those fourteen bodies do grow, the
  gain is concentrated in `copy_process` (+33 stores), `cgroup_can_fork` (+13)
  and `copy_thread` (+6), and the address-formation evidence (53 RIP-relative
  operands to 0) is about those bodies.
- The fork figure should be described as "these fourteen functions", not as
  "the fork chain", since the path has about sixty out-calls.
- A complete fork measurement would need a reachability record the way the read
  chain has one. There is no fork package here, but one is generatable:
  [fork-scope.md](fork-scope.md) records that `copy_process` is callable and
  `__x64_sys_fork` is an entry root, and what such a package costs to build.

## Evidence

`TREE/inputs/{native,aot}.vmlinux`: `copy_process` disassembled and its call
targets collected; the fork name list from `stackuse.py`.
