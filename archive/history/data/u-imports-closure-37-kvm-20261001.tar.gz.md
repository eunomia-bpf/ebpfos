# u-imports-closure-37-kvm-20261001.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/u-imports-closure-37-kvm-20261001.tar.gz`. Run date 2026-10-01 (name); workstream U; stored allocation 7,393,280 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-u-imports-rounds.md](../../../docs/history/2026-10-10-u-imports-rounds.md):

> No compiled export or native donor call was bound. These pending rows are
> static import candidates, not measured `D_L`. A real four-vCPU KVM guest
> retried the five ELFs: three failed external BTF lookup, one had no typed
> program entry, and one loaded with no recognized program. Zero programs
> reached the stock verifier or executed. Raw:
> `results/u-imports-closure-37-kvm-20261001/guest.log` (Linux image SHA-256
> `8a71103569afcec2639c293ce5e5b4d0b1b700bfcbc091abba52045c9b1e70dd`).
> This guest image is newer than the P IR snapshot; layout parity was not
> established. Arena compat supplies isolation, not verification.

From [docs/lessons/extracted-global-definition.md](../../../docs/lessons/extracted-global-definition.md):

> The earlier 2026-10-01 1b3698b7 provider-closure repair already invalidated an `llvm-extract` trial that omitted referenced global definitions. The whole compile-in record marks those raw trials with `INVALID.txt` and excludes their apparent state reductions. The corrected slices kept imported function roots, internal helpers and referenced constant/writable globals through LLVM GlobalDCE. The 37-object replay still had 30 writable-state stops, two codegen failures and five ELFs; a real four-vCPU KVM retry admitted or executed none. Raw: `results/u-imports-closure-37-20261001/` and `results/u-imports-closure-37-kvm-20261001/guest.log`. Its later guest image had no re-established layout parity with P's earlier IR. This is evidence that omitted state was an extraction error, not evidence of compiled ownership or a component that ran.

Recorded command/input/tool observations:

- `u-imports-closure-37-kvm-20261001/guest.log`: [    0.000000] Linux version 7.1.8-00188-g87dbe0a524a5-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #62 SMP PREEMPT_DYNAMIC Thu Oct  1 22:23:10 UTC 2026

Observed results (source statements, including failed attempts):

- `u-imports-closure-37-kvm-20261001/guest.log`: OPEN_FAIL -2
- `u-imports-closure-37-kvm-20261001/qemu-exit-code.txt`: 1
- `u-imports-closure-37-kvm-20261001/guest.log`: [    0.000000] Command line: console=ttyS0 init=/init panic=-1

The extract contains 27 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 24 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [u-imports-closure-37-kvm-20261001.tar.gz.key-001.csv](u-imports-closure-37-kvm-20261001.tar.gz.key-001.csv).
