# v-btf-storage-reads-20261006.tar.gz

Recorded 2026-10-10 from `results/v-btf-storage-reads-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 185,982,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> The C++ LLVM trial types 489 reads in 133 cuts but gains no admissions;
> `89d9b53a` retains it as an experiment, with product-pass edits removed.
> Seventeen LLVM/libbpf fixtures pass. Fresh stock KVM on R's frozen 1,062-root
> matching image admits **21/791**, classes **205/46/519**, with no verdict change;
> 21 bind, 18 run clean, **6,324 compiled calls / zero fallbacks**, output equal
> to native. None of the admitted objects has a rewritten read. Original
> 1,031-cohort exact-object reload remains **9/784**, classes **24/17/734**.
> The original form audit is clean. Correction: the older matching audit
> looked up the fatal-call flags through a stale function label; actual BTF-ID
> matching finds `KF_NORETURN`, so its private terminal is valid. See the
> native-result report. See the report and
> complete comparison.
> Raw: `results/v-btf-storage-reads-20261006.tar.gz`.
> **End counts: original 9 accepted (24/17/734); frozen matching 21 accepted
> (205/46/519); 18 clean composed, V gain 0.**

Recorded command/input/tool observations:

- `v-btf-storage-reads-20261006/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026
- `v-btf-storage-reads-20261006/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026
- `v-btf-storage-reads-20261006/focus-load/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026

Observed results (source statements, including failed attempts):

- `v-btf-storage-reads-20261006/baseline-form-audit.json`: failures[0][0]=__get_user_pages
- `v-btf-storage-reads-20261006/baseline-form-audit.json`: failures[0][1]=__get_user_pages
- `v-btf-storage-reads-20261006/baseline-form-audit.json`: failures[0][2]=7128
- `v-btf-storage-reads-20261006.tar.gz:artifact-counts`: member_bytes=506525475
- `v-btf-storage-reads-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=791
- `v-btf-storage-reads-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18

The extract contains 195,849 observation/field/table rows from 1668 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 31,129 regular files and read 15,979 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-btf-storage-reads-20261006/comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-btf-storage-reads-20261006.tar.gz.001.csv](v-btf-storage-reads-20261006.tar.gz.001.csv), [v-btf-storage-reads-20261006.tar.gz.002.csv](v-btf-storage-reads-20261006.tar.gz.002.csv), [v-btf-storage-reads-20261006.tar.gz.003.csv](v-btf-storage-reads-20261006.tar.gz.003.csv), [v-btf-storage-reads-20261006.tar.gz.004.csv](v-btf-storage-reads-20261006.tar.gz.004.csv), [v-btf-storage-reads-20261006.tar.gz.005.csv](v-btf-storage-reads-20261006.tar.gz.005.csv), [v-btf-storage-reads-20261006.tar.gz.006.csv](v-btf-storage-reads-20261006.tar.gz.006.csv), [v-btf-storage-reads-20261006.tar.gz.007.csv](v-btf-storage-reads-20261006.tar.gz.007.csv), [v-btf-storage-reads-20261006.tar.gz.008.csv](v-btf-storage-reads-20261006.tar.gz.008.csv), [v-btf-storage-reads-20261006.tar.gz.009.csv](v-btf-storage-reads-20261006.tar.gz.009.csv), [v-btf-storage-reads-20261006.tar.gz.010.csv](v-btf-storage-reads-20261006.tar.gz.010.csv), [v-btf-storage-reads-20261006.tar.gz.011.csv](v-btf-storage-reads-20261006.tar.gz.011.csv), [v-btf-storage-reads-20261006.tar.gz.012.csv](v-btf-storage-reads-20261006.tar.gz.012.csv), [v-btf-storage-reads-20261006.tar.gz.013.csv](v-btf-storage-reads-20261006.tar.gz.013.csv), [v-btf-storage-reads-20261006.tar.gz.014.csv](v-btf-storage-reads-20261006.tar.gz.014.csv), [v-btf-storage-reads-20261006.tar.gz.015.csv](v-btf-storage-reads-20261006.tar.gz.015.csv), [v-btf-storage-reads-20261006.tar.gz.016.csv](v-btf-storage-reads-20261006.tar.gz.016.csv), [v-btf-storage-reads-20261006.tar.gz.017.csv](v-btf-storage-reads-20261006.tar.gz.017.csv), [v-btf-storage-reads-20261006.tar.gz.018.csv](v-btf-storage-reads-20261006.tar.gz.018.csv), [v-btf-storage-reads-20261006.tar.gz.019.csv](v-btf-storage-reads-20261006.tar.gz.019.csv), [v-btf-storage-reads-20261006.tar.gz.020.csv](v-btf-storage-reads-20261006.tar.gz.020.csv), [v-btf-storage-reads-20261006.tar.gz.021.csv](v-btf-storage-reads-20261006.tar.gz.021.csv), [v-btf-storage-reads-20261006.tar.gz.022.csv](v-btf-storage-reads-20261006.tar.gz.022.csv), [v-btf-storage-reads-20261006.tar.gz.023.csv](v-btf-storage-reads-20261006.tar.gz.023.csv), [v-btf-storage-reads-20261006.tar.gz.024.csv](v-btf-storage-reads-20261006.tar.gz.024.csv), [v-btf-storage-reads-20261006.tar.gz.025.csv](v-btf-storage-reads-20261006.tar.gz.025.csv), [v-btf-storage-reads-20261006.tar.gz.026.csv](v-btf-storage-reads-20261006.tar.gz.026.csv), [v-btf-storage-reads-20261006.tar.gz.027.csv](v-btf-storage-reads-20261006.tar.gz.027.csv), [v-btf-storage-reads-20261006.tar.gz.028.csv](v-btf-storage-reads-20261006.tar.gz.028.csv).
