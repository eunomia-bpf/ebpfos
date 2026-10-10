# q-kop-post-cr-reads-current-20261003.tar.gz

Recorded 2026-10-10 from `results/q-kop-post-cr-reads-current-20261003.tar.gz`. Run date 2026-10-03 (name); lane Q; stored allocation 4,063,232 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md](../../../docs/history/2026-10-10-p-planner-kop-opcodes-rounds.md):

> The canonical 999-function cohort was rerun at parent `ddf17dc8` with the
> published matching image, IR, CPU feature snapshot, bound pairs, and lowering
> table. Three four-vCPU KVM batches produced 260 BPF objects and 95 ordinary
> stock-verifier admissions. The published 81-function dead-entry retry was
> also rerun in four-vCPU KVM: 81 BPF objects and six admissions. Thus the full
> canonical total remains **260/999 BPF and 101/999 stock-verifier admitted**,
> the same as the `ad788e7a` round. All codegen and admission results match
> function by function; only `update_rq_clock` changed failure label from
> `libbpf_load_failed` to `verifier_pointer_type`. Raw output is under
> `results/q-kop-post-cr-reads-current-20261003/`,
> `results/q-kop-post-cr-reads-retry-20261003/`, and the corresponding
> `results/p-kop-opcodes/canonical-post-cr-reads-{current,retry}.log` files.
> The first diagnostic rerun with the older section-off table is preserved in
> `results/q-kop-post-cr-reads-20261003/`; its ordinary 260/95 result is not
> the comparison used here. The pinned guest image lacks the new CR descriptors,
> and P has not lowered these source forms to them; the attributable gain in
> verified or composed BusyBox functions is zero. Arena compat isolation is not
> verification, and no new composed BusyBox takeover was measured.

Recorded command/input/tool observations:

- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `q-kop-post-cr-reads-current-20261003/guests/2/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026

Observed results (source statements, including failed attempts):

- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: OPEN_FAIL -2
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: libbpf: Error in probe_ldimm64_full_range_off(): Program unexpectedly failed with message: .
- `q-kop-post-cr-reads-current-20261003/inventory/functions.tsv`: numeric.internal_calls.count=20802
- `q-kop-post-cr-reads-current-20261003/inventory/functions.tsv`: numeric.donor_calls.count=20802
- `q-kop-post-cr-reads-current-20261003/inventory/functions.tsv`: numeric.indirect_calls.count=20802
- `q-kop-post-cr-reads-current-20261003/guests/0/qemu-exit-code.txt`: 0
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: Command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-cr-reads-current-20261003/guests/0/guest.log`: Kernel command line: console=ttyS0 init=/init panic=-1
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.kind.asm=572
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.kind.intrinsic=2
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.kind.module_asm=384
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.call_kind.call=563
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.call_kind.callbr=11
- `q-kop-post-cr-reads-current-20261003/machine-table.tsv`: counts.call_kind.module=384

The extract contains 93,855 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 75 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

Extraction limitations; raw is retained for further review:

- q-kop-post-cr-reads-current-20261003/whole-forms.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr-reads-current-20261003/preflight.tsv: no unambiguous named header; cells retained by position, column meanings need review
- q-kop-post-cr-reads-current-20261003/guests/1/guest.log: 3699010 bytes of text not read
- q-kop-post-cr-reads-current-20261003/patterns.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [q-kop-post-cr-reads-current-20261003.tar.gz.001.csv](q-kop-post-cr-reads-current-20261003.tar.gz.001.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.002.csv](q-kop-post-cr-reads-current-20261003.tar.gz.002.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.003.csv](q-kop-post-cr-reads-current-20261003.tar.gz.003.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.004.csv](q-kop-post-cr-reads-current-20261003.tar.gz.004.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.005.csv](q-kop-post-cr-reads-current-20261003.tar.gz.005.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.006.csv](q-kop-post-cr-reads-current-20261003.tar.gz.006.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.007.csv](q-kop-post-cr-reads-current-20261003.tar.gz.007.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.008.csv](q-kop-post-cr-reads-current-20261003.tar.gz.008.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.009.csv](q-kop-post-cr-reads-current-20261003.tar.gz.009.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.010.csv](q-kop-post-cr-reads-current-20261003.tar.gz.010.csv), [q-kop-post-cr-reads-current-20261003.tar.gz.011.csv](q-kop-post-cr-reads-current-20261003.tar.gz.011.csv).
