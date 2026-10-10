# u-nullable-store-20261010.tar.gz

Recorded 2026-10-10 from `results/u-nullable-store-20261010.tar.gz`. Run date 2026-10-10 (name); lane U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [tests/typed-pointer-stores/README.md](../../../tests/typed-pointer-stores/README.md):

> ```sh
> python3 -P tests/typed-pointer-stores/run.py \
>   --canonical /workspaces/canonical/20261006-2d3e88d9f \
>   --image .build/u-nullable-store-kernel/arch/x86/boot/bzImage \
>   --btf .build/u-nullable-store-kernel/vmlinux \
>   --types-plugin .build/u-nullable-store-control/types.so \
>   --build .build/u-nullable-store-control \
>   --out results/u-nullable-store-20261010
> ```

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-nullable-store-20261010/candidate.serial.log`: libbpf: prog 'control': BPF program load failed: -EACCES
- `u-nullable-store-20261010/candidate.serial.log`: libbpf: prog 'control': failed to load: -EACCES
- `u-nullable-store-20261010/candidate.serial.log`: BPF input=0 result=0 rc=0
- `u-nullable-store-20261010/candidate.serial.log`: BPF input=1 result=0 rc=0
- `u-nullable-store-20261010/candidate.serial.log`: BPF input=2 result=0 rc=0
- `u-nullable-store-20261010/verdicts.json`: cases[48].admitted=0
- `u-nullable-store-20261010/verdicts.json`: cases[49].verdict=admitted
- `u-nullable-store-20261010/verdicts.json`: cases[49].admitted=1

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 252 regular files and read 185 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- u-nullable-store-20261010/field-fact-checks/asm-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/bulk-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/external-initializer-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/initializer-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/nonnull-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/null-writer-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/partial-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review
- u-nullable-store-20261010/field-fact-checks/poison-facts.tsv: no unambiguous named header; cells retained by position, column meanings need review

12 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [u-nullable-store-20261010.tar.gz.001.csv](u-nullable-store-20261010.tar.gz.001.csv), [u-nullable-store-20261010.tar.gz.002.csv](u-nullable-store-20261010.tar.gz.002.csv), [u-nullable-store-20261010.tar.gz.003.csv](u-nullable-store-20261010.tar.gz.003.csv), [u-nullable-store-20261010.tar.gz.004.csv](u-nullable-store-20261010.tar.gz.004.csv), [u-nullable-store-20261010.tar.gz.005.csv](u-nullable-store-20261010.tar.gz.005.csv), [u-nullable-store-20261010.tar.gz.006.csv](u-nullable-store-20261010.tar.gz.006.csv), [u-nullable-store-20261010.tar.gz.007.csv](u-nullable-store-20261010.tar.gz.007.csv), [u-nullable-store-20261010.tar.gz.008.csv](u-nullable-store-20261010.tar.gz.008.csv), [u-nullable-store-20261010.tar.gz.009.csv](u-nullable-store-20261010.tar.gz.009.csv), [u-nullable-store-20261010.tar.gz.010.csv](u-nullable-store-20261010.tar.gz.010.csv), [u-nullable-store-20261010.tar.gz.011.csv](u-nullable-store-20261010.tar.gz.011.csv), [u-nullable-store-20261010.tar.gz.012.csv](u-nullable-store-20261010.tar.gz.012.csv), [u-nullable-store-20261010.tar.gz.013.csv](u-nullable-store-20261010.tar.gz.013.csv), [u-nullable-store-20261010.tar.gz.014.csv](u-nullable-store-20261010.tar.gz.014.csv), [u-nullable-store-20261010.tar.gz.015.csv](u-nullable-store-20261010.tar.gz.015.csv), [u-nullable-store-20261010.tar.gz.016.csv](u-nullable-store-20261010.tar.gz.016.csv), [u-nullable-store-20261010.tar.gz.017.csv](u-nullable-store-20261010.tar.gz.017.csv), [u-nullable-store-20261010.tar.gz.018.csv](u-nullable-store-20261010.tar.gz.018.csv), [u-nullable-store-20261010.tar.gz.019.csv](u-nullable-store-20261010.tar.gz.019.csv), [u-nullable-store-20261010.tar.gz.020.csv](u-nullable-store-20261010.tar.gz.020.csv).
