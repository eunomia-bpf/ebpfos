# p-timer-root-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-timer-root-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 15,290,368 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/timer-linkage.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/timer-linkage.md):

> Build scripts are `build-timer-current.sh` and `run-timer-current.sh` in this
> directory. Raw IR, BPF objects, BTF linkage reader/output, byte comparison,
> initramfs images, build logs and full guest logs are under
> `results/p-timer-root-20261002/` and
> `results/p-timer-root-internal-20261002/`. The fixed 139-candidate loop was
> not rerun: 35 BPF ELFs, zero verifier admissions, zero takeovers. A real route
> must bind a live typed root and represent nested pointer relationships with
> arena state or handles; private closure linkage is necessary for this map
> provenance test but does not establish those semantics.

Recorded command/input/tool observations:

- `p-timer-root-20261002/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-timer-root-20261002/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-timer-root-20261002/qemu-exit-code.txt`: 1
- `p-timer-root-20261002/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-timer-root-20261002/guest.log`: [    0.029361] Kernel command line: console=ttyS0 init=/init panic=-1
- `p-timer-root-20261002/guest.log`: processed 12 insns (limit 1000000) max_states_per_insn 0 total_states 1 peak_states 1 mark_read 0
- `p-timer-root-20261002/guest.log`: LOAD_RESULT -13

The extract contains 20 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 53 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- p-timer-root-20261002/linkage-compare.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-timer-root-20261002.tar.gz.key-001.csv](p-timer-root-20261002.tar.gz.key-001.csv).
