# u-busybox-inc32-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-inc32-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 155,463,680 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md](../../archive/experiments/u-imports/BUSYBOX-PERCPU-INC32.md):

> `clang++` built the LLVM 18.1.3 plugin, and `opt-18` verified extracted
> `path_get` IR with the inline asm replaced by helper 154 and `atomicrmw add`.
> Both full arms used the same 993 BusyBox-executed roots, IR, matching image
> SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
> bindings, KOperation IDs, committed ABI pass, and pinned other passes.
> Clang/llc reported Ubuntu LLVM 18.1.3. All three batches in each arm ended
> in real four-vCPU KVM guests. Raw coverage, preflight and guest logs are in
> `results/u-busybox-inc32-20261003/{baseline-full,candidate-full}/`.

Recorded command/input/tool observations:

- `u-busybox-inc32-20261003/baseline-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-inc32-20261003/baseline-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-inc32-20261003/baseline-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-inc32-20261003/baseline-full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-inc32-20261003/baseline-full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-inc32-20261003/baseline-full/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-inc32-20261003/baseline-full/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-inc32-20261003/baseline-full/whole-forms.tsv`: counts.kind.intrinsic=4613
- `u-busybox-inc32-20261003/candidate-full/machine-table.tsv`: counts.call_kind.call=563
- `u-busybox-inc32-20261003/candidate-full/machine-table.tsv`: counts.call_kind.callbr=11
- `u-busybox-inc32-20261003/candidate-full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 72,888 observation/field/table rows from 175 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 10,641 regular files and read 9,556 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

CSV extracts: [u-busybox-inc32-20261003.tar.gz.001.csv](u-busybox-inc32-20261003.tar.gz.001.csv), [u-busybox-inc32-20261003.tar.gz.002.csv](u-busybox-inc32-20261003.tar.gz.002.csv), [u-busybox-inc32-20261003.tar.gz.003.csv](u-busybox-inc32-20261003.tar.gz.003.csv), [u-busybox-inc32-20261003.tar.gz.004.csv](u-busybox-inc32-20261003.tar.gz.004.csv), [u-busybox-inc32-20261003.tar.gz.005.csv](u-busybox-inc32-20261003.tar.gz.005.csv), [u-busybox-inc32-20261003.tar.gz.006.csv](u-busybox-inc32-20261003.tar.gz.006.csv), [u-busybox-inc32-20261003.tar.gz.007.csv](u-busybox-inc32-20261003.tar.gz.007.csv), [u-busybox-inc32-20261003.tar.gz.008.csv](u-busybox-inc32-20261003.tar.gz.008.csv).
