# DNS fast path: Native baseline check (2026-12-01)

Question: are the DNS fast-path speedups (cohorts 3248 Unbound 11.58x, 3283 BIND 13.97x) real, or does the Native baseline run far below what Native can do? Answer: the Native baselines of 3248/3283 were far below Native capacity, and at a saturated client the component arm is slower than Native in 10 of 10 pairs.

## What the old cohorts and the example did

Same guest everywhere: 4 vCPUs, 2048 MiB, host CPUs 0-3, DNSperf inside the guest, loopback TCP 5353, one A record, Unbound 4 threads (BIND 4 workers), same component package.

| | cohorts 3248 / 3283 | example run.py (job 3297) |
|---|---|---|
| DNSperf | `-m tcp -T 4 -c 4 -q 4 -l 30` | same options |
| connections / outstanding | 4 connections, 1 outstanding each | same |
| concurrent load in the guest | wrk `-t4 -c32` against a peer nginx (about 35,000 req/s) for the whole window | none |
| Native result | 592-1064 q/s (Unbound), 365-883 (BIND) | 7,795.79 q/s |
| Native + component | 7,934-9,471 (Unbound), 8,193-10,478 (BIND) | 4,665.06 q/s (0.60x) |

The cohort driver is `experiments/usecases/uc1-specialized/nginx-http-20261128/guest-run.py` (`run_dnsperf`, `service_measure`), started by `tools/eval/workloads/nginx.py`. `service_measure` ran DNSperf and the peer wrk in two threads at once; the example has no peer.

## Why the old Native baselines are low

Per-pair records of 3248 pair 0 control: 30,173 queries in 30.0 s, mean latency 0.221 ms, 4 connections. In-flight time was 30,173 x 0.221 ms = 6.7 s of 120 connection-seconds, so each connection was idle 94 percent of the window. The server was not the limit: the client threads were. The four host vCPUs ran 27.0-28.1 s of 30.1 s (nearly full) with the peer nginx workers and wrk threads (4 + 4 threads) and DNSperf (8 threads) and Unbound (4 threads) all on 4 vCPUs. With only 4 queries in flight, any CFS wait of the client or server thread idles the connection; DNSperf reports only the short send-to-answer latency, so the stall is invisible in its latency line. The component arm answers inside the client's own send path (no Unbound wakeup), so it suffers less from the starvation. The ratio therefore compared a starved Native path with a less starved fast path.

Without the peer (example) Native reached 7,795.79 q/s with the same 4-in-flight client, still client-paced (mean latency 0.116 ms, 4 outstanding gives a ceiling of about 34,000 q/s). Both arms were client-paced there, and the component came out slower (0.60x).

## Host dry run of client concurrency (Native Unbound on the 16-CPU host, port 15353, 5 s each, shared host, load 3-7)

| DNSperf options | q/s | lost | mean latency (ms) | client CPU user+sys (s) |
|---|---:|---:|---:|---:|
| -T4 -c4 -q4 | 28,128 | 0 | 0.091 | 1.13+6.42 |
| -T4 -c16 -q16 | 75,174 | 0 | 0.127 | 1.51+10.51 |
| -T4 -c64 -q64 | 39,551 | 13 | 1.213 | 5.79+21.28 (ran 10 s) |
| -T4 -c256 -q256 | 237 | 8 | 840.9 | 7.84+23.56 (ran 8.9 s) |
| -T8 -c64 -q64 | 158,476 | 24 | 0.191 | 2.59+19.71 |
| -T4 -c64 -q256 | 104,217 | 44 | 1.080 | 3.48+21.38 |
| -T4 -c4 -q4 (repeat) | 32,589 | 0 | 0.079 | 1.10+6.42 |

Native alone does 28,000+ q/s with the old client options. The old cohorts' 600-1,000 q/s was a guest CPU starvation artifact, not Native capacity. -q above -c would pipeline queries on one connection, which the component delegates permanently to the service, so the corrected protocol keeps one outstanding query per connection.

## Corrected protocol

`-m tcp -T 4 -c 16 -q 16 -O latency-histogram -l 30` (16 connections, one outstanding each, official histogram for p50/p99 for Unbound as well as BIND), the DNS window runs alone (no wrk neighbour; the idle peer nginx remains as a process), client CPU (`RUSAGE_CHILDREN` user and system seconds) and guest `/proc/stat` jiffies recorded per window. Code: commit 9bc9f700ed (`guest-run.py` `run_dnsperf`, `service_measure`; `nginx.py` histogram fields for Unbound). Host dry run: `--prepare-only` for both services and both arms returns 0 with `sh -n` ok; finite KVM preflight job 3300 (Unbound, 1 s window): 39,407 q/s, 2 of 39,413 lost, 0 mismatches. One cohort per service: Unbound job 3302, BIND job 3303, 5 alternating pairs, 30 s per arm, raw trees `raw/dns-baseline-20261201/cohort-unbound` and `cohort-bind`.

## Corrected cohorts, all numbers

Columns: DNSperf completed q/s, official histogram p50/p99 upper bound (ms), lost, client CPU user+system (s, DNSperf process over the window), host load1 max, host vCPU run-queue wait (s, summed over 4 vCPUs), fast-path share, connection attempts (16 is the minimum), guest idle jiffies of 4 vCPUs. Every query answered NOERROR; 0 integrity mismatches; 2/0 verified/trusted tiers loaded in candidates; no execution errors.

### Unbound, job 3302

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|control|22,020.53|0.155|0.687|0|2.2+28.6|5.65|226 ms|0|16|6,515|
|0|candidate|4,899.34|0.006|0.099|1|2.1+5.6|4.98|1,175 ms|1.000|29|13,150|
|1|candidate|19,413.44|0.019|0.391|2|3.4+22.6|6.21|1,095 ms|0.851|34|11,063|
|1|control|21,617.56|0.139|0.575|0|2.0+26.5|5.29|158 ms|0|16|6,900|
|2|control|21,705.20|0.147|0.655|0|2.0+27.2|4.61|96 ms|0|16|6,791|
|2|candidate|18,069.62|0.019|0.143|3|3.2+20.7|4.30|810 ms|0.9998|33|11,506|
|3|candidate|7,601.94|0.011|0.135|1|0.7+5.3|4.24|2,864 ms|0.998|31|11,212|
|3|control|10,013.24|0.203|4.607|0|1.3+16.3|6.17|27,783 ms|0|16|7,427|
|4|control|10,253.99|0.207|4.735|0|1.3+16.9|9.65|27,203 ms|0|16|7,284|
|4|candidate|3,352.25|0.006|0.163|2|0.4+2.1|10.85|8,356 ms|0.999|30|11,126|

Candidate/control per pair: 0.222, 0.898, 0.833, 0.759, 0.327; median 0.759 (old cohort 3248: median 11.58x).

### BIND, job 3303

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|control|8,462.99|0.239|4.991|0|1.4+13.3|11.12|34,615 ms|0|16|7,209|
|0|candidate|5,235.92|0.007|1.535|2|3.2+10.7|10.97|17,270 ms|0.9994|32|11,598|
|1|candidate|3,794.55|0.008|1.375|0|0.4+2.8|9.98|10,745 ms|1.000|16|10,980|
|1|control|8,395.94|0.207|4.351|0|1.2+11.8|10.81|33,039 ms|0|16|7,432|
|2|control|18,013.86|0.167|3.583|0|1.8+18.8|11.95|17,461 ms|0|16|6,653|
|2|candidate|9,190.12|0.012|0.123|2|2.4+10.9|10.83|4,332 ms|1.000|29|12,440|
|3|candidate|4,292.30|0.005|0.151|2|2.1+4.9|9.11|2,785 ms|0.995|29|13,131|
|3|control|26,083.45|0.163|0.815|0|2.5+27.0|6.99|269 ms|0|16|5,745|
|4|control|24,906.96|0.163|0.767|0|2.5+28.0|7.79|243 ms|0|16|5,642|
|4|candidate|9,324.97|0.012|0.119|0|0.9+6.8|8.18|1,018 ms|1.000|16|11,094|

Candidate/control per pair: 0.619, 0.452, 0.510, 0.165, 0.374; median 0.452 (old cohort 3283: median 13.97x).

## Old numbers (4 connections, peer wrk in the guest)

Unbound 3248 q/s control / candidate: 893.62 / 9,471.28; 764.62 / 8,850.58; 595.16 / 7,933.52; 591.43 / 8,883.39; 1,063.90 / 9,376.73 (median ratio 11.58). BIND 3283: 469.53 / 8,193.10; 364.66 / 8,511.98; 883.46 / 10,478.43; 725.11 / 9,060.03; 641.49 / 8,963.95 (median ratio 13.97). Trusted-tier cohorts (BIND 847.14 / 9,419.63, 11.1x; Unbound 8.0x) used the same client and neighbour. Example job 3297: Native 7,795.79, Native + component 4,665.06 (0.60x).

## Reading

- Native capacity: with 16 connections and no neighbour Native Unbound reaches 21,600-22,000 q/s and Native BIND up to 26,083 q/s when the host is quiet; in pairs with large host vCPU run-queue wait (17-35 s summed) Native fell to 8,400-10,300. The old 600-1,000 q/s was a starvation artifact of the 4-in-flight client beside wrk, not a property of Native.
- The component arm is below Native in 10 of 10 pairs at this client concurrency (Unbound 0.22-0.90x, BIND 0.17-0.62x). Its latency is far lower (p50 0.005-0.019 ms against 0.14-0.24 ms, p99 0.1-1.5 ms against 0.6-5.0 ms) and nearly every query is a fast-path hit (share 0.85-1.0; 0.851 in Unbound pair 1), but the guest is 70-85 percent idle (candidate idle jiffies 11,000-13,100 against 5,600-7,400 for control) and client CPU is 2-8 s against 14-28 s. Throughput is therefore set by waits that do not show up as CPU or per-query latency.
- Candidate-only faults seen in these windows: 1-3 lost queries (DNSperf timeout) in 8 of 10 arms with extra connection attempts (29-34 against 16; the same 16-connection client opened exactly 16 on every control), but also candidate windows with 0 lost and exactly 16 connections (BIND pairs 1 and 4: 3,794.55 and 9,324.97 q/s) that are still far below Native. So loss and reconnects do not alone explain the gap. Not root-caused here: the candidates are the consume-after-reply path (request skb consumed in the receive callback, reply sent in the same context); the task did not trace it. Named for follow-up: a stall between a fast-path reply and the client's next send (TCP accounting or ACK handling of the consumed request) and the connection resets/closes behind the extra attempts.
- Decision: the paper's DNS ratios (13.97x, 11.58x, 11.1x, 8.0x) compare a starved Native path with the fast path and should not be cited as speedups. The measurement that reflects each path's capacity is the saturated-client one in this note: Native is faster in throughput; the fast path is faster in latency. The example's 0.60x agrees in direction.
- Limits: shared host (load1 max 4.2-11.9), host vCPU wait differs by arm and pair, no quiet-host selection, no rerun; guest CPU jiffies are for the DNSperf window only; p50/p99 are official histogram upper bounds; the throughput gap is independent of host wait order (candidate lost in pairs with low wait too, e.g. Unbound pair 2: 0.096 s vs 0.810 s wait).
- Frozen: images, Native kernel and kernel c6426300d8 unchanged; the component package is the existing producer output of job 3076.
