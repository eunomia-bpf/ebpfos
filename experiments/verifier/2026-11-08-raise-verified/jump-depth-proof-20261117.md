# The jump-depth fix removes the refusal; the survivors need a bigger guest

Base: `inputs/native.bzImage` 5,014,528 B, mtime 1794938872 (18:07:52Z),
kernel `6f62d6e8f` (carries `8be76251b`'s 1<<22 bound and the mem_size fix).
Replay: batch-004 of census 917 selected by its 12 jump-depth rows,
`replay_batch --batches batch-004 --memory-mib 6144 --load-jobs 1
--load-cpu-seconds 600`, output `/var/tmp/replay-jump-c1/batch-004`.

## Result

12/12 rows loaded. **No row prints `The sequence of ... jumps is too
complex`** - the refusal that named all 12 in census 917 is gone.

| Outcome | Rows | Detail |
|---|---:|---|
| verified | 1 | `bpf_prog_has_kfunc_call`, 30 insns processed |
| rejected on a different family | 1 | `bpf_jit_get_kop_payload`, `R1 is ptr_bpf_kfunc_desc_tab invalid negative access: off=-12` |
| `load worker ended during this load (signal 9)` | 10 | guest RAM |

`oom_events: 20` for the run; 426 s wall at 6 GiB.

## Reading

The bound was a pure cliff: the old bound aborted the walk, so the recorded
depth was always exactly 1,048,577. With the bound raised, the walk
continues and completes for one function, and for the rest runs until the
**guest** runs out of memory - the component is genuinely ~4x deeper than the
old ceiling and its state per level is what fills the guest.

So the 111-row family becomes two: 1 verified + 1 moved to another family
here, and a `signal 9` subset that is the same defect the 556-row signal-9
family has - the census guest is too small for a deep component. Both need
one change, a larger census guest (8-10 GiB), not another verifier rule.

`/var/tmp/replay-jump-c1` is scratch and regenerable; the numbers above are
the record.
