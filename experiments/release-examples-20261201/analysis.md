# Release example guest results, 2026-12-01

Question: do the five release examples run with the frozen bundle kernels,
select only their intended behavior and complete rollback?

The [config](config.json) records the setup. The release archive is
1,592,592,262 bytes with ten size-only manifest members. Each guest has four
vCPUs and 2048 MiB RAM. Hello uses the bundle's AOT image; the other examples
use its Native image. The kernel source remains c6426300d8. No image, Native
kernel or kernel source was rebuilt or changed. Components use the existing
producer or the existing prepared Redis/BBR packages. The executable guest
checks are in [test_examples.py](../../runtime/tests/test_examples.py).

## Results

| Example | Job | Actual result | Guest exit |
|---|---:|---|---:|
| hello | 3219 | Selected return 0 → 63001 → 0; peer 0 throughout; one publication and rollback. | 0 |
| mmap-min-addr | 3219 | Selected page-zero mapping fails/succeeds/fails; peer always EPERM; machine value 4096; one publication and rollback. | 0 |
| redis-get | 3219 | First two GETs reach Redis 2 → 0 → 2 times; published peer GET count 2; binary and fallback checks true; entries linked/restored 2/2. | 0 |
| bbr-local-port | 3219 | Port 8080 cubic → bbr → cubic; port 8081 cubic throughout; six connections transfer 4096 bytes each; entries linked/restored 1/1. | 0 |
| pg-wakeup | 3229 | Native 34113.827136 TPS / 1023404 transactions; Native + component 40502.670693 TPS / 1213923 transactions; zero failed transactions in either window; one publication and rollback. | 0 |

The structured values are in [results.csv](results.csv). Redis loaded zero
verified and two trusted programs; BBR loaded zero verified and ten trusted
programs. Those are the actual loader execution tiers, rather than the
package's declared function tier labels. Neither example establishes static
verification. Redis's unsupported-command and fragmented-request fallback
checks passed; short sends were not forced.

PostgreSQL uses pgbench 16.4, scale 1, seed 42, 16 clients, four threads and
prepared SELECT over TCP. Each Native/component window retains its original
five-second warmup and 30-second measurement. Average latencies were 0.469 ms
and 0.395 ms respectively. The server's observed cgroup was
`0::/postgres-point-read`. Both pgbench commands and the public command's
publication and rollback returned zero.

## Failed setup attempts and repairs

Job 3219 ran all five cases: four passed; PostgreSQL exited 255 before
initialization, publication or measurement. Its script called BusyBox's
unavailable `mountpoint` applet and then attempted to remount the cgroup
filesystem already mounted by `ebpfos vm`. Commit d50b8cd733 removes the
duplicate cgroup/BPF mount setup and records the four successful cases.

Only PostgreSQL was retried in job 3228. Initialization and server startup
succeeded, but a task from `cgroup.procs` exited before its diagnostic
`/proc/PID/cgroup` read. The script exited 1 before either measurement window.
Commit a8661e01e0 reads the live server PID from `postmaster.pid` for this
diagnostic. Job 3229 then passed the one PostgreSQL check in 131.32 seconds.

All raw data stays under these repository-relative paths:

- `results/cli-examples-3220-20261201/`: job 3219, including the four successful
  `readback.json` files and the failed PostgreSQL setup output.
- `results/cli-pg-wakeup-retry-20261201/pg-wakeup/`: job 3228 setup failure.
- `results/cli-pg-wakeup-postmaster-20261201/pg-wakeup/`: job 3229's successful
  `readback.json`, compressed pgbench output, transaction logs, command
  receipts, guest serial capture and output archive.

The first raw directory's number is a directory label; its queue job is 3219.
The earlier jobs 3216 and 3218 failed in host test setup without starting any
guest. No successful example was rerun. Only one PostgreSQL Native/component
pair reached measurement, so these numbers are a functional release example
and do not establish a repeatable performance improvement. The read-only
Redis snapshot and matched-port BBR transfer retain their documented limits.

Final host validation used the CI selection: CLI and example checks, the two
guest-controller lifecycle checks and whole-image cache checks. All 13 passed
in 6.81 seconds. The PostgreSQL shell syntax check also passed. The final CSV's
TPS, transaction counts and failures match the retained guest readback.

Conclusion: all five release examples have successful real guest output and
recorded rollback. The two PostgreSQL failures were setup defects repaired
without changing benchmark settings, the component, the kernels or the bundle.
Public release upload remains separate from these local bundle tests.
