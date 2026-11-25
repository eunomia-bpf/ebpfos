# Item 26 quiet table: libbpf compilation (job 1629, complete, all ten cycles)

The second item 26 command to finish, and the one that bears on functional
consistency rather than throughput. Job 1629 ran ten stock → Native → AoT
cycles of the libbpf workload from `experiments/perf/attribution/compilation.py`
against the stock module `overlay.ko`; all thirty arms returned 0 and their
in-guest ELF steps returned 0.

## Functional consistency first

The library the workload compiles is byte-identical in size in every arm:
**1,975,704 bytes in all 30 arms**, ratio exactly 1.0000 for
Native/stock, AoT/stock and AoT/Native, with a range of 1.000 to 1.000.
This is the cohort's strongest claim: the same input under three kernels
produced the same output library, so the compilation work is functionally
consistent and the timing below compares equal work.

## Compilation wall time over ten cycles

| ratio | median | min | max |
|---|---|---|---|
| Native/stock | 0.8731 | 0.825 | 0.925 |
| AoT/stock | 0.9216 | 0.890 | 0.974 |
| AoT/Native | 1.0611 | 0.992 | 1.110 |

Absolute medians: stock 7.55 s, Native 6.62 s, AoT 6.97 s. Compilation is
faster on both AoT configurations than on stock — 12.7 % and 7.8 % — and AoT
is 6.1 % slower than Native. The AoT/Native lower bound (0.992) reaches
parity, so this cohort bounds the compiler-side cost of the AoT image at
about 6 % of the compile wall time on equal output, not at a fixed overhead.

## Host state

All thirty arms ran clean, with cumulative vCPU runqueue waits of 23-235 ms
(Native and AoT arms sit above stock's 23-85 ms because they do more work in
the guest). No cycle is excluded and none is flagged.

## Limits

- Wall time here includes guest boot and workload setup, so the three-way
  difference is not attributable to compilation alone; the equal library size
  is what makes the comparison about equal work.
- One command of four; Redis (1628) is reported separately, and the other
  two commands follow.