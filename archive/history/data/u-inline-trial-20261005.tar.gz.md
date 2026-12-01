# u-inline-trial-20261005.tar.gz

Recorded 2026-10-10 from `results/u-inline-trial-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 466,944 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> The final image and the preceding filtered run completed four-vCPU KVM
> loading and composed BusyBox execution with identical native-control output
> and no first divergence. Raw output: `results/u-c775-final-round-20261005.tar.gz`,
> `results/u-c775-retain-round-20261005.tar.gz`,
> `results/u-provider-c775-20261005.tar.gz`, and
> `results/u-inline-trial-20261005.tar.gz`. R's broad reference is
> `results/r-unified-c775-20261005.tar.gz`. The final archive includes both
> the generated include and full binding manifest; images and IR remain out
> of `results/`.

Recorded command/input/tool observations:

- `u-inline-trial-20261005/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `u-inline-trial-20261005/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-inline-trial-20261005/guest.log`: libbpf: prog 'ebpfos_program': BPF program load failed: -EINVAL
- `u-inline-trial-20261005/guest.log`: libbpf: prog 'ebpfos_program': failed to load: -EINVAL
- `u-inline-trial-20261005/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-inline-trial-20261005/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-inline-trial-20261005/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-inline-trial-20261005/build.tsv`: outcomes[0].reason=
- `u-inline-trial-20261005.tar.gz:artifact-counts`: regular_files=73
- `u-inline-trial-20261005.tar.gz:artifact-counts`: member_bytes=2384493

The extract contains 10,157 observation/field/table rows from 17 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 73 regular files and read 42 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-inline-trial-20261005.tar.gz.001.csv](u-inline-trial-20261005.tar.gz.001.csv), [u-inline-trial-20261005.tar.gz.002.csv](u-inline-trial-20261005.tar.gz.002.csv).
