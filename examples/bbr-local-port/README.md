# BBR selected by local port

Reuse the existing BBR table component and connection-init selector. New connections accepted on local port 8080 select BBR; port 8081 retains the native congestion control. The loader retains callback program FDs through guest shutdown.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'sh run.sh'
```

Expected: port 8080 changes to `bbr`; port 8081 stays at its original algorithm; both return to their original algorithms after rollback. Each connection transfers 4096 bytes.

Recorded output, job 3219 (2026-12-01), Native bundle kernel, four vCPUs: guest command exit 0; `result.json` reported:

| Phase | Port 8080 | Port 8081 | Bytes per connection |
|---|---|---|---:|
| original | cubic | cubic | 4096 |
| published | bbr | cubic | 4096 |
| rollback | cubic | cubic | 4096 |

The six connections transferred 24,576 bytes in total. The loader reported one linked entry and one restored entry, zero linked/restored operation tables, and publication/restoration errors 0. Actual loaded programs: verified 0, trusted 10. This example ran once and recorded no throughput measurement or static-verification result.

The bundle includes the original prepared component package matching the source in this folder. The VM runs its existing image-link harness. These compat/native components provide isolation, not verification; loader identities and counts remain in the result.

See the [matched-port BBR experiment](../../experiments/perf/tcp-congestion-20261130/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
