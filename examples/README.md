# Component examples

Each folder contains a small component and commands to run it with the frozen
release bundle. Install the command from the repository with `pip install .`.
The host needs Python 3.12, LLVM 18, QEMU and access to `/dev/kvm`.
The bundle supplies the Native and AOT kernels, compiler helpers and guest
userspace, including Redis and PostgreSQL. No kernel build is needed.

For a quick host check, activate the [development environment](../CONTRIBUTING.md#build-your-checkout)
and run `make -f examples/Makefile -j"$(nproc)" smoke` from the repository
root. This reads each catalog, compiles the standalone C sources for hello,
mmap-min-addr and pg-wakeup to BPF, checks the documented commands and
inputs for all seven examples, and runs the CLI and MCP tests. It skips
release packaging, kernel verification and guest execution. Follow each
example's instructions for those steps.

| Example | Selected behavior |
|---|---|
| [hello](hello/README.md) | Change one cgroup's `getpgid(0)` result, then [rebuild an edit and roll it back over MCP](hello/README.md#rebuild-an-edit-and-roll-it-back). |
| [mmap-min-addr](mmap-min-addr/README.md) | Allow a low mapping for one process, keeping its peer's policy. |
| [redis-get](redis-get/README.md) | Answer a fixed read-only GET in one server's receive callback. |
| [bbr-local-port](bbr-local-port/README.md) | Select BBR for connections accepted on local port 8080. |
| [pg-wakeup](pg-wakeup/README.md) | Compare PostgreSQL on Native with Native plus a wakeup component. |
| [apache-fastpath](apache-fastpath/README.md) | Serve a fixed GET from Apache's receive callback with the verified fast path, scoped to Apache's cgroup. |
| [unbound-fastpath](unbound-fastpath/README.md) | The same verified fast path for Unbound DNS over TCP, scoped to Unbound's cgroup. |

Fetch the release once and reuse `BUNDLE` for subsequent examples. The member
manifest records file names and sizes; release transport uses HTTPS and GitHub
release downloads. Component publication and rollback happen inside the guest.
The Redis and BBR examples use the existing prepared compat/native packages;
their successful isolation does not establish static verification.

The 2026-12-01 bundle checks passed all five examples: four in job 3219 and
PostgreSQL in job 3229 after two setup repairs. Each example's README contains
its actual output and numbers. The [run record](../experiments/release-examples-20261201/analysis.md)
retains the setup, result table, failed attempts and raw-output locations.

Apache and Unbound are not in the bundle's rootfs: each of those two examples has a `stage.sh` that downloads the Ubuntu packages (and builds wrk 4.2.0 for Apache) into `payload/` before the `vm` command. Their component is the producer's verified package under `package/`. The 2026-12-01 guest runs (jobs 3295 and 3297) are recorded in the [run record](../experiments/release-examples-fastpath-20261201/analysis.md).
