# Redis GET in one cgroup

Reuse the existing receive callback for a read-only DB0 snapshot: one 16-byte binary key and 256-byte value (264-byte RESP reply). The selected Redis server runs in its own cgroup; a second server remains outside. Concurrent writers are outside this example contract.

Set `BUNDLE="$HOME/.local/share/ebpfos/bundle"` to a new directory for the first download, then reuse it across examples. Install the `ebpfos` command, Python 3.12, LLVM 18 and QEMU with KVM on the host. Run these commands from this folder. The bundle contains the frozen kernels and application dependencies; no kernel build is needed.

```sh
ebpfos --bundle "$BUNDLE" fetch
ebpfos --bundle "$BUNDLE" list --catalog catalog.json
ebpfos --bundle "$BUNDLE" vm --image native --command 'python3 run.py'
```

Expected: the first two GETs reach Redis twice before publication, zero times with the cached callback, and twice after rollback. The peer still receives two GETs. Binary bytes match; PING and fragmented-request fallback remain exercised. Two entries publish and restore.

Recorded output, job 3219 (2026-12-01), Native bundle kernel, four vCPUs: guest command exit 0; `result.json` reported:

| Phase | `first_two_get_redis_calls` | `after_fallback_get_redis_calls` |
|---|---:|---:|
| original | 2 | 4 |
| published | 0 | 2 |
| rollback | 2 | 4 |

The published window recorded `peer_get_calls=2` and two cache hits. `binary_integrity`, `unsupported_fallback` and `fragment_fallback` were true in all three phases; short sends were not forced. The reply was 264 bytes for the 16-byte key and 256-byte value. Publication restored both of its two entries, with publication/restoration errors 0. Actual loaded programs: verified 0, trusted 2. This example ran once; these observations establish the tested behavior and isolation, without a static-verification claim.

The bundle includes the original prepared component package matching the source in this folder. The VM runs its existing image-link harness. These compat/native components provide isolation, not verification; loader identities and counts remain in the result.

See the [Redis TCP experiment](../../experiments/usecases/uc1-specialized/redis-tcp-20261127/analysis.md) for the original measurements and limitations. This example checks functionality once, without repeating the performance cohort. Guest output and verifier/loader logs are returned under host `output/vm/` (compressed); `result.json.gz` contains the observations.
