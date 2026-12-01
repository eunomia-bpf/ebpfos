# Unbound DNS over TCP fast path at the verified tier

Publish the receive fast path for the Unbound service only. Unbound (four threads, one static local record `benchmark.test. 3600 IN A 192.0.2.7`, TCP port 5353, no upstream resolution) runs in its own cgroup; the component answers the fixed A query in the kernel receive callback with a reply template taken from Unbound itself, patching the transaction ID, and every other query (AAAA, unknown names, other flags, fragmented or pipelined input) falls back to Unbound. Both programs (`inet_accept`, `tcp_close`) load at the verified tier. The example measures Native against Native plus the component with DNSperf over TCP (four threads, four clients, four outstanding queries, 30 seconds after a five-second warmup), one window each.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels; no kernel build is needed. It carries neither Unbound nor DNSperf, so `stage.sh` downloads the Ubuntu packages (download only, nothing installed) into `payload/`; it needs `apt-get` and `dpkg-deb`.

```sh
ebpfos --bundle "$BUNDLE" fetch
sh stage.sh
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

The component is the producer's verified package in `package/` (built from the sources in this folder); the guest's image-link loads it with `--load-verified-tiers` into Unbound's cgroup and restores it when the window ends.

Expected: both DNSperf windows complete with zero lost queries and only NOERROR responses; the component window serves nearly every query from the fast path (`fast_path_share` close to 1); replies before and after are byte-identical to Unbound's own; the publication loads two verified programs and zero trusted ones, links two entries and restores two, with zero publication and restoration errors. Throughput is recorded, not a fixed pass threshold.

Recorded output, job 3297 (2026-12-01), Native bundle kernel, four vCPUs and 2048 MiB RAM, Unbound 1.19.2, DNSperf 2.14.0: guest command exit 0; `result.json` reported:

| Window | Queries/s | Queries | Lost | Mean latency (ms) |
|---|---:|---:|---:|---:|
| Native | 7795.79 | 233876 | 0 | 0.116 |
| Native + component | 4665.06 | 139960 | 0 | 0.040 |

Here the component window is slower in queries per second: the ratio is 0.60, not the cohort's 11.58. Every completed query used the fast path (hits 139,960 of 139,960) and mean latency fell to about a third, yet DNSperf's rate stayed in the thousands in both windows, so the client, not the server, paced throughput in this guest. This example does not reproduce the cohort's gain; the cohort's Native baseline (764.62 queries/s) was also an order of magnitude below this run's. Replies before, after and for a fragmented query were byte-identical to Unbound's (50 bytes), all responses were NOERROR, the publication loaded two verified programs and zero trusted ones, linked and restored two entries, errors 0/0. The shared host's one-minute load was 8.32 at submission. One pair, run once, reported as measured.

The earlier five-pair cohort (job 3248, 2026-12-01, with an nginx neighbour) measured a median of 764.62 queries/s for Native and 8,883.39 for Native plus the verified component, 11.58 times, with zero lost queries and every program verified. This example runs one pair without the neighbour, so its numbers differ from the cohort's. See the [Unbound analysis](../../experiments/usecases/uc1-specialized/dns-tcp-20261130/analysis.md) for the original measurements and limitations. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.

To roll back, nothing remains after the run: the publication is restored inside the guest before it powers off.
