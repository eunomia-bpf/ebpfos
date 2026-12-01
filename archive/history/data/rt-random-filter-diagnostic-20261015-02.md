# rt-random-filter-diagnostic-20261015-02

Recorded 2026-10-10 from `results/rt-random-filter-diagnostic-20261015-02`. Run date 2026-10-15 (name); workstream RT. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [docs/lessons/bootstrap-btf-call-registration.md](../../../docs/lessons/bootstrap-btf-call-registration.md):

> The RT RNG-entry check/CSVs
> recurs after the declared native set is registered for component replacement.
> Both registrations return zero, but `get_random_u64` still refuses after 139
> processed instructions. Temporary KVM tracing records the native filter's
> correct replacement context and zero verdict, then the existing per-CPU store
> filter's one verdict for the unrelated RNG ID. The arithmetic filter has the
> same unconditional context check by source inspection. Each now checks its own
> ID sets before enforcing the unchanged context restriction. No instruction
> implementation, memory proof, verifier budget or allowed store context changes.
> The final KVM pair executes original address randomization through the checked
> native call; 12 load-only controls preserve per-CPU template rejection in allowed
> contexts and registration rejection in unmarked raw/ordinary tracing contexts.
> The initial control fixture's missing scalar argument remains raw and gets no
> template-check credit. Final BTF numeric IDs change on relink; the preceding
> comparison is rerun on that same image instead of reusing older numeric IDs.
> Raw `results/rt-random-filter-diagnostic-20261015-02/`,
> `results/rt-busybox-random-link-20261015-02/` and
> `results/rt-random-filter-contexts-20261015-02/` retain the separate observations.

Recorded command/input/tool observations:

- `rt-random-filter-diagnostic-20261015-02/diagnostic/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `rt-random-filter-diagnostic-20261015-02/diagnostic/probe.log.gz`: libbpf: prog 'rt_random_link': BPF program load failed: -EACCES
- `rt-random-filter-diagnostic-20261015-02/diagnostic/probe.log.gz`: libbpf: prog 'rt_random_link': failed to load: -EACCES
- `rt-random-filter-diagnostic-20261015-02/diagnostic-serial.log.gz`: PROTO_RESULTS_BEGIN
- `rt-random-filter-diagnostic-20261015-02/diagnostic-serial.log.gz`: PROTO_RESULTS_END
- `rt-random-filter-diagnostic-20261015-02/diagnostic/kernel.log.gz`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `rt-random-filter-diagnostic-20261015-02/link/linux-final-link.log.gz`: removed VAR 29641 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549480 size=8 source_size=8 matches=0
- `rt-random-filter-diagnostic-20261015-02/link/linux-final-link.log.gz`: kept 66082 types; removed 579 invalid allocation descriptions
- `rt-random-filter-diagnostic-20261015-02/link/linux-zoffset-symbols.log.gz`: 00000000002df920 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 46 regular files and read 36 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [rt-random-filter-diagnostic-20261015-02.001.csv](rt-random-filter-diagnostic-20261015-02.001.csv).
