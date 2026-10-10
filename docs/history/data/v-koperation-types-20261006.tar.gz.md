# v-koperation-types-20261006.tar.gz

Recorded 2026-10-10 from `results/v-koperation-types-20261006.tar.gz`. Run date 2026-10-06 (name); lane V; stored allocation 447,586,304 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-v-verifier-rounds.md](../../../docs/history/2026-10-10-v-verifier-rounds.md):

> Raw evidence: `results/v-koperation-types-20261006.tar.gz`. It retains both
> actual object sets, protected compiler assets and source snapshots, source-unit
> hashes, stock/composed wire and decoded output, raw failures, corrected form
> checks and flag diagnostics. This commit explicitly cites focused binary IR
> `focus/before-lifter.bc`, `focus/after-lifter.bc`,
> `focus/before-native-pointer-reads.bc`, `focus/after-native-pointer-reads.bc`.
> Whole-cohort IR and full native ELF/images stay outside results. The exact
> canonical runtime image is referenced by its durable path and hash above.
> Removed product Python generators are never restored or called.

Recorded command/input/tool observations:

- `v-koperation-types-20261006/candidate/10878-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-koperation-types/assets/1f230d4d98-route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-koperation-types/candidate/functions/10878/entry.bc -o /workspaces/repository/.build/v-koperation-types/candidate/functions/10878/entry-0.bc
- `v-koperation-types-20261006/candidate/11470-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-koperation-types/assets/1f230d4d98-route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-koperation-types/candidate/functions/11470/entry.bc -o /workspaces/repository/.build/v-koperation-types/candidate/functions/11470/entry-0.bc
- `v-koperation-types-20261006/candidate/11471-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/v-koperation-types/assets/1f230d4d98-route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/v-koperation-types/candidate/functions/11471/entry.bc -o /workspaces/repository/.build/v-koperation-types/candidate/functions/11471/entry-0.bc

Observed results (source statements, including failed attempts):

- `v-koperation-types-20261006/candidate/10537-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `v-koperation-types-20261006/candidate/10594-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `v-koperation-types-20261006/archive-files.sha256.json`: guest-producers/runtime/compose_admitted.c=2d5b31ddb3b16785bf7005dbecbdfe387c7cc0c5cf25c8a7dcfb611780f26e92
- `v-koperation-types-20261006/archive-files.sha256.json`: producers/candidate/x86_ir_pass.cpp=0ed8f3f05575718e802700c7c61c8a8235ea1b95013eaa8b15e1341bc97a20fa
- `v-koperation-types-20261006/archive-files.sha256.json`: producers/control/x86_ir_pass.cpp=4c861180666226dc15079228e6597d99db28f03f7c74fdbf52126da8e770bd21
- `v-koperation-types-20261006.tar.gz:artifact-counts`: member_bytes=1199729003
- `v-koperation-types-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1539
- `v-koperation-types-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=19

The extract contains 332,796 observation/field/table rows from 3561 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 75,371 regular files and read 38,684 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- v-koperation-types-20261006/comparison.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-koperation-types-20261006/compiler-assets/79fb4e2bf5-koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-koperation-types-20261006/compiler-assets/99de188d24-native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-koperation-types-20261006/prior-native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review
- v-koperation-types-20261006/verified-noreturn-functions.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [v-koperation-types-20261006.tar.gz.001.csv](v-koperation-types-20261006.tar.gz.001.csv), [v-koperation-types-20261006.tar.gz.002.csv](v-koperation-types-20261006.tar.gz.002.csv), [v-koperation-types-20261006.tar.gz.003.csv](v-koperation-types-20261006.tar.gz.003.csv), [v-koperation-types-20261006.tar.gz.004.csv](v-koperation-types-20261006.tar.gz.004.csv), [v-koperation-types-20261006.tar.gz.005.csv](v-koperation-types-20261006.tar.gz.005.csv), [v-koperation-types-20261006.tar.gz.006.csv](v-koperation-types-20261006.tar.gz.006.csv), [v-koperation-types-20261006.tar.gz.007.csv](v-koperation-types-20261006.tar.gz.007.csv), [v-koperation-types-20261006.tar.gz.008.csv](v-koperation-types-20261006.tar.gz.008.csv), [v-koperation-types-20261006.tar.gz.009.csv](v-koperation-types-20261006.tar.gz.009.csv), [v-koperation-types-20261006.tar.gz.010.csv](v-koperation-types-20261006.tar.gz.010.csv), [v-koperation-types-20261006.tar.gz.011.csv](v-koperation-types-20261006.tar.gz.011.csv), [v-koperation-types-20261006.tar.gz.012.csv](v-koperation-types-20261006.tar.gz.012.csv), [v-koperation-types-20261006.tar.gz.013.csv](v-koperation-types-20261006.tar.gz.013.csv), [v-koperation-types-20261006.tar.gz.014.csv](v-koperation-types-20261006.tar.gz.014.csv), [v-koperation-types-20261006.tar.gz.015.csv](v-koperation-types-20261006.tar.gz.015.csv), [v-koperation-types-20261006.tar.gz.016.csv](v-koperation-types-20261006.tar.gz.016.csv), [v-koperation-types-20261006.tar.gz.017.csv](v-koperation-types-20261006.tar.gz.017.csv), [v-koperation-types-20261006.tar.gz.018.csv](v-koperation-types-20261006.tar.gz.018.csv), [v-koperation-types-20261006.tar.gz.019.csv](v-koperation-types-20261006.tar.gz.019.csv), [v-koperation-types-20261006.tar.gz.020.csv](v-koperation-types-20261006.tar.gz.020.csv), [v-koperation-types-20261006.tar.gz.021.csv](v-koperation-types-20261006.tar.gz.021.csv), [v-koperation-types-20261006.tar.gz.022.csv](v-koperation-types-20261006.tar.gz.022.csv), [v-koperation-types-20261006.tar.gz.023.csv](v-koperation-types-20261006.tar.gz.023.csv), [v-koperation-types-20261006.tar.gz.024.csv](v-koperation-types-20261006.tar.gz.024.csv), [v-koperation-types-20261006.tar.gz.025.csv](v-koperation-types-20261006.tar.gz.025.csv), [v-koperation-types-20261006.tar.gz.026.csv](v-koperation-types-20261006.tar.gz.026.csv), [v-koperation-types-20261006.tar.gz.027.csv](v-koperation-types-20261006.tar.gz.027.csv), [v-koperation-types-20261006.tar.gz.028.csv](v-koperation-types-20261006.tar.gz.028.csv), [v-koperation-types-20261006.tar.gz.029.csv](v-koperation-types-20261006.tar.gz.029.csv), [v-koperation-types-20261006.tar.gz.030.csv](v-koperation-types-20261006.tar.gz.030.csv), [v-koperation-types-20261006.tar.gz.031.csv](v-koperation-types-20261006.tar.gz.031.csv), [v-koperation-types-20261006.tar.gz.032.csv](v-koperation-types-20261006.tar.gz.032.csv), [v-koperation-types-20261006.tar.gz.033.csv](v-koperation-types-20261006.tar.gz.033.csv), [v-koperation-types-20261006.tar.gz.034.csv](v-koperation-types-20261006.tar.gz.034.csv), [v-koperation-types-20261006.tar.gz.035.csv](v-koperation-types-20261006.tar.gz.035.csv), [v-koperation-types-20261006.tar.gz.036.csv](v-koperation-types-20261006.tar.gz.036.csv), [v-koperation-types-20261006.tar.gz.037.csv](v-koperation-types-20261006.tar.gz.037.csv), [v-koperation-types-20261006.tar.gz.038.csv](v-koperation-types-20261006.tar.gz.038.csv), [v-koperation-types-20261006.tar.gz.039.csv](v-koperation-types-20261006.tar.gz.039.csv), [v-koperation-types-20261006.tar.gz.040.csv](v-koperation-types-20261006.tar.gz.040.csv), [v-koperation-types-20261006.tar.gz.041.csv](v-koperation-types-20261006.tar.gz.041.csv), [v-koperation-types-20261006.tar.gz.042.csv](v-koperation-types-20261006.tar.gz.042.csv), [v-koperation-types-20261006.tar.gz.043.csv](v-koperation-types-20261006.tar.gz.043.csv), [v-koperation-types-20261006.tar.gz.044.csv](v-koperation-types-20261006.tar.gz.044.csv), [v-koperation-types-20261006.tar.gz.045.csv](v-koperation-types-20261006.tar.gz.045.csv), [v-koperation-types-20261006.tar.gz.046.csv](v-koperation-types-20261006.tar.gz.046.csv).
