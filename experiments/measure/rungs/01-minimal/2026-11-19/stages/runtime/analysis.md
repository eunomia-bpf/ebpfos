# Kernel measurement

Path: runtime. Stage: live.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `unrecorded`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

| Measure | Definitions |
|---|---:|
| definitions | 22148 |
| compiled | unknown |
| running_ebpf_runtime | unknown |
| verified | unknown |
| live_replaceable | unknown |
| native | unknown |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| live | runtime | during.txt | 1 |  |  |  |  |

Live transaction: aot arm skipped: this configuration does not set CONFIG_CGROUPS, and the per-view kernel rule publishes through a cgroup (image-link --cgroup), so this image has no aot live arm; number 5 keeps the runtime path's answer, and the aot path's number stays unknown for this configuration, not zero.

Live transaction: number 5 comes from the runtime path: the aot live arm did not run on this image.

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| — | None recorded | — | — | — |

Recorded entries by tier: trusted 4776 unknown 1901 verified 15540.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| replacement | [Errno 2] No such file or directory: '/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z/live/live/runtime/run/transaction.json.gz' | 22148 | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| compilation | missing_current_compile_receipt | 72 | ___sys_recvmsg; ___sys_sendmsg; __copy_msghdr |

Result: failed. [Errno 2] No such file or directory: '/workspaces/store/trees/edit-loop-native/raw/measure-20261119T055228Z/live/live/runtime/run/transaction.json.gz'

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: This stage failed; earlier completed snapshots remain available.
