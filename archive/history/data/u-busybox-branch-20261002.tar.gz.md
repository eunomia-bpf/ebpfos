# u-busybox-branch-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-branch-20261002.tar.gz`. Run date 2026-10-02 (name); workstream U; stored allocation 165,421,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-ALTERNATIVE-BRANCH.md](../../archive/experiments/u-imports/BUSYBOX-ALTERNATIVE-BRANCH.md):

> `__get_pfnblock_flags_mask` is the sole new BPF object; no objects or
> admissions were lost. Its preflight stop cleared, but stock loading reaches
> `BPF map '12269__u.bss' is referenced but wasn't created` for `mem_section`.
> This is a separate global-data binding failure. No composed execution is
> claimed. Synthetic-entry admission is not execution, and arena compat
> isolation is not verification.
>
> Raw trace, exact joins, form table, coverage, BPF objects, and guest logs:
> `results/u-busybox-branch-20261002/{trace,control,candidate}/`.

Recorded command/input/tool observations:

- `u-busybox-branch-20261002/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 21:44:32 UTC 2026
- `u-busybox-branch-20261002/candidate/work/11659/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/11659/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/11659.o
- `u-busybox-branch-20261002/candidate/work/12227/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-branch-20261002/candidate/work/12227/abi.bc -o /workspaces/repository/results/u-busybox-branch-20261002/candidate/objects/12227.o

Observed results (source statements, including failed attempts):

- `u-busybox-branch-20261002/executed.tsv`: counts.first_failure.=992
- `u-busybox-branch-20261002/executed.tsv`: outcomes[0].first_failure=
- `u-busybox-branch-20261002/whole-forms.tsv`: rows=52505
- `u-busybox-branch-20261002/whole-forms.tsv`: counts.kind.module_asm=15395
- `u-busybox-branch-20261002/whole-forms.tsv`: counts.kind.asm=32499
- `u-busybox-branch-20261002.tar.gz:artifact-counts`: member_bytes=1296882478
- `u-busybox-branch-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=406
- `u-busybox-branch-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=10

The extract contains 114,713 observation/field/table rows from 87 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,635 regular files and read 2,922 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-branch-20261002.tar.gz.001.csv](u-busybox-branch-20261002.tar.gz.001.csv), [u-busybox-branch-20261002.tar.gz.002.csv](u-busybox-branch-20261002.tar.gz.002.csv), [u-busybox-branch-20261002.tar.gz.003.csv](u-busybox-branch-20261002.tar.gz.003.csv), [u-busybox-branch-20261002.tar.gz.004.csv](u-busybox-branch-20261002.tar.gz.004.csv), [u-busybox-branch-20261002.tar.gz.005.csv](u-busybox-branch-20261002.tar.gz.005.csv), [u-busybox-branch-20261002.tar.gz.006.csv](u-busybox-branch-20261002.tar.gz.006.csv), [u-busybox-branch-20261002.tar.gz.007.csv](u-busybox-branch-20261002.tar.gz.007.csv), [u-busybox-branch-20261002.tar.gz.008.csv](u-busybox-branch-20261002.tar.gz.008.csv), [u-busybox-branch-20261002.tar.gz.009.csv](u-busybox-branch-20261002.tar.gz.009.csv), [u-busybox-branch-20261002.tar.gz.010.csv](u-busybox-branch-20261002.tar.gz.010.csv), [u-busybox-branch-20261002.tar.gz.011.csv](u-busybox-branch-20261002.tar.gz.011.csv), [u-busybox-branch-20261002.tar.gz.012.csv](u-busybox-branch-20261002.tar.gz.012.csv).
