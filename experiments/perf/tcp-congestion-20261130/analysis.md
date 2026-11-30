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
Requested netem is 20 ms delay, 25 Mbit/s and 0.1% loss on the
actual guest TCP packet path; the same path and parameters serve every
window. The peer Redis sockets keep the image implementation. Every rate,
p99, error, scope observation and publication/restoration result is reported.
No direction of gain is assumed and no unchanged replay is requested.

Resource dependency: frozen guest CONFIG_NET_SCHED is unset. Workspace
unshare -n /usr/sbin/tc qdisc show returns Operation not permitted. A
coordinator-provided isolated host netem path is required before the actual
guest cohort. Source/component preparation continues independently; no
shared host interface is changed and no guest/network configuration is
silently substituted. No TCP guest has run yet.

## Prepared component and workload (2026-11-30)

Producer job2973, trial1796046238854209292, ran from
13:43:59.440766193 to13:44:12.840999555 UTC:13.400233362 seconds,
exit0. The existing producer emitted6/6 requested callbacks. Projected
source applies without fuzz; image_build=false, guest=false and
publication=false in preparation.json. Native entry ABI and original field
facts remain enabled. No kernel or image was rebuilt.

| Callback | Packaged object | Bytes |
|---|---|---:|
| cubictcp_init | object-0.o | 11376 |
| cubictcp_cwnd_event_tx_start | object-1.o | 23856 |
| cubictcp_cong_avoid | object-2.o | 55296 |
| cubictcp_recalc_ssthresh | object-3.o | 24008 |
| cubictcp_state | object-4.o | 10832 |
| cubictcp_acked | object-5.o | 29480 |

Total object bytes154848. readelf undefined symbols contain only shared
configuration/data (hystart settings, initial_ssthresh, jiffies_64,
cube_factor, cube_rtt_scale, tcp_friendliness, beta_scale, beta and
fast_convergence) and generic tcp_slow_start/tcp_cong_avoid_ai. No private
CUBIC algorithm body is imported from the image. This host inspection is
not a verifier verdict or evidence of executed socket selection.

The existing tools.eval.workloads.network runner accepts this config and
uses one nginx process tree in nginx-selected, Redis in the default scope,
and the existing --cgroup/--objects publication path. Eight continuing
HTTP clients and four Redis SET plus four GET clients retain connection
identity/data checks. GET responses exercise guest outbound TCP too;
64 read keys per reader bound setup data to16 MiB. Redis SET values include
the existing sequence prefix in addition to the65536-byte payload. Both
NICs' HTTP flows reach the same scoped nginx service.

The first30 seconds after clients start form the image window. The next
30-second measurement begins at the host-received live notification;
release follows that measurement without an additional hold in this mode.
The restored window lasts approximately30 seconds after the host-received
rollback event. All raw request timestamps remain retained, including
transition traffic and late completions. congestion-windows.csv reports
nginx, combined Redis, and separate SET/GET rates/p99, using request issue
time and the actual denominator. Connection errors are explicitly lifetime
counts rather than invented per-window attribution. Serial receipt times
are not exact kernel switch instants. Ordering/cache/contention effects
remain part of this single boot. Publication receipts and cgroup membership
alone will not establish executed per-socket selection.

Host dry runs of the unchanged-default and bulk/scoped launch scripts pass
busybox sh -n (8598/8791 bytes). Bulk payload, one nginx cgroup, --objects,
and immediate post-measurement release are present in the generated script.
A reducer check produces12 rows, retains a34-second response issued inside
the candidate window, counts both Redis operations and uses30-second rate
denominators. These are host diagnostics:0 TCP guest runs,0 throughput or
p99 measurements. Raw preparation and dry scripts are under
/workspaces/store/trees/edit-loop-native/raw/tcp-cubic-v6.12-20261130/.

The remaining resource dependency is actual packet-path netem. QEMU's
current usernet forwarding terminates TCP; shaping only host-forwarded
loopback connections does not establish20 ms on guest TCP acknowledgements.
The coordinator must supply an isolated actual guest-packet shaping path
and its parameters (for example, an established TAP path). Integrate that
transport in the existing runner, observe qdisc statistics and guest TCP
RTT/algorithm selection, then run the one4-vCPU/4096-MiB cohort. Do not
interpret this prepared usernet dry script as an executed netem experiment.
