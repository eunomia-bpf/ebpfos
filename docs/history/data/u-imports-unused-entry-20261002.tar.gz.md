# u-imports-unused-entry-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-unused-entry-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 22,573,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/P-UNUSED-ENTRY-ADMISSION.md](../../../experiments/u-imports/P-UNUSED-ENTRY-ADMISSION.md):

> The wrapper was compiled with Clang 18.1.3 (`-target bpf -fshort-wchar -O0`),
> linked to P's `pre-abi.ll.gz`, and lowered with LLVM 18.1.3 `llc -mcpu=v3`.
> The BPF object has a call relocation to the separate `bad_file_open`
> subprogram, no unresolved symbols, and the subprogram's `.text` bytes match
> P's earlier codegen object exactly. Raw source, object, and comparison bytes:
> `results/u-imports-unused-entry-20261002/`.

Recorded command/input/tool observations:

- `u-imports-unused-entry-20261002/guest.log`: [    0.000000] Linux version 7.1.8-00213-gf22125085ecf (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #19 SMP PREEMPT_DYNAMIC Fri Oct  2 02:56:44 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-unused-entry-20261002/guest.log`: libbpf: BTF loading error: -22
- `u-imports-unused-entry-20261002/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1
- `u-imports-unused-entry-20261002/guest.log`: [    0.028906] Kernel command line: console=ttyS0 init=/init panic=-1
- `u-imports-unused-entry-20261002/guest.log`: libbpf: Error loading .BTF into kernel: -22. BTF is optional, ignoring.
- `u-imports-unused-entry-20261002/guest.log`: processed 7 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `u-imports-unused-entry-20261002/guest.log`: PROGRAM ops_provider PASS fd=3
- `u-imports-unused-entry-20261002/guest.log`: LOAD_RESULT 0

The extract contains 9 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33 regular files and read 2 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-unused-entry-20261002.tar.gz.key-001.csv](u-imports-unused-entry-20261002.tar.gz.key-001.csv).
