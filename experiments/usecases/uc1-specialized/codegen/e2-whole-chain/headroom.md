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

## The threshold that matters

The specialized elapsed time must fall by more than
`1 - 164.5/172.5 = 4.6377%` of its own time to cross this historical Native
denominator. The generic chain requires more than
`1 - 164.5/181.1 = 9.1662%`. These are arithmetic thresholds on this retained
cohort, not measurements of the current isolation configuration.

The four `pt_regs` windows are the stock x86 JIT's probe-load range tests.
Replacement itself does not require them. VERIFIED removes the probe mode
image-wide; the compiler/verifier labels must not supply a new code rewrite.
The earlier 2.7 ns estimate came from another workload and does not isolate
these probes on this pread path. Accordingly, subtracting it from the total
and assigning the remainder to spills does not establish a causal breakdown.

The earlier hypothetical subtraction was:

```
164.5 - 2.7 = 161.8 ns  ->  ratio 1.0312
```

That 3.1% and 4.9 ns remainder are conditional arithmetic, not measured
residual costs or lower bounds after probe removal.

The next actual body and paired workload comparisons must establish the
cost after each generic compiler/JIT change. The measured historical gap
alone does not determine how much any one mechanism can recover.

## What would actually cross

Given an 8.2 ns transform gain and a 7.6 ns total cost, a package that paid
less per call would cross. Two ways, both arithmetic rather than measured:

- a shorter inlined chain: the retained comparison counts 101 extra stack
  stores over 38 bodies, led by `iov_iter_zero` (+16) and `vfs_read` (+14);
  a stack store is not by itself an allocator-spill classification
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
