# m3-restricted-bw-live-20261001c.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/m3-restricted-bw-live-20261001c.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 30,265,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/bandwidth-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/bandwidth-summary.md):

> With `mbps=1`, the KVM oracle held `/dev/nullb0` open across native, executed
> fault, attached-native, component and return-to-native I/O. A bounded fsynced
> write made each request fit the driver's roughly 20 KiB tick budget while
> the full phase crossed it. The fault phase recorded `faults=1`, `active=0`,
> `native=6`, `queue_timer=0`. The component phase recorded `native=4`,
> `queue_timer=1`, `hardirq=1`, `faults=0`; switching back raised native entries
> to 9. The guest exited 0. Raw:
> `results/m3-restricted-bw-live-20261001c/guest.log`. Earlier oversized-I/O
> attempts stalled in the workload and are retained under `...20261001a/` and
> `...20261001b/`; they are not takeover passes. The existing null_blk
> softirq/request-timer oracle passed both modes on the updated image:
> `results/m3-restricted-bw-live-20261001c/old-route-regression/mode-{1,2}/guest.log`.

Recorded command/input/tool observations:

- `m3-restricted-bw-live-20261001c/guest.log`: [    0.000000] Linux version 7.1.8-00169-gdfec4419af13-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT_DYNAMIC Thu Oct  1 20:15:16 UTC 2026
- `m3-restricted-bw-live-20261001c/old-route-regression/mode-1/guest.log`: [    0.000000] Linux version 7.1.8-00169-gdfec4419af13-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT_DYNAMIC Thu Oct  1 20:15:16 UTC 2026
- `m3-restricted-bw-live-20261001c/old-route-regression/mode-2/guest.log`: [    0.000000] Linux version 7.1.8-00169-gdfec4419af13-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #11 SMP PREEMPT_DYNAMIC Thu Oct  1 20:15:16 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-restricted-bw-live-20261001c/guest.log`: libbpf: BTF loading error: -EINVAL
- `m3-restricted-bw-live-20261001c/old-route-regression/provider-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-bw-live-20261001c/old-route-regression/provider-build.log`: context=timer imports=0 rejected=0
- `m3-restricted-bw-live-20261001c/bandwidth-build.log`: context=timer imports=0 rejected=0
- `m3-restricted-bw-live-20261001c/route/route.tsv`: 0 data rows; columns: null_cmd_timer_expired, 248, 16, 0
- `m3-restricted-bw-live-20261001c/route/queue-timer-route.tsv`: 0 data rows; columns: nullb_bwtimer_fn, 288, 32, 280, 0, 404, 20000000
- `m3-restricted-bw-live-20261001c/bandwidth/capabilities.tsv`: 0 data rows; columns: import, contexts, may_sleep
- `m3-restricted-bw-live-20261001c/bandwidth/imports-timer.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-bw-live-20261001c/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `m3-restricted-bw-live-20261001c/guest.log`: M3_BW_IO phase=native result=0
- `m3-restricted-bw-live-20261001c/completion/imports-softirq.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-bw-live-20261001c/completion/imports-timer.tsv`: 0 data rows; columns: import, context, status
- `m3-restricted-bw-live-20261001c/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#11)
- `m3-restricted-bw-live-20261001c/completion-build.log`: context=softirq imports=0 rejected=0
- `m3-restricted-bw-live-20261001c/completion-build.log`: context=timer imports=0 rejected=0

The extract contains 71 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 166 regular files and read 33 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m3-restricted-bw-live-20261001c.tar.gz.key-001.csv](m3-restricted-bw-live-20261001c.tar.gz.key-001.csv).
