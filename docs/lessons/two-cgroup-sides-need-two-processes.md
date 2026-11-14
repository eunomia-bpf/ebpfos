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

Use a child **process**, not a subshell. `$$` is the parent shell's pid in a
subshell, in every shell involved here, so the subshell form below does NOT fix
anything (measured 2026-11-14 on the host):

```sh
sh -c '( echo "$$" )'          # parent pid
bash -c '( echo "$$" )'        # parent pid
busybox sh -c '( echo "$$" )'  # parent pid
```

dash and busybox ash have no `BASHPID`; bash does, and it is the only one of the
three that can name a subshell's pid. A child shell is a real process, so:

```sh
join_and_read() {
  side=$1; trace=$2
  busybox sh -c 'echo $$ > /sys/fs/cgroup/$1/cgroup.procs; \
                 exec ./probe "$2"' sh "$side" "$trace" &
}
```

`exec` matters: it replaces the shell with the probe while keeping the pid, so
the probe runs inside the cgroup the shell just joined. Without `exec` the pid
that joined is the shell's and the probe is a separate child with its own.

## How to check it without trusting the script

Have the work print the kernel's own answer. A written pid, an existing
directory and a silent write all looked like success twice (jobs 936, 937: the
directories existed, the writes returned 0, and `/proc/self/cgroup` still said
`0::/`). Read back `/proc/self/cgroup` from inside the process doing the work,
and fail the run when the two sides name the same scope. Anything weaker than
that let a cgroup-against-itself comparison look like a negative result.
