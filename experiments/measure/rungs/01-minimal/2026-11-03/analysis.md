# Kernel measurement

Path: build. Stage: compilation.

Scope: Repaired Native2 cohort, same minimal configuration as canonical Native49/AOT51. Fresh ELF/DWARF and inventory own the denominator. Full Source now completed with every per-definition outcome compiled after the disk-full cache repair. Preparation/export/AOT/runtime/live stages remain unaccepted. Same agent repairs and measures these mechanisms; canonical49/51 remains separate.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/repository/results/measure-nums-rung1-repaired`.

Definition image: `/workspaces/nums-inputs/build/repaired-native/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

| Measure | Definitions |
|---|---:|
| definitions | 21236 |
| compiled | 21236 |
| running_ebpf_from_boot | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The completed stages are published; unavailable later stages remain unknown.

The Source retry completed after explicit ENOSPC outcomes stopped being reused from cache. All compilation outcomes are compiled. Original failed logs and failed census preparation remain under results/link-nums-runtime-repair/full/compile-01-minimal/. The six compilation values are21236,21236,unknown,unknown,unknown,unknown. Later stages are not accepted for this repaired cohort.

Full holder discovery independently reached22GB RSS with2GB available and exitedSIGKILL (discover exit1). The cgroup reports one OOM kill without a before sample; kernel logs are inaccessible. No stop signal was confirmed delivered before exit. The Workspace recovered to23GB available. Receipts: results/link-nums-runtime-repair/catalog/{discover-status.json,discover.log,memory-pressure-outcome.json}. Memory-use diagnosis continues; this is not a compiler rejection or publication result.

An owned resume invocation omitted --config and selected legacy default ladder preparation, starting the observed03-filesystems native build in /workspaces/measure-inputs. Its eight-process tree was stopped; it produced no measurement CSV. The explicit repaired recipe then resumed correctly and produced this compilation stage. Containment and unused generated-product cleanup: results/link-nums-runtime-repair/measurement/missing-config-{containment,cleanup}.json. Canonical49/51 and protected rung2 inputs were not mutation targets.
