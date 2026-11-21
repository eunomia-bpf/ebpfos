# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261121T213315Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.
Kernel: `c6426300d83284b1a41d6fc039ca20944912e017`, the commit the attempt's configuration-time record names. What the image paths hold at each publish is in [image-observations.csv](image-observations.csv); it is a record, and no pass was refused on it.

Image file observations recorded at attempt start (execution is separate evidence):

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 6484992 B, 2026-11-21T21:32:58+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 168526568 B, 2026-11-21T21:32:47+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4842496 B, 2026-11-21T19:50:48+00:00; recorded at attempt start; execution unestablished
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 147080808 B, 2026-11-21T19:50:42+00:00; recorded at attempt start; execution unestablished

| Measure | Definitions |
|---|---:|
| definitions | 30738 |
| compiled | 30738 |
| running_ebpf_from_boot | 30737 |
| verified | unknown |
| live_replaceable | unknown |
| native | 1 |

Each timed workload beside the output comparison it ran with. A mismatch is reported here and refuses nothing; the paper takes the `matched` rows:

| Stage | Arm | Workload | Matched | Stderr matched | Operations | Nanoseconds | ns/operation |
|---|---|---|---:|---:|---:|---:|---:|
| boot | native | busybox | True | 1 |  |  |  |
| boot | native | virtio | True | 1 |  |  |  |
| boot | native | network | True | 1 |  |  |  |
| boot | native | filesystems | True | 1 |  |  |  |
| boot | aot | busybox | True | 1 |  |  |  |
| boot | aot | virtio | True | 1 |  |  |  |
| boot | aot | network | True | 1 |  |  |  |
| boot | aot | filesystems | True | 1 |  |  |  |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| other | 30737 | 1 | unrecorded verifier rejection | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Recorded entries by tier: pipeline_bug 1 trusted_load_ok 30737.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | missing_recorded_diagnostic | 30737 | BUG_func; IO_APIC_get_PCI_irq_vector; I_BDEV |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The workload comparison observations are retained; output equality is not a measurement precondition.

The sole filesystems build started as job1894 and continued in place as
job1897 after the Source-membership dependency repair314bdbf292 (focused
host job1896:1 passed in11.81s). Job1897 completed at21:34:31 UTC with
boot rc0 after5580s. Its saved boot comparison matches busybox, virtio,
network, filesystems and chardev:rungconsole; all four workload stderr rows
also match. No per-operation timing was recorded by this boot comparison.
The same-image census and live columns remain unknown pending their own
runs; this boot does not establish normal-verifier admission.

Before census or live, job1898 loaded one current prepared BPF object in a
2048MiB guest on this AOT image. The object was the smallest prepared ELF
(`object-0_4747.o`, `exit_rcu`,9424B), selected for this loading diagnostic.
The saved transaction reports trusted execution, link/receipt rc0,
linked/restored entries1/1 and publication/restoration errors0. It has no
probe_loading or Invalid offset error. Legacy-frame availability notices
remain in stderr. This is a load/publication/restoration observation with
`/bin/busybox true`, not a call witness or normal-verifier proof for exit_rcu.
The result and raw path are in [manual-load.csv](manual-load.csv).
