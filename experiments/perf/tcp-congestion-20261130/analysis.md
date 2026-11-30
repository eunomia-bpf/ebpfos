# Whole CUBIC implementation per service socket

Question: can the complete upstream CUBIC implementation serve nginx's
sockets while Redis keeps the image version under live traffic and actual
netem? Compare throughput and p99 for both services against image phases.

The candidate is upstream v6.12 net/ipv4/tcp_cubic.c, compiled as one
component with all six algorithm callbacks and their private helper bodies.
The generic tcp_reno_undo_cwnd dependency is unchanged. The private bictcp
struct text is identical to the frozen image. The only API adaptation ports
the older two-argument TX_START event callback to the frozen one-argument
cwnd_event_tx_start entry, with matching ops/BTF names; no new hook or
runtime guard is added. Older HyStart round-detection source and writes
remain the candidate's implementation. v7.2-rc1 and v7.1 have identical
CUBIC source to the image; v6.19/v7.0 mainly differ at this callback API,
whereas v6.12 also contains the earlier HyStart round logic.

Planned workload: the existing live nginx and Redis services, one-MiB HTTP
responses and 64-KiB Redis values, 30-second image/upstream/restored windows.
Actual netem at 20 ms delay, 25 Mbit/s and 0.1% loss makes bulk transfers
exercise congestion control; the same path and parameters serve every
window. The peer Redis sockets keep the image implementation. Every rate,
p99, error, scope observation and publication/restoration result is reported.
No direction of gain is assumed and no unchanged replay is requested.

Resource dependency: frozen guest CONFIG_NET_SCHED is unset. Workspace
unshare -n /usr/sbin/tc qdisc show returns Operation not permitted. A
coordinator-provided isolated host netem path is required before the actual
guest cohort. Source/component preparation continues independently; no
shared host interface is changed and no guest/network configuration is
silently substituted. No TCP guest has run yet.
