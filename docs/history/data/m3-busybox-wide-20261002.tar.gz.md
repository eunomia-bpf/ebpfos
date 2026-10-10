# m3-busybox-wide-20261002.tar.gz

Header audit, 2026-10-10: 14 table(s) have a data record where the original reader assumed a header. Their counts in the primary CSV are corrected to include that record; `first_data_record` preserves its cells. `later_rows_with_inferred_keys` retains the earlier positional interpretation and must not be read as named source columns. Duplicate inferred keys can have lost later cells; this is an extraction limit, not a source verdict. The raw archive was already removed before this defect was found; no fresh reread is claimed. See [m3-busybox-wide-20261002.tar.gz.header-audit.csv](m3-busybox-wide-20261002.tar.gz.header-audit.csv) and [the lesson](../../lessons/headerless-result-tables.md).

Recorded 2026-10-10 from `results/m3-busybox-wide-20261002.tar.gz`. Run date 2026-10-02 (name); lane M3; stored allocation 176,754,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/wide-mul-round.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/wide-mul-round.md):

> Raw host test, both coverage tables, compiler logs, objects, and guest logs
> are in `results/m3-busybox-wide-20261002.tar.gz` (176,748,651 bytes,
> 3,589 entries). The archive was read back and checked for the two coverage
> tables, the host result, and both lowered guest logs before the uncompressed
> directory was removed. Incremental cost: 87 generic LLVM pass lines and
> 12 compiler-driver lines; zero effects, arch headers, kernel changes, or
> target-specific lowering rules.

From [docs/lessons/backend-overflow-libcalls.md](../../../docs/lessons/backend-overflow-libcalls.md):

> The same unsupported library-call boundary appeared before the end-state design. 595d8769 and the whole signed comparison report lowered `vruntime_eligible`'s explicit signed i128 product comparison into exact high/low 64-bit words. Host checks covered all four comparisons, 343 edge triples and 100,000 seeded triples. Matching KVM moved 101→102 emitted objects but stayed 12 admitted: the new object next rejected its synthetic NULL memory input. Raw: `results/m3-busybox-wide-20261002.tar.gz`.

Recorded command/input/tool observations:

- `m3-busybox-wide-20261002/lowered/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-busybox-wide-20261002/lowered/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m3-busybox-wide-20261002/lowered/work/14314/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/14314/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/14314.o
- `m3-busybox-wide-20261002/lowered/work/11507/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/11507/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/11507.o
- `m3-busybox-wide-20261002/lowered/work/3404/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/3404/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/3404.o
- `m3-busybox-wide-20261002/lowered/work/13298/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/13298/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/13298.o
- `m3-busybox-wide-20261002/lowered/work/14531/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/14531/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/14531.o
- `m3-busybox-wide-20261002/lowered/work/12130/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-busybox-wide-20261002/lowered/work/12130/abi.bc -o /workspaces/repository/results/m3-busybox-wide-20261002/lowered/objects/12130.o

Observed results (source statements, including failed attempts):

- `m3-busybox-wide-20261002/lowered/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-busybox-wide-20261002/lowered/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-busybox-wide-20261002/lowered/guests/0/guest.log`: OPEN_FAIL -2
- `m3-busybox-wide-20261002/lowered/guests/0/guest.log`: PROGRAM f_probe_entry FAIL fd=-2
- `m3-busybox-wide-20261002/host/result.log`: wide_mul_compare_pass cases=100343 predicates=4
- `m3-busybox-wide-20261002/lowered/inventory/functions.tsv`: numeric.internal_calls.count=20774
- `m3-busybox-wide-20261002/lowered/inventory/functions.tsv`: numeric.donor_calls.count=20774
- `m3-busybox-wide-20261002/lowered/inventory/functions.tsv`: numeric.indirect_calls.count=20774
- `m3-busybox-wide-20261002/lowered/preflight.tsv`: counts.reason_id.12445=719
- `m3-busybox-wide-20261002/lowered/preflight.tsv`: counts.reason_id.3=1
- `m3-busybox-wide-20261002/control/coverage.tsv`: counts.first_failure.verifier_func_info=10
- `m3-busybox-wide-20261002/control/coverage.tsv`: counts.first_failure.verifier_line_info=6
- `m3-busybox-wide-20261002/control/coverage.tsv`: counts.first_failure.bpf_call_abi=2
- `m3-busybox-wide-20261002/control/coverage.tsv`: numeric.internal_calls.count=1021
- `m3-busybox-wide-20261002/control/coverage.tsv`: numeric.donor_calls.count=1021
- `m3-busybox-wide-20261002/control/coverage.tsv`: numeric.indirect_calls.count=1021

The extract contains 49,287 observation/field/table rows from 63 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,271 regular files and read 2,535 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [m3-busybox-wide-20261002.tar.gz.001.csv](m3-busybox-wide-20261002.tar.gz.001.csv), [m3-busybox-wide-20261002.tar.gz.002.csv](m3-busybox-wide-20261002.tar.gz.002.csv), [m3-busybox-wide-20261002.tar.gz.003.csv](m3-busybox-wide-20261002.tar.gz.003.csv), [m3-busybox-wide-20261002.tar.gz.004.csv](m3-busybox-wide-20261002.tar.gz.004.csv), [m3-busybox-wide-20261002.tar.gz.005.csv](m3-busybox-wide-20261002.tar.gz.005.csv), [m3-busybox-wide-20261002.tar.gz.006.csv](m3-busybox-wide-20261002.tar.gz.006.csv).
