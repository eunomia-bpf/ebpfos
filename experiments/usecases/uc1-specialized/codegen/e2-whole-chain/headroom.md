# How far the chain is from 1.0, in nanoseconds per call

## The arithmetic

Pinned medians, 1,048,576 calls per execution:

| | ms | ns per call |
|---|---:|---:|
| Matched stock | 164.5 | 156.9 |
| Specialized | 172.5 | 164.5 |
| Generic (chain without the substitution) | 181.1 | 172.7 |

So the transform is worth 8.2 ns per call and the specialized chain still
pays 7.6 ns more than stock, 4.9%.

## The bound that matters

Two costs are attributed, and only one of them is removable by changing how
the scope is used:

- The four `pt_regs` window checks, 2.7 ns per call, are what makes the entry
  replaceable at all (`cost-analysis.md`).
- Register spilling and the rest of the body growth account for the other
  4.9 ns (`spills.md`).

If the windows cost nothing:

```
164.5 - 2.7 = 161.8 ns  ->  ratio 1.0312
```

Still 3.1% above stock, and 4.9 ns per call would have to come out of the
inlined body.

That matters for how E2's result should be read. It is not that the entry
overhead alone sinks the chain; removing all of it would not reach 1.0 either.
The chain needs the body itself to get 3% cheaper against x86-64 code that is
already compiled from the same source at the same level.

## What would actually cross

Given an 8.2 ns transform gain and a 7.6 ns total cost, a package that paid
less per call would cross. Two ways, both arithmetic rather than measured:

- a shorter inlined chain: the chain's own spills are 101 over 38 bodies, and
  the two largest are `iov_iter_zero` (+16) and `vfs_read` (+14)
  ([chain-spills.md](chain-spills.md));
- fewer calls through the replaced path per unit of work, which this workload
  cannot show because every operation is one `pread`.

Neither has a second package behind it here, so this note bounds the problem
rather than opening a new experiment.

## Evidence

`TREE/raw/specialization/measure/{pin,pin2}-20261110/measure.csv` (the three
medians), `cost-analysis.md` (2.7 ns), `spills.md` (the spill counts). The
arithmetic is exact division by the workload's fixed call count; no new
measurement was run.
