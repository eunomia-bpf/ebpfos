# Case5: published service-path and subsystem shares

The question is how much of the container service paths has a verified
definition. This report uses only existing census1502 results in the repository.
No image was built, switched or booted. No new verifier proof or performance
measurement is claimed.

The verdict input is the common publication
2026-11-18-06.csv and all its numbered pages. Its config names
raw/verified-census-20261118T211847Z, the frozen isolation census1502.
The source input is that publication's compilation-stage table and its pages.
These records belong to their original isolation image, not the image now
installed on either Workspace. The result below is the union's1,446published
verified labels among2,226exact matches (65.0%);140matched definitions remain
unknown and198retained names have no exact match. These are the tables
published in `8eb891794e`, with their denominator unchanged.

The frozen source reference is repository `a9fb3c7c94`, kernel
`7538567c23e20a0480e3e0b4777359f5983dd5f4`. The publication's recorded
checkout `1e1faaa9eb694ff8d3fa440ad17fbed257b81cd8` pins that same kernel
(the Git submodule entry supplies this source fact). The binary observations
have their own evidence:

| Artifact or record | Recorded image/context | Evidence and limit |
| --- | --- | --- |
| Census1502 verification guest | Native kernel image,5,018,624bytes,2026-11-18T18:18:13Z | CORE's repository record of18/18batch `kernel_image` receipts, November19 13:45/14:55 in [coordination.md](../../coordination.md). This is attributed retained evidence; those remote raw receipts were not copied into will. |
| Definition ELF named by the verdict publication | `/workspaces/store/trees/edit-loop-native/inputs/native.vmlinux` | [Publication result](../measure/rungs/04-isolation/2026-11-18-06/result.json), timestamp2026-11-18T23:15:20Z. Its `images` list is empty and `input_use` is `unrecorded`; an ELF byte/mtime binding is unavailable there. |
| Compiled isolation image1495, separate context | AOT image,6,562,816bytes,2026-11-18T17:15:35Z | CORE's November18 18:28 record names pipeline `7a0b9ce85b`, kernel `7538567c23` and `boot rc=0`. The retained component image observation is also quoted in the [later result's `image_times.aot_image_retained_record`](../measure/rungs/04-isolation/2026-11-19-06/result.json). That observation does not bind this census or its definition ELF to the AOT binary. |
| Retained static path tables | Historical reachable-name sets | Their graph was not reconstructed from the1502guest or definition ELF. Later959tail-edge diagnostics are a separate observation and do not replace these tables. |

The source pin, verification guest observation and compiled image observation
therefore retain their separate scopes. Current mutable input files supply
no missing historical identity. The repository preserves the census labels
even though the original isolation image has since been replaced in place.

The four retained service-path CSVs supply the historical reachable names.
Each name joins only one exact function in the published definition table.
No renamed or missing alias is guessed. Subsystems use the first two C-source
directory components below /ebpfos/source, or just one when the source is
directly in mm, lib, fs or kernel. Unknown source stays explicit. The grouping
does not change the common six measurement definitions.

| Retained service path | Retained names | Matched definitions | Verified | Trusted | Unknown | Verified / matched | Unmatched names |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Read/write/fsync/mmap |2185|2018|1292|597|129|64.0%|167|
| Copy-up |1697|1527|974|463|90|63.8%|170|
| Lookup/permission |1355|1226|785|377|64|64.0%|129|
| Union |2424|2226|1446|640|140|65.0%|198|

Unknown verdicts remain in the matched denominator, and unmatched names are
separate. They are never relabelled verified. In the union, source was
available for every matched definition; all198 unmatched names remain in the
unknown-source group.

Selected union subsystems illustrate the gap; census1502-subsystems.csv
contains every group for every path, including very small groups.

| Source subsystem | Matched | Verified | Trusted | Unknown | Verified / matched |
| --- | ---: | ---: | ---: | ---: | ---: |
| fs/overlayfs |93|67|23|3|72.0%|
| fs (direct source files) |273|197|66|10|72.2%|
| mm |305|117|163|25|38.4%|
| lib (direct source files) |176|77|74|25|43.8%|
| kernel/sched |111|83|27|1|74.8%|
| kernel/cgroup |17|8|7|2|47.1%|
| kernel/locking |54|43|10|1|79.6%|

The data therefore puts much of this retained set's unverified gap outside
overlayfs itself, especially in memory management and the common library.
That observation describes this cohort, not every path a container executes.

Job960 ran the committed existing table reader with four parallel inputs
and a4GiB hard budget. It passed, with no build or guest stage. Per-path totals
equal the sum of their subsystem totals; every exact match is retained as
verified, trusted or unknown. The per-definition CSVs retain the source,
published cause, original status and matching outcome. Queue records and raw
JSON are retained alongside the compact tables.

Limits: the static path sets were not reconstructed from the1502 image.
Earlier diagnostics exposed omitted tail transfers and unresolved indirect
targets in those historical sets. These shares are thus census1502 labels
over retained service-path sets, not complete dynamic coverage, runtime
enforcement or newly measured image-wide coverage. The original static tables
and all historical raw remain unchanged. The case's table work is complete
with these limits; it establishes no execution claim.

The frozen configuration also selects the automatic kernel-view binding path.
The [isolation fragment](../../configs/aot-isolation.config) enables
`CONFIG_EBPFOS_PTVIEW` and `CONFIG_EBPFOS_AUTOBIND`. In kernel `7538567c23`,
`kernel/ebpfos/rule_tasks.c` calls `ebpfos_rule_bind_view` under
`CONFIG_EBPFOS_AUTOBIND`; that option depends on `EBPFOS_PTVIEW` in
`kernel/ebpfos/Kconfig` (paths within the kernel submodule). These source
conditions describe automatic task-boundary mapping. Actual per-view
activation remains unmeasured by this static-table report.

The November19 13:41 assignment makes this retained-table write-up the current
case-study deliverable. No further image, build, boot or guest is required or
scheduled by this report. Published per-definition labels are preserved;
runtime isolation, complete dynamic reachability and service throughput
remain unmeasured here. Kernel, image, compiler, benchmark settings and all
six common measurement definitions are unchanged.
