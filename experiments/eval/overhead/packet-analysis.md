# Packet-timestamp controls are separate from ordinary costs

All 60 fixed jobs pass: two serial jobs and eight BusyBox/worker/pipe/accounting
jobs per guest. These jobs follow loaded publication; they do not measure
publication disruption. Four unchanged driver entries are installed in each
compiled guest, with other kernel code native. New per-entry execution counts
and fentry/fexit costs are unmeasured here; the earlier
[serial counts](../coverage/serial-analysis.md) and [per-call costs](serial-analysis.md)
retain their own scope.

Whole-command serial ratios range 0.499–0.987x native and BusyBox
0.885–1.033x, with two native samples and two compiled samples per arm
per repetition (one per compiled version). [Every ratio](packet-ratios.csv),
[all timings](packet-workloads.csv). The second native control also slows
across other jobs and contains a 165.541 ms concurrent delivery interval.
The bodies are unchanged and host resources are shared: favorable ratios
are not a policy benefit or isolated compiler speedup. These sparse controls
must not replace EV24's separately measured ordinary costs.

The per-packet mode adds two clock reads to each validated packet loop in all
arms. Timer read, payload creation, poll, read/write and byte checking remain
part of its packet cost; packet-file logging occurs after close. This is a
C driver of a host byte echo, on an emulated 115200-baud UART. Case and packet
metrics are different: means of 64-packet cases are not packet percentiles.
Delivery intervals additionally include the gap before a packet starts.
[Measured switching and all tails](../switching/packet-analysis.md).
No BPF tracing/counter programs attach; this is not an uninstrumented
application or a physical UART throughput result.

Raw: `results/ev-eval-20261016-25/`, six real KVM guests.
[Exact image, compilers and method](../switching/packet-analysis.md).
No new agent policy or usefulness claim; prior ordinary-memory results retain
their default-locked negative control, explicit-unlock condition and known
fragmentation/ENOMEM costs. No scheduler policy is used.
