# DNS fast path: connection-visibility change and its cohorts (2026-12-01)

Starting point: jobs 3302 (Unbound) and 3303 (BIND) of `dns-baseline-20261201.md`: candidate/control median 0.759 (Unbound) and 0.452 (BIND); candidate arms with 29-34 connection attempts (16 is the minimum), 1-3 lost queries in 8 of 10 candidate arms, guest idle jiffies 11,063-13,150 (Unbound) and 10,980-13,131 (BIND).

## Diagnostic runs (kernel, images and package of 3302/3303; 16 connections, one query in flight each)

Code: commit 7a1c57e6aa (`--trace poll|reset`: tracefs events from the client start, `traceoff` trigger at the first DNSperf receiver poll() returning 0, or at the first TCP reset or retransmission; `--batch`: DNSperf SCHED_BATCH, off in every row below except job 3362). Host dry run `--prepare-only` returned 0 before the jobs.

| Job | Service | Arm | Window | q/s | Lost | Conn. attempts | Fast share | Guest idle jiffies | Option |
|---|---|---|---:|---:|---:|---:|---:|---:|---|
| 3360 | Unbound | candidate | 20 s | 3,774 | 0 | 16 | 1.000 | 7,469 | `--trace poll` |
| 3361 | Unbound | control | 20 s | 14,622 | 0 | 16 | 0 | 4,683 | `--trace poll` |
| 3362 | Unbound | candidate | 20 s | 196,992 | 2 | 21 | 1.000 | 1,251 | `--trace reset --batch` (TCP OutRsts 1, EstabResets 1, TCPLossProbes 1) |
| 3364 | BIND | candidate | 40 s | 10,403 | 0 | 32 | 0.716 | 13,466 | `--trace reset` (OutRsts 1) |

Per-query timeline in the candidate arm (job 3360 trace, sender thread perf-send-0003, one sendto of a 34-byte query, timestamps in seconds): sendto enter 21.558737, query transmitted on lo 21.558741, server-socket receive probe 21.558743, reply (116 bytes on the wire) transmitted 21.558746, client-socket receive probe 21.558748, sendto exit 21.558750. The reply is in the client's receive queue before sendto returns; the sender then runs a timed futex wait (21.558772), the receiver thread perf-recv-0003 is woken on the same vCPU (21.558772), its poll returns 21.558779 and its recvfrom calls run 21.558781-21.558787. All DNSperf threads in that trace ran on vCPU 2. In the same trace perf-recv-0001 entered a 100 ms poll at 21.458735 and it returned 0 at 21.558914; perf-send-0001 had entered a timed futex wait at 21.458733.

Connection events (job 3362 trace): server-side close (ESTABLISHED to FIN_WAIT1, issued by threads unbound-93 and unbound-94) of the connections to client ports 53891 and 33727 at 13.344436 s and 13.363728 s, 0.300 s after each connection's accept; 2,147 and 1,577 queries had been answered inside the kernel on them, the last 48.7 ms and 0.1 ms before the close. The client opened a new connection (port 43335) at 13.344707. Job 3364 trace: 16 server-side closes, issued by threads isc-net-0000..0003 between 46.966 and 46.969 s, on connections with 1,930-5,243 kernel-answered queries each, the last query 0.8-52.6 ms before the close; the trace stopped at the first retransmission (FIN_WAIT1, 46.973199).

## Change

Commit 35c955f349 (`receive.h`, `state.h`, the handover is compiled for the DNS-over-TCP build; production +42/-4 lines): one query per 50 ms per connection (measured on the TCP microsecond clock `tp->tcp_mstamp`) is not answered in the kernel but left in the receive queue and the service is woken; the service answers it and restarts its own idle timers. After such a handover the component answers in the kernel again once the service has written (`write_seq` moved) and the next request is alone in the queue; any other state permanently delegates the connection as before. `rc_ready` keeps the callback when the service is inside a call on a handed-over connection. Package build: job 3365 (`prepare.py --protocol dns-tcp`), package `raw/dns-perf-20261201/component/package`.

## Correctness checks (candidate arm, package of job 3365)

| Job | Service | Window | q/s | Sent | Lost | Mismatches | Conn. attempts | Fast share | Reply bytes before/after window vs service's own | Tiers verified/trusted/native | Loaded programs verified/trusted |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 3366 | Unbound | 30 s | 19,433 | 583,252 | 0 | 0 | 18 | 0.6795 | equal / equal | 2/0/0 | 0/2 |
| 3367 | BIND | 40 s | 23,852 | 955,072 | 0 | 0 | 16 | 0.6049 | equal / equal | 2/0/0 | 0/2 |
| 3368 | Unbound | 20 s | 22,900 | 458,706 | 0 | 0 | 16 | 0.8876 | equal / equal | 2/0/0 | 0/2 |

Job 3368 ran with `--trace reset`; no reset or retransmission occurred (tracing still on at the end). In its last 3 s the trace shows 63,997 replies transmitted from the DNSperf sender threads' context (kernel-answered) and 4,457 from Unbound threads, per connection 9 to 601 Unbound-context replies of 2,227 to 5,620. The tiers of jobs 3302 and 3303 candidates were 2/0/0 with loaded programs 0/2, the same as here.

## Cohorts with the changed component

Protocol as jobs 3302/3303: `nginx.py --server <service> --cohort` (`-m tcp -T 4 -c 16 -q 16 -O latency-histogram -l 30`, 5 alternating pairs, DNS service alone in its window, DNSperf without `--batch`), code of commits 7a1c57e6aa and 35c955f349, package of job 3365, raw trees `raw/dns-perf-20261201/cohort-unbound` and `cohort-bind`. Columns as in `dns-baseline-20261201.md`. Every query answered NOERROR; 0 integrity mismatches; candidate tiers 2/0/0, loaded programs 0/2, 2 linked entries, 0 refused.

### Unbound, job 3369

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|candidate|14,062.04|0.043|2.495|0|1.7+15.8|7.45|11,361 ms|0.8158|16|9,463|
|0|control|11,326.19|0.243|3.135|0|1.6+19.7|6.75|18,411 ms|0|16|8,072|
|1|candidate|17,635.59|0.043|2.015|0|2.1+21.2|7.19|9,112 ms|0.8117|16|9,054|
|1|control|14,315.48|0.187|2.879|0|1.7+21.8|9.33|13,197 ms|0|16|7,569|
|2|candidate|14,412.43|0.059|1.471|0|1.9+19.0|11.89|11,879 ms|0.7535|16|9,168|
|2|control|13,244.47|0.171|2.239|0|1.5+19.2|10.59|13,994 ms|0|16|8,101|
|3|candidate|14,732.63|0.048|1.343|0|1.7+17.6|9.41|10,448 ms|0.761|16|9,378|
|3|control|12,840.37|0.183|2.367|0|1.3+18.4|8.45|12,921 ms|0|16|8,162|
|4|candidate|16,683.42|0.065|1.599|0|2.0+22.2|7.70|13,047 ms|0.6831|16|8,956|
|4|control|13,124.68|0.195|1.983|0|1.5+20.5|7.30|14,193 ms|0|16|8,034|

Candidate/control per pair: 1.242, 1.232, 1.088, 1.147, 1.271; median 1.232 (job 3302: 0.759). Median q/s candidate 14,732.63, control 13,124.68.

### BIND, job 3370

| Pair | Arm | q/s | p50 | p99 | Lost | Client CPU | Load1 | vCPU wait | Fast share | Conn. | Idle jiffies |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|
|0|candidate|14,272.83|0.020|1.247|0|1.7+13.3|6.88|9,470 ms|0.832|16|9,962|
|0|control|14,319.69|0.207|2.879|0|1.7+19.8|7.58|16,269 ms|0|16|7,127|
|1|candidate|15,686.60|0.055|2.623|0|2.2+17.9|9.33|16,625 ms|0.7094|16|8,850|
|1|control|11,883.93|0.227|3.199|0|1.7+18.0|9.46|18,083 ms|0|16|7,741|
|2|candidate|16,839.90|0.089|2.239|0|2.0+21.3|9.91|12,643 ms|0.5898|16|8,187|
|2|control|13,791.73|0.211|3.007|0|1.9+19.7|11.89|15,621 ms|0|16|7,331|
|3|candidate|15,356.15|0.091|2.751|0|2.0+21.1|8.45|16,403 ms|0.6247|16|8,427|
|3|control|10,954.13|0.223|2.623|0|1.6+17.2|7.37|17,532 ms|0|16|7,872|
|4|candidate|28,055.20|0.062|0.559|0|2.6+29.8|8.61|426 ms|0.6436|16|7,585|
|4|control|11,590.38|0.251|3.135|0|1.8+17.4|7.70|16,294 ms|0|16|7,612|

Candidate/control per pair: 0.997, 1.320, 1.221, 1.402, 2.421; median 1.320 (job 3303: 0.452). Median q/s candidate 15,686.60, control 11,883.93.

Not changed by this commit and recorded in the diagnostic runs above: DNSperf receiver 100 ms poll timeouts and timed futex waits of the sender threads (job 3360 trace), DNSperf threads on one vCPU (job 3360 trace).
