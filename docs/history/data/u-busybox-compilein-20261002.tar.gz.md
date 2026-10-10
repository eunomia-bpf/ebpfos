# u-busybox-compilein-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-busybox-compilein-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 35,131,392 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-COMPILE-IN.md](../../../experiments/u-imports/BUSYBOX-COMPILE-IN.md):

> After the workspace restart removed the prior `/tmp` LTO and guest artifacts,
> Lane U used the rebuilt ACPI-enabled matching-image LTO input at pinned kernel
> `860ca4a0`, with Clang/LLVM 18.1.3. The saved 1,077-name BusyBox execution
> set from `results/m2-busybox-frontier-20261001/executed-frontier.tsv` has
> 1,071 unique definitions in this image; six names are absent. Compiler pass
> revision `c300741f`, the unchanged generated KOperation table, bound-pair
> table, and input hashes are recorded under
> `results/u-busybox-compilein-20261002/`.

Recorded command/input/tool observations:

- `u-busybox-compilein-20261002/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-compilein-20261002/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-compilein-20261002/image-inputs.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `u-busybox-compilein-20261002/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `u-busybox-compilein-20261002/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `u-busybox-compilein-20261002/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `u-busybox-compilein-20261002/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-compilein-20261002/guests/0/qemu-exit-code.txt`: 0
- `u-busybox-compilein-20261002/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `u-busybox-compilein-20261002/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `u-busybox-compilein-20261002/guests/0/guest.log`: processed 5 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-busybox-compilein-20261002/coverage.tsv`: numeric.internal_calls.count=1071
- `u-busybox-compilein-20261002/coverage.tsv`: numeric.donor_calls.count=1071
- `u-busybox-compilein-20261002/coverage.tsv`: numeric.indirect_calls.count=1071
- `u-busybox-compilein-20261002/functions.tsv`: numeric.internal_calls.count=20774
- `u-busybox-compilein-20261002/functions.tsv`: numeric.donor_calls.count=20774
- `u-busybox-compilein-20261002/functions.tsv`: numeric.indirect_calls.count=20774

The extract contains 1,731 observation/field/table rows from 8 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 162 regular files and read 22 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- u-busybox-compilein-20261002/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-compilein-20261002/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-busybox-compilein-20261002/declaration-calls.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [u-busybox-compilein-20261002.tar.gz.key-001.csv](u-busybox-compilein-20261002.tar.gz.key-001.csv).
