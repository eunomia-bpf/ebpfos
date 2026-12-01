# m3-restricted-bw-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-restricted-bw-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 20,164,608 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/bandwidth-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/bandwidth-summary.md):

> Recursive extraction exposes three imports:
> `blk_mq_start_stopped_hw_queues`, `hrtimer_cb_get_time`, and
> `hrtimer_forward`. The generated private-image adapter stages the queue-wake
> and timer-forward effects and links the unchanged callback. The context
> filter then reports zero unresolved imports. The resulting 23-instruction
> `BPF_PROG_TYPE_RAW_TRACEPOINT` program loaded on the stock verifier in the
> real KVM guest (`fd=3`, guest exit 0):
> `results/m3-restricted-bw-20261001/verifier/guest.log`. The prior NBD loader
> path still passes: `results/m3-restricted-bw-20261001/nbd-loader-regression/guest.log`.

Recorded command/input/tool observations:

- `m3-restricted-bw-20261001/verifier/guest.log`: [    0.000000] Linux version 7.1.8-00168-g8d3607b8e544 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Thu Oct  1 20:01:18 UTC 2026
- `m3-restricted-bw-20261001/nbd-loader-regression/guest.log`: [    0.000000] Linux version 7.1.8-00168-g8d3607b8e544 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #10 SMP PREEMPT_DYNAMIC Thu Oct  1 20:01:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-restricted-bw-20261001/filter.log`: context=timer imports=3 rejected=1
- `m3-restricted-bw-20261001/kernel-build.log`: /workspaces/repository/kernel/kernel/ebpfos/restricted_block.c:55:21: error: a function declaration without a prototype is deprecated in all versions of C [-Werror,-Wstrict-prototypes]
- `m3-restricted-bw-20261001/kernel-build.log`: /workspaces/repository/kernel/kernel/ebpfos/restricted_block.c:133:6: error: incompatible integer to pointer conversion passing 'long' to parameter of type 'unsigned long (*)()' [-Wint-conversion]
- `m3-restricted-bw-20261001/verifier/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-restricted-bw-20261001/route/route.tsv`: 0 data rows; columns: null_cmd_timer_expired, 248, 16, 0
- `m3-restricted-bw-20261001/route/queue-timer-route.tsv`: 0 data rows; columns: nullb_bwtimer_fn, 288, 32, 280, 0, 404, 20000000
- `m3-restricted-bw-20261001/sleepable-capabilities.tsv`: 3 data rows; columns: import, contexts, may_sleep
- `m3-restricted-bw-20261001/nbd-loader-regression/provider/layout.tsv`: 1 data rows; columns: command, size, status_offset, timer_offset
- `m3-restricted-bw-20261001/nbd-loader-regression/provider/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-bw-20261001/nbd-loader-regression/provider/imports-softirq.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-bw-20261001/generated/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-bw-20261001/generated/imports-timer.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-bw-20261001/kernel-build2.log`: Kernel: arch/x86/boot/bzImage is ready  (#11)

The extract contains 45 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 113 regular files and read 24 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-restricted-bw-20261001.tar.gz.key-001.csv](m3-restricted-bw-20261001.tar.gz.key-001.csv).
