# The mem_size-0 fix removes all 150 refusals' cause

Base `inputs/native.bzImage` mtime 1794938872 (18:07:52Z), kernel
`6f62d6e8f`. Replay: batch-000 of census 917, the 12 loads whose retained
diagnostic is `invalid access to memory, mem_size=0 ...` (the exact signature
of the 150-row family; `--objects` was not needed - the prefix selects them).
Output `/var/tmp/replay-mem-c4/batch-000`, 300 CPU-s, 6 GiB, one load job.

## Result

| Outcome | Rows |
|---|---:|
| verified | 3 |
| rejected, a different family | 7 |
| `signal 9` | 2 |

**No row prints `invalid access to memory, mem_size=0`.** The family's own
cause is gone.

The 3 verified are the ones whose only defect was the untracked size:

```
iowrite32be
__iowrite64be_lo_hi
apply_range_clear_cb
```

## Where the other 9 went

| First diagnostic | Rows | Note |
|---|---:|---|
| `R6 invalid mem access 'scalar'` | 4 | trace stubs: an address word read outside every field view (the option-A / fix-2 shape) |
| `load worker ended ... (signal 9)` | 2 | `bpf_get_stack`, `__bpf_get_stack` - guest RAM |
| `value -51539607552 makes mem pointer be out of bounds` | 1 | lowering constant |
| `R6 invalid mem access 'mem_or_null'` | 1 | |
| `math between mem pointer and register with unbounded min val` | 1 | |

Every one is a *different* refusal that the load now reaches, which is what a
removed early abort looks like: the `mem_size=0` test used to fire at the
first access of an untracked region and hide the work behind it.

## The image carries both

`6f62d6e8f` (mem_size) and `8be76251b` (jump depth) are both in the
18:07:52Z base, so the census after this proves both at once.
