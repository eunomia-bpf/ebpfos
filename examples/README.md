# Component examples

Each folder contains a small component and commands to run it with the frozen
release bundle. Install the command from the repository with `pip install .`.
The host needs Python 3.12, LLVM 18, QEMU and access to `/dev/kvm`.
The bundle supplies the Native and AOT kernels, compiler helpers and guest
userspace, including Redis and PostgreSQL. No kernel build is needed.

| Example | Selected behavior |
|---|---|
| [hello](hello/README.md) | Change one cgroup's `getpgid(0)` result and roll it back. |
| [mmap-min-addr](mmap-min-addr/README.md) | Allow a low mapping for one process, keeping its peer's policy. |
| [redis-get](redis-get/README.md) | Answer a fixed read-only GET in one server's receive callback. |
| [bbr-local-port](bbr-local-port/README.md) | Select BBR for connections accepted on local port 8080. |
| [pg-wakeup](pg-wakeup/README.md) | Compare PostgreSQL on Native with Native plus a wakeup component. |

Fetch the release once and reuse `BUNDLE` for subsequent examples. The member
manifest records file names and sizes; release transport uses HTTPS and GitHub
release downloads. Component publication and rollback happen inside the guest.
The Redis and BBR examples use the existing prepared compat/native packages;
their successful isolation does not establish static verification.

The 2026-12-01 bundle checks passed all five examples: four in job 3219 and
PostgreSQL in job 3229 after two setup repairs. Each example's README contains
its actual output and numbers. The [run record](../experiments/release-examples-20261201/analysis.md)
retains the setup, result table, failed attempts and raw-output locations.
