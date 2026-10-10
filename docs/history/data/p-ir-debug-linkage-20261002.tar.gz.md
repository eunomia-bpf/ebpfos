# p-ir-debug-linkage-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-ir-debug-linkage-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 17,719,296 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/ir-debug-linkage.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/ir-debug-linkage.md):

> With `P_ROOT_INTERNALIZE_TARGET=1`, both saved source closures pass `opt
> -passes=p-entry-root,verify`, disassemble without invalid-debug warnings,
> and emit exactly the same BPF disassembly as the prior text-edited objects.
> The BTF FUNC records also match: `hrtimer_active` id 43, proto 42, static
> linkage 0; `xfrm_policy_lookup_inexact_addr` id 61, proto 48, static linkage
> 0. Raw IR, objects, disassembly comparisons, BTF reader output, initramfs and
> full guest logs are under `results/p-ir-debug-linkage-20261002/`.

Recorded command/input/tool observations:

- `p-ir-debug-linkage-20261002/timer-build/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-ir-debug-linkage-20261002/timer-build/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `p-ir-debug-linkage-20261002/xfrm-btf-linkage.tsv`: counts.results/p-ir-debug-linkage-20261002/xfrm-build/root.o.results/p-entry-root-local-20261002/root.o=1
- `p-ir-debug-linkage-20261002/entry-btf-linkage.tsv`: counts.results/p-ir-debug-linkage-20261002/timer-build/root.o.results/p-timer-root-internal-20261002/root.o=1
- `p-ir-debug-linkage-20261002/entry-btf-linkage.tsv`: counts.results/p-ir-debug-linkage-20261002/timer-build/root.o.results/p-ir-debug-linkage-20261002/xfrm-build/root.o=1
- `p-ir-debug-linkage-20261002/entry-btf-linkage.tsv`: counts.results/p-ir-debug-linkage-20261002/timer-build/root.o.results/p-entry-root-local-20261002/root.o=1
- `p-ir-debug-linkage-20261002/timer-build/qemu-exit-code.txt`: 1
- `p-ir-debug-linkage-20261002/timer-build/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: [    0.031781] Kernel command line: console=ttyS0 init=/init panic=-1
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: processed 40 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: LOAD_RESULT -22
- `p-ir-debug-linkage-20261002/timer-btf-linkage.tsv`: counts.results/p-ir-debug-linkage-20261002/timer-build/root.o.results/p-timer-root-internal-20261002/root.o=1

The extract contains 48 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 80 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-ir-debug-linkage-20261002.tar.gz.key-001.csv](p-ir-debug-linkage-20261002.tar.gz.key-001.csv).
