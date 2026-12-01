# BBR selected by local port

Reuse the existing BBR table component and connection-init selector. New connections accepted on local port 8080 select BBR; port 8081 retains the native congestion control. The loader retains callback program FDs through guest shutdown.

Set `BUNDLE="$HOME/.local/share/ebpfos/examples"` to a new directory and `EXAMPLES_BUNDLE_URL` to the examples release bundle URL supplied by the release. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch --url "$EXAMPLES_BUNDLE_URL"
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

Expected: port 8080 changes to `bbr`; port 8081 stays at its original algorithm; both return to their original algorithms after rollback. Each connection transfers 4096 bytes.

The bundle includes the original prepared component package matching the source in this folder. The VM runs its existing image-link harness. These compat/native components provide isolation, not verification; loader identities and counts remain in the result.

See the [matched-port BBR experiment](../../experiments/perf/tcp-congestion-20261130/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
