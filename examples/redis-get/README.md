# Redis GET in one cgroup

Reuse the existing receive callback for a read-only DB0 snapshot: one 16-byte binary key and 256-byte value (264-byte RESP reply). The selected Redis server runs in its own cgroup; a second server remains outside. Concurrent writers are outside this example contract.

Set `BUNDLE="$HOME/.local/share/ebpfos/examples"` to a new directory and `EXAMPLES_BUNDLE_URL` to the examples release bundle URL supplied by the release. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch --url "$EXAMPLES_BUNDLE_URL"
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'python3 run.py'
```

Expected: the first two GETs reach Redis twice before publication, zero times with the cached callback, and twice after rollback. The peer still receives two GETs. Binary bytes match; PING and fragmented-request fallback remain exercised. Two entries publish and restore.

The bundle includes the original prepared component package matching the source in this folder. The VM runs its existing image-link harness. These compat/native components provide isolation, not verification; loader identities and counts remain in the result.

See the [Redis TCP experiment](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
