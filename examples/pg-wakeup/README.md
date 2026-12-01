# PostgreSQL wakeup queueing

Return false from `ttwu_queue_wakelist` to select the existing direct activation and on_cpu wait paths when the current waker belongs to the PostgreSQL cgroup. This reuses the point-read workload: scale 1, seed 42, 16 clients, four threads, prepared SELECT over TCP.

Set `BUNDLE="$HOME/.local/share/ebpfos/examples"` to a new directory and `EXAMPLES_BUNDLE_URL` to the examples release bundle URL supplied by the release. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch --url "$EXAMPLES_BUNDLE_URL"
ebpfos --bundle "$BUNDLE" component build component.c:ttwu_queue_wakelist --catalog catalog.json --out component
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

Expected: native and component windows each complete transactions with zero failed transactions; one publication and one rollback. Each window includes five seconds warmup and 30 seconds measurement. Throughput is recorded, not a fixed pass threshold.

See the [PostgreSQL point-read experiment](../../experiments/usecases/pg-point-read/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
