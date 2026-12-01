# m2-busybox-wide-shift-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Header audit, 2026-10-10: 1 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m2-busybox-wide-shift-20261002.tar.gz.header-audit.csv](m2-busybox-wide-shift-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m2-busybox-wide-shift-20261002.tar.gz`. Run date 2026-10-02 (name); workstream M2; stored allocation 16,584,704 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/wide-shift-round.md](../../../experiments/m2-busybox-set/wide-shift-round.md):

> The generic BPF ABI pass now lowers a direct-only expression of the form
> `(zext(a) * zext(b) + zext(c)) >> zext(shift)`, truncated to 64 bits.
> It computes the product's low and high words from four 32-bit partial
> products, carries the addition into the high word, and selects the correct
> result for shifts below 64, from 64 to 127, and above 127. It only matches
> zero-extended inputs of at most 64 bits and leaves other 128-bit arithmetic
> untouched. LLVM 18's BPF backend cannot emit the original `__multi3` and
> `__lshrti3` sequence. The lowered host fixture matched the mathematical
> 128-bit result for 2,376 boundary cases and 100,000 seeded random cases;
> the same lowered fixture emitted a BPF ELF. Raw host result:
> `results/m2-busybox-wide-shift-20261002/full/host-arithmetic.txt`.

Recorded command/input/tool observations:

- `m2-busybox-wide-shift-20261002/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-wide-shift-20261002/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-wide-shift-20261002/full/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-wide-shift-20261002/full/guests/1/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m2-busybox-wide-shift-20261002/full/target-logs/6402/codegen-mc.log`: /workspaces/repository/results/m2-busybox-wide-shift-20261002/full/work/6402/codegen.s:656:2: error: invalid register/token name
- `m2-busybox-wide-shift-20261002/full/target-logs/13256/codegen-mc.log`: /workspaces/repository/results/m2-busybox-wide-shift-20261002/full/work/13256/codegen.s:1135:2: error: invalid register/token name
- `m2-busybox-wide-shift-20261002/full/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m2-busybox-wide-shift-20261002/full/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m2-busybox-wide-shift-20261002/full/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m2-busybox-wide-shift-20261002/full/preflight.tsv`: counts.reason_id.12445=705
- `m2-busybox-wide-shift-20261002/full/preflight.tsv`: counts.reason_id.3=1
- `m2-busybox-wide-shift-20261002/full/preflight.tsv`: counts.reason_id.4=1
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.kind.asm=572
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.kind.intrinsic=2
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.kind.module_asm=384
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.call_kind.call=563
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.call_kind.callbr=11
- `m2-busybox-wide-shift-20261002/full/machine-table.tsv`: counts.call_kind.module=384

The extract contains 12,632 observation/field/table rows from 10 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 183 regular files and read 43 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [m2-busybox-wide-shift-20261002.tar.gz.key-001.csv](m2-busybox-wide-shift-20261002.tar.gz.key-001.csv), [m2-busybox-wide-shift-20261002.tar.gz.key-002.csv](m2-busybox-wide-shift-20261002.tar.gz.key-002.csv).
