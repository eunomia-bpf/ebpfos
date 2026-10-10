# p-encoded-refusals-20261010.tar.gz

Recorded 2026-10-10 from `results/p-encoded-refusals-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p encoded refusals 20261010. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-encoded-refusals-20261010/check.log`: sha256_blocks_phe False error: unlowered x86 assembly: opcode=XSHA256; effect instruction requires its lowering: XSHA256 in sha256_blocks_phe at line 5204825
- `p-encoded-refusals-20261010/check.log`: delay_halt_tpause False error: unlowered x86 assembly: opcode=TPAUSE; effect instruction requires its lowering: TPAUSE in delay_halt_tpause at line 3748100
- `p-encoded-refusals-20261010/initial-index-scope.log`: {'arm': 'baseline', 'id': 20913, 'function': 'delay_halt_tpause', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: MC instruction parse failed in delay_halt_tpause at line 3748100', 'whole_image_batch': False, 'intermediate_hashes': {'assembly-requirements.bc': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'idioms.bc': '0122df559117b57919417f9fce94e00fd57caf7fcca34e895e866e67562d11b7', 'optimize.bc': 'c8ac610abd261422a83413721e57113c04ea6f428be9d05b45669414cc593cda', 'assembly.bc': '47711157d71b13578c5bfc5993ea1426ac07e2e437e21c1e5383889426e7441b', 'types.bc': '35e
- `p-encoded-refusals-20261010/scope.log`: {'arm': 'baseline', 'id': 20913, 'function': 'delay_halt_tpause', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: MC instruction parse failed in delay_halt_tpause at line 3748100', 'whole_image_batch': False, 'intermediate_hashes': {'assembly-requirements.bc': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'idioms.bc': '0122df559117b57919417f9fce94e00fd57caf7fcca34e895e866e67562d11b7', 'optimize.bc': 'c8ac610abd261422a83413721e57113c04ea6f428be9d05b45669414cc593cda', 'assembly.bc': '47711157d71b13578c5bfc5993ea1426ac07e2e437e21c1e5383889426e7441b', 'types.bc': '35e
- `p-encoded-refusals-20261010/scope.log`: {'arm': 'candidate', 'id': 15484, 'function': 'sha256_blocks_phe', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: opcode=XSHA256; effect instruction requires its lowering: XSHA256 in sha256_blocks_phe at line 5204825', 'whole_image_batch': False, 'intermediate_hashes': {'assembly-requirements.bc': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'idioms.bc': 'cb6f38d63f076f074ef2d2b80a85c3f6bd965d9c4be46efbf425e1090b8ba7d2', 'optimize.bc': '3e481766dd23e9f96807743dcfaf12759fb2a519204b8e84fb65536286522efb', 'assembly.bc': 'bc21e884f16988c446c9443b5c31e5285d7080a307b7
- `p-encoded-refusals-20261010/scope.log`: {'arm': 'candidate', 'id': 20913, 'function': 'delay_halt_tpause', 'compiled': False, 'stage': 'assembly-requirements', 'message': 'error: unlowered x86 assembly: opcode=TPAUSE; effect instruction requires its lowering: TPAUSE in delay_halt_tpause at line 3748100', 'whole_image_batch': False, 'intermediate_hashes': {'assembly-requirements.bc': 'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855', 'idioms.bc': '0122df559117b57919417f9fce94e00fd57caf7fcca34e895e866e67562d11b7', 'optimize.bc': 'c8ac610abd261422a83413721e57113c04ea6f428be9d05b45669414cc593cda', 'assembly.bc': '47711157d71b13578c5bfc5993ea1426ac07e2e437e21c

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 66 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

CSV extracts: [p-encoded-refusals-20261010.tar.gz.001.csv](p-encoded-refusals-20261010.tar.gz.001.csv).
