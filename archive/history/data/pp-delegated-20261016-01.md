# pp-delegated-20261016-01

Recorded 2026-10-10 from `results/pp-delegated-20261016-01`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/delegated-analysis.md](../../archive/experiments/pp-process-versions/delegated-analysis.md):

> Host-only attempt `results/pp-delegated-20261016-01/` stops before KVM because
> the raw kernel capability header leaves `__user` undefined in C++. A local
> annotation shim lets permission diagnostic `results/pp-delegated-20261016-02/`
> pass, but source review finds its forked courier still has the supervisor's
> address-space snapshot. Final `results/pp-delegated-20261016-03/` execs the
> standalone C courier before dropping privileges and becoming dumpable.
> Credential inspection now uses installed userspace headers in C, removing the
> mixed C++ capability include and annotation shim entirely. No attempt reads
> private supervisor memory; the address-space concern was found by source
> review, not a demonstrated leak. All three attempts retain actual commands,
> sources, binaries and failures. Exact image:
> `results/pp-aligned-image-20261016-01/bzImage.gz`, Linux7.1.8 #6,
> Clang/LLD18.1.3, CONFIG_NET=n, older pair-entry API and historical
> 2,048-subprogram cap. No whole-image batch or kernel/verifier/budget change.
> Native attachment/rebinding remains diagnostic; publication and policy bodies
> are verified eBPF. General direct-call routing, VMA-field-reading policies and
> full current RT workload integration remain open.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `pp-delegated-20261016-01/aligned-controller-build.log.gz`: /workspaces/repository/kernel/include/uapi/linux/capability.h:43:2: error: expected ';' after struct
- `pp-delegated-20261016-01/aligned-controller-build.log.gz`: /workspaces/repository/kernel/include/uapi/linux/capability.h:43:3: error: unknown type name '__user'
- `pp-delegated-20261016-01/aligned-controller-build.log.gz`: /workspaces/repository/kernel/include/uapi/linux/capability.h:50:45: error: expected ';' after top level declarator
- `pp-delegated-20261016-01/failure.log.gz`: /workspaces/repository/kernel/include/uapi/linux/capability.h:50:45: error: expected ';' after top level declarator
- `pp-delegated-20261016-01/previous-function_entries.h.log.gz`: __s32 result, state, descriptor, recovery;
- `pp-delegated-20261016-01/previous-function_entries.h.log.gz`: __s32 probe_result;

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 50 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [pp-delegated-20261016-01.001.csv](pp-delegated-20261016-01.001.csv).
