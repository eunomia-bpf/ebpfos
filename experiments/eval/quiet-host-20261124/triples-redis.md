# Item 26 quiet table: Redis (job 1628, complete, cycles 2-9 usable)

Fourth command of the item 26 chain to finish. Job 1628 ran ten
stock → Native → AoT cycles and returned `Success`; two of its cycles coin-
cided with a neighbour guest and are reported separately.

## Result, over the eight clean cycles (2-9)

Medians of eight paired ratios:

| metric | ratio | median | min | max |
|---|---|---|---|---|
| redis.set (req/s, higher is better) | Native/stock | 1.0305 | 0.9611 | 1.0828 |
| | AoT/stock | 0.9374 | 0.8922 | 1.0069 |
| | AoT/Native | 0.9250 | 0.8808 | 0.9299 |
| redis.get (req/s, higher is better) | Native/stock | 0.9370 | 0.9093 | 0.9658 |
| | AoT/stock | 0.8595 | 0.8353 | 0.8817 |
| | AoT/Native | 0.9149 | 0.9063 | 0.9372 |
| redis.set.p99 (ms, lower is better) | Native/stock | 0.8715 | 0.1814 | 0.9421 |
| | AoT/stock | 0.8992 | 0.1744 | 1.0069 |
| | AoT/Native | 1.0271 | 0.9614 | 1.0646 |
| redis.get.p99 (ms, lower is better) | Native/stock | 0.9602 | 0.9049 | 1.0000 |
| | AoT/stock | 0.9857 | 0.9084 | 1.0119 |
| | AoT/Native | 1.0227 | 0.9726 | 1.0518 |

Zero request-error pairs in every arm.

Directions: stock serves 3.0 % more SET and 6.7 % more GET per second than
Native (1/1.0305 and 1/0.9370), and Native serves 8.1 % more SET and 9.3 %
more GET than AoT (1/0.9250 and 1/0.9149). Unlike nginx and PostgreSQL, none
of these gaps is large: Redis is the workload least sensitive to the
subsystems where the kernels differ most.

## The two contaminated cycles, and why they are excluded

`triples.py` joins every arm with its own `contention.json` (`redis-hosts.csv`).

| cycle | stock load/wait ms | native | aot | note |
|---|---|---|---|---|
| 0 | 9.76 / **1,053,355** | 10.15 / **1,183,369** | 10.25 / **1,198,929** | neighbour guest |
| 1 | 11.89 / **611,660** | 10.27 / 6,042 | 9.84 / 5,431 | neighbour in stock arm only |
| 2-9 | 5.0-7.6 / 4,669-5,227 | 5.0-7.6 / 4,882-5,132 | 5.2-6.8 / 5,447-5,519 | clean |

USECASE job 1638 (its own kvm guest) ran 05:06:30-05:40:26 and shared the
kvm group's two slots, so cycle 0's three arms and cycle 1's stock arm were
starved: 543-607 s windows with 611-1,199 s of cumulative vCPU wait, against
63-75 s and 4.7-5.5 s once it ended. Their absolute rates show it: cycle 0
`redis.set` 3,699-4,199 against 27,725-31,958 in the clean cycles.

A Redis arm is legitimately about 70 s because it issues one million SET and
one million GET with `redis-benchmark`, where nginx runs a 30 s timer, so the
window length alone does not identify contamination here; the wait column
does. `redis-hosts.csv` keeps every arm's values.

If all ten pairs are used instead, the medians barely move for GET
(0.9370 → same) but the SET maxima inflate to 6.96/7.27 because cycle 0
divides two starved rates, which is why the eight-cycle read is the reported
one.

## Against the published Redis rows

The paper's Redis rows come from job 1952: ten alternating Native/AoT pairs
on a shared host, no stock arm. Comparable figures:

| | 1952 (shared host) | this cohort, eight clean cycles |
|---|---|---|
| redis.get throughput (AoT/Native cost) | 1.0135 | 1.0930 = 1/0.9149 |
| redis.get p99 (AoT/Native) | 0.9498 | 1.0227 |
| redis.set throughput | 1.0671 | 1.0811 = 1/0.9250 |
| redis.set p99 | 1.2194 | 1.0271 |

GET throughput cost is about 7.8 % larger here; SET p99 cost about 15.8 % smaller.
1952's own per-pair spreads are wide (GET throughput 0.492-1.111), so these
are consistency comparisons, not precision claims. The published rows stand.

## Limits

- Two of ten cycles excluded for measured neighbour contention, both kept raw.
- No stock arm exists in 1952, so only the Native/AoT direction is comparable.
- One command of four; the libbpf compilation (1629) follows.
- No ratio here isolates a compiler or verifier cost; the configuration table
  in [analysis.md](analysis.md) lists what differs between the kernels.