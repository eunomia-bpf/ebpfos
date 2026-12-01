# pp-file-views-20261016-02

Recorded 2026-10-10 from `results/pp-file-views-20261016-02`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/file-analysis.md](../../archive/experiments/pp-process-versions/file-analysis.md):

> Final raw execution: `results/pp-file-views-20261016-02/`; the earlier paired
> `-01/` passes but overwrites its earlier cohort's verifier/JIT filenames.
> The final run retains those outputs separately. Native image raw:
> `results/pp-file-image-20261016-{01,02}/`. Attempt 01 fails before boot when a
> new header-local `mmap_write_unlock` duplicates an existing registered name;
> namespacing the diagnostic's private instance fixes the link. No registration
> is dropped. The image appends only the view-service and diagnostic C objects
> to the retained native RT aggregate, with normal Linux linking/BTF generation.
> No eBPF whole-image batch, kernel source change, or budget change is made.

Recorded command/input/tool observations:

- `pp-file-views-20261016-02/compiled/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `pp-file-views-20261016-02/native/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-file-views-20261016-02/compiled/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-file-views-20261016-02/compiled/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `pp-file-views-20261016-02/previous-function_entries.bpf.c.log.gz`: int result=-22,state=-1,recovery=0;
- `pp-file-views-20261016-02/previous-function_entries.bpf.c.log.gz`: if(resident>=0)result=-16;
- `pp-file-views-20261016-02/previous-function_entries.bpf.c.log.gz`: result=bpf_ebpfos_function_entries_open_many(r->entries,count*sizeof(r->entries[0]));
- `pp-file-views-20261016-02/native/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `pp-file-views-20261016-02/native/kernel.log.gz`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 120 regular files and read 47 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-file-views-20261016-02/compiled/manager-57.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-file-views-20261016-02/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-file-views-20261016-02/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-file-views-20261016-02/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-file-views-20261016-02/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-file-views-20261016-02/compiled/file-cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-file-views-20261016-02/compiled/file-cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-file-views-20261016-02/compiled/rt-source-exports.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

18 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-file-views-20261016-02.001.csv](pp-file-views-20261016-02.001.csv).
