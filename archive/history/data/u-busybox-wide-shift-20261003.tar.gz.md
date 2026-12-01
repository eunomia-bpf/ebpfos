# u-busybox-wide-shift-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-wide-shift-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 155,525,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-MUL32.md](../../archive/experiments/u-imports/BUSYBOX-MUL32.md):

> The full matching-image 993-function set used image SHA-256
> `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
> the same selected functions, KOperation IDs, bindings, and frozen other passes
> as `results/u-busybox-wide-shift-20261003/candidate-full/`. Clang and llc
> reported Ubuntu LLVM 18.1.3. All three batches finished in real four-vCPU
> KVM guests (`F_GUEST_END` in each log). Raw coverage, preflight, object and
> guest failure logs: `results/u-busybox-mul32-20261003/full/`.

Recorded command/input/tool observations:

- `u-busybox-wide-shift-20261003/baseline-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-wide-shift-20261003/baseline-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-wide-shift-20261003/baseline-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-wide-shift-20261003/baseline-full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-wide-shift-20261003/baseline-full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-wide-shift-20261003/baseline-full/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-wide-shift-20261003/baseline-full/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-wide-shift-20261003/baseline-full/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-wide-shift-20261003/target-current/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-wide-shift-20261003/target-current/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-wide-shift-20261003/target-current/machine-table.tsv`: counts.call_kind.module=384

The extract contains 86,564 observation/field/table rows from 207 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10,692 regular files and read 9,605 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-wide-shift-20261003.tar.gz.001.csv](u-busybox-wide-shift-20261003.tar.gz.001.csv), [u-busybox-wide-shift-20261003.tar.gz.002.csv](u-busybox-wide-shift-20261003.tar.gz.002.csv), [u-busybox-wide-shift-20261003.tar.gz.003.csv](u-busybox-wide-shift-20261003.tar.gz.003.csv), [u-busybox-wide-shift-20261003.tar.gz.004.csv](u-busybox-wide-shift-20261003.tar.gz.004.csv), [u-busybox-wide-shift-20261003.tar.gz.005.csv](u-busybox-wide-shift-20261003.tar.gz.005.csv), [u-busybox-wide-shift-20261003.tar.gz.006.csv](u-busybox-wide-shift-20261003.tar.gz.006.csv), [u-busybox-wide-shift-20261003.tar.gz.007.csv](u-busybox-wide-shift-20261003.tar.gz.007.csv), [u-busybox-wide-shift-20261003.tar.gz.008.csv](u-busybox-wide-shift-20261003.tar.gz.008.csv), [u-busybox-wide-shift-20261003.tar.gz.009.csv](u-busybox-wide-shift-20261003.tar.gz.009.csv), [u-busybox-wide-shift-20261003.tar.gz.010.csv](u-busybox-wide-shift-20261003.tar.gz.010.csv).
