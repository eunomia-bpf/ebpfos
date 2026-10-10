# r-busybox-entry-root-cohort-20261002.tar.gz

Recorded 2026-10-10 from `results/r-busybox-entry-root-cohort-20261002.tar.gz`. Run date 2026-10-02 (name); lane R; stored allocation 11,526,144 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/entry-root-cohort.md](../../../docs/history/runtime-before-end-state/entry-root-cohort.md):

> Raw paired logs, ELFs, hashes, and the 51-row summary:
> `results/r-busybox-entry-root-cohort-20261002/`. Generated guest root files
> and initramfs archives were removed after the guest logs were retained.
> This is an opt-in diagnostic comparison. The full 1,021-function metric
> has not been rerun and remains 101/12; no live component execution or
> takeover is claimed. A map root supplies bounded compat state but not
> Linux object identity or abstract-state equivalence. Arena compat safety
> is isolation, not verification.

Recorded command/input/tool observations:

- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/component-entry-root.LCnHBS/root/abi.bc -o /tmp/component-entry-root.LCnHBS/root.o
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-entry-root-cohort-20261002/14314/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `r-busybox-entry-root-cohort-20261002/14314/control-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/component-entry-root.LCnHBS/control/abi.bc -o /tmp/component-entry-root.LCnHBS/control.o
- `r-busybox-entry-root-cohort-20261002/11507/root-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/component-entry-root.QoNaNm/root/abi.bc -o /tmp/component-entry-root.QoNaNm/root.o
- `r-busybox-entry-root-cohort-20261002/11507/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-entry-root-cohort-20261002/11507/compiler.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `r-busybox-entry-root-cohort-20261002/11507/control-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /tmp/component-entry-root.QoNaNm/control/abi.bc -o /tmp/component-entry-root.QoNaNm/control.o

Observed results (source statements, including failed attempts):

- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `r-busybox-entry-root-cohort-20261002/5950.driver.log`: root did not reach expected PASS verdict
- `r-busybox-entry-root-cohort-20261002/14314/qemu-exit-code.txt`: 0
- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/tmp/component-entry-root.LCnHBS/root/abi.bc'.
- `r-busybox-entry-root-cohort-20261002/14314/root-codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@init_once.15434'
- `r-busybox-entry-root-cohort-20261002/14314/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `r-busybox-entry-root-cohort-20261002/4488/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `r-busybox-entry-root-cohort-20261002/4488/guest.log`: LOAD_RESULT -13
- `r-busybox-entry-root-cohort-20261002/4488/guest.log`: Kernel panic - not syncing: Attempted to kill init! exitcode=0x00000100
- `r-busybox-entry-root-cohort-20261002/4488/control-codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `r-busybox-entry-root-cohort-20261002/4488/control-codegen.log`: 1.	Running pass 'Function Pass Manager' on module '/tmp/component-entry-root.y6ftYJ/control/abi.bc'.
- `r-busybox-entry-root-cohort-20261002/4488/control-codegen.log`: 2.	Running pass 'BPF Assembly Printer' on function '@min_vruntime_cb_rotate'

The extract contains 38,961 observation/field/table rows from 55 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,728 regular files and read 1,517 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [r-busybox-entry-root-cohort-20261002.tar.gz.001.csv](r-busybox-entry-root-cohort-20261002.tar.gz.001.csv), [r-busybox-entry-root-cohort-20261002.tar.gz.002.csv](r-busybox-entry-root-cohort-20261002.tar.gz.002.csv), [r-busybox-entry-root-cohort-20261002.tar.gz.003.csv](r-busybox-entry-root-cohort-20261002.tar.gz.003.csv), [r-busybox-entry-root-cohort-20261002.tar.gz.004.csv](r-busybox-entry-root-cohort-20261002.tar.gz.004.csv), [r-busybox-entry-root-cohort-20261002.tar.gz.005.csv](r-busybox-entry-root-cohort-20261002.tar.gz.005.csv).
