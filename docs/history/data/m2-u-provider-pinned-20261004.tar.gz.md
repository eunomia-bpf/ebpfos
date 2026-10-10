# m2-u-provider-pinned-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-u-provider-pinned-20261004.tar.gz`. Run date 2026-10-04 (name); lane M2; stored allocation 703,537,152 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> M2's prior selected cut of the pinned 1,031-function cohort has **888
> compiled / 221 stock-verifier diagnostic admissions / 667 compiled but
> rejected** in nine complete four-vCPU KVM batches. Its
> per-function decision table contains
> all 667 terminal guest or loader messages, source paths, patterns, and
> first-barrier classes: **(a) 92 type/provenance lost by lowering or entry,
> (b) 50 source operations that full types do not prove, (c) 525 import,
> loader, map, compiler-generated arena, or emitted-form barriers**.
> The exact pinned image SHA-256 is
> `7767923836531a11a5d2964facd290364dc481f74cbf6a5a9f821d36208d908f`;
> the frozen libbpf SHA-256 is
> `cc0b1e6193ebd417cffc19c90b13c06d55b861afb22e3b16da89e791e9f2288b`.
> Selection and raw guest coverage are
> `/workspaces/canonical/20261004-f696333e3/selected221/` and
> `results/m2-u-provider-pinned-20261004/selected-full-load/`.

Recorded command/input/tool observations:

- `m2-u-provider-pinned-20261004/candidate-cd66/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-provider-pinned-20261004/candidate-cd66/guests/4/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-u-provider-pinned-20261004/candidate-cd66/guests/5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-u-provider-pinned-20261004/candidate-cd66/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-u-provider-pinned-20261004/candidate-cd66/guests/0/guest.log`: OPEN_FAIL -2
- `m2-u-provider-pinned-20261004/candidate-cd66/ready-koperations/classes.tsv`: rows=59
- `m2-u-provider-pinned-20261004/candidate-cd66/ready-koperations/classes.tsv`: counts.status.ready=44
- `m2-u-provider-pinned-20261004/candidate-cd66/ready-koperations/classes.tsv`: counts.status.descriptor_needed=11
- `m2-u-provider-pinned-20261004.tar.gz:artifact-counts`: member_bytes=1938051403
- `m2-u-provider-pinned-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=33
- `m2-u-provider-pinned-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=2646

The extract contains 203,406 observation/field/table rows from 178 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20,194 regular files and read 17,219 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-u-provider-pinned-20261004/candidate-cd66/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-u-provider-pinned-20261004/candidate-cd66/section-features.tsv: 768 rows disagree with the table header
- m2-u-provider-pinned-20261004/candidate-cd66/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-u-provider-pinned-20261004/candidate-p317/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-u-provider-pinned-20261004/candidate-p317/section-features.tsv: 768 rows disagree with the table header
- m2-u-provider-pinned-20261004/candidate-p317/section-features.tsv: no unambiguous named header; cells retained by position, column meanings need review
- m2-u-provider-pinned-20261004/candidate/whole-forms.tsv: 1 rows disagree with the table header
- m2-u-provider-pinned-20261004/candidate/bound-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

10 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-u-provider-pinned-20261004.tar.gz.001.csv](m2-u-provider-pinned-20261004.tar.gz.001.csv), [m2-u-provider-pinned-20261004.tar.gz.002.csv](m2-u-provider-pinned-20261004.tar.gz.002.csv), [m2-u-provider-pinned-20261004.tar.gz.003.csv](m2-u-provider-pinned-20261004.tar.gz.003.csv), [m2-u-provider-pinned-20261004.tar.gz.004.csv](m2-u-provider-pinned-20261004.tar.gz.004.csv), [m2-u-provider-pinned-20261004.tar.gz.005.csv](m2-u-provider-pinned-20261004.tar.gz.005.csv), [m2-u-provider-pinned-20261004.tar.gz.006.csv](m2-u-provider-pinned-20261004.tar.gz.006.csv), [m2-u-provider-pinned-20261004.tar.gz.007.csv](m2-u-provider-pinned-20261004.tar.gz.007.csv), [m2-u-provider-pinned-20261004.tar.gz.008.csv](m2-u-provider-pinned-20261004.tar.gz.008.csv), [m2-u-provider-pinned-20261004.tar.gz.009.csv](m2-u-provider-pinned-20261004.tar.gz.009.csv), [m2-u-provider-pinned-20261004.tar.gz.010.csv](m2-u-provider-pinned-20261004.tar.gz.010.csv), [m2-u-provider-pinned-20261004.tar.gz.011.csv](m2-u-provider-pinned-20261004.tar.gz.011.csv), [m2-u-provider-pinned-20261004.tar.gz.012.csv](m2-u-provider-pinned-20261004.tar.gz.012.csv), [m2-u-provider-pinned-20261004.tar.gz.013.csv](m2-u-provider-pinned-20261004.tar.gz.013.csv), [m2-u-provider-pinned-20261004.tar.gz.014.csv](m2-u-provider-pinned-20261004.tar.gz.014.csv), [m2-u-provider-pinned-20261004.tar.gz.015.csv](m2-u-provider-pinned-20261004.tar.gz.015.csv), [m2-u-provider-pinned-20261004.tar.gz.016.csv](m2-u-provider-pinned-20261004.tar.gz.016.csv), [m2-u-provider-pinned-20261004.tar.gz.017.csv](m2-u-provider-pinned-20261004.tar.gz.017.csv), [m2-u-provider-pinned-20261004.tar.gz.018.csv](m2-u-provider-pinned-20261004.tar.gz.018.csv), [m2-u-provider-pinned-20261004.tar.gz.019.csv](m2-u-provider-pinned-20261004.tar.gz.019.csv), [m2-u-provider-pinned-20261004.tar.gz.020.csv](m2-u-provider-pinned-20261004.tar.gz.020.csv), [m2-u-provider-pinned-20261004.tar.gz.021.csv](m2-u-provider-pinned-20261004.tar.gz.021.csv), [m2-u-provider-pinned-20261004.tar.gz.022.csv](m2-u-provider-pinned-20261004.tar.gz.022.csv), [m2-u-provider-pinned-20261004.tar.gz.023.csv](m2-u-provider-pinned-20261004.tar.gz.023.csv), [m2-u-provider-pinned-20261004.tar.gz.024.csv](m2-u-provider-pinned-20261004.tar.gz.024.csv).
