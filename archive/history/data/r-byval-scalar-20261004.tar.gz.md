# r-byval-scalar-20261004.tar.gz

Recorded 2026-10-10 from `results/r-byval-scalar-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> Two real four-vCPU KVM trials did not admit either new provider. The
> `mprotect_folio_pte_batch` object compiled but load failed because its
> `.data..ro_after_init` BPF map was not created. `in_group_p` compiled after
> the existing generic x86 lowering pass handled its per-CPU read, but the
> stock verifier rejected an RCU nullable `cred` dereference. Raw logs:
> `results/r-byval-scalar-20261004/{twentyfive,twentyfive-in-group}/console.log`.
> The latter trial selected 25 providers, admitted 24, exercised 22, and made
> 893 compiled calls with zero fallbacks. Native and substituted BusyBox output
> matched (`first_divergence=-1`), but the **25-provider oracle failed** on
> incomplete admission (`COMPOSED_GUEST_EXIT 1`). The new provider contributed
> zero compiled calls.

Recorded command/input/tool observations:

- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct  4 05:51:34 UTC 2026
- `r-byval-scalar-20261004/twentyfive/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct  4 05:51:34 UTC 2026

Observed results (source statements, including failed attempts):

- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: Permission denied
- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: libbpf: prog 'ebpfos_function_entry': failed to load: -13
- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-byval-scalar-20261004/twentyfive-in-group/console.log`: libbpf: BTF loading error: -22
- `r-byval-scalar-20261004/selection/unsupported.tsv`: outcomes[3].reason=init_once.15443: expected one BTF FUNC, found 0
- `r-byval-scalar-20261004.tar.gz:artifact-counts`: regular_files=6
- `r-byval-scalar-20261004.tar.gz:artifact-counts`: member_bytes=88405

The extract contains 106 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-byval-scalar-20261004.tar.gz.001.csv](r-byval-scalar-20261004.tar.gz.001.csv), [r-byval-scalar-20261004.tar.gz.diagnostics.csv](r-byval-scalar-20261004.tar.gz.diagnostics.csv).
