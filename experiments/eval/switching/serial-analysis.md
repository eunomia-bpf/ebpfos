# Switching while one serial descriptor stays open

Each of four compiled guests performs 12 loaded update requests while the
same serial process keeps `/dev/ttyS1` open across both packet-size cases.
All 48 requests overlap a checked serial case. Every packet's byte order and
contents pass, with no workload retry or descriptor restart. These are two
copies of unchanged bodies, not a driver policy change.
[Application intervals](serial-concurrent-io.csv),
[every request/interval overlap](serial-request-io.csv).

The 48 requests comprise four initial publications from native entries and
44 true retargets between compiled copies. Ordinary retarget medians are
3.695/2.547 ms (11 per run); initial publications are 7.981/6.705 ms.
[Summary](serial-summary.csv), [all requests](serial-requests.csv),
[cold load times](serial-loads.csv). Cold load includes ELF/BTF preparation,
verification, JIT and loader work; request time includes transport and grace
periods. Neither is an isolated verifier timer or stopped-CPU interval.

The independent four-millisecond userspace heartbeat has maximum ordinary
gaps 32.293–32.447 ms overlapping requests and
30.721–40.001 ms outside requests. [All heartbeat distributions](serial-disruption.csv).
There is no per-packet timestamp series: case means and correct byte streams
cannot rule out a stall within a case. Overlap is temporal evidence, not a
causal attribution of delay or a bound on lost service. Later fixed jobs run
after publication. Other-workstream VMs shared the host.

Stale requests preserve the selected version. Following forced workload
failure, all four native entry prefixes are restored and both BusyBox and a
new serial session pass. [Recovery checks](../safety/serial-analysis.md).
Restored code does not retract bytes already sent. Old graphs remain retained;
whole-call epochs, physical retirement and general state recovery stay open.

Raw: `results/ev-eval-20261016-24/`, eight real KVM guests.
[Exact method](../overhead/serial-analysis.md).
