# p-following-align-20261009.tar.gz

Recorded 2026-10-10 from `results/p-following-align-20261009.tar.gz`. Run date 2026-10-09 (name); workstream P.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p following align 20261009. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-following-align-20261009/baseline-family.log`: subprocess.CalledProcessError: Command '['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', '/workspaces/repository/.build/p-following-align-baseline-driver/lifted.bc', '-o', '/workspaces/repository/.build/p-following-align-baseline-driver/closure.o']' returned non-zero exit status 1.
- `p-following-align-20261009/baseline-mc.json`: failure_forms[0].asm=.byte 0xf3,0x0f,0xa6,0xd0
- `p-following-align-20261009/baseline-mc.json`: failure_forms[0].constraints=={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags}
- `p-following-align-20261009/prepared-input-identity.json.gz`: compiler.loop-counts.so=c81d50ddacea7392e0e4695460c0969a7f38cea8084bfb1e45e5838db5245914
- `p-following-align-20261009.tar.gz:artifact-counts`: regular_files=30

These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 30 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-following-align-20261009.tar.gz.001.csv](p-following-align-20261009.tar.gz.001.csv), [p-following-align-20261009.tar.gz.002.csv](p-following-align-20261009.tar.gz.002.csv), [p-following-align-20261009.tar.gz.003.csv](p-following-align-20261009.tar.gz.003.csv), [p-following-align-20261009.tar.gz.004.csv](p-following-align-20261009.tar.gz.004.csv), [p-following-align-20261009.tar.gz.005.csv](p-following-align-20261009.tar.gz.005.csv).
## Retention

Raw removed after this analysis and its CSV were pushed (commit `c40b9ecf`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
