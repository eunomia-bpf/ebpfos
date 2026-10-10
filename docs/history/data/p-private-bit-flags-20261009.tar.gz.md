# p-private-bit-flags-20261009.tar.gz

Recorded 2026-10-10 from `results/p-private-bit-flags-20261009.tar.gz`. Run date 2026-10-09 (name); lane P; stored allocation 2,211,840 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p private bit flags 20261009. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-private-bit-flags-20261009/initial-family-command.log`: Traceback (most recent call last):
- `p-private-bit-flags-20261009/initial-family-command.log`: File "/workspaces/repository/experiments/p-inline-asm/run-family.py", line 146, in <module>
- `p-private-bit-flags-20261009/initial-family-command.log`: command('codegen',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',build/'lifted.bc','-o',build/'closure.o'])

Observed results (source statements, including failed attempts):

- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].asm=.byte 0xf3,0x0f,0xa6,0xd0
- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].constraints=={ax},={cx},={si},{di},0,1,2,~{memory},~{dirflag},~{fpsr},~{flags}
- `p-private-bit-flags-20261009/baseline-mc.json`: failure_forms[0].first_function=sha256_blocks_phe
- `p-private-bit-flags-20261009/range-only-candidate-mc.log`: P_MEMCPY_LOOP	perf_trace_bpf_xdp_link_attach_failed
- `p-private-bit-flags-20261009/range-only-family-kvm/admission-verifier.log`: processed 792 insns (limit 1000000) max_states_per_insn 2 total_states 35 peak_states 35 mark_read 0
- `p-private-bit-flags-20261009/range-only-family-kvm/bpf-verifier.log`: processed 792 insns (limit 1000000) max_states_per_insn 2 total_states 35 peak_states 35 mark_read 0

The extract contains 62,054 observation/field/table rows from 20 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 85 regular files and read 68 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [p-private-bit-flags-20261009.tar.gz.001.csv](p-private-bit-flags-20261009.tar.gz.001.csv), [p-private-bit-flags-20261009.tar.gz.002.csv](p-private-bit-flags-20261009.tar.gz.002.csv), [p-private-bit-flags-20261009.tar.gz.003.csv](p-private-bit-flags-20261009.tar.gz.003.csv), [p-private-bit-flags-20261009.tar.gz.004.csv](p-private-bit-flags-20261009.tar.gz.004.csv), [p-private-bit-flags-20261009.tar.gz.005.csv](p-private-bit-flags-20261009.tar.gz.005.csv), [p-private-bit-flags-20261009.tar.gz.006.csv](p-private-bit-flags-20261009.tar.gz.006.csv), [p-private-bit-flags-20261009.tar.gz.007.csv](p-private-bit-flags-20261009.tar.gz.007.csv), [p-private-bit-flags-20261009.tar.gz.008.csv](p-private-bit-flags-20261009.tar.gz.008.csv).
