# AOT measurement

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-2026-10-30`.

Definition image: `/workspaces/measure-inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 22696 |
| compiled | unknown |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: failed. link exited -15; see /workspaces/repository/results/measure-2026-10-30/link.log

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This attempt does not establish running-image coverage; the failed stage remains with its owning workstream.

The first process stopped without a final receipt; no cause or exit code is
inferred for that interruption. The resumed process was explicitly stopped
with SIGTERM when the maintainer replaced boot-only waiting with preparation
of every A3d rung. Thus link exit -15 is an intentional interruption, not a
compiler, verifier or JIT failure class. The saved CSV leaves execution
measures unknown. No KVM comparison was launched by this broad attempt.
The old expanded build was removed after its process ended; the one MEASURE
build now prepares the configuration ladder. Logs remain retained unchanged.
See ../ladder/README.md for the new preparation route.
