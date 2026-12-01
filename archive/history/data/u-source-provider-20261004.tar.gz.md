# u-source-provider-20261004.tar.gz

Recorded 2026-10-10 from `results/u-source-provider-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 10,977,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/SOURCE-PROVIDER-FRONTIER.md](../../archive/experiments/u-imports/SOURCE-PROVIDER-FRONTIER.md):

> The selected object set and matching image are unchanged, so the table cites
> the completed nine-batch KVM cohort in
> `results/u-global-data-probe-20261004/full891/`. The two focused provider
> retries and their four-vCPU guest failures are in
> `results/u-source-provider-20261004/`. The latest separate composed run is
> 26 functions, 23 exercised; composition was not rerun with these rejected
> provider variants. Arena compatibility provides isolation, not verification.

Recorded command/input/tool observations:

- `u-source-provider-20261004/kvfree-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026
- `u-source-provider-20261004/kvfree-two/work/12583/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-source-provider-20261004/kvfree-two/work/12583/optimized.bc -o /workspaces/repository/results/u-source-provider-20261004/kvfree-two/objects/12583.o
- `u-source-provider-20261004/kvfree-two-guest/guest-0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sun Oct  4 22:31:14 UTC 2026

Observed results (source statements, including failed attempts):

- `u-source-provider-20261004/kvfree-guest/guest-0/guest.log`: libbpf: object '12583__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-source-provider-20261004/kvfree-guest/guest-0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `u-source-provider-20261004/kvfree-guest/map-exports.tsv`: rows=1
- `u-source-provider-20261004/kvfree-guest/guest-0/qemu-exit-code.txt`: 0
- `u-source-provider-20261004/kvfree-guest/guest-0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-source-provider-20261004/kvfree/native-btf-functions.txt`: tracefs_failed_creating
- `u-source-provider-20261004/kvfree/native-btf-functions.txt`: tty_ldisc_failto
- `u-source-provider-20261004/targets.tsv`: rows=1

The extract contains 26,091 observation/field/table rows from 30 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 206 regular files and read 130 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-source-provider-20261004.tar.gz.001.csv](u-source-provider-20261004.tar.gz.001.csv), [u-source-provider-20261004.tar.gz.002.csv](u-source-provider-20261004.tar.gz.002.csv), [u-source-provider-20261004.tar.gz.003.csv](u-source-provider-20261004.tar.gz.003.csv).
