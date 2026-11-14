# Two cgroup sides need two processes, not one pid written twice

Found 2026-11-14, writing the agent case study's guest script.

## The trap

The comparison needs two processes in two cgroups: one that received a published
version, one that kept the image's body. Written the obvious way, it does not
work:

```sh
read_trace() { echo $$ > /sys/fs/cgroup/$1/cgroup.procs; ...; }
read_trace switched &
read_trace sibling &
wait
```

`$$` in a POSIX shell is the pid of the **parent** shell, and it does not change
between function calls or in a background job. So both writes name the same
process, the second write moves that process out of the first cgroup, and the run
ends with **both** sides actually in `sibling`. A publication into `switched` then
has no process to affect, and the experiment reads as "the change did nothing" --
the most expensive kind of wrong answer, because it looks like a negative result.

## The fix

Run each side in a subshell, where `$$` is that subshell's own pid:

```sh
read_trace() {
  side=$1
  ( echo $$ > /sys/fs/cgroup/$side/cgroup.procs; ... reads ... )
}
```

The background job's `$!` is the subshell, and `$$` inside it names the reader
that will do the work. One process per side, each joined once.

## How to check it without trusting the script

Read back both sides after joining: `/sys/fs/cgroup/<side>/cgroup.procs` must
contain a different pid for each side, and neither may be the controller's pid.
If the two files show the same pid, the scope is a single process and every
comparison drawn from it is void.