# p-frozen-stack-20261012

Recorded 2026-10-10 from `results/p-frozen-stack-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p frozen stack 20261012. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-frozen-stack-20261012/host-controller.log`: FileNotFoundError: [Errno 2] No such file or directory: PosixPath('/workspaces/repository/.build/p-next-family/frozen-stack-probe')
- `p-frozen-stack-20261012/scoped-controller.log`: {"arm": "before", "source_sha256": "5b046ab63f5bb14326ebe1040dc92117feb1bea0f0c540f80bd147505c73a37e", "compiler_plugin_sha256": "6d5343fb3c4fe7ee27bc0b5498b0b2b55634aa3cb65fe87ca9bcbd3122338104", "compiled": false, "stage": "codegen", "message": "LLVM ERROR: Named registers not implemented for this target"}
- `p-frozen-stack-20261012/host-controller.log`: result=subprocess.run([args.probe.resolve(),path,path.with_suffix('.out.ll')],capture_output=True)
- `p-frozen-stack-20261012/host-final-controller.log`: PASS 10 frozen RSP transport controls; host only

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 55 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-frozen-stack-20261012.001.csv](p-frozen-stack-20261012.001.csv).
