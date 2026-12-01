# PostgreSQL wakeup queueing

Return false from `ttwu_queue_wakelist` to select the existing direct activation and on_cpu wait paths when the current waker belongs to the PostgreSQL cgroup. This reuses the point-read workload: scale 1, seed 42, 16 clients, four threads, prepared SELECT over TCP.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch
ebpfos --bundle "$BUNDLE" component build component.c:ttwu_queue_wakelist --catalog catalog.json --out component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

Expected: native and component windows each complete transactions with zero failed transactions; one publication and one rollback. Each window includes five seconds warmup and 30 seconds measurement. Throughput is recorded, not a fixed pass threshold.

The first attempt, job 3219 (2026-12-01), exited 255 during setup: `mountpoint: applet not found`, followed by `mount: mounting none on /sys/fs/cgroup failed: Device or resource busy`. Neither measurement window nor publication ran. The script now uses the cgroup and BPF mounts already supplied by `ebpfos vm`.

Job 3228 initialized and started PostgreSQL, then exited 1 before either measurement window: a task from the cgroup task listing exited before its `/proc/PID/cgroup` diagnostic was read. The script now reads the running server's PID from `postmaster.pid` for that diagnostic.

Recorded output, job 3229 (2026-12-01), Native bundle kernel, four vCPUs and 2048 MiB RAM: guest command exit 0; pgbench 16.4 reported:

| Window | TPS, excluding connection time | Transactions | Failed | Average latency (ms) |
|---|---:|---:|---:|---:|
| Native | 34113.827136 | 1023404 | 0 | 0.469 |
| Native + component | 40502.670693 | 1213923 | 0 | 0.395 |

`result.json` recorded `publications=1`, `rollbacks=1`, `component_rc=0`; both pgbench commands exited 0. The server's cgroup was `0::/postgres-point-read`. Only this failed example was retried; the successful run measured one Native/component pair with the original settings. This pair is a functional example with recorded throughput, and does not establish a repeatable performance improvement.

See the [PostgreSQL point-read experiment](../../experiments/usecases/pg-point-read/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
