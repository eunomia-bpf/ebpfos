# px3-nofault-store-prefix-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-nofault-store-prefix-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nofault-store-prefix/README.md](../../../experiments/proto/archive/native-abi/nofault-store-prefix/README.md):

> Raw and analysis: `results/px3-nofault-store-prefix-20261010-01/` is a host-only
> failed module build, with commands and compressed build log. An attempted
> private core-function call referenced unexported `__x86_indirect_thunk_nt_rax`
> at modpost; it never reached KVM or registered a probe. The successful
> `results/px3-nofault-store-prefix-20261010-02/` uses the local copy body above
> and retains compressed build/module/disassembly, serial, verifier logs, own
> objects, admitted bytecode/JIT and JIT disassembly. Key CSV
> analyzes both runs: one build-failure row, 1,200 native/compiled case rows with
> full native/helper destination snapshots, admission/size records and final
> verdict (1,227 records, 211,118 bytes). Both raw directories remain retained.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-nofault-store-prefix-20261010-01/build.log.gz`: ERROR: modpost: "__x86_indirect_thunk_nt_rax" [probe.ko] undefined!
- `px3-nofault-store-prefix-20261010-01/build.log.gz`: make[3]: *** [/workspaces/repository/kernel/scripts/Makefile.modpost:147: Module.symvers] Error 1
- `px3-nofault-store-prefix-20261010-01/build.log.gz`: make[2]: *** [/workspaces/repository/kernel/Makefile:2115: modpost] Error 2
- `px3-nofault-store-prefix-20261010-01/build.log.gz`: make[1]: *** [/workspaces/repository/kernel/Makefile:248: __sub-make] Error 2
- `px3-nofault-store-prefix-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 3 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nofault-store-prefix-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nofault-store-prefix-20261010-01.tar.gz.001.csv](px3-nofault-store-prefix-20261010-01.tar.gz.001.csv).
