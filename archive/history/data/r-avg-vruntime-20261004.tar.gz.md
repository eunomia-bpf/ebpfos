# r-avg-vruntime-20261004.tar.gz

Recorded 2026-10-10 from `results/r-avg-vruntime-20261004.tar.gz`. Run date 2026-10-04 (name); workstream R; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/composed-canonical.md](../../../docs/history/runtime-before-end-state/composed-canonical.md):

> Three 26-provider KVM attempts had different new-provider blockers:
> `avg_vruntime` wrote to a read-only `cfs_rq` pointer
> (`results/r-avg-vruntime-20261004/twentysix/console.log`);
> `__zone_watermark_ok` computed an unbounded trusted-pointer offset
> (`results/r-zone-watermark-20261004/twentysix/console.log`);
> `pid_child_should_wake` used an invalid variable offset into
> `signal_struct` (`results/r-pid-child-20261004/twentysix/console.log`).
> The candidate sequence stopped at the third blocker. None of these three
> was admitted, so none contributes compiled calls.

Recorded command/input/tool observations:

- `r-avg-vruntime-20261004/twentysix/console.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #5 SMP PREEMPT Sun Oct  4 06:05:47 UTC 2026

Observed results (source statements, including failed attempts):

- `r-avg-vruntime-20261004/twentysix/console.log`: mount: mounting tmpfs on /tmp/m failed: No such file or directory
- `r-avg-vruntime-20261004/twentysix/console.log`: libbpf: prog 'ebpfos_function_entry': BPF program load failed: Permission denied
- `r-avg-vruntime-20261004/twentysix/console.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-avg-vruntime-20261004/twentysix/console.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-avg-vruntime-20261004/twentysix/console.log`: COMPOSED_FAIL divergence, incomplete admission, or no compiled calls
- `r-avg-vruntime-20261004.tar.gz:artifact-counts`: regular_files=2
- `r-avg-vruntime-20261004.tar.gz:artifact-counts`: member_bytes=46979

The extract contains 39 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-avg-vruntime-20261004.tar.gz.001.csv](r-avg-vruntime-20261004.tar.gz.001.csv).
