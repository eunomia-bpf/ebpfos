# Apache fast path at the verified tier

Publish the HTTP receive fast path for the Apache service only. Apache's event MPM master and workers run in their own cgroup; the component answers the fixed 40-byte `GET / HTTP/1.1` in the kernel receive callback with a reply template taken from Apache itself, and every other request falls back to Apache. Both programs (`inet_accept`, `tcp_close`) load at the verified tier. The example measures Native against Native plus the component with wrk (four threads, 32 connections, 30 seconds after a five-second warmup), one window each.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels; no kernel build is needed. It carries neither Apache nor wrk, so `stage.sh` downloads the Ubuntu Apache 2.4 packages (download only, nothing installed) and builds wrk 4.2.0 into `payload/`; it needs `apt-get`, `dpkg-deb`, `curl`, `make` and `gcc`.

```sh
ebpfos --bundle "$BUNDLE" fetch
sh stage.sh
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

The component is the producer's verified package in `package/` (built from the sources in this folder); the guest's image-link loads it with `--load-verified-tiers` into Apache's cgroup and restores it when the window ends.

Expected: both wrk windows complete with no socket or HTTP errors; the component window serves nearly every request from the fast path (`fast_path_share` close to 1); replies before and after are byte-identical to Apache's own (the Date header is compared in the same second); the publication loads two verified programs and zero trusted ones, links two entries and restores two, with zero publication and restoration errors. Throughput is recorded, not a fixed pass threshold.

Recorded output, job 3295 (2026-12-01), Native bundle kernel, four vCPUs and 2048 MiB RAM, wrk 4.2.0, Apache 2.4.58: guest command exit 0; `result.json` reported:

| Window | Requests/s | Requests | p99 (ms) |
|---|---:|---:|---:|
| Native | 18538.73 | 556619 | 7.75 |
| Native + component | 249368.77 | 7506084 | 0.163 |

The ratio is 13.45. Fast-path hits were 7,506,114 (share 1.000004: the kernel counter and wrk stop at different boundaries). Replies before, after and for a fragmented request were byte-identical to Apache's (4302 bytes). The publication loaded two verified programs and zero trusted ones, linked and restored two entries, with publication/restoration errors 0/0. wrk reported no socket errors and no non-2xx responses. The shared host's one-minute load was 12.15 at submission, with other jobs running. One pair, run once; the pair shows the tested behavior and does not establish a repeatable factor.

The earlier five-pair cohort (job 3246, 2026-12-01, with an nginx neighbour on port 8081 and wrk 4.2.0) measured a median of 5,439.67 requests/s for Native and 59,250.28 for Native plus the verified component, 11.04 times, with every program verified. This example runs one pair without the neighbour, so its numbers differ from the cohort's. See the [Apache analysis](../../experiments/usecases/uc1-specialized/nginx-http-20261128/apache-20261130/analysis.md) for the original measurements and limitations. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.

To roll back, nothing remains after the run: the publication is restored inside the guest before it powers off. In your own guest, `ebpfos rollback` detaches a published version.
