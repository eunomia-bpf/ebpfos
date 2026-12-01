# pp-delegated-20261016-02

Recorded 2026-10-10 from `results/pp-delegated-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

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

Recorded command/input/tool observations:

- `pp-delegated-20261016-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-delegated-20261016-02/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-delegated-20261016-02/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-delegated-20261016-02/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `pp-delegated-20261016-02/previous-function_entries.bpf.c.log.gz`: int result=-22,state=-1,recovery=0;
- `pp-delegated-20261016-02/previous-function_entries.bpf.c.log.gz`: if(resident>=0)result=-16;
- `pp-delegated-20261016-02/previous-function_entries.bpf.c.log.gz`: result=bpf_ebpfos_function_entries_open_many(r->entries,count*sizeof(r->entries[0]));
- `pp-delegated-20261016-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-delegated-20261016-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 156 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-delegated-20261016-02/compiled/rebind.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-delegated-20261016-02/compiled/rebind.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-delegated-20261016-02/compiled/manager-57.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-delegated-20261016-02/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-delegated-20261016-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-delegated-20261016-02/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-delegated-20261016-02/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-delegated-20261016-02/compiled/file-cases.csv.gz: some rows disagree with the table header; the CSV records the extent

26 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-delegated-20261016-02.001.csv](pp-delegated-20261016-02.001.csv).
