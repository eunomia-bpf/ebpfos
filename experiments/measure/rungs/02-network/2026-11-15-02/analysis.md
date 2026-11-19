# Kernel measurement

Path: aot. Stage: image-tiers.

Scope: Persistent build tree /workspaces/store/trees/edit-loop-native, updated in place by tools/aot/tree.mk.

Question: how many C definitions in the configured ELF image compile, run from boot, verify, and can be replaced live?

Setup: the compiler census, original definition inventory, native kernel, exporter, linker and workloads are named in [config.json](config.json). Raw commands, failures and KVM output: `/workspaces/store/trees/edit-loop-native/raw/measure-20261115T092755Z`.

Definition image: `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux`. If linking fails, this is the native baseline; no completed AOT denominator is claimed.

Later observations of mutable input paths, compared with the earliest retained raw timestamp (`2026-11-15T09:27:55+00:00`). The attempt wrote no `image-inputs.json`; that raw timestamp is not an attempt-start receipt, and time ordering alone does not establish which image was read:

- `/workspaces/store/trees/edit-loop-native/inputs/aot.bzImage` — 4404224 B, 2026-11-19T05:52:18+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity
- `/workspaces/store/trees/edit-loop-native/inputs/aot.vmlinux` — 110579552 B, 2026-11-19T05:52:11+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity
- `/workspaces/store/trees/edit-loop-native/inputs/native.bzImage` — 4146176 B, 2026-11-19T07:08:03+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity
- `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` — 124870864 B, 2026-11-19T07:07:57+00:00: mtime postdates the earliest retained raw timestamp; these later observations do not recover the original read identity

| Measure | Definitions |
|---|---:|
| definitions | 26864 |
| compiled | 26864 |
| running_ebpf_from_boot | 26863 |
| verified | 26863 (image-path label, not a verdict: see below) |
| live_replaceable | unknown |
| native | 1 |

Failure classes come from these same per-definition rows, using the shared cause labels. Each class counts original C definitions, not exported copies. Classes are sorted largest first. [Complete class table](failure-classes.csv). Stage-wide errors remain in result.json; unattempted stages are not failures.

Refused definitions by verifier class, over the whole image (every refused definition once, largest class first; the export's own terminating diagnostic and the shared classifier name each one; [full table](refusal-histogram.csv)). A fix starts from the largest class:

| Class | Refused definitions | Distinct causes | Most frequent cause | Examples |
|---|---:|---:|---|---|
| — | None recorded | — | — | — |

Recorded entries by tier: pipeline_bug 1 verified 26863.

`verified` here is the export's per-body tier, not a count of the normal verifier's verdicts: the image path loads every body through `BPF_F_TRUSTED_KERNEL` and asks the verifier nothing. The value equals `running_ebpf_from_boot` exactly and 0 definitions are refused above, which is the shape of a label rather than a verdict. The configuration's own measured verified count is its 11-13 verification stage: 11,800 of 25,987 (14,187 trusted), kernel `9cd6d3bb60`.

Observed failures:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| loading | pipeline_bug_-524 | 1 | bpf_ebpfos_x86_wbnoinvd |

Unavailable per-definition evidence:

| Phase | Class | Definitions | Examples |
|---|---|---:|---|
| — | None recorded at this stage | — | — |

Result: passed.

Limits: installed eBPF from boot is image placement, not a call witness for every body. Missing compile or same-image live-publication evidence is unknown. Trusted code has no verifier safety claim. Other coverage reports are diagnostics with different inputs and counting units.

Conclusion: The paired AOT workloads match native Linux; this describes the supplied image only.
