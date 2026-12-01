# Ordinary serial-driver costs

Two ordinary native/compiled pairs run in opposite order. Each compiled guest
installs only four unchanged driver bodies, with two independent copies each.
Whole serial-session cost is 1.013–1.055x native; BusyBox
1.013–1.039x, accounting 0.997–1.015x, round-robin workers
0.888–1.383x and pipe 1.006–1.054x. All 320 jobs pass.
[Every ratio and sample count](serial-ratios.csv), [all jobs](serial-workloads.csv).
This small selected set does not measure the full 281-entry configuration.

Each serial case exchanges 64 packets with one packet outstanding, through a
second QEMU UART configured raw at 115200 baud. The payload lengths are 16 and
256 bytes. The timed case includes poll/read/write, monotonic deadline reads
and validation; CSV logging is outside it. Case means are not packet-latency
percentiles. The whole-session timer also includes process launch, termios,
logging and cleanup. [Cases](serial-cases.csv), [case ratios](serial-case-ratios.csv).
The Python host byte echo is orchestration; the benchmark is C. Emulated UART,
interrupt delivery and host scheduling contribute substantially. Concurrent
other-workstream VMs were present on the shared host. These results are not a physical
UART benchmark, isolated CPU-throughput cost or a universal compiler penalty.

A separate native/compiled pair adds the removable reservoir observer from
EV23, without reading driver input fields. It observes fixed windows only:

| Entry | Native median, ns | First copy, ns | Second copy, ns | Native p99, ns | Compiled p99, first/second, ns |
|---|---:|---:|---:|---:|---:|
| io_serial_in | 18800 | 24270 | 24025.5 | 59901 | 62791/57391 |
| io_serial_out | 29781 | 30146 | 29931 | 86462 | 89232/84172 |
| tty_port_default_wakeup | 660 | 890 | 910 | 2680 | 3280/2300 |

[Comparisons](serial-comparisons.csv), [all distributions](serial-spans.csv),
[all omissions and exclusions](serial-exclusions.csv). There are
917,453 entries, 917,451 paired spans and 27,423 retained
reservoir samples. Two context-switch crossings are excluded; migrations,
unpaired calls, entry losses and residual entries are zero. The observer's
bounded per-CPU reservoirs do not retain every duration. All observer/counter
recursion misses are zero. Timing includes tracing effects, which are not
subtracted; register offsets, I/O values, interrupt context and UART instance
are not stratified. Both identical input copies and their tails stay visible.
No latency bound or isolated explanation of the median differences is claimed.

Root JIT sizes are 137/144/76/34 bytes and verifier processed counts are
15/20/25/8 for input/output/wakeup/flush respectively. The untouched flush entry
has no measured call cost. [All admissions](../safety/serial-admissions.csv).

Raw: `results/ev-eval-20261016-24/`, eight real KVM guests.
Image SHA256:
`6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481`.
It is the same retained image as EV23, Linux 7.1.8 #6 with its historical build
stamp. Frozen RT source objects were emitted by LLVM 18.1.3/BPFv4; no Linux
body is recompiled here. The evaluation loader/manager/observers use local
Clang/LLVM 18.1.3 and BPFv3; the static C benchmark uses GCC 13.3.0. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit remain.
No kernel, verifier/JIT, authority, native-boundary or product-runtime change
and no whole-image batch. This remains partial native Linux.

[Runner](../serial_run.py), [reader](../serial_report.py),
[C workload](serial_workload.c). Preparation reuses the frozen RT loader,
headers, field-authority objects and already admitted bodies. The generic VM
transport records optional extra QEMU arguments; they add a separate serial
socket while the console stays on the first port. An optional C++ evaluation
control also runs the serial workload after native restoration. Reproduce
extracts with `python3 experiments/eval/serial_report.py --raw results/ev-eval-20261016-24`.
