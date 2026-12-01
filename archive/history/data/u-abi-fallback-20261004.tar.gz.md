# u-abi-fallback-20261004.tar.gz

Recorded 2026-10-10 from `results/u-abi-fallback-20261004.tar.gz`. Run date 2026-10-04 (name); workstream U; stored allocation 28,401,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/u-imports-native/WIDE-ABI-RETRY.md](../../../docs/history/toolchain-before-end-state/u-imports-native/WIDE-ABI-RETRY.md):

> Raw evidence: `results/u-abi-fallback-20261004/` (`target11`, `optin2`,
> `target11-f696-image`, `selected-f696-load`, `provider-optin2`,
> `provider-optin2-f696-image`, `provider-selected-f696-load`). The guest image
> is the `f696333e3` matching source/config variant with the generated 18-entry
> kfunc set, SHA-256
> `290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
> The small retained image is `.build/u-cut-kfunc-f696-image.bzImage`; its
> source and intermediate build directories were removed after the guest runs.
> Remaining missing-BTF classes include static-call symbols and globals absent
> from vmlinux BTF. Native pointer imports still need lifetime and effect
> contracts for stock-verifier admission.

Recorded command/input/tool observations:

- `u-abi-fallback-20261004/target11/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `u-abi-fallback-20261004/provider-selected-f696-load/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026
- `u-abi-fallback-20261004/provider-selected-f696-load/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 08:52:07 UTC 2026

Observed results (source statements, including failed attempts):

- `u-abi-fallback-20261004/target11/guests/0/guest.log`: OPEN_FAIL -4005
- `u-abi-fallback-20261004/target11/guests/0/guest.log`: libbpf: object '13127__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `u-abi-fallback-20261004/target11-driver.log`: guest=1 verified=2
- `u-abi-fallback-20261004/target11-driver.log`: total=11 bpf=6 verified=2
- `u-abi-fallback-20261004/target11/whole-forms.tsv`: rows=53395
- `u-abi-fallback-20261004/provider-optin2/native-btf-functions.txt`: trace_raw_output_percpu_alloc_percpu_fail
- `u-abi-fallback-20261004/provider-optin2/native-btf-functions.txt`: tracefs_failed_creating
- `u-abi-fallback-20261004/provider-optin2/native-btf-functions.txt`: tty_ldisc_failto

The extract contains 89,063 observation/field/table rows from 63 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 394 regular files and read 248 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Reader inspection version: 7.

CSV extracts: [u-abi-fallback-20261004.tar.gz.001.csv](u-abi-fallback-20261004.tar.gz.001.csv), [u-abi-fallback-20261004.tar.gz.002.csv](u-abi-fallback-20261004.tar.gz.002.csv), [u-abi-fallback-20261004.tar.gz.003.csv](u-abi-fallback-20261004.tar.gz.003.csv), [u-abi-fallback-20261004.tar.gz.004.csv](u-abi-fallback-20261004.tar.gz.004.csv), [u-abi-fallback-20261004.tar.gz.005.csv](u-abi-fallback-20261004.tar.gz.005.csv), [u-abi-fallback-20261004.tar.gz.006.csv](u-abi-fallback-20261004.tar.gz.006.csv), [u-abi-fallback-20261004.tar.gz.007.csv](u-abi-fallback-20261004.tar.gz.007.csv), [u-abi-fallback-20261004.tar.gz.008.csv](u-abi-fallback-20261004.tar.gz.008.csv), [u-abi-fallback-20261004.tar.gz.009.csv](u-abi-fallback-20261004.tar.gz.009.csv), [u-abi-fallback-20261004.tar.gz.010.csv](u-abi-fallback-20261004.tar.gz.010.csv), [u-abi-fallback-20261004.tar.gz.011.csv](u-abi-fallback-20261004.tar.gz.011.csv).
